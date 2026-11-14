import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.core.scheduler import CronScheduler
from backend.core.runs import RunStore, RunEngine
from backend.core.tool_registry import ToolRegistry


class DurableSchedulerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = RunStore(self.root/'runs.sqlite3')
        self.responses = []
        self.entered = asyncio.Event()

        async def model(*args, **kwargs):
            self.entered.set()
            if not self.responses:
                await asyncio.Event().wait()
            return self.responses.pop(0)

        self.engine = RunEngine(self.store, ToolRegistry(self.root), model)
        self.scheduler = CronScheduler(engine=self.engine, legacy_path=self.root/'schedules.json')

    async def asyncTearDown(self):
        await self.scheduler.stop()
        await self.engine.shutdown()
        self.tmp.cleanup()

    async def test_restart_and_overlap_keep_one_occurrence_and_one_run(self):
        job = self.scheduler.add_job('Read', 'Read local status', 10)
        await self.scheduler.tick(now=job['next_run'])
        await asyncio.wait_for(self.entered.wait(), 2)
        original = self.scheduler.list_jobs()[0]['occurrences'][0]
        await self.scheduler.tick(now=job['next_run']+100)
        restored = CronScheduler(engine=self.engine, legacy_path=self.root/'schedules.json')
        await restored.tick(now=job['next_run']+200)
        self.assertEqual(len(self.store.list()), 1)
        self.assertEqual(restored.list_jobs()[0]['occurrences'][0]['id'], original['id'])
        await self.engine.stop(original['run_id'])
        self.store.recover_interrupted()
        await restored.tick(now=job['next_run']+300)
        self.assertEqual(restored.list_jobs()[0]['occurrences'][0]['state'], 'PAUSED')
        self.assertEqual(len(self.store.list()), 1)

    async def test_interrupted_dispatch_is_durable_before_model_request(self):
        job = self.scheduler.add_job('Restart', 'Read status', 10)
        identity = self.scheduler._claim(job['id'], job['next_run'])
        self.assertEqual(self.store.get(identity)['state'], 'QUEUED')
        # Crash after transaction commit, before engine.start. New store/engine.
        restarted_store = RunStore(self.root/'runs.sqlite3')
        restarted_store.recover_interrupted()
        engine = RunEngine(restarted_store, ToolRegistry(self.root), self.engine.model)
        restored = CronScheduler(engine=engine, legacy_path=self.root/'schedules.json')
        try:
            await restored.tick(now=job['next_run']+100)
            occurrence = restored.list_jobs()[0]['occurrences'][0]
            self.assertEqual(occurrence['run_id'], identity)
            self.assertEqual(occurrence['state'], 'PAUSED')
            self.assertEqual(len(restarted_store.list()), 1)
            self.assertFalse(self.entered.is_set())
        finally:
            await engine.shutdown()

    async def test_exact_approval_and_cancelled_occurrence_states(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"approved.txt","content":"scheduled"}}', '{"final":"Done"}']
        job = self.scheduler.add_job('Write', 'Write a report', 10)
        await self.scheduler.tick(now=job['next_run'])
        occurrence = self.scheduler.list_jobs()[0]['occurrences'][0]
        await self.engine.wait(occurrence['run_id'])
        run = self.store.get(occurrence['run_id'])
        self.assertEqual(self.scheduler.list_jobs()[0]['occurrences'][0]['state'], 'WAITING_FOR_APPROVAL')
        self.assertFalse((self.root/'approved.txt').exists())
        with self.assertRaises(ValueError):
            await self.scheduler.control(job['id'],occurrence['id'],'pause')
        self.assertEqual(self.store.get(occurrence['run_id'])['pending_action']['id'],run['pending_action']['id'])
        await self.scheduler.tick(now=job['next_run']+50)
        self.assertEqual(len(self.store.list()), 1)
        with self.assertRaises(ValueError):
            await self.engine.approve(run['id'], True, 'stale')
        await self.engine.approve(run['id'], True, run['pending_action']['id'])
        await self.engine.wait(run['id'])
        self.assertEqual(self.scheduler.list_jobs()[0]['occurrences'][0]['state'], 'COMPLETED')
        self.assertEqual((self.root/'approved.txt').read_text(), 'scheduled')
        await self.scheduler.tick(now=job['next_run']+60)
        second = self.scheduler.list_jobs()[0]['occurrences'][0]
        await self.scheduler.control(job['id'], second['id'], 'cancel')
        self.assertEqual(self.scheduler.list_jobs()[0]['occurrences'][0]['state'], 'CANCELLED')

    async def test_atomic_dispatch_failure_preserves_occurrence_for_explicit_retry(self):
        job = self.scheduler.add_job('Retry', 'Read status', 10)
        with patch.object(self.engine, 'start', side_effect=RuntimeError('fixture dispatch failure')):
            await self.scheduler.tick(now=job['next_run'])
        occurrence = self.scheduler.list_jobs()[0]['occurrences'][0]
        self.assertEqual(occurrence['state'], 'PAUSED')
        await self.scheduler.tick(now=job['next_run']+100)
        self.assertEqual(len(self.store.list()), 1)
        self.responses = ['{"final":"Recovered"}']
        await self.scheduler.control(job['id'], occurrence['id'], 'resume')
        await self.engine.wait(occurrence['run_id'])
        self.assertEqual(self.scheduler.list_jobs()[0]['occurrences'][0]['state'], 'COMPLETED')
        self.assertEqual(len(self.store.list()), 1)

    async def test_legacy_migration_retains_bytes_history_and_requires_review(self):
        legacy = self.root/'legacy.json'
        records = [{'id':'old', 'name':'Legacy', 'prompt':'Inspect', 'model_id':'ollama/test',
                    'interval_seconds':15, 'next_run':1, 'enabled':True, 'history':[{'summary':'old report'}]}]
        legacy.write_text(json.dumps(records))
        original = legacy.read_bytes()
        migrated = CronScheduler(engine=self.engine, legacy_path=legacy)
        job = migrated.list_jobs()[0]
        self.assertEqual(job['history'], records[0]['history'])
        self.assertFalse(job['enabled'])
        await migrated.tick(now=100)
        self.assertEqual(len(self.store.list()), 0)
        migrated.set_enabled('old', True)
        await migrated.tick(now=100)
        self.assertEqual(len(self.store.list()), 1)
        self.assertEqual(legacy.read_bytes(), original)
        self.assertTrue(migrated.delete_job('old'))
        self.assertTrue(migrated.list_jobs()[0]['archived'])
        again = CronScheduler(engine=self.engine, legacy_path=legacy)
        self.assertEqual(len(again.list_jobs()), 1)

    async def test_claim_transaction_rolls_back_then_retries_same_due_time(self):
        job = self.scheduler.add_job('Atomic', 'Inspect', 10)
        with patch.object(self.store, '_event', side_effect=RuntimeError('fixture transaction interruption')):
            await self.scheduler.tick(now=job['next_run'])
        self.assertTrue(self.scheduler.list_jobs()[0]['dispatch_error'])
        self.assertEqual(self.store.list(), [])
        self.assertEqual(self.scheduler.list_jobs()[0]['next_run'], job['next_run'])
        self.assertEqual(self.scheduler.list_jobs()[0]['occurrences'], [])
        await asyncio.gather(self.scheduler.tick(now=job['next_run']), self.scheduler.tick(now=job['next_run']))
        self.assertEqual(len(self.store.list()), 1)
        self.assertEqual(len(self.scheduler.list_jobs()[0]['occurrences']), 1)

    async def test_uncertain_tool_effect_blocks_restart_retry_and_future_occurrences(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"uncertain.txt","content":"effect"}}']
        effect = asyncio.Event()

        async def uncertain(*args, **kwargs):
            (self.root/'uncertain.txt').write_text('effect')
            effect.set()
            await asyncio.Event().wait()

        job = self.scheduler.add_job('Uncertain', 'Write', 10)
        await self.scheduler.tick(now=job['next_run'])
        occurrence = self.scheduler.list_jobs()[0]['occurrences'][0]
        await self.engine.wait(occurrence['run_id'])
        pending = self.store.get(occurrence['run_id'])['pending_action']
        with patch.object(self.engine.registry, 'execute', side_effect=uncertain):
            await self.engine.approve(occurrence['run_id'], True, pending['id'])
            await asyncio.wait_for(effect.wait(), 2)
            await self.scheduler.control(job['id'],occurrence['id'],'cancel')
        self.store.recover_interrupted()
        restored = CronScheduler(engine=self.engine, legacy_path=self.root/'schedules.json')
        await restored.tick(now=job['next_run']+100)
        self.assertEqual(restored.list_jobs()[0]['occurrences'][0]['state'], 'BLOCKED')
        self.assertIsNotNone(self.store.get(occurrence['run_id'])['in_flight'])
        self.assertEqual(len(self.store.list()), 1)
        with self.assertRaises(ValueError):
            await restored.control(job['id'],occurrence['id'],'resume')

    async def test_budget_pause_and_local_only_validation(self):
        with self.assertRaises(ValueError):
            self.scheduler.add_job('Cloud', 'Forbidden', 10, model_id='nvidia/test')
        self.responses = ['{"tool":"list_files","arguments":{}}']
        job = self.scheduler.add_job('Budget', 'List', 10, max_model_calls=1)
        await self.scheduler.tick(now=job['next_run'])
        occurrence = self.scheduler.list_jobs()[0]['occurrences'][0]
        await self.engine.wait(occurrence['run_id'])
        self.assertEqual(self.store.get(occurrence['run_id'])['model_calls'], 1)
        self.assertEqual(self.scheduler.list_jobs()[0]['occurrences'][0]['state'], 'PAUSED')
        await self.scheduler.tick(now=job['next_run']+100)
        self.assertEqual(len(self.store.list()), 1)

    async def test_invalid_prompt_cannot_starve_other_jobs(self):
        with self.assertRaises(ValueError):
            self.scheduler.add_job('Invalid','x'+' '*20000,10)
        broken=self.scheduler.add_job('Interrupted claim','Inspect',10)
        valid=self.scheduler.add_job('Unaffected','Inspect',10)
        original=self.scheduler._claim

        def fail_one(identity,now):
            if identity==broken['id']:
                raise RuntimeError('fixture isolated claim failure')
            return original(identity,now)

        with patch.object(self.scheduler,'_claim',side_effect=fail_one):
            await self.scheduler.tick(now=max(broken['next_run'],valid['next_run']))
        self.assertEqual(len(self.store.list()),1)
        self.assertTrue(self.scheduler.list_jobs()[0]['dispatch_error'])

    async def test_duplicate_legacy_ids_and_invalid_rows_are_retained_disabled(self):
        legacy=self.root/'duplicates.json'
        valid={'id':'same','name':'Old','prompt':'Inspect','model_id':'ollama/test',
               'interval_seconds':10,'next_run':1,'history':[]}
        legacy.write_text(json.dumps([valid,valid,'unparseable legacy row']))
        original=legacy.read_bytes()
        migrated=CronScheduler(engine=self.engine,legacy_path=legacy)
        jobs=migrated.list_jobs()
        self.assertEqual(len(jobs),3)
        self.assertEqual(len({job['id'] for job in jobs}),3)
        self.assertTrue(all(not job['enabled'] for job in jobs))
        self.assertIn('migration_error',jobs[2])
        self.assertEqual(legacy.read_bytes(),original)

    async def test_concurrent_resume_cannot_replace_a_cancelling_worker(self):
        job=self.scheduler.add_job('Control race','Inspect',10)
        await self.scheduler.tick(now=job['next_run'])
        occurrence=self.scheduler.list_jobs()[0]['occurrences'][0]
        await asyncio.wait_for(self.entered.wait(),2)
        worker=self.engine.tasks[occurrence['run_id']]

        async def resume_when_done():
            try:
                await worker
            except asyncio.CancelledError:
                pass
            try:
                await self.scheduler.control(job['id'],occurrence['id'],'resume')
                return 'accepted'
            except ValueError:
                return 'rejected'

        resumer=asyncio.create_task(resume_when_done())
        await asyncio.sleep(0)  # Register the resumer before stop's task waiter.
        await self.scheduler.control(job['id'],occurrence['id'],'cancel')
        self.assertEqual(await resumer,'rejected')
        self.assertEqual(self.store.get(occurrence['run_id'])['state'],'CANCELLED')

    async def test_waiting_approval_survives_restart_and_rejection_is_cancelled(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"rejected.txt","content":"no"}}']
        job = self.scheduler.add_job('Review', 'Write', 10)
        await self.scheduler.tick(now=job['next_run'])
        occurrence = self.scheduler.list_jobs()[0]['occurrences'][0]
        await self.engine.wait(occurrence['run_id'])
        pending = self.store.get(occurrence['run_id'])['pending_action']
        recovered = RunStore(self.root/'runs.sqlite3')
        recovered.recover_interrupted()
        engine = RunEngine(recovered, ToolRegistry(self.root), self.engine.model)
        restored = CronScheduler(engine=engine,legacy_path=self.root/'schedules.json')
        try:
            await restored.tick(now=job['next_run']+100)
            self.assertEqual(restored.list_jobs()[0]['occurrences'][0]['state'],'WAITING_FOR_APPROVAL')
            self.assertEqual(recovered.get(occurrence['run_id'])['pending_action']['id'],pending['id'])
            await engine.approve(occurrence['run_id'],False,pending['id'])
            self.assertEqual(restored.list_jobs()[0]['occurrences'][0]['state'],'CANCELLED')
            self.assertFalse((self.root/'rejected.txt').exists())
        finally:
            await engine.shutdown()

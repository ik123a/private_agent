"""Deterministic post-audit regressions; no host execution or provider calls."""
import asyncio
import json
import tempfile
import base64
import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.core.command_manager import CommandManager
from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry


class CommandClaimTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.pending = patch.object(CommandManager, '_pending', {})
        self.pending.start()
        self.addCleanup(self.pending.stop)

    async def test_concurrent_approval_dispatches_once(self):
        entered, release = asyncio.Event(), asyncio.Event()
        count = 0
        async def execute(command):
            nonlocal count
            count += 1
            entered.set()
            await release.wait()
            return {'exit_code': 0, 'timed_out': False}
        item = CommandManager.create_pending('synthetic-command')
        with patch.object(CommandManager, 'execute', execute):
            first = asyncio.create_task(CommandManager.approve(item['id']))
            await entered.wait()
            second = asyncio.create_task(CommandManager.approve(item['id']))
            await asyncio.sleep(0)
            release.set()
            results = await asyncio.gather(first, second, return_exceptions=True)
        self.assertEqual(count, 1)
        self.assertEqual(sum(isinstance(r, KeyError) for r in results), 1)

    async def test_cancelled_dispatch_is_uncertain_and_not_retryable(self):
        entered = asyncio.Event()
        async def execute(command):
            entered.set()
            await asyncio.Event().wait()
        item = CommandManager.create_pending('synthetic-command')
        with patch.object(CommandManager, 'execute', execute):
            task = asyncio.create_task(CommandManager.approve(item['id']))
            await entered.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError): await task
            with self.assertRaises(KeyError):
                await asyncio.wait_for(CommandManager.approve(item['id']), 0.2)
        self.assertEqual(item['status'], 'blocked')
        self.assertTrue(item['execution_uncertain'])

    async def test_timeout_or_executor_exception_never_reopens_approval(self):
        for outcome in [{'exit_code': None, 'timed_out': True}, RuntimeError('uncertain')]:
            async def execute(command):
                if isinstance(outcome, Exception): raise outcome
                return outcome
            item = CommandManager.create_pending('synthetic-command')
            with patch.object(CommandManager, 'execute', execute):
                try: await CommandManager.approve(item['id'])
                except RuntimeError: pass
                with self.assertRaises(KeyError): await CommandManager.approve(item['id'])
            self.assertEqual(item['status'], 'blocked')


class GoalAcceptanceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = RunStore(self.root / 'runs.sqlite3')
        self.responses = []
        async def model(*args, **kwargs): return self.responses.pop(0)
        self.engine = RunEngine(self.store, ToolRegistry(self.root), model)
        self.addAsyncCleanup(self.engine.shutdown)

    async def run_task(self, goal, **kwargs):
        run = self.store.create(goal, 'ollama/test', **kwargs)
        await self.engine.start(run['id'])
        await self.engine.wait(run['id'])
        return self.store.get(run['id'])

    async def test_missing_requested_file_is_not_completed(self):
        self.responses = ['{"final":"Created missing.txt successfully."}']
        run = await self.run_task('Create missing.txt')
        self.assertEqual(run['state'], 'BLOCKED')
        self.assertFalse(run['completion_verified'])

    async def test_explicit_output_check_survives_restart_and_requires_run_receipt(self):
        self.responses = ['{"final":"Done"}']
        (self.root / 'result.txt').write_text('preexisting')
        run = await self.run_task('Perform the requested task', acceptance_checks=[{'type':'file_created','path':'result.txt'}])
        self.assertEqual(run['state'], 'BLOCKED')
        restored = RunStore(self.root / 'runs.sqlite3').get(run['id'])
        self.assertEqual(restored['acceptance_checks'], [{'type':'file_created','path':'result.txt'}])

    async def test_verified_write_is_rechecked_at_final(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"result.txt","content":"verified"}}', '{"final":"Done"}']
        run = await self.run_task('Create result.txt')
        # Simulate alteration after the write receipt but before the final turn.
        original = self.engine.model
        async def changed(*args, **kwargs):
            (self.root / 'result.txt').write_text('tampered')
            return await original(*args, **kwargs)
        self.engine.model = changed
        await self.engine.approve(run['id'], True, run['pending_action']['id'])
        await self.engine.wait(run['id'])
        self.assertEqual(self.store.get(run['id'])['state'], 'BLOCKED')

    async def test_valid_file_and_answer_only_have_accurate_completion_basis(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"result.txt","content":"verified"}}','{"final":"Created result.txt"}']
        run = await self.run_task('Create result.txt')
        await self.engine.approve(run['id'], True, run['pending_action']['id'])
        await self.engine.wait(run['id'])
        done = self.store.get(run['id'])
        self.assertEqual(done['state'], 'COMPLETED')
        self.assertTrue(done['completion_verified'])
        self.responses = ['{"final":"Explanation only"}']
        answer = await self.run_task('Explain a concept')
        self.assertEqual(answer['state'], 'COMPLETED')
        self.assertFalse(answer['completion_verified'])
        self.assertEqual(answer['completion_basis'], 'response_only')

    async def test_unsupported_effect_claim_without_receipt_is_blocked(self):
        self.responses = ['{"final":"I deleted the files successfully."}']
        self.assertEqual((await self.run_task('Perform maintenance'))['state'], 'BLOCKED')

    async def test_explanation_of_past_effect_is_not_an_execution_claim(self):
        self.responses = ['{"final":"This code generated a report when called."}']
        self.assertEqual((await self.run_task('Explain this code'))['state'], 'COMPLETED')

    async def test_explicit_hash_mismatch_and_artifact_absence_block_completion(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"result.txt","content":"verified"}}','{"final":"Done"}']
        run = await self.run_task('Write the output',acceptance_checks=[{'type':'file_created','path':'result.txt','sha256':'0'*64}])
        await self.engine.approve(run['id'],True,run['pending_action']['id'])
        await self.engine.wait(run['id'])
        self.assertEqual(self.store.get(run['id'])['state'],'BLOCKED')
        self.responses = ['{"final":"Done"}']
        missing = await self.run_task('Produce the requested output',acceptance_checks=[{'type':'artifact_created'}])
        self.assertEqual(missing['state'],'BLOCKED')

    async def test_acceptance_check_cannot_read_protected_path(self):
        self.responses = ['{"final":"Done"}']
        run = await self.run_task('Perform the requested task',acceptance_checks=[{'type':'file_created','path':'../outside.txt'}])
        self.assertEqual(run['state'],'BLOCKED')

    async def test_equivalent_workspace_paths_match_the_write_receipt(self):
        for name in ['./dot.txt','nested/forward.txt',str(self.root/'absolute.txt')]:
            (self.root/'nested').mkdir(exist_ok=True)
            content='verified'
            self.responses=[json.dumps({'tool':'write_file','arguments':{'path':name,'content':content}}),'{"final":"Done"}']
            run=await self.run_task('Write the output',acceptance_checks=[{'type':'file_created','path':name,'sha256':hashlib.sha256(content.encode()).hexdigest()}])
            await self.engine.approve(run['id'],True,run['pending_action']['id'])
            await self.engine.wait(run['id'])
            self.assertEqual(self.store.get(run['id'])['state'],'COMPLETED',name)


class VideoPersistenceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from backend.core import media
        self.media = media
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.joinpath('videos').mkdir()
        self.root.joinpath('desktop').mkdir()
        for p in [patch.object(media,'VIDEOS_DIR',str(self.root/'videos')),
                  patch.object(media,'GALLERY_INDEX',str(self.root/'gallery.json')),
                  patch.object(media.MediaEngine,'_get_api_key',return_value='synthetic'),
                  patch.object(media.MediaEngine,'_get_desktop_dir',return_value=str(self.root/'desktop'))]:
            p.start(); self.addCleanup(p.stop)

    async def generate(self, payload):
        import httpx
        client = httpx.AsyncClient
        transport = httpx.MockTransport(lambda request:httpx.Response(200,json={'artifacts':[{'base64':payload}]}))
        with patch.object(self.media.httpx,'AsyncClient',lambda **kw:client(transport=transport)):
            return await self.media.MediaEngine.generate_video('synthetic local fixture')

    async def test_cosmos_bytes_persist_before_gallery_success(self):
        video = b'synthetic-video-bytes-no-real-model'
        record = await self.generate(base64.b64encode(video).decode())
        path = Path(record['local_path'])
        self.assertTrue(path.is_file())
        self.assertEqual(path.read_bytes(),video)
        self.assertEqual(record['sha256'],hashlib.sha256(video).hexdigest())
        self.assertEqual(record['generation_method'],'cosmos_nim')
        self.assertEqual(Path(record['desktop_path']).read_bytes(),video)
        self.assertEqual(len(self.media.MediaEngine.get_gallery()),1)

    async def test_invalid_success_payload_does_not_fallback_or_record_success(self):
        from unittest.mock import AsyncMock
        with patch.object(self.media.MediaEngine,'generate_image',AsyncMock()) as fallback:
            with self.assertRaises(ValueError): await self.generate('!!invalid-base64!!')
            fallback.assert_not_awaited()
        self.assertEqual(self.media.MediaEngine.get_gallery(),[])

    async def test_persistence_failure_never_records_gallery_success(self):
        self.root.joinpath('videos').rmdir()
        with self.assertRaises(OSError): await self.generate(base64.b64encode(b'video').decode())
        self.assertEqual(self.media.MediaEngine.get_gallery(),[])

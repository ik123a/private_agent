import asyncio
import tempfile
import unittest
from pathlib import Path

from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry


class RunTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = RunStore(self.root / 'runs.sqlite3')
        self.responses = []

        async def model(*args, **kwargs):
            return self.responses.pop(0)

        self.engine = RunEngine(self.store, ToolRegistry(self.root), model)

    async def asyncTearDown(self):
        await self.engine.shutdown()
        self.temp.cleanup()

    async def run_until_stopped(self, run):
        await self.engine.start(run['id'])
        await self.engine.wait(run['id'])
        return self.store.get(run['id'])

    async def test_real_read_and_event_replay(self):
        (self.root / 'input.txt').write_text('actual evidence', encoding='utf-8')
        self.responses = ['{"tool":"read_file","arguments":{"path":"input.txt"}}',
                          '{"final":"Read the input"}']
        run = self.store.create('read input', 'ollama/test')
        result = await self.run_until_stopped(run)
        self.assertEqual(result['state'], 'COMPLETED')
        self.assertIn('actual evidence', result['observations'][0]['output']['content'])
        events = self.store.events(run['id'])
        self.assertTrue(any(e['type'] == 'tool_completed' for e in events))
        self.assertEqual(self.store.events(run['id'], events[-2]['id']), events[-1:])

    async def test_write_waits_for_durable_approval_then_resume(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"result.txt","content":"verified"}}',
                          '{"final":"Created result"}']
        run = await self.run_until_stopped(self.store.create('write', 'ollama/test'))
        self.assertEqual(run['state'], 'WAITING_FOR_APPROVAL')
        self.assertFalse((self.root / 'result.txt').exists())
        restored = RunStore(self.root / 'runs.sqlite3')
        self.assertEqual(restored.get(run['id'])['pending_action'], run['pending_action'])
        await self.engine.approve(run['id'], True, run['pending_action']['id'])
        await self.engine.wait(run['id'])
        self.assertEqual((self.root / 'result.txt').read_text(), 'verified')
        self.assertEqual(self.store.get(run['id'])['state'], 'COMPLETED')

    async def test_restart_pauses_running_task(self):
        run = self.store.create('interrupted', 'ollama/test')
        self.store.update(run['id'], state='RUNNING')
        restored = RunStore(self.root / 'runs.sqlite3')
        restored.recover_interrupted()
        self.assertEqual(restored.get(run['id'])['state'], 'PAUSED')

    async def test_uncertain_side_effect_is_blocked_not_replayed(self):
        run = self.store.create('interrupted write', 'ollama/test')
        self.store.update(run['id'], state='RUNNING', in_flight={'tool':'write_file'})
        self.store.recover_interrupted()
        self.assertEqual(self.store.get(run['id'])['state'], 'BLOCKED')

    async def test_budget_exhaustion_does_not_claim_completion(self):
        self.responses = ['{"tool":"list_files","arguments":{}}']
        run = self.store.create('inspect', 'ollama/test', max_model_calls=1)
        result = await self.run_until_stopped(run)
        self.assertEqual(result['state'], 'PAUSED')
        self.assertIn('budget', result['blocker'].lower())

    async def test_cancel_propagates_to_model(self):
        started = asyncio.Event()
        cancelled = asyncio.Event()

        async def slow(*args, **kwargs):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        self.engine.model = slow
        run = self.store.create('cancel', 'ollama/test')
        await self.engine.start(run['id'])
        await started.wait()
        await self.engine.stop(run['id'], 'CANCELLED')
        self.assertTrue(cancelled.is_set())
        self.assertEqual(self.store.get(run['id'])['state'], 'CANCELLED')

    async def test_invalid_protocol_is_bounded(self):
        self.responses = ['{"tool":"delete_everything","arguments":{}}'] * 3
        result = await self.run_until_stopped(self.store.create('bad', 'ollama/test'))
        self.assertEqual(result['state'], 'BLOCKED')
        self.assertLessEqual(result['model_calls'], 3)

    async def test_each_approval_proposal_has_unique_identity(self):
        response = '{"tool":"write_file","arguments":{"path":"folder/result.txt","content":"test"}}'
        self.responses = [response, response]
        run = await self.run_until_stopped(self.store.create('write', 'ollama/test'))
        old_id = run['pending_action']['id']
        await self.engine.approve(run['id'], True, old_id)
        await self.engine.wait(run['id'])
        (self.root / 'folder').mkdir()
        # Explicit inspection/recovery checkpoint, not an automatic retry.
        self.store.update(run['id'], state='PAUSED', in_flight=None)
        run = await self.run_until_stopped(self.store.get(run['id']))
        self.assertNotEqual(old_id, run['pending_action']['id'])
        with self.assertRaises(ValueError):
            await self.engine.approve(run['id'], True, old_id)


class ToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_large_read_has_explicit_continuation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'large.txt').write_text('x' * 4000 + 'TRAILING_MARKER')
            registry = ToolRegistry(root)
            first = await registry.execute('read_file', {'path':'large.txt'})
            self.assertTrue(first['truncated'])
            second = await registry.execute('read_file', {'path':'large.txt', 'offset':first['next_offset']})
            self.assertIn('TRAILING_MARKER', second['content'])
            self.assertFalse(second['truncated'])
    async def test_paths_and_secret_locations_are_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = ToolRegistry(Path(tmp))
            for path in ['../escape.txt', '.env', '.git/config', 'data/settings.json']:
                with self.subTest(path=path), self.assertRaises(PermissionError):
                    await registry.execute('read_file', {'path': path})

    async def test_write_requires_approval_and_verifies_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = ToolRegistry(Path(tmp))
            args = {'path': 'new.txt', 'content': 'hello'}
            with self.assertRaises(PermissionError):
                await registry.execute('write_file', args)
            result = await registry.execute('write_file', args, approved=True)
            self.assertTrue(result['verified'])
            with self.assertRaises(FileExistsError):
                await registry.execute('write_file', args, approved=True)

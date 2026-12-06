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

    async def test_plan_can_inspect_files_without_requiring_execution_outputs(self):
        (self.root / 'input.txt').write_text('actual evidence', encoding='utf-8')
        self.responses = ['{"tool":"read_file","arguments":{"path":"input.txt"}}',
                          '{"final":"Write report.txt after reviewing input.txt, then check its contents."}']
        result = await self.run_until_stopped(self.store.create(
            'Write report.txt', 'ollama/test', mode='plan'))
        self.assertEqual(result['state'], 'COMPLETED')
        self.assertEqual(result['mode'], 'plan')
        self.assertIn('actual evidence', result['observations'][0]['output']['content'])
        self.assertFalse(result['completion_verified'])
        self.assertFalse((self.root / 'report.txt').exists())

    async def test_plan_rejects_side_effects_even_for_tools_marked_read(self):
        for tool in ['write_file', 'todo_list', 'run_terminal', 'open_windows_app']:
            with self.subTest(tool=tool):
                self.responses = ['{"tool":"' + tool + '","arguments":{}}']
                result = await self.run_until_stopped(self.store.create(
                    'Inspect the workspace', 'ollama/test', mode='plan'))
                self.assertEqual(result['state'], 'BLOCKED')
                self.assertIsNone(result['pending_action'])
                self.assertEqual(result['tool_calls'], 0)

    async def test_paused_plan_cannot_delegate(self):
        run = self.store.create('Explore', 'ollama/test', mode='plan')
        self.store.update(run['id'], state='PAUSED')
        with self.assertRaisesRegex(ValueError, 'cannot delegate'):
            self.store.create_child(run['id'], key='review', role='reader', goal='Inspect')

    async def test_selected_workspace_excerpts_survive_resume_and_file_edits(self):
        import json

        source = self.root / 'brief.txt'
        original = 'Original prompt evidence\n' * 200
        source.write_text(original, encoding='utf-8')
        registry = self.engine.registry
        snapshot = registry.workspace_file_snapshot(['./brief.txt', 'brief.txt'])
        self.assertEqual(len(snapshot), 1)
        run = self.store.create('Plan using the brief', 'ollama/test', mode='plan', _workspace_file_snapshot=snapshot)
        self.store.update(run['id'], state='PAUSED')
        source.write_text('Changed on disk', encoding='utf-8')

        async def model(prompt, **kwargs):
            chosen = json.loads(prompt)['selected_workspace_files']
            self.assertEqual(chosen[0]['content'], original[:1000])
            self.assertTrue(chosen[0]['truncated'])
            self.assertEqual(chosen[0]['next_offset'], 1000)
            return '{"final":"Use the brief as evidence."}'

        await self.engine.shutdown()
        self.store = RunStore(self.root / 'runs.sqlite3')
        self.engine = RunEngine(self.store, ToolRegistry(self.root), model)
        result = await self.run_until_stopped(run)
        self.assertEqual(result['state'], 'COMPLETED')
        self.assertEqual(result['tool_calls'], 0)
        public = self.store.public_snapshot(run['id'])
        self.assertNotIn('workspace_file_snapshot', public)
        self.assertNotIn('Original prompt evidence', str(self.store.public_runs()))
        self.assertEqual(public['workspace_files'][0]['path'], 'brief.txt')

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

    async def test_branch_does_not_inherit_pending_actions_or_permissions(self):
        self.responses = ['{"tool":"write_file","arguments":{"path":"result.txt","content":"first"}}']
        source = await self.run_until_stopped(self.store.create(
            'write result.txt', 'ollama/test', allow_workspace_content=True))
        self.assertEqual(source['state'], 'WAITING_FOR_APPROVAL')
        branch = self.store.create('try an alternative', 'ollama/test', source_run_id=source['id'])
        self.assertEqual(branch['source_run_id'], source['id'])
        self.assertIsNone(branch['pending_action'])
        self.assertFalse(branch['allow_workspace_content'])
        self.assertFalse(branch['provider_messages'])
        self.assertFalse(branch['tool_receipts'])
        self.assertEqual(self.store.get(source['id']), source)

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

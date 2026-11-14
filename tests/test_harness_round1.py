import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from unittest.mock import AsyncMock

from backend.core.tools import SkillManager


class SkillSelectionTests(unittest.TestCase):
    def skill(self, root, folder, name, body='Useful instructions'):
        path = Path(root) / folder / 'SKILL.md'
        path.parent.mkdir(parents=True)
        path.write_text(f'---\nname: {name}\ndescription: A test skill\n---\n{body}', encoding='utf-8')
        return path

    def test_frontmatter_name_resolves_nested_catalogue_entry(self):
        with tempfile.TemporaryDirectory() as root:
            path = self.skill(root, 'nested/folder', 'actual-name')
            manager = SkillManager(root)
            self.assertEqual(manager.load_instructions('actual-name'), path.read_text(encoding='utf-8'))
            with self.assertRaises(ValueError):
                manager.load_instructions('../folder')

    def test_ambiguous_tool_names_are_not_advertised_or_loaded(self):
        with tempfile.TemporaryDirectory() as root:
            self.skill(root, 'one', 'same-name')
            self.skill(root, 'two', 'same_name')
            manager = SkillManager(root)
            self.assertEqual(manager.get_skill_tools_format(), [])
            with self.assertRaises(ValueError):
                manager.load_instructions('same-name')

    def test_catalogue_does_not_read_retargeted_path_outside_root(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as other:
            self.skill(root, 'one', 'safe')
            manager = SkillManager(root)
            outside = self.skill(other, 'external', 'safe', 'External secret')
            manager.skills[0]['path'] = str(outside)
            with self.assertRaises(PermissionError):
                manager.load_instructions('safe')


class SubagentFollowupTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from backend.core.subagents import SubagentManager
        self.manager = SubagentManager
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / 'agents.json'
        self.patches = [patch.object(self.manager, '_agents', {}),
                        patch.object(self.manager, '_tasks', {}),
                        patch('backend.core.subagents.SUBAGENTS_STORE', str(self.store))]
        for p in self.patches:
            p.start()

    async def asyncTearDown(self):
        tasks = list(self.manager._tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    async def completed(self):
        with patch('backend.core.subagents.router.call_model', return_value='Initial report'):
            agent = self.manager.spawn('reader', 'Read', model_id='ollama/test', parent_id='parent')
            await self.manager._tasks[agent.id]
            return agent

    async def test_followup_collects_persists_result_and_context(self):
        agent = await self.completed()
        with patch('backend.core.subagents.router.call_model', return_value='Updated report') as call:
            result = await self.manager.send_message(agent.id, 'Continue')
        self.assertEqual(result['response'], 'Updated report')
        self.assertEqual(agent.result, 'Updated report')
        self.assertEqual(agent.status, 'completed')
        self.assertIn('Initial report', call.call_args.kwargs['prompt'])
        saved = json.loads(self.store.read_text())
        self.assertEqual(saved[0]['result'], 'Updated report')
        self.assertEqual(saved[0]['parent_id'], 'parent')
        await asyncio.sleep(0)
        self.assertNotIn(agent.id, self.manager._tasks)

    async def test_followup_cancellation_reaches_model_and_rejects_overlap(self):
        agent = await self.completed()
        entered, stopped = asyncio.Event(), asyncio.Event()

        async def slow(**kwargs):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        with patch('backend.core.subagents.router.call_model', side_effect=slow):
            request = asyncio.create_task(self.manager.send_message(agent.id, 'Continue'))
            await asyncio.wait_for(entered.wait(), 2)
            try:
                with self.assertRaises(ValueError):
                    await asyncio.wait_for(self.manager.send_message(agent.id, 'Overlap'), 0.2)
                self.assertTrue(self.manager.kill(agent.id))
                await asyncio.gather(request, return_exceptions=True)
                self.assertTrue(stopped.is_set())
                self.assertEqual(agent.status, 'killed')
            finally:
                request.cancel()
                await asyncio.gather(request, return_exceptions=True)


class SkillOrchestrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_model_sees_exact_names_and_loads_registered_instructions(self):
        from backend.core.orchestrator import AgentOrchestrator
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'category' / 'folder' / 'SKILL.md'
            path.parent.mkdir(parents=True)
            path.write_text('---\nname: registered-name\ndescription: Test selection\n---\nCATALOGUE_EVIDENCE')
            manager = SkillManager(root)
            agent = AgentOrchestrator.__new__(AgentOrchestrator)
            agent._load_system_prompt = lambda: 'Test system'
            agent.memory_agent = AsyncMock()
            agent.memory_agent.run.return_value = ''
            with patch('backend.core.orchestrator.skill_manager', manager), patch(
                    'backend.core.orchestrator.HealingModule.invoke_with_healing',
                    new_callable=AsyncMock, side_effect=[
                        '<execute_skill name="registered-name">Test</execute_skill>', 'Done']) as model:
                result = await agent.process_message('Use a skill', model_id='ollama/test')
            self.assertIn('registered-name', model.call_args_list[0].args[0])
            self.assertIn('CATALOGUE_EVIDENCE', model.call_args_list[1].args[0])
            self.assertTrue(result['final_response'].endswith('Done'))

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from backend.core.action_protocol import parse_action


class ProtocolTests(unittest.TestCase):
    def test_legacy_read_adapter_and_unknown_tag(self):
        self.assertEqual(parse_action('<file_action action="read" path="a.txt"/>').tool, 'read_file')
        for raw in ['<execute_command>del data</execute_command>',
                    '{"tool":"read_file","final":"done"}',
                    '{"final":"done","unexpected":true}', 'success']:
            with self.subTest(raw=raw), self.assertRaises(Exception):
                parse_action(raw)


class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_subagent_kill_cancels_actual_task(self):
        from backend.core.subagents import SubagentManager
        entered = asyncio.Event()
        stopped = asyncio.Event()

        async def slow(**kwargs):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        with tempfile.TemporaryDirectory() as tmp, patch('backend.core.subagents.SUBAGENTS_STORE', str(Path(tmp) / 'agents.json')), patch('backend.core.subagents.router.call_model', side_effect=slow):
            agent = SubagentManager.spawn('reader', 'read')
            await entered.wait()
            self.assertTrue(SubagentManager.kill(agent.id))
            await asyncio.sleep(0)
            self.assertTrue(stopped.is_set())
            self.assertEqual(agent.status, 'killed')

    async def test_schedules_survive_restart_and_validate_target(self):
        from backend.core.scheduler import CronScheduler
        with tempfile.TemporaryDirectory() as tmp, patch('backend.core.scheduler.SCHEDULER_STORE', str(Path(tmp) / 'schedules.json')):
            first = CronScheduler()
            job = first.add_job('test', 'hello', 15)
            restored = CronScheduler()
            self.assertEqual(restored.list_jobs()[0]['id'], job['id'])
            self.assertEqual(restored.list_jobs()[0]['interval_seconds'], 15)
            with self.assertRaises(ValueError):
                first.add_job('unsupported', 'hello', 15, target='slack')

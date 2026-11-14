"""Bounded admission through the existing RunEngine, with synthetic models."""
import asyncio
import tempfile
import unittest
from pathlib import Path
from backend.core.runs import RunStore, RunEngine
from backend.core.tool_registry import ToolRegistry


class RunCapacityTests(unittest.IsolatedAsyncioTestCase):
    async def test_active_limit_queue_cancellation_and_durable_identities(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=RunStore(root/'runs.db')
            ready=asyncio.Event();release=asyncio.Event();active=peak=calls=0
            async def model(*args,**kwargs):
                nonlocal active,peak,calls
                active+=1;calls+=1;peak=max(peak,active)
                if calls==2:ready.set()
                try:
                    await release.wait()
                    return '{"final":"Synthetic response"}'
                finally:active-=1
            engine=RunEngine(store,ToolRegistry(root),model,max_active_runs=2,max_queued_runs=2)
            runs=[store.create('capacity fixture','ollama/fixture') for _ in range(5)]
            try:
                for run in runs[:4]:await engine.start(run['id'])
                await asyncio.wait_for(ready.wait(),3)
                self.assertEqual(peak,2)
                self.assertEqual([store.get(r['id'])['state'] for r in runs[:4]],['RUNNING','RUNNING','QUEUED','QUEUED'])
                with self.assertRaises(ValueError):await engine.start(runs[4]['id'])
                self.assertEqual(store.get(runs[4]['id'])['state'],'QUEUED')
                await engine.stop(runs[2]['id'],'CANCELLED')
                self.assertEqual(store.get(runs[2]['id'])['model_calls'],0)
                release.set()
                for index in [0,1,3]:await engine.wait(runs[index]['id'])
                await engine.start(runs[4]['id']);await engine.wait(runs[4]['id'])
                self.assertLessEqual(peak,2);self.assertEqual(calls,4)
                self.assertEqual(store.get(runs[2]['id'])['state'],'CANCELLED')
                for index in [0,1,3,4]:self.assertEqual(store.get(runs[index]['id'])['state'],'COMPLETED')
                self.assertEqual(len({r['id'] for r in runs}),5)
            finally:
                release.set();await engine.shutdown()

    async def test_resumed_run_is_visibly_queued_and_restart_pauses_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=RunStore(root/'runs.db');ready=asyncio.Event()
            async def model(*args,**kwargs):
                ready.set();await asyncio.Event().wait()
            engine=RunEngine(store,ToolRegistry(root),model,max_active_runs=1,max_queued_runs=1)
            first=store.create('first','ollama/fixture');second=store.create('second','ollama/fixture')
            store.update(second['id'],state='PAUSED')
            try:
                await engine.start(first['id']);await asyncio.wait_for(ready.wait(),3)
                await engine.start(second['id'])
                self.assertEqual(store.get(second['id'])['state'],'QUEUED')
                await engine.shutdown()
                restored=RunStore(root/'runs.db');restored.recover_interrupted()
                self.assertEqual(restored.get(second['id'])['state'],'PAUSED')
                self.assertEqual(restored.get(second['id'])['model_calls'],0)
            finally:await engine.shutdown()

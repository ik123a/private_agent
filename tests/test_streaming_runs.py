import asyncio
import json
import tempfile
import unittest
from pathlib import Path
import httpx
from backend.core.runs import RunStore, RunEngine
from backend.core.execution_model import ExecutionModel
from backend.core.capabilities import CapabilityRegistry, ModelCapabilities
from backend.core.tool_registry import ToolRegistry
from backend.core.providers import NvidiaAdapter
from test_streaming_providers import Wire, content
from test_streaming_providers import Recorder


class StreamingRunTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.store=RunStore(self.root/'runs.db'); self.caps=CapabilityRegistry(self.root/'caps.db')
        self.caps.put(ModelCapabilities(provider='nvidia',model_id='fixture',streaming='supported',
            native_tool_calling='supported',evidence_source='Synthetic test',verification_status='configured'))
    async def asyncTearDown(self): self.tmp.cleanup()
    def engine(self,wire):
        adapter=NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',
            transport=httpx.MockTransport(lambda r:httpx.Response(200,headers={'Content-Type':'text/event-stream'},stream=wire)))
        return RunEngine(self.store,ToolRegistry(self.root),ExecutionModel(self.caps,{'nvidia':adapter}))

    async def test_completed_attempt_and_replay_are_atomic(self):
        wire=Wire([content('safe answer '*80),content('done','stop')]); engine=self.engine(wire)
        run=self.store.create('synthetic','nvidia/fixture',routing_policy='nvidia_only')
        await engine.start(run['id']); await engine.wait(run['id'])
        snapshot=self.store.get(run['id']); events=self.store.events(run['id'])
        self.assertEqual(snapshot['state'],'COMPLETED')
        self.assertTrue(any(e['type']=='model_token' for e in events))
        self.assertEqual(len([e for e in events if e['type']=='model_completed']),1)
        self.assertTrue(any(e['type']=='run_status' for e in events))
        self.assertTrue(all(e['payload'].get('provider')=='nvidia' for e in events if e['type'].startswith('model_') and e['type'] in ('model_started','model_token','model_completed')))
        self.assertIsNone(snapshot['active_attempt'])
        self.assertEqual(self.store.events(run['id']),events)

    async def test_stop_closes_http_and_never_completes_attempt(self):
        wire=Wire([content('waiting '*80)],True); engine=self.engine(wire)
        run=self.store.create('synthetic','nvidia/fixture',routing_policy='nvidia_only')
        await engine.start(run['id']); await asyncio.wait_for(wire.ready.wait(),2)
        await engine.stop(run['id'],'CANCELLED')
        self.assertTrue(wire.closed)
        self.assertFalse(any(e['type']=='model_completed' for e in self.store.events(run['id'])))
        self.assertTrue(any(e['type']=='model_interrupted' for e in self.store.events(run['id'])))

    async def test_stream_http_failure_cannot_use_explicit_candidate_to_hide_error(self):
        for status in (400,401,422,500):
            calls=[]
            def handle(request):
                calls.append(json.loads(request.content))
                return httpx.Response(status,text='synthetic-key')
            adapter=NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',transport=httpx.MockTransport(handle))
            model=ExecutionModel(self.caps,{'nvidia':adapter})
            with self.assertRaises(Exception):
                await model('synthetic','nvidia/fixture',routing_policy='nvidia_only',fallback_models=['nvidia/other'],
                    observer=Recorder(),streaming=True)
            self.assertEqual(len(calls),1)

    async def test_streamed_tools_share_dispatcher_and_durable_approval(self):
        (self.root/'input.txt').write_text('observed source')
        count=0
        def handle(request):
            nonlocal count
            count+=1
            if count==3: frames=[content('done','stop')]
            else:
                name='read_file' if count==1 else 'write_file'
                args={'path':'input.txt'} if count==1 else {'path':'output.txt','content':'observed source'}
                raw=json.dumps(args)
                frames=[{'choices':[{'delta':{'tool_calls':[{'index':0,'id':'original-'+str(count),
                    'function':{'name':name,'arguments':raw[:5]}}]}}]},
                    {'choices':[{'delta':{'tool_calls':[{'index':0,'function':{'arguments':raw[5:]}}]},'finish_reason':'tool_calls'}]}]
            return httpx.Response(200,headers={'Content-Type':'text/event-stream'},stream=Wire(frames))
        adapter=NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',transport=httpx.MockTransport(handle))
        engine=RunEngine(self.store,ToolRegistry(self.root),ExecutionModel(self.caps,{'nvidia':adapter}))
        run=self.store.create('synthetic','nvidia/fixture',routing_policy='nvidia_only',allow_workspace_content=True)
        await engine.start(run['id']); await engine.wait(run['id'])
        snapshot=self.store.get(run['id'])
        self.assertEqual(snapshot['state'],'WAITING_FOR_APPROVAL',snapshot['blocker'])
        self.assertFalse((self.root/'output.txt').exists())
        self.assertEqual(snapshot['pending_action']['tool_call_id'],'original-2')
        await engine.approve(run['id'],True,snapshot['pending_action']['id']); await engine.wait(run['id'])
        self.assertEqual((self.root/'output.txt').read_text(),'observed source')
        self.assertEqual(self.store.get(run['id'])['state'],'COMPLETED')
        self.assertEqual(self.store.get(run['id'])['tool_calls'],2)

    async def test_timeout_aborts_and_closes_request(self):
        from unittest.mock import patch
        wire=Wire([content('waiting '*80)],True); engine=self.engine(wire)
        run=self.store.create('synthetic','nvidia/fixture',routing_policy='nvidia_only')
        actual_wait=asyncio.wait_for
        async def bounded(awaitable,timeout): return await actual_wait(awaitable,min(timeout,0.05))
        with patch('backend.core.runs.asyncio.wait_for',bounded):
            await engine.start(run['id']); await engine.wait(run['id'])
        self.assertEqual(self.store.get(run['id'])['state'],'PAUSED')
        self.assertTrue(wire.closed)
        self.assertFalse(any(e['type']=='model_completed' for e in self.store.events(run['id'])))

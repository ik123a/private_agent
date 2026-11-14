import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from backend.core.providers import OpenAICompatibleAdapter
from backend.core.capabilities import CapabilityRegistry, ModelCapabilities
from backend.core.execution_model import ExecutionModel
from backend.core.runs import RunStore, RunEngine
from backend.core.tool_registry import ToolRegistry


class LoopbackStreamTests(unittest.IsolatedAsyncioTestCase):
    async def test_socket_closed_on_cancellation_and_replay_does_not_reconnect(self):
        closed=asyncio.Event(); ready=asyncio.Event(); connections=[]
        async def serve(reader,writer):
            connections.append(writer)
            try:
                head=await reader.readuntil(b'\r\n\r\n')
                length=int(next(line.split(b':')[1] for line in head.split(b'\r\n') if line.lower().startswith(b'content-length:')))
                await reader.readexactly(length)
                writer.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\n\r\n')
                writer.write(('data: '+json.dumps({'choices':[{'delta':{'content':'safe '*200}}]})+'\n\n').encode())
                await writer.drain(); ready.set()
                await reader.read()
                closed.set()
            finally:
                writer.close(); await writer.wait_closed()
        server=await asyncio.start_server(serve,'127.0.0.1',0)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); store=RunStore(root/'runs.db'); registry=CapabilityRegistry(root/'caps.db')
                registry.put(ModelCapabilities(provider='custom',model_id='fixture',streaming='supported',native_tool_calling='supported',
                    evidence_source='Loopback synthetic test',verification_status='configured'))
                adapter=OpenAICompatibleAdapter(base_url='http://127.0.0.1:'+str(server.sockets[0].getsockname()[1]),config_loader=lambda:{},key_loader=lambda:None)
                engine=RunEngine(store,ToolRegistry(root),ExecutionModel(registry,{'custom':adapter}))
                run=store.create('synthetic','custom/fixture',routing_policy='selected_model')
                await engine.start(run['id']); await asyncio.wait_for(ready.wait(),3)
                await engine.stop(run['id'],'CANCELLED')
                await asyncio.wait_for(closed.wait(),3)
                events=store.events(run['id'])
                self.assertFalse(any(e['type']=='model_completed' for e in events))
                self.assertEqual(store.events(run['id']),events)
                self.assertEqual(len(connections),1)
        finally:
            server.close(); await server.wait_closed()
            for writer in connections: writer.close()

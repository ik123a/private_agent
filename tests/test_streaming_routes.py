import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.core.runs import RunStore
from backend.api import run_routes


class Request:
    headers={}
    async def is_disconnected(self): return False


class RouteStreamTests(unittest.IsolatedAsyncioTestCase):
    async def test_cursor_replay_is_read_only_and_includes_run_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=RunStore(Path(tmp)/'run.db'); run=store.create('synthetic','ollama/fixture')
            store.update(run['id'],state='RUNNING')
            store.update(run['id'],state='COMPLETED',final_response='done')
            first=store.events(run['id'])[0]['id']
            request=Request(); request.headers={'last-event-id':str(first)}
            with patch.object(run_routes,'store',store):
                response=await run_routes.stream(run['id'],request)
                chunks=[chunk async for chunk in response.body_iterator]
            self.assertNotIn('run_started',''.join(chunks))
            self.assertIn('"run_id"',''.join(chunks))
            self.assertEqual(store.get(run['id'])['model_calls'],0)

    async def test_slow_send_times_out(self):
        async def data(): yield 'safe'
        response=run_routes.RunEventResponse(data(),media_type='text/event-stream')
        response.send_timeout=0.01
        async def send(message): await asyncio.Event().wait()
        async def receive(): await asyncio.Event().wait()
        with self.assertRaises(asyncio.TimeoutError):
            await response({'type':'http','asgi':{'spec_version':'2.4'}},receive,send)

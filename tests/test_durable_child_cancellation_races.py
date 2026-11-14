"""Deterministic cancellation and admission race tests for durable children.

Covers:
- Parent cancellation racing with running child (using asyncio.Event).
- Parent cancellation racing with queued child waiting for execution slots (max_active_runs=1).
- Child cancellation in queue prevents model inference (0 model calls).
- Cancelled child cannot be restarted or resumed (HTTP 409).
- Authenticated SSE stream replay with bounded termination on terminal state.
- Restart with uncertain in-flight child blocks resumption.
"""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock

import httpx
from fastapi import FastAPI

from backend.api import run_routes
from backend.api.security import LocalSecurityMiddleware
from backend.core.runs import RunEngine, RunStore
from backend.core.stream_redaction import RedactionPolicy
from backend.core.tool_registry import ToolRegistry

TOKEN = 'cancellation-race-test-token'


def build_app():
    app = FastAPI()
    app.include_router(run_routes.run_router)
    app.add_middleware(LocalSecurityMiddleware, token=TOKEN)
    return app


class DurableChildCancellationRacesTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = RunStore(self.root / 'runs.sqlite3', policy_loader=RedactionPolicy,
                              artifacts_enabled=False, conversation_loader=lambda: [])
        self.app = build_app()

    def _client(self):
        transport = httpx.ASGITransport(app=self.app, raise_app_exceptions=False)
        return httpx.AsyncClient(
            transport=transport,
            base_url='http://localhost',
            headers={'authorization': f'Bearer {TOKEN}'}
        )

    def _patch_routes(self, engine):
        p1 = patch.object(run_routes, 'store', self.store)
        p2 = patch.object(run_routes, 'engine', engine)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)

    async def test_parent_cancellation_racing_with_running_child_reconciles_via_events(self):
        """When parent is cancelled while child is actively executing in model inference,
        child task is cancelled via events and reconciled to CANCELLED without runaway loop."""
        child_started = asyncio.Event()
        child_cancelled = asyncio.Event()
        child_release = asyncio.Event()
        model_calls = []

        async def model(*args, **kwargs):
            model_calls.append(1)
            child_started.set()
            try:
                await child_release.wait()
                return '{"final":"done"}'
            except asyncio.CancelledError:
                child_cancelled.set()
                raise

        engine = RunEngine(self.store, ToolRegistry(self.root), model)
        self._patch_routes(engine)

        parent = self.store.create('parent goal', 'ollama/fixture', max_model_calls=6)
        self.store.update(parent['id'], state='PAUSED')
        child, _ = self.store.create_child(parent['id'], key='race-child', role='reporter',
                                           goal='child goal', max_model_calls=2)

        try:
            # Start child
            await engine.start(child['id'])
            # Deterministically wait for child model execution to begin
            await asyncio.wait_for(child_started.wait(), timeout=5.0)

            # Cancel parent via HTTP control route
            async with self._client() as client:
                res = await client.post(f"/api/runs/{parent['id']}/cancel")
                self.assertEqual(res.status_code, 200)

            # Deterministically verify child task cancellation occurred
            await asyncio.wait_for(child_cancelled.wait(), timeout=5.0)

            parent_snap = self.store.get(parent['id'])
            child_snap = self.store.get(child['id'])
            self.assertEqual(parent_snap['state'], 'CANCELLED')
            self.assertEqual(child_snap['state'], 'CANCELLED')
            self.assertEqual(len(model_calls), 1)
            self.assertLessEqual(child_snap['model_calls'], child['max_model_calls'])
        finally:
            child_release.set()
            await engine.shutdown()

    async def test_parent_cancellation_racing_with_queued_child_waiting_for_slot(self):
        """When child is queued waiting on execution slots (max_active_runs=1),
        cancelling parent reconciles queued child to CANCELLED with 0 model calls."""
        blocker_started = asyncio.Event()
        blocker_release = asyncio.Event()
        child_model_called = asyncio.Event()

        async def model(context, **kwargs):
            if 'blocker' in context:
                blocker_started.set()
                await blocker_release.wait()
                return '{"final":"blocker done"}'
            child_model_called.set()
            return '{"final":"child done"}'

        # Single execution slot enforces strict queuing
        engine = RunEngine(self.store, ToolRegistry(self.root), model, max_active_runs=1)
        self._patch_routes(engine)

        # 1. Start a blocker run that occupies the only execution slot
        blocker = self.store.create('blocker task', 'ollama/fixture')
        await engine.start(blocker['id'])
        await asyncio.wait_for(blocker_started.wait(), timeout=5.0)

        # 2. Create parent and child; start child (it enters queue waiting for the slot)
        parent = self.store.create('parent task', 'ollama/fixture', max_model_calls=6)
        self.store.update(parent['id'], state='PAUSED')
        child, _ = self.store.create_child(parent['id'], key='queued-race', role='reporter',
                                           goal='queued child goal')

        await engine.start(child['id'])
        self.assertEqual(self.store.get(child['id'])['state'], 'QUEUED')

        try:
            # 3. Cancel the parent while child is queued waiting for execution admission
            async with self._client() as client:
                res_cancel = await client.post(f"/api/runs/{parent['id']}/cancel")
                self.assertEqual(res_cancel.status_code, 200)

            # 4. Release the blocker so the execution slot becomes available
            blocker_release.set()
            await engine.wait(blocker['id'])

            # 5. Allow queued child task to finish its lifecycle
            await engine.wait(child['id'])

            # Child must be CANCELLED and never have invoked the model
            child_snap = self.store.get(child['id'])
            self.assertEqual(child_snap['state'], 'CANCELLED')
            self.assertEqual(child_snap['model_calls'], 0)
            self.assertFalse(child_model_called.is_set())
        finally:
            blocker_release.set()
            await engine.shutdown()

    async def test_cancelled_child_cannot_restart_or_resume(self):
        """Cancelled children cannot be resumed or restarted via engine or HTTP."""
        parent = self.store.create('parent for cancel', 'ollama/fixture')
        self.store.update(parent['id'], state='PAUSED')
        child, _ = self.store.create_child(parent['id'], key='to-cancel', role='reporter',
                                           goal='child goal')

        engine = RunEngine(self.store, ToolRegistry(self.root), AsyncMock())
        self._patch_routes(engine)

        try:
            # Cancel child
            await engine.stop(child['id'], 'CANCELLED')
            self.assertEqual(self.store.get(child['id'])['state'], 'CANCELLED')

            # Engine start raises ValueError
            with self.assertRaises(ValueError):
                await engine.start(child['id'])

            # HTTP resume returns 409
            async with self._client() as client:
                res = await client.post(f"/api/runs/{child['id']}/resume")
                self.assertEqual(res.status_code, 409)

            # State remains CANCELLED
            self.assertEqual(self.store.get(child['id'])['state'], 'CANCELLED')
        finally:
            await engine.shutdown()

    async def test_child_cannot_start_when_parent_is_already_cancelled(self):
        """If parent is in CANCELLED state, starting the child must fail immediately."""
        parent = self.store.create('parent cancelled', 'ollama/fixture')
        self.store.update(parent['id'], state='CANCELLED')
        # Simulate an existing child record
        child = self.store.create('child of cancelled', 'ollama/fixture', _parent_id=parent['id'],
                                  _worker={'key': 'k-canc', 'role': 'reporter', 'allowed_tools': [],
                                           'owned_paths': [], 'required_fields': []})
        self.store.update(parent['id'], child_ids=[child['id']])

        engine = RunEngine(self.store, ToolRegistry(self.root), AsyncMock())
        self._patch_routes(engine)

        try:
            with self.assertRaises(ValueError):
                await engine.start(child['id'])

            async with self._client() as client:
                res = await client.post(f"/api/runs/{child['id']}/resume")
                self.assertEqual(res.status_code, 409)
        finally:
            await engine.shutdown()

    async def test_restart_with_uncertain_in_flight_child_blocks_resumption(self):
        """A child run that was interrupted while executing an uncertain action becomes
        BLOCKED upon recovery and cannot be resumed without explicit operator inspection."""
        parent = self.store.create('parent for recovery', 'ollama/fixture')
        self.store.update(parent['id'], state='PAUSED')
        child, _ = self.store.create_child(parent['id'], key='in-flight-child', role='reporter',
                                           goal='child goal')
        self.store.update(child['id'], state='RUNNING',
                          in_flight={'id': 'act-test', 'tool': 'write_file', 'arguments': {}})

        # Simulate restart recovery
        fresh_store = RunStore(self.store.path, policy_loader=RedactionPolicy,
                               artifacts_enabled=False, conversation_loader=lambda: [])
        fresh_store.recover_interrupted()

        child_after = fresh_store.get(child['id'])
        self.assertEqual(child_after['state'], 'BLOCKED')
        self.assertTrue(child_after.get('in_flight'))

        engine = RunEngine(fresh_store, ToolRegistry(self.root), AsyncMock())
        self._patch_routes(engine)
        try:
            with self.assertRaises(ValueError):
                await engine.start(child['id'])

            patch_store = patch.object(run_routes, 'store', fresh_store)
            patch_store.start()
            try:
                async with self._client() as client:
                    res = await client.post(f"/api/runs/{child['id']}/resume")
                    self.assertEqual(res.status_code, 409)
            finally:
                patch_store.stop()
        finally:
            await engine.shutdown()

    async def test_authenticated_sse_stream_replay_and_bounded_termination(self):
        """Authenticated clients can stream child events; stream terminates when run reaches terminal state."""
        parent = self.store.create('parent for stream', 'ollama/fixture')
        self.store.update(parent['id'], state='PAUSED')
        child, _ = self.store.create_child(parent['id'], key='stream-child', role='reporter',
                                           goal='child goal')

        engine = RunEngine(self.store, ToolRegistry(self.root), AsyncMock(return_value='{"final":"done"}'))
        self._patch_routes(engine)

        try:
            # 1. Anonymous SSE stream is rejected (401)
            transport_anon = httpx.ASGITransport(app=self.app, raise_app_exceptions=False)
            async with httpx.AsyncClient(transport=transport_anon, base_url='http://localhost') as anon:
                res_anon = await anon.get(f"/api/runs/{child['id']}/stream")
                self.assertEqual(res_anon.status_code, 401)

            # 2. Run child to completion
            await engine.start(child['id'])
            await engine.wait(child['id'])
            self.assertEqual(self.store.get(child['id'])['state'], 'COMPLETED')

            # 3. Authenticated client connects to stream; should replay events and close cleanly
            async with self._client() as client:
                async with client.stream('GET', f"/api/runs/{child['id']}/stream") as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertIn('text/event-stream', response.headers.get('content-type', ''))
                    lines = []
                    async for line in response.aiter_lines():
                        lines.append(line)
                    event_lines = [l for l in lines if l.startswith('data: ')]
                    self.assertTrue(len(event_lines) >= 1)
                    parsed_events = [json.loads(l[6:]) for l in event_lines]
                    self.assertTrue(any(e['type'] in {'run_started', 'run_status', 'run_completed'} for e in parsed_events))
        finally:
            await engine.shutdown()


if __name__ == '__main__':
    unittest.main()

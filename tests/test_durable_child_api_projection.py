"""Durable-child projection through the EXISTING runs API (tests only).

Builds real parent/child runs with ``RunStore.create_child`` in disposable SQLite
state, then reads them through the shipped run-list, snapshot and event-replay
routes (``/api/runs``, ``/api/runs/{id}``, ``/api/runs/{id}/events``) mounted on
an isolated FastAPI app with the real ``LocalSecurityMiddleware``.

No endpoint, product-code or schema change; no production service is started and
no provider is called - the only model is a synthetic coroutine used once to reach
COMPLETED for one child.
"""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import run_routes
from backend.api.security import LocalSecurityMiddleware
from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry

TOKEN = 'durable-child-contract-token'
LOOPBACK = ('127.0.0.1', 50000)


def build_app():
    app = FastAPI()
    app.include_router(run_routes.run_router)
    app.add_middleware(LocalSecurityMiddleware, token=TOKEN)
    return app


def new_client():
    return TestClient(build_app(), base_url='http://localhost', client=LOOPBACK)


async def complete_child(engine, run_id):
    await asyncio.wait_for(engine.start(run_id), 10)
    await asyncio.wait_for(engine.wait(run_id), 10)


class DurableChildApiProjectionTests(unittest.TestCase):
    """Read-only API projection of children created by the durable store."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.store = RunStore(cls.root / 'runs.sqlite3')
        cls.calls = {'count': 0}

        async def model(*args, **kwargs):
            cls.calls['count'] += 1
            return '{"final":"Synthetic child report"}'

        cls.engine = RunEngine(cls.store, ToolRegistry(cls.root), model)

        parent = cls.store.create('parent contract goal', 'ollama/fixture',
                                  max_model_calls=20, max_seconds=600)
        cls.store.update(parent['id'], state='PAUSED')
        cls.parent_id = parent['id']
        cls.child_ids = {}

        cls.roles = {
            'queued': 'queued-worker',
            'paused': 'paused-worker',
            'blocked': 'blocked-worker',
            'cancelled': 'cancelled-worker',
            'completed': 'report-worker',
        }
        for kind, role in cls.roles.items():
            child, created = cls.store.create_child(
                cls.parent_id, key='k-' + kind, role=role,
                goal='child goal for ' + kind, max_model_calls=1, max_seconds=60,
                required_fields=['summary'] if kind == 'queued' else None,
                owned_paths=['docs/' + kind + '.md'] if kind == 'queued' else None)
            assert created, kind
            cls.child_ids[kind] = child['id']

        asyncio.run(complete_child(cls.engine, cls.child_ids['completed']))
        cls.store.update(cls.child_ids['paused'], state='PAUSED')
        cls.store.update(cls.child_ids['blocked'], state='BLOCKED',
                         blocker='Synthetic blocker awaiting operator review.')
        cls.store.update(cls.child_ids['cancelled'], state='CANCELLED')

        cls.patchers = [
            patch.object(run_routes, 'store', cls.store),
            patch.object(run_routes, 'engine', cls.engine),
        ]
        for patcher in cls.patchers:
            patcher.start()

        cls.client = new_client()
        assert cls.client.post('/api/session',
                               headers={'authorization': 'Bearer ' + TOKEN}).status_code == 200

    @classmethod
    def tearDownClass(cls):
        for patcher in reversed(cls.patchers):
            patcher.stop()
        cls.client.close()
        asyncio.run(cls.engine.shutdown())
        cls.temp.cleanup()

    def snapshot(self, run_id):
        response = self.client.get('/api/runs/' + run_id)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def events(self, run_id, after=None):
        suffix = '' if after is None else '?after=' + str(after)
        response = self.client.get('/api/runs/' + run_id + '/events' + suffix)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()['events']

    # ------------------------------------------------------- relationship projection

    def test_list_and_snapshot_represent_parent_child_relationships(self):
        listed = {run['id']: run for run in self.client.get('/api/runs').json()['runs']}
        self.assertIn(self.parent_id, listed)
        parent = listed[self.parent_id]
        self.assertIsNone(parent['parent_id'])
        self.assertEqual(set(parent['child_ids']), set(self.child_ids.values()))

        for kind, child_id in self.child_ids.items():
            self.assertIn(child_id, listed, 'child %s missing from the run list' % kind)
            entry = listed[child_id]
            self.assertEqual(entry['parent_id'], self.parent_id)
            self.assertEqual(entry['worker']['role'], self.roles[kind])
            self.assertEqual(entry['worker']['key'], 'k-' + kind)

            direct = self.snapshot(child_id)
            self.assertEqual(direct['id'], child_id)
            self.assertEqual(direct['parent_id'], self.parent_id)
            self.assertEqual(direct['state'], entry['state'])

    def test_child_scope_and_report_only_flags_are_distinguishable(self):
        for child_id in self.child_ids.values():
            child = self.snapshot(child_id)
            self.assertEqual(child['worker']['allowed_tools'], [])
            # ``allow_artifacts`` is not persisted on run snapshots (a documented API
            # gap), so report-only scope is asserted through the fields actually exposed.
            self.assertIs(child.get('allow_artifacts', False), False)
            self.assertIs(child['allow_workspace_content'], False)
            self.assertIs(child['allow_cross_provider_fallback'], False)
            self.assertEqual(child['fallback_models'], [])
            self.assertEqual(child['model'], self.snapshot(self.parent_id)['model'])

        queued = self.snapshot(self.child_ids['queued'])
        self.assertEqual(queued['worker']['owned_paths'], ['docs/queued.md'])
        self.assertEqual(queued['worker']['required_fields'], ['summary'])

    # --------------------------------------------------------------- state fidelity

    def test_paused_blocked_cancelled_completed_are_not_mislabelled(self):
        expected = {'queued': 'QUEUED', 'paused': 'PAUSED', 'blocked': 'BLOCKED',
                    'cancelled': 'CANCELLED', 'completed': 'COMPLETED'}
        listed = {run['id']: run for run in self.client.get('/api/runs').json()['runs']}
        for kind, state in expected.items():
            child = self.snapshot(self.child_ids[kind])
            self.assertEqual(child['state'], state, kind)
            self.assertEqual(listed[self.child_ids[kind]]['state'], state, kind)

        blocked = self.snapshot(self.child_ids['blocked'])
        self.assertIn('Synthetic blocker', blocked['blocker'])
        completed = self.snapshot(self.child_ids['completed'])
        self.assertEqual(completed['final_response'], 'Synthetic child report')
        self.assertEqual(completed['completion_basis'], 'response_only')
        self.assertIs(completed['completion_verified'], False)

    # ------------------------------------------------------------- read-only guarantees

    def test_reads_never_start_inference_or_resume_work(self):
        before_states = {kind: self.snapshot(cid)['state'] for kind, cid in self.child_ids.items()}
        before_calls = {cid: self.snapshot(cid)['model_calls'] for cid in self.child_ids.values()}
        before_model_calls = self.calls['count']

        self.client.get('/api/runs')
        for child_id in self.child_ids.values():
            self.snapshot(child_id)
            self.events(child_id)
        self.snapshot(self.parent_id)
        self.events(self.parent_id)

        self.assertEqual(self.calls['count'], before_model_calls, 'reading runs invoked the model')
        for kind, child_id in self.child_ids.items():
            after = self.snapshot(child_id)
            self.assertEqual(after['state'], before_states[kind], kind)
            self.assertEqual(after['model_calls'], before_calls[child_id], kind)
        self.assertEqual(self.snapshot(self.parent_id)['state'], 'PAUSED')
        self.assertEqual(self.snapshot(self.child_ids['queued'])['state'], 'QUEUED')

    def test_event_replay_is_idempotent_and_creates_no_execution(self):
        child_id = self.child_ids['completed']
        first = self.events(child_id)
        second = self.events(child_id)
        self.assertEqual(first, second, 'event replay changed content')
        self.assertEqual(len({event['id'] for event in first}), len(first), 'duplicate event ids')
        cursor = first[-1]['id']
        self.assertEqual(self.events(child_id, after=cursor), [])

        self.assertEqual(len(self.store.events(child_id)), len(first),
                         'reading events created new stored events')
        after = self.snapshot(child_id)
        self.assertEqual(after['state'], 'COMPLETED')
        self.assertEqual(after['model_calls'], 1)

        parent_events = self.events(self.parent_id)
        delegated = [e for e in parent_events if e['type'] == 'child_delegated']
        self.assertEqual(len(delegated), len(self.child_ids))
        self.assertEqual({e['payload']['child_id'] for e in delegated}, set(self.child_ids.values()))

    # -------------------------------------------------------------------- auth / errors

    def test_existing_authentication_protects_child_snapshots_and_events(self):
        child_id = self.child_ids['completed']
        for path in ('/api/runs', '/api/runs/' + child_id, '/api/runs/' + child_id + '/events'):
            anonymous = new_client()
            try:
                self.assertEqual(anonymous.get(path).status_code, 401, path)
                self.assertEqual(anonymous.get(path, headers={'authorization': 'Bearer wrong'}).status_code,
                                 401, path)
            finally:
                anonymous.close()

        with_token = new_client()
        try:
            response = with_token.get('/api/runs/' + child_id,
                                      headers={'authorization': 'Bearer ' + TOKEN})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['parent_id'], self.parent_id)
        finally:
            with_token.close()

        foreign = self.client.get('/api/runs/' + child_id,
                                  headers={'origin': 'https://attacker.example'})
        self.assertEqual(foreign.status_code, 403)

    def test_unknown_ids_follow_the_existing_error_contract(self):
        for path in ('/api/runs/not-a-real-run',
                     '/api/runs/not-a-real-run/events'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 404, path)
            self.assertEqual(response.json()['detail'], 'Run not found.', path)

        anonymous = new_client()
        try:
            self.assertEqual(anonymous.get('/api/runs/not-a-real-run').status_code, 401)
        finally:
            anonymous.close()


if __name__ == '__main__':
    unittest.main()

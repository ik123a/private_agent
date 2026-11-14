"""Tests for POST /api/runs/{parent_id}/children creation API.

Covers:
- Strict schema validation, forbidden extra authority/model/routing fields.
- Authentication (401) and same-origin (403) protection.
- Correct status codes (201 for new, 200 for identical retry, 404 for missing parent, 409 for conflicts).
- Idempotency with zero extra reservations on retries.
- Zero partial reservations on invalid requests or conflicts.
- Report-only scoping, model/routing inheritance, and no inference from creation.
- Existing run controls (resume, pause, cancel) operating on children.
"""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import run_routes
from backend.api.security import LocalSecurityMiddleware
from backend.core.runs import RunEngine, RunStore
from backend.core.stream_redaction import RedactionPolicy
from backend.core.tool_registry import ToolRegistry

TOKEN = 'child-creation-api-test-token'
LOOPBACK = ('127.0.0.1', 50000)


def build_app():
    app = FastAPI()
    app.include_router(run_routes.run_router)
    app.add_middleware(LocalSecurityMiddleware, token=TOKEN)
    return app


class DurableChildCreationApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = RunStore(self.root / 'runs.sqlite3', policy_loader=RedactionPolicy,
                              artifacts_enabled=False, conversation_loader=lambda: [])
        self.model_calls = []

        async def model(*args, **kwargs):
            self.model_calls.append((args, kwargs))
            return '{"final":"Child report result"}'

        self.engine = RunEngine(self.store, ToolRegistry(self.root), model)
        self.patchers = [
            patch.object(run_routes, 'store', self.store),
            patch.object(run_routes, 'engine', self.engine),
        ]
        for patcher in self.patchers:
            patcher.start()
        self.addCleanup(self._stop_patchers)

        self.client = TestClient(build_app(), base_url='http://localhost', client=LOOPBACK)
        auth = self.client.post('/api/session', headers={'authorization': 'Bearer ' + TOKEN})
        self.assertEqual(auth.status_code, 200)

        # Create a paused root parent fixture
        parent = self.store.create('parent goal for child creation api', 'ollama/fixture',
                                   max_model_calls=6, max_seconds=300, routing_policy='balanced')
        self.store.update(parent['id'], state='PAUSED')
        self.parent_id = parent['id']

    def _stop_patchers(self):
        for patcher in reversed(self.patchers):
            patcher.stop()

    # -------------------------------------------------------------------------
    # Authentication and Origin Security
    # -------------------------------------------------------------------------

    def test_unauthenticated_request_rejected(self):
        anon = TestClient(build_app(), base_url='http://localhost', client=LOOPBACK)
        try:
            res = anon.post(f'/api/runs/{self.parent_id}/children', json={
                'key': 'anon-key', 'role': 'reporter', 'goal': 'child goal'
            })
            self.assertEqual(res.status_code, 401)
            self.assertEqual(res.json()['detail'], 'Authentication required.')
        finally:
            anon.close()

    def test_cross_origin_request_rejected(self):
        res = self.client.post(f'/api/runs/{self.parent_id}/children',
                               headers={'origin': 'https://attacker.example'},
                               json={'key': 'xorigin', 'role': 'reporter', 'goal': 'child goal'})
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()['detail'], 'Cross-origin request denied.')

    # -------------------------------------------------------------------------
    # Strict Schema Validation & Extra Field Rejection
    # -------------------------------------------------------------------------

    def test_forbidden_extra_authority_fields_rejected(self):
        """Child creation must strictly reject authority/model/routing injection attempts."""
        forbidden_payloads = [
            {'model': 'other/model'},
            {'routing_policy': 'custom_chain'},
            {'fallback_models': ['fallback/model']},
            {'tools': [{'name': 'sh'}]},
            {'allowed_tools': ['write_file']},
            {'allow_workspace_content': True},
            {'allow_cross_provider_fallback': True},
            {'allow_artifacts': True},
            {'arbitrary_extra_field': 'malicious'},
        ]
        base_valid = {'key': 'test-key', 'role': 'reporter', 'goal': 'valid goal'}
        for extra in forbidden_payloads:
            with self.subTest(extra=extra):
                payload = {**base_valid, **extra}
                res = self.client.post(f'/api/runs/{self.parent_id}/children', json=payload)
                self.assertEqual(res.status_code, 400, res.text)
                self.assertIn('extra', res.text.lower())

    def test_invalid_budgets_rejected_including_booleans(self):
        """Booleans and out-of-bound budgets must return 400 without state mutation."""
        base_valid = {'key': 'budget-key', 'role': 'reporter', 'goal': 'valid goal'}
        before_parent = self.store.get(self.parent_id)

        invalid_calls = [True, False, 0, -1, 101, '5']
        for bad_call in invalid_calls:
            with self.subTest(bad_call=bad_call):
                res = self.client.post(f'/api/runs/{self.parent_id}/children',
                                       json={**base_valid, 'max_model_calls': bad_call})
                self.assertEqual(res.status_code, 400, res.text)

        invalid_secs = [True, False, 0, -10, 3601, '60']
        for bad_sec in invalid_secs:
            with self.subTest(bad_sec=bad_sec):
                res = self.client.post(f'/api/runs/{self.parent_id}/children',
                                       json={**base_valid, 'max_seconds': bad_sec})
                self.assertEqual(res.status_code, 400, res.text)

        # Parent remains untouched
        self.assertEqual(self.store.get(self.parent_id), before_parent)
        self.assertEqual(len(self.store.list()), 1)

    def test_blank_strings_and_invalid_lists_rejected(self):
        before_parent = self.store.get(self.parent_id)
        invalid_bodies = [
            {'key': '', 'role': 'reporter', 'goal': 'valid goal'},
            {'key': '   ', 'role': 'reporter', 'goal': 'valid goal'},
            {'key': 'k1', 'role': '', 'goal': 'valid goal'},
            {'key': 'k1', 'role': 'reporter', 'goal': ''},
            {'key': 'k1', 'role': 'reporter', 'goal': 'valid goal', 'owned_paths': ['']},
            {'key': 'k1', 'role': 'reporter', 'goal': 'valid goal', 'owned_paths': 'not-a-list'},
            {'key': 'k1', 'role': 'reporter', 'goal': 'valid goal', 'required_fields': [' ']},
        ]
        for body in invalid_bodies:
            with self.subTest(body=body):
                res = self.client.post(f'/api/runs/{self.parent_id}/children', json=body)
                self.assertEqual(res.status_code, 400, res.text)

        self.assertEqual(self.store.get(self.parent_id), before_parent)
        self.assertEqual(len(self.store.list()), 1)

    # -------------------------------------------------------------------------
    # Idempotency, Status Codes (201 / 200), and Snapshot Integrity
    # -------------------------------------------------------------------------

    def test_successful_creation_returns_201_and_snapshot(self):
        payload = {
            'key': 'worker-1',
            'role': 'research-worker',
            'goal': 'analyze codebase',
            'max_model_calls': 2,
            'max_seconds': 90,
            'owned_paths': ['docs/report.md'],
            'required_fields': ['summary'],
        }
        res = self.client.post(f'/api/runs/{self.parent_id}/children', json=payload)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertTrue(data['created'])
        child = data['child']
        self.assertEqual(child['parent_id'], self.parent_id)
        self.assertEqual(child['state'], 'QUEUED')
        self.assertEqual(child['model'], 'ollama/fixture')
        self.assertEqual(child['routing_policy'], 'balanced')
        self.assertEqual(child['fallback_models'], [])
        self.assertFalse(child['allow_workspace_content'])
        self.assertFalse(child['allow_cross_provider_fallback'])
        self.assertFalse(child.get('allow_artifacts'))
        self.assertEqual(child['worker']['key'], 'worker-1')
        self.assertEqual(child['worker']['role'], 'research-worker')
        self.assertEqual(child['worker']['owned_paths'], ['docs/report.md'])
        self.assertEqual(child['worker']['required_fields'], ['summary'])
        self.assertEqual(child['worker']['allowed_tools'], [])

        # Parent updated atomically
        parent = self.store.get(self.parent_id)
        self.assertEqual(parent['max_model_calls'], 4)
        self.assertEqual(parent['delegated_model_calls_reserved'], 2)
        self.assertEqual(parent['child_ids'], [child['id']])

        # No inference was executed merely from creation
        self.assertEqual(self.model_calls, [])
        self.assertEqual(child['model_calls'], 0)

    def test_identical_retry_returns_200_without_new_reservation(self):
        payload = {
            'key': 'task-retry',
            'role': 'reporter',
            'goal': 'deterministic task',
            'max_model_calls': 1,
            'max_seconds': 60,
        }
        res1 = self.client.post(f'/api/runs/{self.parent_id}/children', json=payload)
        self.assertEqual(res1.status_code, 201)
        data1 = res1.json()
        self.assertTrue(data1['created'])
        child_id = data1['child']['id']

        before_parent = self.store.get(self.parent_id)
        before_child = self.store.get(child_id)

        # Identical retry
        res2 = self.client.post(f'/api/runs/{self.parent_id}/children', json=payload)
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertFalse(data2['created'])
        self.assertEqual(data2['child']['id'], child_id)

        # State completely preserved without new reservations
        after_parent = self.store.get(self.parent_id)
        after_child = self.store.get(child_id)
        self.assertEqual(after_parent, before_parent)
        self.assertEqual(after_child, before_child)
        self.assertEqual(len(self.store.list()), 2)

    def test_conflicting_spec_for_existing_key_returns_409(self):
        payload = {'key': 'task-conflict', 'role': 'initial-role', 'goal': 'initial goal'}
        res = self.client.post(f'/api/runs/{self.parent_id}/children', json=payload)
        self.assertEqual(res.status_code, 201)
        child_id = res.json()['child']['id']

        before_parent = self.store.get(self.parent_id)
        before_child = self.store.get(child_id)

        conflicts = [
            {'role': 'changed-role'},
            {'goal': 'changed goal'},
            {'max_model_calls': 3},
            {'max_seconds': 120},
            {'owned_paths': ['docs/new.md']},
            {'required_fields': ['summary']},
        ]
        for conf in conflicts:
            with self.subTest(conf=conf):
                res_bad = self.client.post(f'/api/runs/{self.parent_id}/children',
                                           json={**payload, **conf})
                self.assertEqual(res_bad.status_code, 409)
                self.assertIn('conflicting', res_bad.text.lower())
                self.assertEqual(self.store.get(self.parent_id), before_parent)
                self.assertEqual(self.store.get(child_id), before_child)

    # -------------------------------------------------------------------------
    # Precondition & Conflict Errors (404 / 409)
    # -------------------------------------------------------------------------

    def test_unknown_parent_returns_404(self):
        res = self.client.post('/api/runs/non-existent-parent/children',
                               json={'key': 'k1', 'role': 'reporter', 'goal': 'test'})
        self.assertEqual(res.status_code, 404)

    def test_non_paused_or_uncertain_parent_returns_409(self):
        queued = self.store.create('queued parent', 'ollama/fixture')
        res1 = self.client.post(f"/api/runs/{queued['id']}/children",
                                json={'key': 'k1', 'role': 'reporter', 'goal': 'test'})
        self.assertEqual(res1.status_code, 409)

        running = self.store.create('running parent', 'ollama/fixture')
        self.store.update(running['id'], state='RUNNING')
        res2 = self.client.post(f"/api/runs/{running['id']}/children",
                                json={'key': 'k1', 'role': 'reporter', 'goal': 'test'})
        self.assertEqual(res2.status_code, 409)

        uncertain = self.store.create('uncertain parent', 'ollama/fixture')
        self.store.update(uncertain['id'], state='RUNNING',
                          in_flight={'id': 'act-1', 'tool': 'write_file', 'arguments': {}})
        self.store.update(uncertain['id'], state='PAUSED')
        res3 = self.client.post(f"/api/runs/{uncertain['id']}/children",
                                json={'key': 'k1', 'role': 'reporter', 'goal': 'test'})
        self.assertEqual(res3.status_code, 409)

    def test_nested_delegation_rejected_with_409(self):
        res1 = self.client.post(f'/api/runs/{self.parent_id}/children',
                                json={'key': 'child-root', 'role': 'reporter', 'goal': 'test'})
        self.assertEqual(res1.status_code, 201)
        child_id = res1.json()['child']['id']
        self.store.update(child_id, state='PAUSED')

        # Attempting to delegate from the child run
        res2 = self.client.post(f'/api/runs/{child_id}/children',
                                json={'key': 'nested-child', 'role': 'reporter', 'goal': 'nested'})
        self.assertEqual(res2.status_code, 409)
        self.assertIn('nested', res2.text.lower())

    def test_insufficient_parent_budget_returns_409_without_partial_writes(self):
        before = self.store.get(self.parent_id)
        # Parent max_model_calls is 6. Requesting 6 leaves 0 unused (< 1).
        res = self.client.post(f'/api/runs/{self.parent_id}/children',
                               json={'key': 'too-many', 'role': 'reporter', 'goal': 'test',
                                     'max_model_calls': 6})
        self.assertEqual(res.status_code, 409)
        self.assertEqual(self.store.get(self.parent_id), before)

    def test_sibling_path_overlap_returns_409(self):
        res1 = self.client.post(f'/api/runs/{self.parent_id}/children',
                                json={'key': 'sib-1', 'role': 'reporter', 'goal': 'test',
                                      'owned_paths': ['notes/a.md']})
        self.assertEqual(res1.status_code, 201)

        before = self.store.get(self.parent_id)
        res2 = self.client.post(f'/api/runs/{self.parent_id}/children',
                                json={'key': 'sib-2', 'role': 'reporter', 'goal': 'test',
                                      'owned_paths': ['notes/a.md', 'notes/b.md']})
        self.assertEqual(res2.status_code, 409)
        self.assertIn('overlap', res2.text.lower())
        self.assertEqual(self.store.get(self.parent_id), before)

    # -------------------------------------------------------------------------
    # Existing Run Control Routes on Children (resume / pause / cancel)
    # -------------------------------------------------------------------------

    def test_existing_control_routes_work_for_child(self):
        res_create = self.client.post(f'/api/runs/{self.parent_id}/children',
                                      json={'key': 'ctrl-key', 'role': 'reporter', 'goal': 'test'})
        self.assertEqual(res_create.status_code, 201)
        child_id = res_create.json()['child']['id']

        # 1. Start / Resume child via existing control route
        res_resume = self.client.post(f'/api/runs/{child_id}/resume')
        self.assertEqual(res_resume.status_code, 200)

        # Allow child task to complete
        asyncio.run(self.engine.wait(child_id))
        child_snap = self.store.get(child_id)
        self.assertEqual(child_snap['state'], 'COMPLETED')
        self.assertEqual(child_snap['model_calls'], 1)

        # 2. Resuming a completed child fails with 409
        res_completed_resume = self.client.post(f'/api/runs/{child_id}/resume')
        self.assertEqual(res_completed_resume.status_code, 409)


if __name__ == '__main__':
    unittest.main()

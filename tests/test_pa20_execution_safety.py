"""Private Agent2.0 M1 safety regressions; never executes generated host code."""
import ast
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from backend.api.main import app
from backend.core.runs import RunStore
from backend.core.sequential_orchestrator import sequential_orchestrator


class ExecutionSafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_terminal_transitions_are_rejected_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=RunStore(Path(tmp)/'runs.db')
            for terminal in ['COMPLETED','FAILED','CANCELLED']:
                run=store.create('fixture','ollama/test')
                store.update(run['id'],state='RUNNING')
                store.update(run['id'],state=terminal)
                before=store.get(run['id']);events=store.events(run['id'])
                with self.assertRaises(ValueError):store.update(run['id'],state='RUNNING')
                self.assertEqual(store.get(run['id']),before)
                self.assertEqual(store.events(run['id']),events)

    async def test_terminal_metadata_updates_remain_supported(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=RunStore(Path(tmp)/'runs.db');run=store.create('fixture','ollama/test')
            store.update(run['id'],state='CANCELLED')
            self.assertEqual(store.update(run['id'],elapsed_seconds=2)['state'],'CANCELLED')

    async def test_static_verifier_never_calls_host_exec(self):
        with patch('builtins.exec',side_effect=AssertionError('Unsafe execution trap')) as execute:
            result=sequential_orchestrator._verify_code_deterministically('assert True')
        execute.assert_not_called()
        self.assertTrue(result['ast_syntax_valid'])
        self.assertFalse(result['tests_executed'])

    async def test_ast_validity_does_not_claim_execution_or_success(self):
        result=sequential_orchestrator._verify_code_deterministically('def solution():\n    return True\n')
        self.assertTrue(result['ast_syntax_valid'])
        self.assertFalse(result['deterministic_passed'])
        self.assertEqual(result['verification_type'],'static_only')

    async def test_uncontained_pipeline_refuses_before_any_side_effect(self):
        with tempfile.TemporaryDirectory() as tmp:
            workflow_root=Path(tmp)/'workflows';workflow_root.mkdir()
            with patch('backend.core.sequential_orchestrator.WORKFLOWS_DIR',workflow_root),patch('backend.core.sequential_orchestrator.lifecycle_manager.prepare_model',AsyncMock()) as lifecycle,patch('backend.core.sequential_orchestrator.router.call_model',AsyncMock(side_effect=RuntimeError('Provider unavailable'))) as model,patch.object(sequential_orchestrator,'_verify_code_deterministically',return_value={'ast_syntax_valid':False,'deterministic_passed':False}):
                with self.assertRaises(PermissionError):
                    await sequential_orchestrator.execute_collaborative_workflow('fixture',run_id='../probe-output')
                lifecycle.assert_not_awaited();model.assert_not_awaited()
                self.assertEqual(list(workflow_root.iterdir()),[])
                self.assertFalse((Path(tmp)/'probe-output').exists())

    async def test_unavailable_pipeline_api_reports_generic_503(self):
        client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000))
        self.assertEqual(client.post('/api/session',headers={'authorization':'Bearer integration-test-token'}).status_code,200)
        with patch.object(sequential_orchestrator,'execute_collaborative_workflow',AsyncMock(side_effect=PermissionError('synthetic-private-error'))):
            response=client.post('/api/orchestrator/execute',json={'prompt':'fixture'})
        self.assertEqual(response.status_code,503)
        self.assertEqual(response.json()['detail'],'CODE_EXECUTION_UNAVAILABLE')

"""Independent review regressions; assertions describe required safe behavior."""
import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.security import LocalSecurityMiddleware
from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry


def test_configured_bearer_cannot_be_bypassed_by_session_bootstrap():
    app = FastAPI()
    app.add_middleware(LocalSecurityMiddleware, token='required-secret')

    @app.get('/api/private')
    async def private():
        return {'secret': 'synthetic'}

    with TestClient(app, base_url='http://localhost', client=('127.0.0.1', 50000)) as client:
        assert client.get('/api/private').status_code == 401
        response = client.post('/api/session')
        private_response = client.get('/api/private')
        assert private_response.status_code == 401, (
            response.status_code, private_response.status_code, private_response.json())


def test_context_retains_goal_and_valid_json_after_large_read():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        store = RunStore(root / 'runs.sqlite3')
        run = store.create('CRITICAL_GOAL_RETAIN_ME', 'ollama/test')
        run['observations'] = [{'output': {'content': 'x' * 100000}}]
        context = RunEngine(store, ToolRegistry(root), None)._context(run)
        assert run['goal'] in context
        assert json.loads(context)['goal'] == run['goal']


def test_context_bounds_nested_evidence_and_keeps_small_continuation_fields(tmp_path):
    store = RunStore(tmp_path / 'runs.sqlite3')
    run = store.create('Inspect output', 'ollama/test')
    output = {'data': {'lines': ['雪\\' * 3000] * 40}, 'next_offset': 3000, 'context_truncated': False}
    run['observations'] = [{'output': output}]
    engine = RunEngine(store, ToolRegistry(tmp_path), None)
    projected = json.loads(engine._context(run))['observations'][0]['output']
    assert len(json.dumps(projected, ensure_ascii=True)) <= 4096
    assert projected['context_truncated'] is True
    assert projected['next_offset'] == 3000
    assert run['observations'][0]['output'] == output


def test_delayed_approval_does_not_authorize_next_action():
    async def reproduce():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = RunStore(root / 'runs.sqlite3')
            responses = iter([
                json.dumps({'tool': 'write_file', 'arguments': {'path': 'A.txt', 'content': 'A'}}),
                json.dumps({'tool': 'write_file', 'arguments': {'path': 'B.txt', 'content': 'B'}}),
                '{"final":"done"}',
            ])

            async def model(*args, **kwargs):
                return next(responses)

            engine = RunEngine(store, ToolRegistry(root), model)
            run = store.create('create two files', 'ollama/test')
            await engine.start(run['id'])
            await engine.wait(run['id'])
            seen_by_two_tabs = store.get(run['id'])['pending_action']['id']
            await engine.approve(run['id'], True, seen_by_two_tabs)
            await engine.wait(run['id'])
            assert store.get(run['id'])['pending_action']['id'] != seen_by_two_tabs
            # Second tab sends its delayed approval of A using the public API's
            # entire decision payload: just a boolean, with no action identity.
            with pytest.raises(ValueError, match='stale'):
                await engine.approve(run['id'], True, seen_by_two_tabs)
            assert not (root / 'B.txt').exists(), 'Stale approval of A executed B'

    asyncio.run(reproduce())


def test_approved_tool_is_bounded_by_remaining_run_time():
    async def reproduce():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = RunStore(root / 'runs.sqlite3')
            completed = []

            class SlowRegistry(ToolRegistry):
                async def execute(self, *args, **kwargs):
                    await asyncio.sleep(0.15)
                    completed.append(True)
                    return {'verified': True}

            async def model(*args, **kwargs):
                return '{"final":"done"}'

            engine = RunEngine(store, SlowRegistry(root), model)
            run = store.create('bounded', 'ollama/test', max_seconds=1)
            store.update(run['id'], elapsed_seconds=0.95, state='PAUSED',
                         pending_action={'id': 'synthetic', 'tool': 'write_file',
                                         'arguments': {'path': 'A.txt', 'content': 'A'},
                                         'approved': True})
            await engine.start(run['id'])
            await engine.wait(run['id'])
            assert not completed, store.get(run['id'])['elapsed_seconds']

    asyncio.run(reproduce())


def test_actual_provider_attempts_obey_model_call_budget():
    async def reproduce():
        # Suppress loading the provider router and its user settings; only the
        # real healing control flow is relevant here.
        import importlib.util
        import sys
        import types
        fake_router_module = types.ModuleType('backend.core.router')
        fake_router_module.RateLimitError = type('RateLimitError', (Exception,), {})
        calls = []

        async def call_model(**kwargs):
            calls.append(kwargs['model_id'])
            if len(calls) == 1:
                raise OSError('synthetic transient failure')
            return '{"final":"done"}'

        fake_router_module.router = types.SimpleNamespace(call_model=call_model)
        spec = importlib.util.spec_from_file_location(
            'review_healing', Path(__file__).resolve().parents[1] / 'backend/core/healing.py')
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'backend.core.router': fake_router_module}):
            spec.loader.exec_module(module)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = RunStore(root / 'runs.sqlite3')
            engine = RunEngine(store, ToolRegistry(root), module.HealingModule.invoke_with_healing)
            run = store.create('bounded attempts', 'ollama/test', max_model_calls=1)
            await engine.start(run['id'])
            await engine.wait(run['id'])
            assert len(calls) <= 1, (calls, store.get(run['id'])['model_calls'])

    asyncio.run(reproduce())


def test_read_can_be_repeated_after_new_evidence():
    async def reproduce():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'input.txt').write_text('synthetic', encoding='utf-8')
            store = RunStore(root / 'runs.sqlite3')
            responses = iter([
                '{"tool":"read_file","arguments":{"path":"input.txt"}}',
                '{"tool":"list_files","arguments":{}}',
                '{"tool":"read_file","arguments":{"path":"input.txt"}}',
                '{"final":"done"}',
            ])

            async def model(*args, **kwargs):
                return next(responses)

            engine = RunEngine(store, ToolRegistry(root), model)
            run = store.create('inspect and verify', 'ollama/test')
            await engine.start(run['id'])
            await engine.wait(run['id'])
            result = store.get(run['id'])
            assert result['state'] == 'COMPLETED', result['blocker']

    asyncio.run(reproduce())


@pytest.mark.skipif(os.name != 'nt', reason='Windows junction behavior')
def test_python310_rejects_inside_workspace_junction():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        target = root / 'actual'
        target.mkdir()
        (target / 'public.txt').write_text('synthetic', encoding='utf-8')
        link = root / 'alias'
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)],
                       check=True, capture_output=True)
        try:
            with pytest.raises(PermissionError):
                ToolRegistry(root).path('alias/public.txt')
        finally:
            os.rmdir(link)

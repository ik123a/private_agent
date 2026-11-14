"""Durable bridge contract tests: legacy subagent endpoints over the shared
RunStore/RunEngine (M2 integration round, GLM bridge worker).

Covers the shared integration contract for /api/subagents/spawn (compatibility
entry delegating through run_routes.store/run_routes.engine), /api/subagents/list
projection, DELETE cancellation and honest follow-up conflicts. Synthetic
providers and temporary state only; runs.py, run_routes.py and frontend are
read-only.
"""
import asyncio
import json
import os
from types import SimpleNamespace

import httpx
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock

from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry
from backend.core.subagents import SubagentManager
import backend.core.subagents as subagents_module
from backend.api import run_routes

TOKEN = os.getenv('PRIVATE_AGENT_API_TOKEN', 'integration-test-token')
CHILD_REPORT = '{"final":"Child report"}'

pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def offline_provider_guard(monkeypatch):
    """Process-wide guard: legacy paths can never reach a real provider."""
    mock_call = AsyncMock(return_value='Offline guarded response')
    monkeypatch.setattr('backend.core.router.router.call_model', mock_call)
    yield mock_call


@pytest_asyncio.fixture
async def bridge_env(tmp_path, monkeypatch):
    root = tmp_path
    store = RunStore(root / 'runs.db')
    calls = []

    async def model(*args, **kwargs):
        calls.append(1)
        return CHILD_REPORT

    engine = RunEngine(store, ToolRegistry(root), model)
    monkeypatch.setattr(run_routes, 'store', store)
    monkeypatch.setattr(run_routes, 'engine', engine)

    legacy_store = root / 'subagents.json'
    monkeypatch.setattr(subagents_module, 'SUBAGENTS_STORE', str(legacy_store))
    SubagentManager.STORE_PATH = str(legacy_store)
    SubagentManager._agents.clear()
    SubagentManager._tasks.clear()

    release = asyncio.Event()
    yield SimpleNamespace(store=store, engine=engine, calls=calls, root=root,
                          legacy=legacy_store, release=release)

    await engine.shutdown()
    tasks = [t for t in SubagentManager._tasks.values() if not t.done()]
    for task in tasks:
        task.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
    SubagentManager._tasks.clear()
    SubagentManager._agents.clear()
    SubagentManager.STORE_PATH = None


@pytest_asyncio.fixture
async def client(bridge_env):
    from backend.api.main import app
    async_client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=('127.0.0.1', 50000)),
        base_url='http://localhost')
    response = await async_client.post('/api/session',
                                       headers={'authorization': 'Bearer ' + TOKEN})
    assert response.status_code == 200
    try:
        yield async_client
    finally:
        await async_client.aclose()


def paused_parent(store):
    run = store.create('bridge parent goal', 'ollama/fixture')
    store.update(run['id'], state='PAUSED')
    return run['id']


def spawn_body(parent_id, key='bridge-1', **extra):
    body = {'parent_id': parent_id, 'key': key, 'role': 'reporter',
            'prompt': 'Summarize the fixture data.'}
    body.update(extra)
    return body


async def wait_for_state(store, run_id, state, timeout=5.0):
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        if store.get(run_id)['state'] == state:
            return True
        await asyncio.sleep(0.01)
    return False


class TestSpawnBridge:
    async def test_spawn_creates_durable_child_201(self, bridge_env, client):
        parent = paused_parent(bridge_env.store)
        response = await client.post('/api/subagents/spawn',
                                     json=spawn_body(parent))
        assert response.status_code == 201
        body = response.json()
        assert body['created'] is True
        child = body['child']
        assert child['parent_id'] == parent
        assert child['worker']['role'] == 'reporter'
        assert child['worker']['key'] == 'bridge-1'
        assert child['worker']['allowed_tools'] == []
        assert await wait_for_state(bridge_env.store, child['id'], 'COMPLETED')
        assert len(bridge_env.calls) == 1

    async def test_identical_spawn_retry_200_never_restarts(self, bridge_env, client):
        parent = paused_parent(bridge_env.store)
        first = await client.post('/api/subagents/spawn', json=spawn_body(parent))
        assert first.status_code == 201
        assert await wait_for_state(bridge_env.store, first.json()['child']['id'], 'COMPLETED')
        calls_after_first = len(bridge_env.calls)

        second = await client.post('/api/subagents/spawn', json=spawn_body(parent))
        assert second.status_code == 200
        body = second.json()
        assert body['created'] is False
        assert body['child']['id'] == first.json()['child']['id']
        assert len(bridge_env.calls) == calls_after_first
        assert bridge_env.store.get(body['child']['id'])['state'] == 'COMPLETED'

    async def test_spawn_rejects_model_and_authority_fields(self, bridge_env, client):
        parent = paused_parent(bridge_env.store)
        for extra in ({'model_id': 'ollama/llama3.2'},
                      {'fallback_models': ['other/model']},
                      {'routing_policy': 'balanced'},
                      {'allow_workspace_content': True},
                      {'allow_cross_provider_fallback': True},
                      {'allow_artifacts': True}):
            response = await client.post('/api/subagents/spawn',
                                         json=spawn_body(parent, key='reject', **extra))
            assert response.status_code == 422, extra
        assert bridge_env.calls == []
        assert [run['id'] for run in bridge_env.store.list()] == [parent]

    async def test_spawn_missing_parent_404_never_falls_back_to_legacy(self, bridge_env, client):
        response = await client.post('/api/subagents/spawn',
                                     json=spawn_body('missing-parent-id'))
        assert response.status_code == 404
        assert bridge_env.calls == []
        assert SubagentManager._agents == {}
        assert not bridge_env.legacy.exists() or json.loads(
            bridge_env.legacy.read_text(encoding='utf-8')) == []
        assert bridge_env.store.list() == []

    async def test_spawn_requires_paused_root(self, bridge_env, client):
        queued = bridge_env.store.create('queued parent goal', 'ollama/fixture')
        response = await client.post('/api/subagents/spawn',
                                     json=spawn_body(queued['id']))
        assert response.status_code == 409
        assert bridge_env.calls == []
        assert bridge_env.store.list() == [bridge_env.store.get(queued['id'])]

        child, _created = bridge_env.store.create_child(
            paused_parent(bridge_env.store), key='nested-root', role='r',
            goal='nested child goal')
        nested = await client.post('/api/subagents/spawn',
                                   json=spawn_body(child['id'], key='nested'))
        assert nested.status_code == 409
        assert bridge_env.calls == []

    async def test_conflicting_key_specification_409(self, bridge_env, client):
        parent = paused_parent(bridge_env.store)
        first = await client.post('/api/subagents/spawn', json=spawn_body(parent))
        assert first.status_code == 201
        assert await wait_for_state(bridge_env.store, first.json()['child']['id'], 'COMPLETED')
        calls_after_first = len(bridge_env.calls)
        conflict = await client.post(
            '/api/subagents/spawn',
            json=spawn_body(parent, key='bridge-1', prompt='A different goal.'))
        assert conflict.status_code == 409
        assert len(bridge_env.calls) == calls_after_first


class TestListProjection:
    async def test_durable_children_project_into_list_envelope(self, bridge_env, client):
        parent = paused_parent(bridge_env.store)
        spawned = await client.post('/api/subagents/spawn', json=spawn_body(parent))
        child_id = spawned.json()['child']['id']
        assert await wait_for_state(bridge_env.store, child_id, 'COMPLETED')

        listed = (await client.get('/api/subagents/list')).json()['subagents']
        durable = [entry for entry in listed if entry.get('durable')]
        assert len(durable) == 1
        entry = durable[0]
        assert entry['id'] == child_id
        assert entry['run_id'] == child_id
        assert entry['parent_id'] == parent
        assert entry['role'] == 'reporter'
        assert entry['prompt'] == 'Summarize the fixture data.'
        assert entry['status'] == 'completed'
        assert entry['durable'] is True
        assert entry['history_only'] is False
        assert entry['result'] == 'Child report'
        assert isinstance(entry['logs'], list)

    async def test_legacy_history_stays_available_and_distinguishable(self, bridge_env, client):
        legacy_records = [
            {'id': 'legacy-done', 'role': 'archivist', 'prompt': 'old work',
             'model_id': 'test-model', 'status': 'completed',
             'created_at': '2026-11-11 08:00:00', 'logs': ['Done'], 'result': 'ok'},
            {'id': 'legacy-run', 'role': 'interrupted', 'prompt': 'old run',
             'model_id': 'test-model', 'status': 'running',
             'created_at': '2026-11-11 08:10:00', 'logs': [], 'result': None},
        ]
        bridge_env.legacy.write_text(json.dumps(legacy_records), encoding='utf-8')
        parent = paused_parent(bridge_env.store)
        spawned = await client.post('/api/subagents/spawn', json=spawn_body(parent))
        child_id = spawned.json()['child']['id']
        assert await wait_for_state(bridge_env.store, child_id, 'COMPLETED')

        listed = (await client.get('/api/subagents/list')).json()['subagents']
        by_id = {entry['id']: entry for entry in listed}
        assert by_id['legacy-done']['history_only'] is True
        assert by_id['legacy-done'].get('durable') is not True
        assert by_id['legacy-run']['status'] == 'paused'
        assert by_id['legacy-run']['original_status'] == 'running'
        durable = by_id[child_id]
        assert durable['durable'] is True and durable['history_only'] is False
        # Raw legacy bytes remain untouched on disk.
        assert json.loads(bridge_env.legacy.read_text(encoding='utf-8')) == legacy_records

    async def test_restart_projects_queued_children_without_inference(self, bridge_env, client, monkeypatch):
        # Capacity-limited engine: the spawned child is durably retained as
        # QUEUED with zero model calls, so restart projection is deterministic.
        release = bridge_env.release

        async def blocking_model(*args, **kwargs):
            await release.wait()
            return CHILD_REPORT

        busy_engine = RunEngine(bridge_env.store, ToolRegistry(bridge_env.root),
                                blocking_model, max_active_runs=1, max_queued_runs=0)
        monkeypatch.setattr(run_routes, 'engine', busy_engine)
        occupant = bridge_env.store.create('occupant goal', 'ollama/fixture')
        await busy_engine.start(occupant['id'])
        parent = paused_parent(bridge_env.store)
        response = await client.post('/api/subagents/spawn',
                                     json=spawn_body(parent, key='restart-1'))
        assert response.status_code == 201
        child_id = response.json()['child']['id']
        assert bridge_env.store.get(child_id)['state'] == 'QUEUED'
        assert bridge_env.calls == []

        fresh = RunStore(bridge_env.root / 'runs.db')
        monkeypatch.setattr(run_routes, 'store', fresh)
        listed = (await client.get('/api/subagents/list')).json()['subagents']
        durable = [entry for entry in listed if entry.get('durable')
                   and entry['id'] == child_id]
        assert len(durable) == 1
        assert durable[0]['parent_id'] == parent
        assert durable[0]['durable'] is True
        assert durable[0]['status'] == 'queued'
        assert bridge_env.calls == []  # listing never initiates inference
        assert fresh.get(child_id)['parent_id'] == parent
        assert fresh.get(parent)['child_ids'] == [child_id]


class TestCapacityAndLifecycle:
    async def test_capacity_queued_child_retained_then_resumes(self, bridge_env, client, monkeypatch):
        release = bridge_env.release
        calls = bridge_env.calls

        async def blocking_model(*args, **kwargs):
            calls.append(1)
            await release.wait()
            return CHILD_REPORT

        busy_engine = RunEngine(bridge_env.store, ToolRegistry(bridge_env.root),
                                blocking_model, max_active_runs=1, max_queued_runs=0)
        monkeypatch.setattr(run_routes, 'engine', busy_engine)
        try:
            occupant = bridge_env.store.create('occupant goal', 'ollama/fixture')
            await busy_engine.start(occupant['id'])
            assert await wait_for_state(bridge_env.store, occupant['id'], 'RUNNING')
            calls_at_spawn = len(calls)
            assert calls_at_spawn >= 1

            parent = paused_parent(bridge_env.store)
            response = await client.post('/api/subagents/spawn',
                                         json=spawn_body(parent, key='capacity-1'))
            assert response.status_code == 201
            body = response.json()
            child_id = body['child']['id']
            assert body['status'] == 'queued'
            assert bridge_env.store.get(child_id)['state'] == 'QUEUED'
            assert len(calls) == calls_at_spawn  # no child execution was claimed

            release.set()
            assert await wait_for_state(bridge_env.store, occupant['id'], 'COMPLETED')
            resume = await client.post(f'/api/runs/{child_id}/resume')
            assert resume.status_code == 200
            assert await wait_for_state(bridge_env.store, child_id, 'COMPLETED')
            assert len(calls) == calls_at_spawn + 1

            listed = (await client.get('/api/subagents/list')).json()['subagents']
            entry = next(e for e in listed if e.get('durable') and e['id'] == child_id)
            assert entry['status'] == 'completed'
        finally:
            release.set()
            await busy_engine.shutdown()

    async def test_delete_cancels_durable_worker_through_engine(self, bridge_env, client, monkeypatch):
        release = bridge_env.release

        async def hanging_model(*args, **kwargs):
            await release.wait()
            return CHILD_REPORT

        hanging_engine = RunEngine(bridge_env.store, ToolRegistry(bridge_env.root),
                                   hanging_model)
        monkeypatch.setattr(run_routes, 'engine', hanging_engine)
        try:
            parent = paused_parent(bridge_env.store)
            response = await client.post('/api/subagents/spawn',
                                         json=spawn_body(parent, key='cancel-1'))
            child_id = response.json()['child']['id']
            assert await wait_for_state(bridge_env.store, child_id, 'RUNNING')

            deleted = await client.delete(f'/api/subagents/{child_id}')
            assert deleted.status_code == 200
            body = deleted.json()
            assert body['cancelled'] is True
            assert body['durable'] is True
            assert body['status'] == 'cancelled'
            assert bridge_env.store.get(child_id)['state'] == 'CANCELLED'

            again = await client.delete(f'/api/subagents/{child_id}')
            assert again.status_code == 200
            assert again.json()['cancelled'] is False  # never claim success twice
            assert bridge_env.store.get(child_id)['state'] == 'CANCELLED'
        finally:
            release.set()
            await hanging_engine.shutdown()

    async def test_delete_historical_record_is_truthful(self, bridge_env, client):
        legacy_records = [{'id': 'legacy-cold', 'role': 'archivist',
                           'prompt': 'old work', 'model_id': 'test-model',
                           'status': 'completed', 'created_at': '2026-11-11 08:00:00',
                           'logs': [], 'result': 'ok'}]
        bridge_env.legacy.write_text(json.dumps(legacy_records), encoding='utf-8')

        response = await client.delete('/api/subagents/legacy-cold')
        assert response.status_code == 200
        body = response.json()
        assert body['cancelled'] is False
        assert body['status'] == 'historical'
        assert json.loads(bridge_env.legacy.read_text(encoding='utf-8')) == legacy_records

        missing = await client.delete('/api/subagents/unknown-id')
        assert missing.status_code == 404


class TestFollowUpConflicts:
    async def test_message_on_durable_or_historical_conflicts_without_fallback(self, bridge_env, client):
        parent = paused_parent(bridge_env.store)
        spawned = await client.post('/api/subagents/spawn', json=spawn_body(parent))
        child_id = spawned.json()['child']['id']
        assert await wait_for_state(bridge_env.store, child_id, 'COMPLETED')
        calls_after_spawn = len(bridge_env.calls)

        durable_message = await client.post(f'/api/subagents/{child_id}/message',
                                            json={'message': 'follow up please'})
        assert durable_message.status_code == 409
        assert len(bridge_env.calls) == calls_after_spawn
        assert bridge_env.store.get(child_id)['state'] == 'COMPLETED'

        bridge_env.legacy.write_text(json.dumps(
            [{'id': 'legacy-cold', 'role': 'archivist', 'prompt': 'old',
              'model_id': 'test-model', 'status': 'completed',
              'created_at': '2026-11-11 08:00:00', 'logs': [], 'result': 'ok'}]),
            encoding='utf-8')
        historical_message = await client.post('/api/subagents/legacy-cold/message',
                                               json={'message': 'resume?'})
        assert historical_message.status_code == 409
        assert len(bridge_env.calls) == calls_after_spawn

        unknown = await client.post('/api/subagents/unknown-id/message',
                                    json={'message': 'hello'})
        assert unknown.status_code == 404
        assert len(bridge_env.calls) == calls_after_spawn


class TestAuthentication:
    async def test_spawn_requires_authentication(self, bridge_env):
        from backend.api.main import app
        async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app, client=('127.0.0.1', 50000)),
                base_url='http://localhost') as anonymous:
            parent = paused_parent(bridge_env.store)
            unauthenticated = await anonymous.post('/api/subagents/spawn',
                                                   json=spawn_body(parent))
            assert unauthenticated.status_code == 401
            wrong_token = await anonymous.post(
                '/api/session', headers={'authorization': 'Bearer wrong-token'})
            assert wrong_token.status_code == 401
            assert bridge_env.calls == []
            assert bridge_env.store.list() == [bridge_env.store.get(parent)]

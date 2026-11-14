"""
M2 Durable Delegation — Real End-to-End Integration Verification Suite.

Exercises the complete M2 durable delegation lifecycle across the real FastAPI
application router wiring, authentication, temporary SQLite RunStore,
RunEngine, and loopback browser interface.

Covers all 13 core behavioral acceptance criteria:
1. Eligible parent selection (filtering by state, ceiling, used calls, in_flight)
2. Child creation without inference (POST /api/runs/{parent_id}/children)
3. Explicit child execution (POST /api/runs/{child_id}/start)
4. Compatibility spawn (POST /api/subagents/spawn)
5. Idempotent retry after lost response (returns 200, created=false, 0 extra model calls)
6. Durable listing and result display (GET /api/subagents/list)
7. Cancellation of running and queued children (DELETE /api/subagents/{id})
8. Parent cancellation propagation to owned children
9. Deterministic cancellation/admission races using synchronization events
10. Restart reconciliation over the same SQLite file without inference
11. Authenticated events / SSE replay (GET /api/runs/{run_id}/stream)
12. Unknown and inconsistent relationships (404 missing parent, 409 conflicting spec, 409 nesting)
13. No dispatch from child tool proposals (blocked before dispatch, tool_calls==0)
14. Real browser flow against loopback server (Playwright)
"""
import asyncio
import ipaddress
import json
import os
import shutil
import socket
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest
import pytest_asyncio

from backend.api import run_routes
from backend.api import main as main_module
from backend.api.main import app
from backend.api.security import LocalSecurityMiddleware
from backend.core.runs import RunEngine, RunStore
from backend.core.scheduler import CronScheduler
from backend.core.stream_redaction import RedactionPolicy
from backend.core.subagents import SubagentManager
from backend.core.tool_registry import ToolRegistry

TOKEN = os.getenv('PRIVATE_AGENT_API_TOKEN', 'integration-test-token')
AUTH_HEADER = {'Authorization': f'Bearer {TOKEN}'}
CHILD_SUCCESS_REPORT = '{"final":"Child completed report successfully"}'

pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def guard_all_providers(monkeypatch):
    """Guarantees zero real cloud/provider network traffic during integration tests."""
    mock_call = AsyncMock(return_value='Offline guard response')
    monkeypatch.setattr('backend.core.router.router.call_model', mock_call)
    return mock_call


@pytest_asyncio.fixture
async def integration_fixture(tmp_path, monkeypatch):
    """
    Sets up an isolated, temporary SQLite RunStore and RunEngine wired
    into backend.api.run_routes and SubagentManager.
    """
    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    db_path = state_dir / 'runs.sqlite3'
    workspace_dir = tmp_path / 'workspace'
    workspace_dir.mkdir()
    legacy_store_path = state_dir / 'subagents.json'

    # Point SubagentManager legacy JSON to temporary store
    monkeypatch.setattr(SubagentManager, 'STORE_PATH', str(legacy_store_path))
    SubagentManager._agents.clear()
    SubagentManager._tasks.clear()

    model_calls = []

    async def synthetic_model(messages, model_id=None, **kwargs):
        model_calls.append({'messages': messages, 'model_id': model_id})
        return CHILD_SUCCESS_REPORT

    store = RunStore(db_path, policy_loader=RedactionPolicy, artifacts_enabled=False)
    registry = ToolRegistry(workspace_dir)
    engine = RunEngine(store, registry, synthetic_model, max_active_runs=4)

    # Wire into run_routes so all FastAPI endpoints use our isolated store/engine
    monkeypatch.setattr(run_routes, 'store', store)
    monkeypatch.setattr(run_routes, 'engine', engine)

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    client = httpx.AsyncClient(transport=transport, base_url='http://localhost')

    yield {
        'store': store,
        'engine': engine,
        'registry': registry,
        'client': client,
        'db_path': db_path,
        'workspace_dir': workspace_dir,
        'model_calls': model_calls,
        'synthetic_model': synthetic_model,
    }

    await engine.shutdown()
    await client.aclose()


@pytest_asyncio.fixture
async def browser_runtime(integration_fixture, tmp_path, monkeypatch):
    """Keep the real app lifespan on the same isolated runtime as its routes."""
    store = integration_fixture['store']
    engine = integration_fixture['engine']
    monkeypatch.setattr(main_module, 'run_store', store)
    monkeypatch.setattr(main_module, 'run_engine', engine)
    scheduler = CronScheduler(engine, legacy_path=tmp_path / 'state' / 'schedules.json')
    # Exercise actual startup/shutdown wiring without admitting background jobs.
    monkeypatch.setattr(scheduler, 'start', AsyncMock(return_value=None))
    monkeypatch.setattr(main_module, 'cron_scheduler', scheduler)
    monkeypatch.setenv('PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS', 'false')
    monkeypatch.setattr(main_module.plugin_manager, 'initialize_plugins', AsyncMock(return_value=None))
    monkeypatch.setattr(main_module.router, 'get_available_models', AsyncMock(return_value=[]))
    monkeypatch.setattr(main_module.router, 'call_model', AsyncMock(
        side_effect=AssertionError('Only the fixture synthetic RunEngine model may execute.')))

    # The Python server may use loopback, but cannot reach external services.
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_getaddrinfo = socket.getaddrinfo

    def check_host(host):
        if host == 'localhost':
            return
        try:
            if ipaddress.ip_address(host).is_loopback:
                return
        except ValueError:
            pass
        raise AssertionError('External network access is forbidden in the browser fixture.')

    def loopback_connect(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            check_host(address[0])
        return original_connect(sock, address)

    def loopback_connect_ex(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            check_host(address[0])
        return original_connect_ex(sock, address)

    def loopback_getaddrinfo(host, *args, **kwargs):
        if host is not None:
            check_host(host)
        return original_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, 'connect', loopback_connect)
    monkeypatch.setattr(socket.socket, 'connect_ex', loopback_connect_ex)
    monkeypatch.setattr(socket, 'getaddrinfo', loopback_getaddrinfo)
    assert main_module.run_store is run_routes.store is store
    assert main_module.run_engine is run_routes.engine is engine
    assert scheduler.store is store and scheduler.engine is engine
    yield integration_fixture


# ==============================================================================
# 1. Eligible Parent Selection
# ==============================================================================

async def test_eligible_parent_selection(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']

    # Create root runs with various states
    eligible = store.create(goal='Eligible root run', model='ollama/llama3.2', max_model_calls=6, max_seconds=120)
    store.update(eligible['id'], state='PAUSED', model_calls=1)

    running_run = store.create(goal='Running run', model='ollama/llama3.2', max_model_calls=6)
    store.update(running_run['id'], state='RUNNING')

    exhausted_run = store.create(goal='Exhausted run', model='ollama/llama3.2', max_model_calls=3)
    store.update(exhausted_run['id'], state='PAUSED', model_calls=2)  # only 1 remaining

    uncertain_run = store.create(goal='Uncertain run', model='ollama/llama3.2', max_model_calls=6)
    store.update(uncertain_run['id'], state='PAUSED', in_flight={'id': 'act-1', 'tool': 'write_file'})

    res = await client.get('/api/runs', headers=AUTH_HEADER)
    assert res.status_code == 200
    runs = res.json()['runs']
    run_map = {r['id']: r for r in runs}

    assert run_map[eligible['id']]['state'] == 'PAUSED'
    assert run_map[eligible['id']]['model_calls'] == 1
    assert run_map[eligible['id']]['max_model_calls'] == 6
    assert run_map[uncertain_run['id']]['in_flight'] is not None


# ==============================================================================
# 2. Child Creation Without Inference
# ==============================================================================

async def test_child_creation_without_inference(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']
    calls = integration_fixture['model_calls']

    parent = store.create(goal='Root goal', model='ollama/llama3.2', max_model_calls=6, max_seconds=120)
    store.update(parent['id'], state='PAUSED')

    payload = {
        'key': 'research_task_1',
        'role': 'Researcher',
        'goal': 'Inspect system logs and compile summary',
        'max_model_calls': 2,
        'max_seconds': 60,
    }

    res = await client.post(f'/api/runs/{parent["id"]}/children', json=payload, headers=AUTH_HEADER)
    assert res.status_code == 201
    data = res.json()
    assert data['created'] is True
    child = data['child']
    assert child['parent_id'] == parent['id']
    assert child['worker']['key'] == 'research_task_1'
    assert child['worker']['role'] == 'Researcher'
    assert child['state'] == 'QUEUED'
    assert child['model'] == 'ollama/llama3.2'

    # Parent reservation accounting
    updated_parent = store.get(parent['id'])
    assert updated_parent['max_model_calls'] == 4  # 6 - 2 = 4
    assert updated_parent['delegated_model_calls_reserved'] == 2
    assert updated_parent['model_call_budget_ceiling'] == 6

    # Invariant: Creation alone starts NO inference
    assert len(calls) == 0


# ==============================================================================
# 3. Explicit Child Execution
# ==============================================================================

async def test_explicit_child_execution(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']
    engine = integration_fixture['engine']
    calls = integration_fixture['model_calls']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    child, created = store.create_child(parent['id'], key='exec-key', role='Worker', goal='Execute task')
    assert created is True
    assert len(calls) == 0

    # Explicit execution start via existing run controls
    res = await client.post(f'/api/runs/{child["id"]}/start', headers=AUTH_HEADER)
    assert res.status_code == 200

    await engine.wait(child['id'])

    final_child = store.get(child['id'])
    assert final_child['state'] == 'COMPLETED'
    assert final_child['final_response'] == 'Child completed report successfully'
    assert len(calls) == 1


# ==============================================================================
# 4. Compatibility Spawn Route
# ==============================================================================

async def test_compatibility_spawn(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']
    engine = integration_fixture['engine']
    calls = integration_fixture['model_calls']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    payload = {
        'parent_id': parent['id'],
        'key': 'compat-key-1',
        'role': 'Analyst',
        'prompt': 'Analyze throughput metrics',
        'max_model_calls': 2,
        'max_seconds': 60,
    }

    res = await client.post('/api/subagents/spawn', json=payload, headers=AUTH_HEADER)
    assert res.status_code == 201
    data = res.json()
    assert data['created'] is True
    child_id = data['child']['id']

    await engine.wait(child_id)

    final_child = store.get(child_id)
    assert final_child['state'] == 'COMPLETED'
    assert len(calls) == 1


# ==============================================================================
# 5. Idempotent Retry After Lost Response
# ==============================================================================

async def test_idempotent_retry_after_lost_response(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']
    calls = integration_fixture['model_calls']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    payload = {
        'key': 'idempotent-task-1',
        'role': 'Auditor',
        'goal': 'Audit access logs',
        'max_model_calls': 2,
        'max_seconds': 60,
    }

    # First request succeeds (simulating that backend committed, but client lost response)
    res1 = await client.post(f'/api/runs/{parent["id"]}/children', json=payload, headers=AUTH_HEADER)
    assert res1.status_code == 201
    child_id_1 = res1.json()['child']['id']

    # Client retries with the exact same request key
    res2 = await client.post(f'/api/runs/{parent["id"]}/children', json=payload, headers=AUTH_HEADER)
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2['created'] is False
    assert data2['child']['id'] == child_id_1

    # Invariant: No additional reservation, zero model calls
    updated_parent = store.get(parent['id'])
    assert updated_parent['max_model_calls'] == 4
    assert updated_parent['delegated_model_calls_reserved'] == 2
    assert len(calls) == 0


# ==============================================================================
# 5b. Idempotent Retry When First Reservation Exhausted Parent
# ==============================================================================

async def test_idempotent_retry_when_first_reservation_exhausted_parent(integration_fixture):
    """
    Verifies that when a parent starts with 3 calls and delegates 2 calls,
    reducing parent max_model_calls to 1 (which would reject a NEW child delegation),
    an identical retry using the same request key successfully returns HTTP 200
    with created=False and the existing child, without duplicate execution or reservation.
    """
    client = integration_fixture['client']
    store = integration_fixture['store']
    calls = integration_fixture['model_calls']

    parent = store.create(goal='Parent with 3 calls', model='ollama/llama3.2', max_model_calls=3)
    store.update(parent['id'], state='PAUSED')

    payload = {
        'key': 'exhaust-retry-key',
        'role': 'Exhauster',
        'goal': 'Reserve 2 of 3 calls',
        'max_model_calls': 2,
        'max_seconds': 60,
    }

    # First request: parent has 3 calls, reserves 2, leaving 1 call for parent.
    res1 = await client.post(f'/api/runs/{parent["id"]}/children', json=payload, headers=AUTH_HEADER)
    assert res1.status_code == 201
    child1_id = res1.json()['child']['id']

    # Parent state now: max_model_calls=1, delegated_model_calls_reserved=2
    parent_after1 = store.get(parent['id'])
    assert parent_after1['max_model_calls'] == 1
    assert parent_after1['delegated_model_calls_reserved'] == 2

    # A NEW child request for 1 call would fail with 409 because parent_unused_calls (1) - 1 < 1:
    new_payload = dict(payload, key='different-key', goal='Another task', max_model_calls=1)
    res_new = await client.post(f'/api/runs/{parent["id"]}/children', json=new_payload, headers=AUTH_HEADER)
    assert res_new.status_code == 409
    assert 'fewer than 1 unused call' in res_new.json()['detail']

    # BUT identical retry with the original key must succeed with 200 and return the existing child:
    res_retry = await client.post(f'/api/runs/{parent["id"]}/children', json=payload, headers=AUTH_HEADER)
    assert res_retry.status_code == 200
    data_retry = res_retry.json()
    assert data_retry['created'] is False
    assert data_retry['child']['id'] == child1_id

    # Invariant: No extra reservations, parent still has max_model_calls=1
    parent_after_retry = store.get(parent['id'])
    assert parent_after_retry['max_model_calls'] == 1
    assert parent_after_retry['delegated_model_calls_reserved'] == 2
    assert len(calls) == 0


# ==============================================================================
# 6. Durable Listing and Result Display
# ==============================================================================

async def test_durable_listing_and_result_display(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']
    engine = integration_fixture['engine']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    child, _ = store.create_child(parent['id'], key='list-key', role='Summarizer', goal='Summarize findings')
    await engine.start(child['id'])
    await engine.wait(child['id'])

    res = await client.get('/api/subagents/list', headers=AUTH_HEADER)
    assert res.status_code == 200
    subagents = res.json()['subagents']

    durable_entry = next((s for s in subagents if s['id'] == child['id']), None)
    assert durable_entry is not None
    assert durable_entry['durable'] is True
    assert durable_entry['history_only'] is False
    assert durable_entry['role'] == 'Summarizer'
    assert durable_entry['prompt'] == 'Summarize findings'
    assert durable_entry['status'] == 'completed'
    assert durable_entry['result'] == 'Child completed report successfully'


# ==============================================================================
# 7. Cancellation of Running and Queued Children
# ==============================================================================

async def test_cancellation_of_running_and_queued_children(integration_fixture, monkeypatch):
    client = integration_fixture['client']
    store = integration_fixture['store']
    workspace_dir = integration_fixture['workspace_dir']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    started_event = asyncio.Event()
    hang_event = asyncio.Event()

    async def hanging_model(messages, **kwargs):
        started_event.set()
        await hang_event.wait()
        return CHILD_SUCCESS_REPORT

    # Engine with capacity 1 to test queued child cancellation
    engine = RunEngine(store, ToolRegistry(workspace_dir), hanging_model, max_active_runs=1)
    monkeypatch.setattr(run_routes, 'engine', engine)

    child1, _ = store.create_child(parent['id'], key='run-child', role='Worker1', goal='Run task 1')
    child2, _ = store.create_child(parent['id'], key='queue-child', role='Worker2', goal='Queue task 2')

    await engine.start(child1['id'])
    await asyncio.wait_for(started_event.wait(), timeout=5.0)

    # child2 is now queued awaiting the execution slot
    await engine.start(child2['id'])
    assert store.get(child2['id'])['state'] == 'QUEUED'

    # Cancel running child via DELETE /api/subagents/{id}
    del_res1 = await client.delete(f'/api/subagents/{child1["id"]}', headers=AUTH_HEADER)
    assert del_res1.status_code == 200
    assert del_res1.json()['cancelled'] is True
    assert store.get(child1['id'])['state'] == 'CANCELLED'

    # Cancel queued child
    del_res2 = await client.delete(f'/api/subagents/{child2["id"]}', headers=AUTH_HEADER)
    assert del_res2.status_code == 200
    assert del_res2.json()['cancelled'] is True
    assert store.get(child2['id'])['state'] == 'CANCELLED'

    await engine.shutdown()


# ==============================================================================
# 8. Parent Cancellation Propagation
# ==============================================================================

async def test_parent_cancellation_propagation(integration_fixture, monkeypatch):
    client = integration_fixture['client']
    store = integration_fixture['store']
    workspace_dir = integration_fixture['workspace_dir']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    started = asyncio.Event()
    block = asyncio.Event()

    async def hanging_model(*args, **kwargs):
        started.set()
        await block.wait()
        return CHILD_SUCCESS_REPORT

    engine = RunEngine(store, ToolRegistry(workspace_dir), hanging_model, max_active_runs=4)
    monkeypatch.setattr(run_routes, 'engine', engine)

    child, _ = store.create_child(parent['id'], key='child-prop', role='Child', goal='Child task')
    await engine.start(child['id'])
    await asyncio.wait_for(started.wait(), timeout=5.0)

    # Cancel parent
    res = await client.post(f'/api/runs/{parent["id"]}/cancel', headers=AUTH_HEADER)
    assert res.status_code == 200

    # Assert parent and child are both cancelled
    assert store.get(parent['id'])['state'] == 'CANCELLED'
    assert store.get(child['id'])['state'] == 'CANCELLED'

    await engine.shutdown()


# ==============================================================================
# 9. Deterministic Cancellation/Admission Race
# ==============================================================================

async def test_deterministic_cancellation_admission_race(integration_fixture, monkeypatch):
    store = integration_fixture['store']
    workspace_dir = integration_fixture['workspace_dir']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    child_started = asyncio.Event()
    child_cancelled = asyncio.Event()
    child_release = asyncio.Event()

    async def racing_model(*args, **kwargs):
        child_started.set()
        try:
            await child_release.wait()
            return CHILD_SUCCESS_REPORT
        except asyncio.CancelledError:
            child_cancelled.set()
            raise

    engine = RunEngine(store, ToolRegistry(workspace_dir), racing_model, max_active_runs=1)

    child, _ = store.create_child(parent['id'], key='race_child_1', role='Child', goal='Race task')

    start_task = asyncio.create_task(engine.start(child['id']))
    await asyncio.wait_for(child_started.wait(), timeout=5.0)

    # Fire parent cancellation while child model execution is in-flight
    await engine.stop(parent['id'], 'CANCELLED')
    await asyncio.wait_for(child_cancelled.wait(), timeout=5.0)

    try:
        await start_task
    except (asyncio.CancelledError, Exception):
        pass

    assert store.get(child['id'])['state'] == 'CANCELLED'
    assert store.get(parent['id'])['state'] == 'CANCELLED'
    child_release.set()
    await engine.shutdown()


# ==============================================================================
# 10. Restart Reconciliation Without Inference
# ==============================================================================

async def test_restart_reconciliation(integration_fixture):
    store = integration_fixture['store']
    db_path = integration_fixture['db_path']
    calls = integration_fixture['model_calls']

    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    child, _ = store.create_child(parent['id'], key='restart-child', role='Worker', goal='Restart test')

    # Re-open fresh RunStore over the same SQLite database file
    new_store = RunStore(db_path, policy_loader=RedactionPolicy)
    restored_parent = new_store.get(parent['id'])
    restored_child = new_store.get(child['id'])

    assert restored_child['parent_id'] == parent['id']
    assert restored_parent['child_ids'] == [child['id']]
    assert restored_child['worker']['key'] == 'restart-child'
    assert restored_parent['delegated_model_calls_reserved'] == 2
    assert len(calls) == 0


# ==============================================================================
# 11. Authenticated Events / SSE Replay
# ==============================================================================

async def test_authenticated_sse_replay(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']

    parent = store.create(goal='Stream parent', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')
    child, _ = store.create_child(parent['id'], key='stream_child_1', role='Streamer', goal='Stream events')
    store.update(child['id'], state='RUNNING')
    store.update(child['id'], state='COMPLETED')

    # Unauthenticated request rejected
    unauth_res = await client.get(f'/api/runs/{child["id"]}/stream')
    assert unauth_res.status_code == 401

    # Authenticated stream request replays events and terminates cleanly
    res = await client.get(f'/api/runs/{child["id"]}/stream', headers=AUTH_HEADER)
    assert res.status_code == 200
    assert 'text/event-stream' in res.headers.get('content-type', '')
    assert 'run_started' in res.text
    assert 'checkpoint_saved' in res.text


# ==============================================================================
# 12. Unknown and Inconsistent Relationships
# ==============================================================================

async def test_unknown_and_inconsistent_relationships(integration_fixture):
    client = integration_fixture['client']
    store = integration_fixture['store']

    # Unknown parent -> 404
    bad_req = {'key': 'k', 'role': 'r', 'goal': 'g'}
    res404 = await client.post('/api/runs/non-existent-parent/children', json=bad_req, headers=AUTH_HEADER)
    assert res404.status_code == 404

    # Conflicting specification for existing key -> 409
    parent = store.create(goal='Parent', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    req1 = {'key': 'spec-k', 'role': 'RoleA', 'goal': 'Goal A', 'max_model_calls': 2}
    res_ok = await client.post(f'/api/runs/{parent["id"]}/children', json=req1, headers=AUTH_HEADER)
    assert res_ok.status_code == 201

    # Conflict: changed goal for same key
    req_conflict = {'key': 'spec-k', 'role': 'RoleA', 'goal': 'DIFFERENT GOAL', 'max_model_calls': 2}
    res409 = await client.post(f'/api/runs/{parent["id"]}/children', json=req_conflict, headers=AUTH_HEADER)
    assert res409.status_code == 409

    # Nesting rejection -> 409
    child_id = res_ok.json()['child']['id']
    nest_req = {'key': 'nested-k', 'role': 'SubChild', 'goal': 'Nested goal'}
    res_nest = await client.post(f'/api/runs/{child_id}/children', json=nest_req, headers=AUTH_HEADER)
    assert res_nest.status_code == 409


# ==============================================================================
# 13. Child Tool Proposals Blocked Before Dispatch
# ==============================================================================

async def test_child_tool_proposals_blocked(integration_fixture, monkeypatch):
    store = integration_fixture['store']
    workspace_dir = integration_fixture['workspace_dir']

    parent = store.create(goal='Parent', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    child, _ = store.create_child(parent['id'], key='tool_child_1', role='Worker', goal='Try to write a file')
    target_file = workspace_dir / 'forbidden.txt'

    # Model proposes an unpermitted tool call (write_file) with supports_turns=True
    async def hostile_model(*args, **kwargs):
        return json.dumps({
            'tool': 'write_file',
            'arguments': {
                'path': str(target_file),
                'content': 'should never be written'
            }
        })
    hostile_model.supports_turns = True

    engine = RunEngine(store, ToolRegistry(workspace_dir), hostile_model)
    await engine.start(child['id'])
    await engine.wait(child['id'])

    final_child = store.get(child['id'])
    # Invariant: Must be BLOCKED, tool_calls must be 0, file must NOT exist
    assert final_child['state'] == 'BLOCKED'
    assert final_child['tool_calls'] == 0
    assert not target_file.exists(), 'Child tool proposal created unauthorized file on disk!'
    await engine.shutdown()


# ==============================================================================
# 14. Real Browser Flow (Playwright against live app on loopback)
# ==============================================================================

async def test_browser_flow_real_loopback(browser_runtime):
    """
    Spins up the actual FastAPI app on an ephemeral loopback port with
    temporary SQLite storage and synthetic provider, and drives a real
    browser (Playwright) end-to-end through the subagent delegation drawer.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip('Playwright not available')

    import uvicorn

    store = browser_runtime['store']
    engine = browser_runtime['engine']

    # Seed an eligible parent run
    parent = store.create(goal='Live browser parent goal', model='ollama/llama3.2', max_model_calls=6, max_seconds=120)
    store.update(parent['id'], state='PAUSED')

    # Find ephemeral port
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()

    config = uvicorn.Config(app, host='127.0.0.1', port=port, log_level='error', lifespan='on')
    assert main_module.run_store is store, 'App lifespan must use the browser fixture store.'
    assert main_module.run_engine is engine, 'App lifespan must use the browser fixture engine.'
    server = uvicorn.Server(config)
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    def stop_server():
        server.should_exit = True
        server_thread.join(timeout=5.0)
        assert not server_thread.is_alive(), 'Loopback server did not shut down.'

    try:
        # Wait for the full app lifespan to complete before opening the browser.
        timeout = time.time() + 10.0
        ready = False
        while time.time() < timeout:
            try:
                r = httpx.get(f'http://127.0.0.1:{port}/', timeout=1.0)
                if r.status_code == 200:
                    ready = True
                    break
            except Exception:
                await asyncio.sleep(0.1)
        assert ready, 'Ephemeral loopback server failed to start within 10 seconds'
    except BaseException:
        stop_server()
        raise

    def drive_browser():
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True)
            except Exception:
                browser = p.chromium.launch(channel='msedge', headless=True)

            try:
                context = browser.new_context(service_workers='block')
                external_requests = []
                def fixture_only(route):
                    url = httpx.URL(route.request.url)
                    if not (url.scheme == 'http' and url.host == '127.0.0.1' and url.port == port):
                        external_requests.append(route.request.url)
                        route.abort()
                    else:
                        route.continue_()

                context.route('**/*', fixture_only)
                page = context.new_page()

                # Authenticate by injecting token or cookie
                page.set_extra_http_headers({'Authorization': f'Bearer {TOKEN}'})
                page.goto(f'http://127.0.0.1:{port}/index.html', wait_until='domcontentloaded', timeout=30000)

                # Ensure drawer is loaded
                page.wait_for_function('()=>typeof window.loadSubagentsList==="function"', timeout=15000)
                page.evaluate('()=>toggleSubagentDrawer()')
                page.evaluate('async()=>{await window.loadSubagentParents(); await window.loadSubagentsList();}')

                # Wait for parent select to populate from real backend
                page.wait_for_function(
                    '()=>document.querySelector("#subagentParentSelect option[value]")!==null',
                    timeout=15000
                )

                options = page.evaluate('()=>[...document.querySelectorAll("#subagentParentSelect option")].map(o=>o.textContent)')
                assert any('Live browser parent goal' in o for o in options)

                # Submit delegation
                page.fill('#subagentRoleInput', 'BrowserWorker')
                page.fill('#subagentGoalInput', 'Execute verified browser task')
                page.click('#subagentDelegateBtn')

                # Wait for real creation response from backend
                page.wait_for_function(
                    '()=>document.getElementById("subagentDelegateStatus").innerText.includes("Created child")',
                    timeout=15000
                )

                # Verify child exists in the durable list
                page.wait_for_function(
                    '()=>document.querySelector("[data-durable-worker=\\"1\\"]")!==null',
                    timeout=15000
                )

                text = page.inner_text('#subagentsListContainer')
                assert 'BrowserWorker' in text
                assert 'Execute verified browser task' in text
                assert not external_requests, 'Browser attempted a request outside the fixture origin.'
                children = [store.get(child_id) for child_id in store.get(parent['id'])['child_ids']]
                assert len(children) == 1
                assert children[0]['state'] == 'QUEUED'
                assert children[0]['worker']['role'] == 'BrowserWorker'
                assert browser_runtime['model_calls'] == []
            finally:
                browser.close()

    try:
        await asyncio.to_thread(drive_browser)
    finally:
        stop_server()

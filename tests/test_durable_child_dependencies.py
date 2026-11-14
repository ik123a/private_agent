import asyncio
import json
import pytest
import tempfile
from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api import run_routes
from backend.api.security import LocalSecurityMiddleware
from backend.core.runs import RunStore, RunEngine
from backend.core.stream_redaction import RedactionPolicy
from backend.core.tool_registry import ToolRegistry


class SyntheticModel:
    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls = []
        self.concurrent_active = 0
        self.max_concurrent_seen = 0

    async def __call__(self, context, model_id=None, system_instruction=None,
                       routing_policy=None, fallback_models=None, before_attempt=None, **kwargs):
        self.concurrent_active += 1
        if self.concurrent_active > self.max_concurrent_seen:
            self.max_concurrent_seen = self.concurrent_active
        self.calls.append({
            'context': context,
            'model_id': model_id,
            'kwargs': kwargs,
        })
        if before_attempt:
            await before_attempt(model_id or 'default')
        # Allow async switch so concurrency can be observed
        await asyncio.sleep(0.02)
        self.concurrent_active -= 1
        if self.responses:
            resp = self.responses.pop(0)
            if isinstance(resp, Exception):
                raise resp
            return resp
        return json.dumps({'final': 'Worker completed successfully.'})


@pytest.fixture
def temp_env():
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / 'test_deps.sqlite3'
        store = RunStore(str(db_path), policy_loader=RedactionPolicy)
        yield {'td': td, 'db_path': str(db_path), 'store': store}


@pytest.mark.asyncio
async def test_dependency_validation_and_invalid_references(temp_env):
    store = temp_env['store']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    # 1. First worker has no dependencies
    w1, created1 = store.create_child(
        parent['id'], key='worker_1', role='Researcher', goal='Research task',
        max_model_calls=1, max_seconds=30
    )
    assert created1 is True
    assert w1['dependencies'] == []

    # 2. Second worker depends on worker_1 by key
    w2, created2 = store.create_child(
        parent['id'], key='worker_2', role='Analyzer', goal='Analyze task',
        max_model_calls=1, max_seconds=30, dependencies=['worker_1']
    )
    assert created2 is True
    assert w2['dependencies'] == [w1['id']]

    # 3. Third worker depends on worker_2 by child_id
    w3, created3 = store.create_child(
        parent['id'], key='worker_3', role='Writer', goal='Write task',
        max_model_calls=1, max_seconds=30, dependencies=[w2['id']]
    )
    assert created3 is True
    assert w3['dependencies'] == [w2['id']]

    # Invalid: Self-dependency by key
    with pytest.raises(ValueError, match="Self-dependency"):
        store.create_child(
            parent['id'], key='worker_self', role='Worker', goal='Task',
            max_model_calls=1, max_seconds=30, dependencies=['worker_self']
        )

    # Invalid: Reference to parent
    with pytest.raises(ValueError, match="Parent"):
        store.create_child(
            parent['id'], key='worker_parent', role='Worker', goal='Task',
            max_model_calls=1, max_seconds=30, dependencies=[parent['id']]
        )

    # Invalid: Reference to non-existent sibling UUID
    with pytest.raises(ValueError, match="Invalid dependency"):
        store.create_child(
            parent['id'], key='worker_bad_uuid', role='Worker', goal='Task',
            max_model_calls=1, max_seconds=30, dependencies=['11111111-2222-3333-4444-555555555555']
        )


@pytest.mark.asyncio
async def test_cycle_detection(temp_env):
    store = temp_env['store']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=10)
    store.update(parent['id'], state='PAUSED')

    # Sibling A depends on sibling B (forward reference by key)
    store.create_child(
        parent['id'], key='step_a', role='Worker A', goal='Task A',
        max_model_calls=1, max_seconds=30, dependencies=['step_b']
    )

    # Sibling B depends on sibling A -> direct cycle!
    with pytest.raises(ValueError, match="Cyclic dependency"):
        store.create_child(
            parent['id'], key='step_b', role='Worker B', goal='Task B',
            max_model_calls=1, max_seconds=30, dependencies=['step_a']
        )

    # Now create sibling B with no dependencies
    store.create_child(
        parent['id'], key='step_b', role='Worker B', goal='Task B',
        max_model_calls=1, max_seconds=30, dependencies=[]
    )

    # Sibling C depends on A. (A depends on B, B depends on nothing: valid DAG B -> A -> C)
    store.create_child(
        parent['id'], key='step_c', role='Worker C', goal='Task C',
        max_model_calls=1, max_seconds=30, dependencies=['step_a']
    )

    # Sibling D depends on C (valid: B -> A -> C -> D)
    store.create_child(
        parent['id'], key='step_d', role='Worker D', goal='Task D',
        max_model_calls=1, max_seconds=30, dependencies=['step_c']
    )


@pytest.mark.asyncio
async def test_idempotent_retry_and_conflict_rejection(temp_env):
    store = temp_env['store']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    w1, _ = store.create_child(
        parent['id'], key='worker_1', role='Researcher', goal='Research task',
        max_model_calls=1, max_seconds=30
    )

    # Create worker_2 with dependency worker_1
    w2, created = store.create_child(
        parent['id'], key='worker_2', role='Analyzer', goal='Analyze task',
        max_model_calls=1, max_seconds=30, dependencies=['worker_1']
    )
    assert created is True

    # Identical retry returns existing without mutation
    retry_w2, created_retry = store.create_child(
        parent['id'], key='worker_2', role='Analyzer', goal='Analyze task',
        max_model_calls=1, max_seconds=30, dependencies=['worker_1']
    )
    assert created_retry is False
    assert retry_w2['id'] == w2['id']

    # Retry with conflicting dependencies raises ValueError
    with pytest.raises(ValueError, match="Conflicting child specification"):
        store.create_child(
            parent['id'], key='worker_2', role='Analyzer', goal='Analyze task',
            max_model_calls=1, max_seconds=30, dependencies=[]
        )


@pytest.mark.asyncio
async def test_dependency_ordering_and_context_injection(temp_env):
    store = temp_env['store']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    # Worker 1 returns a report
    w1, _ = store.create_child(
        parent['id'], key='worker_1', role='Step1', goal='Produce step 1 report',
        max_model_calls=1, max_seconds=30
    )
    # Worker 2 depends on worker 1
    w2, _ = store.create_child(
        parent['id'], key='worker_2', role='Step2', goal='Produce step 2 report',
        max_model_calls=1, max_seconds=30, dependencies=['worker_1']
    )

    step1_report = json.dumps({'findings': 'step 1 complete'})
    step2_report = json.dumps({'summary': 'step 2 complete'})

    model = SyntheticModel([
        json.dumps({'final': step1_report}),
        json.dumps({'final': step2_report}),
    ])
    engine = RunEngine(store, ToolRegistry(temp_env['td']), model)

    # Start both workers concurrently
    await engine.start(w1['id'])
    await engine.start(w2['id'])

    await engine.wait(w1['id'])
    await engine.wait(w2['id'])

    snap1 = store.get(w1['id'])
    snap2 = store.get(w2['id'])

    assert snap1['state'] == 'COMPLETED'
    assert snap2['state'] == 'COMPLETED'
    assert len(model.calls) == 2

    # Verify that worker 2 received worker 1's report in its context
    w2_context = json.loads(model.calls[1]['context'])
    assert 'dependency_results' in w2_context
    assert any(d['key'] == 'worker_1' and step1_report in d['result'] for d in w2_context['dependency_results'])


@pytest.mark.asyncio
async def test_bounded_parallel_execution(temp_env):
    store = temp_env['store']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=8)
    store.update(parent['id'], state='PAUSED')

    # Create two independent workers
    w1, _ = store.create_child(parent['id'], key='indep_1', role='R1', goal='G1', max_model_calls=1, max_seconds=30)
    w2, _ = store.create_child(parent['id'], key='indep_2', role='R2', goal='G2', max_model_calls=1, max_seconds=30)

    model = SyntheticModel([
        json.dumps({'final': 'Result 1'}),
        json.dumps({'final': 'Result 2'}),
    ])
    engine = RunEngine(store, ToolRegistry(temp_env['td']), model, max_active_runs=2)

    await engine.start(w1['id'])
    await engine.start(w2['id'])

    await engine.wait(w1['id'])
    await engine.wait(w2['id'])

    assert store.get(w1['id'])['state'] == 'COMPLETED'
    assert store.get(w2['id'])['state'] == 'COMPLETED'
    # Verified parallel concurrency through the single RunEngine
    assert model.max_concurrent_seen == 2


@pytest.mark.asyncio
async def test_failure_propagation_without_blind_retry(temp_env):
    store = temp_env['store']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    # Worker 1 requires fields that will be missing -> will transition to BLOCKED
    w1, _ = store.create_child(
        parent['id'], key='w1_failing', role='Worker1', goal='G1',
        max_model_calls=1, max_seconds=30, required_fields=['must_have_field']
    )
    # Worker 2 depends on Worker 1
    w2, _ = store.create_child(
        parent['id'], key='w2_dependent', role='Worker2', goal='G2',
        max_model_calls=1, max_seconds=30, dependencies=['w1_failing']
    )

    model = SyntheticModel([
        # Worker 1 returns report missing 'must_have_field'
        json.dumps({'final': json.dumps({'other': 'value'})}),
    ])
    engine = RunEngine(store, ToolRegistry(temp_env['td']), model)

    await engine.start(w1['id'])
    await engine.start(w2['id'])

    await engine.wait(w1['id'])
    await engine.wait(w2['id'])

    snap1 = store.get(w1['id'])
    snap2 = store.get(w2['id'])

    # Worker 1 blocked because required field missing
    assert snap1['state'] == 'BLOCKED'
    assert snap1['failure']['code'] == 'required_fields_missing'

    # Worker 2 failure propagation: blocked because dependency failed; NO model call attempted
    assert snap2['state'] == 'BLOCKED'
    assert snap2['failure']['category'] == 'execution'
    assert snap2['failure']['code'] == 'dependency_failed'
    assert 'w1_failing' in snap2['blocker'] or w1['id'] in snap2['blocker']
    # Model was only called once (for worker 1), NEVER for worker 2
    assert len(model.calls) == 1


@pytest.mark.asyncio
async def test_result_collection_and_conflict_detection(temp_env):
    store = temp_env['store']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=10)
    store.update(parent['id'], state='PAUSED')

    # Worker 1: owns 'docs/report.md', required_fields=['summary']
    w1, _ = store.create_child(
        parent['id'], key='collector_1', role='DocWorker', goal='Write report',
        max_model_calls=1, max_seconds=30, owned_paths=['docs/report.md'], required_fields=['summary']
    )
    # Worker 2: owns 'docs/specs.md', required_fields=['summary']
    w2, _ = store.create_child(
        parent['id'], key='collector_2', role='SpecWorker', goal='Write specs',
        max_model_calls=1, max_seconds=30, owned_paths=['docs/specs.md'], required_fields=['summary']
    )

    model = SyntheticModel([
        json.dumps({'final': json.dumps({'summary': 'Report A', 'version': '1.0.0'})}),
        # Worker 2 reports conflicting value for 'version' and proposes modifying 'docs/report.md'
        json.dumps({'final': json.dumps({'summary': 'Specs B', 'version': '2.0.0', 'proposed_files': ['docs/report.md']})}),
    ])
    engine = RunEngine(store, ToolRegistry(temp_env['td']), model)

    await engine.start(w1['id'])
    await engine.start(w2['id'])
    await engine.wait(w1['id'])
    await engine.wait(w2['id'])

    results = store.get_child_results(parent['id'])

    assert results['total_count'] == 2
    assert results['completed_count'] == 2
    assert results['failed_count'] == 0
    assert 'collector_1' in results['reports']
    assert 'collector_2' in results['reports']

    # Conflicts detected without silent overwrite:
    assert results['has_conflicts'] is True
    assert len(results['conflicts']) >= 2

    conflict_types = {c['type'] for c in results['conflicts']}
    assert 'field_conflict' in conflict_types  # version 1.0.0 vs 2.0.0
    assert 'proposed_file_conflict' in conflict_types  # docs/report.md owned by collector_1


@pytest.mark.asyncio
async def test_conflict_detection_order_independence(temp_env):
    store = temp_env['store']

    # --- Case 1: Creation order A -> B ---
    # Worker A created first and proposes modifying docs/b.md
    # Worker B created second and owns docs/b.md
    p1 = store.create(goal='Parent 1', model='ollama/llama3.2', max_model_calls=6)
    store.update(p1['id'], state='PAUSED')

    w_a1, _ = store.create_child(p1['id'], key='worker_a', role='Proposer', goal='Propose changes', max_model_calls=1, max_seconds=30)
    w_b1, _ = store.create_child(p1['id'], key='worker_b', role='Owner', goal='Owns file', max_model_calls=1, max_seconds=30, owned_paths=['docs/b.md'])

    model1 = SyntheticModel([
        json.dumps({'final': json.dumps({'summary': 'Worker A proposal', 'proposed_files': ['docs/b.md']})}),
        json.dumps({'final': json.dumps({'summary': 'Worker B report'})}),
    ])
    engine1 = RunEngine(store, ToolRegistry(temp_env['td']), model1)
    await engine1.start(w_a1['id'])
    await engine1.start(w_b1['id'])
    await engine1.wait(w_a1['id'])
    await engine1.wait(w_b1['id'])

    results1 = store.get_child_results(p1['id'])
    assert results1['has_conflicts'] is True
    assert any(c['type'] == 'proposed_file_conflict' and c['path'] == 'docs/b.md' for c in results1['conflicts'])

    # --- Case 2: Creation order B -> A ---
    # Worker B created first and owns docs/b.md
    # Worker A created second and proposes modifying docs/b.md
    p2 = store.create(goal='Parent 2', model='ollama/llama3.2', max_model_calls=6)
    store.update(p2['id'], state='PAUSED')

    w_b2, _ = store.create_child(p2['id'], key='worker_b', role='Owner', goal='Owns file', max_model_calls=1, max_seconds=30, owned_paths=['docs/b.md'])
    w_a2, _ = store.create_child(p2['id'], key='worker_a', role='Proposer', goal='Propose changes', max_model_calls=1, max_seconds=30)

    model2 = SyntheticModel([
        json.dumps({'final': json.dumps({'summary': 'Worker B report'})}),
        json.dumps({'final': json.dumps({'summary': 'Worker A proposal', 'proposed_files': ['docs/b.md']})}),
    ])
    engine2 = RunEngine(store, ToolRegistry(temp_env['td']), model2)
    await engine2.start(w_b2['id'])
    await engine2.start(w_a2['id'])
    await engine2.wait(w_b2['id'])
    await engine2.wait(w_a2['id'])

    results2 = store.get_child_results(p2['id'])
    assert results2['has_conflicts'] is True
    assert any(c['type'] == 'proposed_file_conflict' and c['path'] == 'docs/b.md' for c in results2['conflicts'])


@pytest.mark.asyncio
async def test_restart_preserves_dependencies_and_results(temp_env):
    store = temp_env['store']
    db_path = temp_env['db_path']
    parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
    store.update(parent['id'], state='PAUSED')

    w1, _ = store.create_child(parent['id'], key='step1', role='R1', goal='G1', max_model_calls=1, max_seconds=30)
    w2, _ = store.create_child(parent['id'], key='step2', role='R2', goal='G2', max_model_calls=1, max_seconds=30, dependencies=['step1'])

    model = SyntheticModel([json.dumps({'final': json.dumps({'status': 'ok', 'data': 42})})])
    engine = RunEngine(store, ToolRegistry(temp_env['td']), model)
    await engine.start(w1['id'])
    await engine.wait(w1['id'])

    # Restart: re-open fresh store
    new_store = RunStore(db_path, policy_loader=RedactionPolicy)
    restored_w1 = new_store.get(w1['id'])
    restored_w2 = new_store.get(w2['id'])

    assert restored_w1['state'] == 'COMPLETED'
    assert restored_w2['dependencies'] == [w1['id']]
    assert restored_w2['state'] == 'QUEUED'

    results = new_store.get_child_results(parent['id'])
    assert results['completed_count'] == 1
    assert results['reports']['step1'] == {'status': 'ok', 'data': 42}


def test_api_child_dependencies_and_results():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        store = RunStore(str(root / 'runs.sqlite3'), policy_loader=RedactionPolicy)
        model = SyntheticModel()
        engine = RunEngine(store, ToolRegistry(td), model)
        app = FastAPI()
        app.include_router(run_routes.run_router)
        app.add_middleware(LocalSecurityMiddleware, token='test-token')

        orig_store = run_routes.store
        orig_engine = run_routes.engine
        run_routes.store = store
        run_routes.engine = engine
        try:
            client = TestClient(app, base_url='http://localhost', client=('127.0.0.1', 50000))
            auth = client.post('/api/session', headers={'authorization': 'Bearer test-token'})
            assert auth.status_code == 200

            parent = store.create(goal='Parent task', model='ollama/llama3.2', max_model_calls=6)
            store.update(parent['id'], state='PAUSED')

            # Step 1
            res1 = client.post(f'/api/runs/{parent["id"]}/children', json={
                'key': 'step1', 'role': 'R1', 'goal': 'G1', 'max_model_calls': 1, 'max_seconds': 30
            })
            assert res1.status_code == 201

            # Step 2 depends on step1
            res2 = client.post(f'/api/runs/{parent["id"]}/children', json={
                'key': 'step2', 'role': 'R2', 'goal': 'G2', 'max_model_calls': 1, 'max_seconds': 30,
                'dependencies': ['step1']
            })
            assert res2.status_code == 201
            data2 = res2.json()
            assert data2['child']['dependencies'] == [res1.json()['child']['id']]

            # Direct cycle step3 depends on step4, step4 depends on step3
            res3 = client.post(f'/api/runs/{parent["id"]}/children', json={
                'key': 'step3', 'role': 'R3', 'goal': 'G3', 'max_model_calls': 1, 'max_seconds': 30,
                'dependencies': ['step4']
            })
            assert res3.status_code == 201

            res4 = client.post(f'/api/runs/{parent["id"]}/children', json={
                'key': 'step4', 'role': 'R4', 'goal': 'G4', 'max_model_calls': 1, 'max_seconds': 30,
                'dependencies': ['step3']
            })
            assert res4.status_code == 409
            assert 'Cyclic dependency' in res4.json()['detail']

            # GET children
            res_list = client.get(f'/api/runs/{parent["id"]}/children')
            assert res_list.status_code == 200
            list_data = res_list.json()
            assert list_data['total_count'] == 3
            assert len(list_data['children']) == 3
        finally:
            run_routes.store = orig_store
            run_routes.engine = orig_engine


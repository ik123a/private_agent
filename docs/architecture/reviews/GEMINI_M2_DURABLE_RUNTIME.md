# Gemini M2 Durable Runtime & API Review — Shared Integration & Race Verification

Date: 2026-11-12  
Worker: Gemini (Private Agent M2 Durable Delegation Runtime & API Slice)  
Workspace: `D:\Projects\private_agent` (NTFS Junction verified from `C:\Users\SKV\Desktop\private_agent`)  
Scope Ownership:
- `backend/core/runs.py`
- `backend/api/run_routes.py`
- `tests/test_durable_children_boundaries.py`
- `tests/test_durable_child_creation_api.py`
- `tests/test_durable_child_cancellation_races.py`
- `docs/architecture/reviews/GEMINI_M2_DURABLE_RUNTIME.md`

Read-Only Protected Files:
- `tests/test_durable_children.py`

---

## 1. Executive Summary

This round completed the runtime and HTTP API implementation of the frozen M2 durable delegation contract across `backend/core/runs.py` and `backend/api/run_routes.py`.

Key achievements:
1. **Authenticated Child Creation Endpoint (`POST /api/runs/{parent_id}/children`)**:
   - Strict bounded request schema with `extra='forbid'`, rejecting any unauthorized escalation, model override, routing policy, or extra fields.
   - Strict integer validation on budgets (`max_model_calls`, `max_seconds`) rejecting boolean, string, or float coercions.
   - Non-empty sequence validation on `owned_paths` and `required_fields`.
   - Returns HTTP 201 for freshly created children with durable public snapshot and `{"created": true}`.
   - Returns HTTP 200 for identical retries with zero new reservations and `{"created": false}`.
   - Returns HTTP 404 for unknown parents.
   - Returns HTTP 409 for conflicting specifications, non-PAUSED or in-flight parents, nested delegation, or sibling path overlap.
   - Returns HTTP 400 for validation failures.
   - Creation alone never initiates model inference or execution.

2. **Existing Run Controls Integration**:
   - `POST /api/runs/{run_id}/resume` and `POST /api/runs/{run_id}/start` operate on child runs through the existing `RunEngine`.
   - `POST /api/runs/{run_id}/pause` and `POST /api/runs/{run_id}/cancel` operate on child runs cleanly.
   - Parent cancellation cascades via `RunEngine._stop` to reconcile running and queued child tasks to `CANCELLED`.
   - Cancelled children are permanently terminal and cannot be restarted or resumed (HTTP 409).

3. **Deterministic Race & Queue Verification**:
   - Implemented `tests/test_durable_child_cancellation_races.py` using `asyncio.Event` and execution slot admission (`max_active_runs=1`).
   - Verified that parent cancellation racing with an in-flight child model call cleanly cancels the child task and reconciles state to `CANCELLED`.
   - Verified that parent cancellation racing with a queued child awaiting execution slots reconciles the queued child to `CANCELLED` with exactly 0 model calls.
   - Verified authenticated SSE event streaming (`GET /api/runs/{run_id}/stream`) replays durable events and terminates cleanly on terminal run state.
   - Verified server restart with uncertain in-flight child blocks resumption (HTTP 409).

4. **Testing Evidence**:
   - 74 tests across 8 suites executed and passed (**74 passed, 0 failed in 27.73s**).
   - `test_durable_child_creation_api.py`: 14 passed
   - `test_durable_child_cancellation_races.py`: 6 passed
   - `test_durable_children_boundaries.py`: 6 passed
   - `test_durable_children.py`: 18 passed (frozen contract)
   - Existing run suites (`test_runs.py`, `test_run_capacity.py`, `test_approval_expiry.py`, `test_run_lifecycle.py`): 30 passed

Full M2 completion is **not claimed**; compatibility routing (`/api/subagents/spawn`, `list`, `delete`) and coordinator verification remain.

---

## 2. API Contract & Implementation Details

### 2.1. Request Schema & Route Implementation (`backend/api/run_routes.py`)

```python
class CreateChildRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    key: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=200)
    goal: str = Field(min_length=1, max_length=20000)
    max_model_calls: int = Field(default=2, ge=1, le=100)
    max_seconds: int = Field(default=60, ge=1, le=3600)
    owned_paths: list[str] = Field(default_factory=list, max_length=100)
    required_fields: list[str] = Field(default_factory=list, max_length=100)

    @field_validator('max_model_calls', 'max_seconds', mode='before')
    @classmethod
    def reject_bool_budget(cls, v):
        if type(v) is not int:
            raise ValueError('Budgets must be strict integers, not booleans, strings, or floats.')
        return v
...
```

Route handler:
- `POST /api/runs/{parent_id}/children`:
  - Validates request body with `bounded_json` and `CreateChildRequest`.
  - Rejects extra fields (e.g. `allowed_tools`, `model`, `routing_policy`, `fallback_models`) with HTTP 400.
  - Invokes `store.create_child(...)`.
  - Catches `KeyError` -> raises `HTTPException(404)`.
  - Catches `ValueError` -> raises `HTTPException(409)`.
  - Maps `created=True` to HTTP 201 (`response.status_code = status.HTTP_201_CREATED`), `created=False` to HTTP 200.
  - Response body: `{"child": store.public_snapshot(child['id']), "created": created}`.

Operation controls:
- Extended `@run_router.post('/{run_id}/{operation}')` to accept `'start'` alongside `'resume'`.

---

## 3. Boundary & Race Defect Verifications

### 3.1. Engine Wait on Cancelled Tasks
- **Observation**: During race testing, awaiting `engine.wait(child['id'])` when a child task was already cancelled raised unhandled `asyncio.CancelledError`.
- **Resolution**: Updated `RunEngine.wait(run_id)` in `backend/core/runs.py` to catch `asyncio.CancelledError` and return cleanly, as waiting on a finished/cancelled task indicates completion.

### 3.2. Asynchronous Event-Loop Deadlock Prevention in Testing
- **Observation**: Standard synchronous `TestClient` runs requests in a separate thread/event loop via anyio, causing deadlocks when coordinating with `asyncio.Event` instances created in the test's event loop.
- **Resolution**: Implemented tests in `test_durable_child_cancellation_races.py` using `httpx.AsyncClient` backed by `httpx.ASGITransport(app=self.app, raise_app_exceptions=False)` with bearer authorization headers, running purely inside the test event loop.

---

## 4. Test Execution Evidence

```powershell
C:\Users\SKV\.conda\envs\py310\python.exe -m pytest tests/test_durable_child_creation_api.py tests/test_durable_child_cancellation_races.py tests/test_durable_children_boundaries.py tests/test_durable_children.py tests/test_runs.py tests/test_run_capacity.py tests/test_approval_expiry.py tests/test_run_lifecycle.py -v
```

**Result: 74 passed, 0 failed in 27.73s**

Detailed Breakdown:
- `tests/test_durable_child_creation_api.py`:
  - `test_blank_strings_and_invalid_lists_rejected`: PASSED
  - `test_conflicting_spec_for_existing_key_returns_409`: PASSED
  - `test_cross_origin_request_rejected`: PASSED
  - `test_existing_control_routes_work_for_child`: PASSED
  - `test_forbidden_extra_authority_fields_rejected`: PASSED
  - `test_identical_retry_returns_200_without_new_reservation`: PASSED
  - `test_insufficient_parent_budget_returns_409_without_partial_writes`: PASSED
  - `test_invalid_budgets_rejected_including_booleans`: PASSED
  - `test_nested_delegation_rejected_with_409`: PASSED
  - `test_non_paused_or_uncertain_parent_returns_409`: PASSED
  - `test_sibling_path_overlap_returns_409`: PASSED
  - `test_successful_creation_returns_201_and_snapshot`: PASSED
  - `test_unauthenticated_request_rejected`: PASSED
  - `test_unknown_parent_returns_404`: PASSED
- `tests/test_durable_child_cancellation_races.py`:
  - `test_authenticated_sse_stream_replay_and_bounded_termination`: PASSED
  - `test_cancelled_child_cannot_restart_or_resume`: PASSED
  - `test_child_cannot_start_when_parent_is_already_cancelled`: PASSED
  - `test_parent_cancellation_racing_with_queued_child_waiting_for_slot`: PASSED
  - `test_parent_cancellation_racing_with_running_child_reconciles_via_events`: PASSED
  - `test_restart_with_uncertain_in_flight_child_blocks_resumption`: PASSED
- `tests/test_durable_children_boundaries.py`: 6 passed
- `tests/test_durable_children.py`: 18 passed (frozen contract)
- `tests/test_runs.py`: 11 passed
- `tests/test_run_capacity.py`: 2 passed
- `tests/test_approval_expiry.py`: 12 passed
- `tests/test_run_lifecycle.py`: 5 passed

---

## 5. Limitations & Coordinator Dependencies

1. **Subagent Compatibility Layer**:
   - `backend/core/subagents.py` and compatibility endpoints (`/api/subagents/spawn`, `/api/subagents/list`, `/api/subagents/{id}`) remain owned by the coordinator / parallel agent.
2. **First-Slice Invariants Retained**:
   - Nested delegation remains forbidden (only root runs can have children).
   - Budgets reserved for children are non-refundable in this slice.
   - Resumption of parent requires explicit caller invocation after children terminate.
3. **Environment & Security Safeguards**:
   - No real provider calls, cloud inference, package installs, or git commits were executed.
   - Dirty tree, humanizer plugin, Obsidian Atelier styling, and parallel agent edits remain intact.

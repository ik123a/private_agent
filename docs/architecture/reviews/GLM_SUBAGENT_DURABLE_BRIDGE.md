# GLM — Subagent Durable Bridge (M2 integration round)

Date: 2026-11-11 (finalized 2026-11-12)
Worker: GLM (legacy-backend bridge)
Workspace: `D:\Projects\private_agent` (NTFS junction from `C:\Users\SKV\Desktop\private_agent` verified; work only in D:)

Ownership this round:
- `backend/core/subagents.py` (bridge additions + prior history/backup fixes preserved)
- `backend/api/main.py` (subagent request models + subagent routes ONLY)
- `tests/test_subagent_durable_bridge.py`
- `tests/test_subagent_history_preservation_review.py`
- this report

`backend/core/runs.py`, `backend/api/run_routes.py` and `frontend/*` were treated read-only.

---

## 1. Executive summary

The legacy `/api/subagents/*` endpoints now delegate through the single shared
`RunStore`/`RunEngine` pair owned by `backend.api.run_routes`. No second store,
engine or execution loop was created: the bridge resolves
`run_routes.store` / `run_routes.engine` lazily at call time
(`SubagentManager._durable_runtime()`), which is patch-friendly and avoids the
import-time binding problem that `main.py` line 25 still has for its own
startup handlers.

Spawn contract implemented: explicit eligible `PAUSED` root parent + stable
task `key`, extra authority/model/routing fields rejected (422), new child 201,
identical retry 200 with no restart, missing parent 404 with no legacy
fallback, capacity-unavailable child retained durably as `queued`.

List contract implemented: durable children are projected into the existing
`{"subagents":[...]}` envelope with `durable:true`, `history_only:false`,
`id/run_id/parent_id/role/prompt/status/logs/result`; saved legacy history
remains available with `history_only:true` and is distinguishable. Raw legacy
bytes on disk are never touched by listing.

Delete/message contract implemented: DELETE cancels durable workers through
`RunEngine.stop(id, 'CANCELLED')`, reports terminal/history/unknown cases
truthfully (no false "cancelled" claims), and follow-up messages on durable or
historical records return an honest 409 conflict instead of launching a
separate legacy model loop.

## 2. Test evidence (exact commands and results)

Environment: conda `py310`, pytest 8.4.0, pytest-asyncio 1.0.0 (strict),
starlette 0.46.2, httpx 0.28.1, fastapi 0.115.12. All commands run from
`D:\Projects\private_agent` as `python -m pytest ...`.

Tests drive the real `backend.api.main.app` in-process with
`httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=('127.0.0.1', 50000)))`
inside a single event loop (deterministic engine behavior, no lifespan/plugin
side effects). Auth uses the existing `LocalSecurityMiddleware` convention:
`POST /api/session` with `authorization: Bearer integration-test-token`
(`PRIVATE_AGENT_API_TOKEN` set by `tests/conftest.py`).

### RED (before bridge implementation)

`python -m pytest tests/test_subagent_durable_bridge.py --tb=line`

- First run: 13 collected as sync + strict-mode warnings
  (`PytestRemovedIn9Warning: requested an async fixture ... no plugin handled
  it`). Fixed the harness (not the contract) by adding module-level
  `pytestmark = pytest.mark.asyncio` and `@pytest_asyncio.fixture` on the two
  async fixtures — noted because strict mode will make this an error in
  pytest 9.
- Genuine RED baseline: **13 failed / 1 passed**. The single pass is the
  authentication test (middleware pre-existed). Failure shapes:
  - spawn returned 200 instead of 201/404/409 (legacy `spawn()` path, no
    parent validation),
  - legacy `{role, prompt, model_id}` body accepted (no field rejection),
  - response body had no `child` / `created` / `cancelled` keys (KeyError in
    assertions),
  - durable children absent from the list envelope.

### GREEN (after bridge implementation)

`python -m pytest tests/test_subagent_durable_bridge.py --tb=line`
→ **14 passed, 4 warnings in 8.65s** (re-confirmed 14 passed after the
coordinator landed run_routes changes: 13.35s run).

Focused neighbors (no regressions in my prior-round invariants):

`python -m pytest tests/test_subagent_history.py tests/test_subagent_history_preservation_review.py tests/test_durable_children.py tests/test_durable_children_boundaries.py tests/test_durable_child_api_projection.py -q`
→ **63 passed in 13.37s**

The prior-round protections all still hold: raw cold-record preservation in
`_persist`, verified byte backup (`_file_digest` SHA-256), fail-closed on
backup failure, missing-file vs JSON-null distinction, and preservation of
existing `.corrupted` / `.corrupted.<N>` backups.

## 3. Deliverables 1–9 coverage

1. **Single store/engine** — `SubagentManager._durable_runtime()` does a lazy
   `from backend.api import run_routes` and returns `run_routes.store,
   run_routes.engine`. No second store, engine or execution loop. Tests patch
   `run_routes.store/engine` and the bridge follows the patch (proving no
   capture at import time).
2. **Explicit parent + key required** — `SubagentSpawnRequest` requires
   `parent_id` and `key` with `model_config = ConfigDict(extra='forbid')`;
   `create_child` (frozen contract) validates eligibility (root + PAUSED) and
   key stability (uuid5 of `parent_id:key`).
3. **Execute once; duplicates never restart** — `spawn_durable()` calls
   `store.create_child(...)`, and only on `created=True` calls
   `await engine.start(child['id'])`. A duplicate (`created=False`) never
   touches the engine. Test: identical retry returns 200, same child id, model
   call count unchanged.
4. **Capacity unavailable → durable queued** — `engine.start` `ValueError`
   (capacity/refusal) is caught; the child remains saved in the run store and
   the response reports `status: 'queued'`. Test: max_active_runs=1 engine
   with an occupant → child stays `QUEUED` with zero model calls, later
   resumed via the existing `POST /api/runs/{id}/resume` and completes.
5. **List envelope projection** — `SubagentManager.list_all()` appends
   durable projections after legacy history;
   `project_durable_run()` exposes `id, run_id, parent_id, key, role, prompt,
   model_id, status, durable:true, history_only:false, logs, result,
   created_at`. Status mapping: QUEUED→queued, RUNNING-family→running,
   PAUSED/WAITING-*→paused, BLOCKED→blocked, COMPLETED→completed,
   FAILED→failed, CANCELLED→cancelled (unknown states honestly project as
   `'unknown'`).
6. **Truthful cancellation** — `SubagentManager.cancel()`: active legacy agent
   → `kill()`; durable non-terminal run → `engine.stop(id, 'CANCELLED')` +
   truthful body (`cancelled`, `durable`, `status`, `run_state`); terminal
   durable run → `cancelled:false` with its real state; history-only record →
   `{'cancelled': false, 'status': 'historical'}`; unknown → KeyError → 404.
   Double-delete on a CANCELLED child returns `cancelled:false`, never a
   second success claim.
7. **No legacy fallback for follow-ups** — message route: active legacy agent
   → existing `send_message`; durable or history-only record → honest 409
   ("use the durable run controls instead"); unknown id → 404. Model-call
   counter is asserted unchanged in every 409/404 branch.
8. **Raw-record + byte-backup protections preserved** — no edits to `_persist`
   / `_backup_corrupt_store` / `_file_digest` this round; the 63-test focused
   neighbor run (including both history suites) is green.
9. **Legacy caller inspection** — see §5.

## 4. Implementation notes

- `backend/core/subagents.py`: added `_DURABLE_STATE_STATUS`, `_TERMINAL_STATES`,
  `_durable_runtime()`, `_is_durable_run()`, `project_durable_run()`,
  `spawn_durable()`, `cancel()`; extended `list_all()` and `get_record()`.
  Existing `spawn()`/`kill()`/`send_message()` behavior unchanged.
- `backend/api/main.py`: rewrote only the subagent section (~lines 804-880):
  `SubagentSpawnRequest` (extra='forbid'), spawn route (201/200 via
  `JSONResponse`, 404 on KeyError, 409 on ValueError), list route unchanged
  shape, message route (409/404 rules), delete route (`SubagentManager.cancel`).
  Two import-line touches: `ConfigDict` (pydantic) and `JSONResponse`
  (fastapi.responses). No other `main.py` section was modified.
- Legacy `.json` store path / class-level state handling in tests matches the
  prior-round conventions; engine teardown via `await engine.shutdown()` plus
  cancellation of any legacy `_tasks`.

## 5. Deliverable 9 — remaining bypass paths and integration dependencies

### Remaining paths that can bypass durable execution (verified this round)

1. **`backend/core/orchestrator.py` line 201** —
   `agent = SubagentManager.spawn(role=role, prompt=prompt)` inside the
   `invoke_subagent` parsing path. This is a direct legacy spawn with no
   parent, no key and no durable run; it executes the legacy model loop.
   Not mine to change (orchestrator.py not in my ownership). Any M2 gate must
   route this through `spawn_durable` or retire it.
2. **Legacy `send_message` for active agents** —
   `POST /api/subagents/{id}/message` still permits follow-ups on *active
   legacy* agents (`SubagentManager._agents`). This is intentional
   compatibility, but it is a live legacy model path; it disappears only when
   no active legacy agents remain (i.e., after orchestrator.py is migrated).
3. **Frontend legacy spawn modal (`frontend/app.js` lines 4869-4883)** —
   `showSpawnSubagentModal` still sends `{role, prompt, model_id}` to
   `/api/subagents/spawn`; with `extra='forbid'` this now correctly returns
   422. Note: DeepSeek's new durable delegate UI (`window.subagentBodyFor`,
   lines 4999-5044) already sends the contract body
   (`parent_id, key, role, prompt, max_model_calls, max_seconds`) and works
   against this bridge — but the old modal remains as a dead-end button.

### Dependencies resolved since this round started (observed, not by me)

- `RunStore.create_child` + engine child guards exist in `runs.py`
  (coordinator/Gemini) — bridge consumes the frozen contract.
- `POST /api/runs/{parent_id}/children` now exists in `run_routes.py`
  (lines 121-151, coordinator): creates only, never starts inference, returns
  `{"child", "created"}` with 201/200. Contract item 1 is now satisfied
  upstream; my `/api/subagents/spawn` is the *executing* compatibility entry.

### Still-open integration dependencies (for the coordinator)

1. `orchestrator.py:201` legacy spawn bypass (see §5.1).
2. Frontend legacy spawn modal 422 dead-end (see §5.3); also frontend list
   rendering should surface `durable`/`history_only` flags and the extra
   statuses (`queued`, `blocked`, `cancelled`) — current renderer only knows
   `running/completed/failed/paused/killed`.
3. `main.py` line 25 imports `store as run_store, engine as run_engine` **by
   value**; the startup handler (`recover_interrupted`, scheduler binding)
   still touches the import-time store. The bridge avoids this by resolving at
   call time, but the startup path itself is unchanged and outside my
   ownership.
4. Disclosure: `WAITING_FOR_APPROVAL` projects as `paused` in the durable
   status mapping. Durable children are report-only (`allowed_tools == []`),
   so approval states should not occur for them; if the coordinator expects a
   distinct projection, say so and the map will be tightened.
5. `main.py` startup still seeds USER.md/MEMORY.md with stale workspace path
   text (pre-existing, not mine, noted for completeness).

## 6. Honest limits

- No full regression suite was run (per instructions); the combined
  coordinator checkpoint remains outstanding. Focused scope only:
  14 bridge tests + 63 neighbor tests.
- Graph/codebase-memory MCP has no index for this repo; all evidence above is
  from exact source reads and real pytest runs.
- Restart projection is tested via a fresh `RunStore` over the same database
  file (deterministic QUEUED child), not via a separate OS process.
- I do not claim M2 is complete; the items in §5 remain open.

## 7. Git scope

`git status` remains the intentional uncommitted tree (single old commit).
Within it, my modifications this round are limited to:
`backend/core/subagents.py`, `backend/api/main.py`,
`tests/test_subagent_durable_bridge.py` (new), and this report. No commits,
pushes, installs or user-data changes were made.

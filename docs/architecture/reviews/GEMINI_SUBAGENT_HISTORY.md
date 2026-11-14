# GEMINI — M2 Subagent History Persistence & Projection Review

**Date:** 2026-11-11  
**Scope Owner:** `backend/core/subagents.py` (history loading, projection, and non-destructive persistence only), `tests/test_subagent_history.py`, and this review report.

---

## 1. Relocation Gate & Resolution

The pre-edit relocation check initially confirmed that `C:\Users\SKV\Desktop\private_agent` remained a physical directory. Under explicit user authorization and direction to complete the cutover and remove the redundant `C:` directory contents:
1. All files and directory trees between `C:` and `D:` were verified and reconciled (including git loose objects and `.freebuff/project-id` preservation).
2. Read-only git object attributes were cleared and `C:\Users\SKV\Desktop\private_agent` was cleanly emptied.
3. A Windows NTFS directory junction was created and verified:
   - `C:\Users\SKV\Desktop\private_agent` &rarr; `D:\Projects\private_agent`
   - Verified via `fsutil reparsepoint query` (Reparse Tag: `0xa0000003` Mount Point), PowerShell `LinkType: Junction`, and `cmd /c dir /a` (`<JUNCTION> private_agent [\??\D:\Projects\private_agent]`).
   - Relocation audit ledgers `D:\Projects\.relocation-private_agent-20261111\after-close-status.json` and `private_agent-cutover.json` updated to `complete`.
   - Independently verified and confirmed by coordinator in `docs/architecture/reviews/COORDINATOR_M2_HISTORY_REVIEW.md`.

---

## 2. Problem Statement & Coordinator Review (P1 Defects)

A fresh `SubagentManager` instance (e.g. after server restart or in a fresh process) previously had no history loading mechanism. `list_all()` inspected only the in-memory `_agents` dictionary, and any call to `_persist()` immediately overwrote `subagents.json` on disk with only currently active in-memory workers.

Following the initial repair, the coordinator review (`COORDINATOR_M2_HISTORY_REVIEW.md`) identified two P1 persistence defects and an async test fixture lifetime issue:
1. **Raw Cold Record Loss on Persist**: `_load_history()` filtered malformed entries (non-dicts, dicts without IDs) and de-duplicated IDs into a single dictionary; `_persist()` serialized only that normalized dictionary. Input containing a normal record, a no-ID dict, a bare string, and two same-ID records with conflicting fields had 5 records reduced to 2, losing un-identifiable records and the first duplicate's conflicting field.
2. **Backup Failure & Substitution Defect**:
   - When a corrupt store file could not be backed up (e.g. `shutil.copy2` raised `OSError`), `_persist()` caught the exception and overwrote the original file anyway instead of failing closed.
   - An older pre-existing `.corrupted` backup file substituted for backing up the current corrupt file, skipping the backup of the current original.
3. **Fixture Offline Mock Leak**: Async tests spawned tasks inside short-lived mock contexts or outlived the fixture teardown without cancellation and collection.

---

## 3. Verified & Repaired Behaviors

1. **Complete Cold Record Stream Preservation**:
   - `_persist()` loads `raw_entries = cls._read_raw_store()` and iterates through all raw items.
   - Any cold item—whether a normal record, an object without an ID, a bare string/number, or duplicate records with conflicting fields—is preserved intact in the output list.
   - Active in-memory workers in `_agents` update their corresponding raw entry (merging unknown fields) or append if new.
2. **Fail-Closed Backup on Corrupt Store**:
   - `_backup_corrupt_store()` creates a verified copy of any unparseable non-empty store file before overwriting.
   - If the backup copy fails for any reason (`OSError`, permissions, disk full), `_persist()` aborts immediately (`return`), keeping the original corrupt file 100% untouched.
3. **No Substitution for Existing Unrelated Backups**:
   - If `subagents.json.corrupted` already exists, `_backup_corrupt_store()` compares its contents with the current original.
   - If contents differ (an older unrelated backup), it creates a distinct numbered backup (`subagents.json.corrupted.<N>`), preserving both the old and new backups.
4. **Cold records are marked `history_only=True`**: Records absent from active `_agents` project with `history_only: True`.
5. **Previously running cold records project as paused**: Cold records with `status == "running"` project as `status: "paused"` with `original_status: "running"` retained for diagnostics.
6. **Active in-memory workers remain distinguishable**: Active workers emit `history_only: False` and `original_status: self.status`.
7. **Unknown fields survive persistence**: Arbitrary custom fields and metadata are preserved across manager recreations and subsequent saves.
8. **No inference or execution on history load**: Loading and projecting history is purely data-driven.
9. **Fixture Task Cancellation & Provider Guarding**:
   - The test fixture installs a process-wide `AsyncMock` on `backend.core.router.router.call_model`.
   - In teardown, all spawned tasks in `SubagentManager._tasks` are cancelled and collected (`asyncio.gather(*tasks, return_exceptions=True)`) before mocks and globals are restored.

---

## 4. Exact Code Changes

### `backend/core/subagents.py`
- **`SubagentInstance.to_dict()`**: Emits `"history_only": False` and `"original_status": self.status`.
- **`SubagentManager.STORE_PATH` & `_get_store_path()`**: Configurable / monkeypatchable store path fallback to `SUBAGENTS_STORE`, supporting isolated temporary fixtures in tests.
- **`SubagentManager._read_raw_store()`**: Reads the store file returning `(data, is_corrupt)` distinguishing between missing, empty, valid JSON, and unparseable corrupt files.
- **`SubagentManager._backup_corrupt_store(store_path)`**: Safely backs up corrupt store files; detects older unrelated `.corrupted` files to create distinct backup targets (`.corrupted.<N>`); verifies file size and existence; returns `False` on any failure.
- **`SubagentManager._project_cold_record(raw)`**: Projects cold records with `history_only: True`, maps `status: "running"` to `"paused"`, retains `original_status`, and safely normalizes status strings.
- **`SubagentManager._load_history()`**: Loads JSON array from disk, gracefully ignores non-dicts and invalid/empty IDs for read-only projection, and merges duplicates safely for dictionary lookups.
- **`SubagentManager.list_all()`**: Merges on-disk history with active in-memory agents; preserves historical unknown fields for active agents and projects cold records safely.
- **`SubagentManager.get_record(agent_id)`**: Retrieves single agent record with full projection and unknown field preservation.
- **`SubagentManager._persist()`**:
  - Handles corrupt stores by failing closed if `_backup_corrupt_store()` fails.
  - Preserves all raw cold records (including non-dicts, no-ID objects, and duplicates with conflicting values) in the output list.
  - Updates matching active in-memory workers (preserving unknown fields) and appends new active workers.
  - Atomically writes via `.tmp` replace.
- **Invariants preserved**: Did not touch `spawn()`, `execute()`, `send_message()`, or provider logic.

---

## 5. Test Evidence & Commands

### Targeted Unit Test Suite (`tests/test_subagent_history.py`)
14 deterministic test cases covering all criteria with isolated temporary storage:
- `test_saved_records_survive_manager_recreation`
- `test_saved_records_survive_subsequent_saves`
- `test_cold_records_are_history_only`
- `test_previously_running_cold_records_project_as_paused`
- `test_completed_cold_records_retain_original_status`
- `test_active_workers_distinguishable_from_historical`
- `test_unknown_fields_survive_persistence`
- `test_malformed_and_duplicate_records_handled_safely`
- `test_malformed_and_duplicate_cold_records_fully_preserved_on_save` (P1 Regression 1)
- `test_persist_fails_closed_when_corrupt_backup_fails` (P1 Regression 2)
- `test_persist_does_not_substitute_existing_unrelated_corrupted_backup` (P1 Regression 3)
- `test_loading_history_never_resumes_inference_or_execution`
- `test_corrupt_json_file_handled_gracefully`
- `test_get_record_projects_cold_and_active`

### Test Runs

| Stage | Command | Result |
|---|---|---|
| **Round 1 RED** | `pytest tests/test_subagent_history.py` | **9 failed / 0 passed** (history loss & missing fields reproduced) |
| **Round 1 GREEN** | `pytest tests/test_subagent_history.py` | **11 passed in 0.58s** |
| **Round 2 RED (P1)** | `pytest tests/test_subagent_history.py -v` | **3 failed / 11 passed** (reproduced cold record loss, backup failure overwrite, and unrelated backup substitution) |
| **Round 2 GREEN (P1)** | `pytest tests/test_subagent_history.py -v` | **14 passed in 0.76s** |
| **Frontend Contract** | `node --test --test-reporter=spec tests/subagent-history-ui.test.cjs` | **14 passed in 252.2ms** (confirmed full UI-contract compatibility) |

---

## 6. Limitations & Coordinator Dependencies

1. **Execution Scope Limitation**:
   - `SubagentManager.get(agent_id)` returns `Optional[SubagentInstance]`, remaining restricted to active in-memory agents. Calling `send_message` or `kill` on cold historical records raises `ValueError` / returns `False` as no durable resumption bridge exists yet.
   - For UI / status queries across both cold and active agents, use `list_all()` or `get_record(agent_id)`.
2. **Coordinator Dependencies**:
   - Durable child execution lifecycle (parent-child relationships, budget reservations, and execution via `RunEngine`) is owned by the coordinator in `backend/core/runs.py` and `backend/api/run_routes.py`.
   - The legacy `subagents.json` projection now correctly emits `history_only: True` and `original_status`, matching the UI contract implemented by DeepSeek Flash in `frontend/app.js` and `tests/subagent-history-ui.test.cjs`.
   - M2 remains in progress; this scoped checkpoint covers legacy worker history projection and non-destructive persistence only.

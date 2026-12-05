# Phase 2: The Hermes learning loop — checkpoint

2026-12-05. Branch `feature/team-agent`. All new mutating tools (`spawn_subagent`, `execute_code`, `run_terminal`, `create_automation`, `memory_manage`, `skill_manage`) stay gated behind exact-action approvals, loopback RPC is restricted to read-only tools, and workspace context discovery preserves cloud disclosure checks.

## Built

- **Curated Memory, Nudges & Workspace Context Discovery**:
  - Updated [hermes_memory.py](../../backend/core/hermes_memory.py) with editable `MEMORY.md`, `USER.md`, and `SOUL.md` workspace helpers (`read_workspace_files`, `save_workspace_file`) plus symlink-safe, injection-scanned `discover_workspace_context_files()` (`AGENTS.md`, `CLAUDE.md`, `.private_agent/CONTEXT.md`).
  - Updated [hermes_sessions.py](../../backend/core/hermes_sessions.py) (`PRAGMA user_version = 1`) with `memory_nudges` and `skill_patch_proposals` tables, `sync_from_channels_db()` indexing multi-bot `channel_messages` into FTS5 search, and `summarize_session()`.
  - Updated [runs.py](../../backend/core/runs.py) to inject sanitized workspace context (only when local or `allow_workspace_content=True`), trigger periodic memory nudges every `PRIVATE_AGENT_MEMORY_NUDGE_INTERVAL` tool calls (default `10`), and emit `memory_nudge` events.
- **Closed Skill Learning & Self-Improvement Loop**:
  - Updated [hermes_skills.py](../../backend/core/hermes_skills.py) to scan `skills/<name>/SKILL.md`, `plugins/skills/`, `data/hermes_skills/`, and `data/generated_skills/`, generate autonomous draft proposals after `>= 8` tool calls or `>= 3` distinct tools (`propose_skill_from_run`), generate failure-triggered unified-diff proposals (`propose_skill_patch_from_failure`) using copy-on-write for bundled/workspace skills, and apply approved proposals cleanly.
- **Cron Scheduler, NLP Automations, Multi-Backend Terminal, `execute_code` RPC & Importer**:
  - Added [cron_service.py](../../backend/scheduler/cron_service.py) (`automations` and `automation_runs` tables in `runs.sqlite3`, 5-field cron parser, one-sentence `parse_nl_schedule`, missed-run coalescing, durable `RunEngine` dispatch).
  - Added [terminal_backends.py](../../backend/core/terminal_backends.py) (`powershell` default on Windows plus optional `docker`, `wsl`, `ssh` with scrubbed env) and wired `spawn_subagent`, `run_terminal`, `create_automation`, and `execute_code` (ephemeral `127.0.0.1` loopback read-only RPC + `POST /api/runs/{run_id}/rpc`) in [tool_registry.py](../../backend/core/tool_registry.py) and [run_routes.py](../../backend/api/run_routes.py).
  - Added [automation_routes.py](../../backend/api/automation_routes.py), extended [hermes_routes.py](../../backend/api/hermes_routes.py), wired [main.py](../../backend/api/main.py), created [import_agent.py](../../scripts/import_agent.py) (`--from claude-code|codex|cursor|hermes|openclaw --dry-run` with secret scrubbing), and added [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).
- **UI & Mobile Fix**:
  - Updated [hermes.js](../../frontend/hermes.js) and [maus.js](../../frontend/maus.js) with one-sentence automation preview + 7-day weekly calendar strip, pending skill proposal diff cards, `MEMORY.md`/`USER.md`/`SOUL.md` editor + context-file detection, Importer UI tab, and terminal backend options; fixed `openKanbanOverlay` header reuse bug and mobile `.sidebar.collapsed .maus-roster-section` width overflow in [maus.css](../../frontend/maus.css).
  - Added [test_phase2_hermes_learning.py](../../tests/test_phase2_hermes_learning.py) and expanded [test_hermes_browser.py](../../tests/test_hermes_browser.py); updated [CODEMAP.md](CODEMAP.md) and [RUNNING.md](../RUNNING.md).

## Verified

- **Full Python & Playwright regression (`.\.venv\Scripts\python.exe -m pytest -q`)**: `616 passed, 1 skipped, 4 warnings, 172 subtests passed` in `232.83s` (sole skip: `tests/test_packaging.py:62` Windows symlink privilege).
- **Frontend Node contract suite (`node --test tests\*.test.cjs`)**: `65 passed, 0 failed` in `7.97s`.
- **Static skills inventory (`.\.venv\Scripts\python.exe scripts\audit_skills.py`)**: `Static-only skill inventory: 141 skills` (`exit 0`).
- **Diagnostics (`.\.venv\Scripts\python.exe scripts\doctor.py --doctor`)**: `Verified runs.sqlite3(v0), hermes_sessions.sqlite3(v1)` (`PASS`, with `ollama WARN` while local Ollama daemon offline).

## Explicitly not verified / Limits

- Optional `docker`, `wsl`, and `ssh` terminal backends report availability honestly via `list_terminal_backends()` and were not executed against live remote daemons/containers in this session (native Windows PowerShell backend and loopback `execute_code` RPC ran live).
- Live `<4B` Ollama NLP scheduling fallback was not invoked because the local Ollama daemon was offline during automated tests; deterministic heuristic cron parsing (`parse_nl_schedule`) was verified directly.
- Existing `docs/screenshots/activity-mobile-light.png` regenerated during `smoke_activity.py` remains unstaged outside Phase 2 commits unless intentionally refreshed.

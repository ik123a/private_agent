# Phase 1: Bots, channels and the Chief of Staff (MausBot shape) — checkpoint

2026-12-05. Branch `feature/team-agent`. All bot/channel messaging routes dispatch through durable `/api/runs` executions with local Ollama defaults (`local_only`, `ollama/qwen2.5:3b`) and existing exact-action approvals preserved.

## Built

- **SQLite schema v2 migration (`mausbot.sqlite3`, `PRAGMA user_version = 2`)**:
  - Updated [maus_bot.py](../../backend/core/maus_bot.py) with `contexts` (`work`, `personal`, plus user-created contexts), `channel_members`, `channel_messages`, and Phase 1 columns on `bots` (`handle`, `avatar`, `provider`, `routing_policy`, `persona_md`, `working_folder`, `computer_backend`, `enabled_toolsets`, `enabled_connectors`, `voice_profile`, `hidden`) and `channels` (`kind`, `context_id`, `shared_instructions_md`, `working_folder`, `responder_rule`).
  - Seeded built-in Chief of Staff persona from [chief_of_staff.md](../../backend/bots/builtin/chief_of_staff.md) and defaulted built-in/new bots to local Ollama (`ollama/qwen2.5:3b`, `local_only`) unless opted in otherwise.
  - Added Context CRUD, Channel member synchronization (`_sync_channel_members`), durable channel message logging (`channel_messages`), and async decision-model routing (`decide_channel_responder_async`) with `<500ms` timeout lead-bot fallback.
- **Durable multi-bot execution & Chief of Staff delegation**:
  - Updated [runs.py](../../backend/core/runs.py) so `RunStore.create` and `RunStore.create_child` carry server-side per-bot `system_prompt` into `RunEngine._run`, and `create_child` enforces that a `local_only` parent cannot widen a child's routing policy to cloud.
  - Created [team_routes.py](../../backend/api/team_routes.py) and mounted `team_router` in [main.py](../../backend/api/main.py):
    - `/api/contexts` (list, create, update, delete)
    - `/api/bots` (list/include_hidden, get, create, update, `/model` mid-conversation switch recording a channel system line, `/duplicate`, `/hide`, `/pin`, `/unread`, delete)
    - `/api/channels` (list, get, create, update, delete, `/members`, `/messages`, and `/stream` SSE fan-in sorted by unique `event.id`)
    - Chief of Staff unaddressed group delegation spawns durable teammate child runs (`create_child`) and synthesizes a `"Who did what"` report.
- **Messaging-app UI & tests**:
  - Updated [maus.js](../../frontend/maus.js) and [maus.css](../../frontend/maus.css) with Context filter pills (`All`, `Work`, `Personal`, custom), `Hidden (N)` toggle, unread badges, 7-action bot context menu (Pin, Mark unread, Edit profile & Computer, Duplicate, Copy conversation ID, Hide, Delete with confirm), mid-conversation model switcher (`POST /api/bots/{id}/model`), durable channel `EventSource` SSE fan-in (`event.id` dedupe and `attempt_id` provisional grouping), and Bot Inspector persistence (`PATCH /api/bots/{id}`).
  - Updated [doctor.py](../../scripts/doctor.py) to check v2 tables (`contexts`, `channel_members`, `channel_messages`) when `mausbot.sqlite3` is at `user_version >= 2`.
  - Added [test_phase1_team_channels.py](../../tests/test_phase1_team_channels.py) and expanded [test_mausbot_browser.py](../../tests/test_mausbot_browser.py); updated [CODEMAP.md](CODEMAP.md) and [RUNNING.md](../RUNNING.md).

## Verified

- **Full Python & Playwright regression (`.\.venv\Scripts\python.exe -m pytest -q`)**: `609 passed, 1 skipped, 4 warnings, 172 subtests passed` in `231.45s` (`tests/test_phase1_team_channels.py` + `tests/test_mausbot_browser.py` + full existing suite; sole skip: `tests/test_packaging.py:62` Windows symlink privilege).
- **Frontend Node contract suite (`node --test tests\*.test.cjs`)**: `65 passed, 0 failed` in `8.48s`.
- **Static skills inventory (`.\.venv\Scripts\python.exe scripts\audit_skills.py`)**: `Static-only skill inventory: 141 skills` (`exit 0`).
- **Diagnostics (`.\.venv\Scripts\python.exe scripts\doctor.py --doctor`)**: `PASS`/`WARN` table (`ollama WARN` while local Ollama daemon offline).

## Explicitly not verified / Limits

- Local Ollama daemon was offline during automated runs (`tests/test_phase1_team_channels.py` tested scripted 3-bot `ollama/*` runs with a fake local model function adhering to `RunEngine`'s `ProviderTurn` + `RunObserver` contract).
- Decision-model auto-routing (`decide_channel_responder_async`) was verified with scripted fast/slow deciders (`test_decision_model_auto_routing_and_timeout_fallback`) rather than a live `<4B` Ollama model.
- Existing Phase 0 baseline note files `docs/screenshots/*.png` remain untouched outside Phase 1 commits.

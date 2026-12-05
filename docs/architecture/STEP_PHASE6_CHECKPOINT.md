# Phase 6: Curated Team Packages, Security Hardening & Final Verification — checkpoint

2026-12-05. Branch `feature/team-agent`. Curated local-first multi-bot Team Packages (BotMRR Markdown v2) ship ready for one-click idempotent install in Obsidian Atelier while maintaining all exact-action approvals, `127.0.0.1` loopback binding, and write-only DPAPI secret boundaries.

## Built

- **Curated Team Packages ([team_packages.py](../../backend/core/team_packages.py), [engineering-sprint.md](../../backend/bots/packages/engineering-sprint.md), [reverse-engineering-lab.md](../../backend/bots/packages/reverse-engineering-lab.md), [research-desk.md](../../backend/bots/packages/research-desk.md))**:
  - Defined three secret-free BotMRR Markdown v2 packages (`engineering-sprint`, `reverse-engineering-lab`, `research-desk`) with every member bot configured local-first (`ollama/qwen2.5:3b`, `local_only`) and routines arriving paused.
  - Preserved per-bot `model_id`, `routing_policy`, and `enabled_toolsets` across `MausBotStore.preview_playbook_markdown()` and `MausBotStore.import_playbook_markdown()` in [maus_bot.py](../../backend/core/maus_bot.py), and implemented idempotent `list_team_packages()` / `install_team_package()` in `backend/core/team_packages.py`.
- **Team Packages API & Playbooks UI ([team_routes.py](../../backend/api/team_routes.py), [maus.js](../../frontend/maus.js))**:
  - Added `GET /api/packages` and `POST /api/packages/{package_id}/install` on `team_router`.
  - Updated the Playbooks overlay in `frontend/maus.js` to list `"Curated Team Packages (Local-First)"` cards and trigger single-click installation and roster refresh.
- **Security Invariant & Packaging Hardening ([test_phase6_packages_hardening.py](../../tests/test_phase6_packages_hardening.py), [CODEMAP.md](CODEMAP.md), [RUNNING.md](../RUNNING.md))**:
  - Verified exact-action approval gates for every mutating/sensitive tool in `ToolRegistry` (`hermes_tools_enabled=True`), `127.0.0.1` binding defaults, zero secret exposure across `/api/connectors` and `/api/packages`, idempotent package installs, and Playwright headless Edge UI install flow.
  - Updated `docs/architecture/CODEMAP.md` and `docs/RUNNING.md` with `/api/packages/*` and `backend/bots/packages/*.md`.

## Verified

- **Full Python & Playwright regression (`.\.venv\Scripts\python.exe -m pytest -q`)**: `633 passed, 1 skipped, 4 warnings, 172 subtests passed` in `582.81s` (sole skip: `tests/test_packaging.py:62` Windows symlink privilege).
- **Frontend Node contract suite (`node --test tests\*.test.cjs`)**: `65 passed, 0 failed` (`12380.69ms`).
- **Static skills inventory (`.\.venv\Scripts\python.exe scripts\audit_skills.py`)**: `Static-only skill inventory: 141 skills` (`exit 0`).
- **Diagnostics (`.\.venv\Scripts\python.exe scripts\doctor.py --doctor`)**: `python_version PASS`, `virtualenv PASS`, `requirements PASS`, `node PASS`, `sqlite_schemas PASS (runs.sqlite3 v0, hermes_sessions.sqlite3 v1)`, `port_8002 PASS`, `protected_storage PASS`, `ollama WARN` (offline at `127.0.0.1:11434`).

## Explicitly not verified / Limits

- Standalone PyInstaller bundle generation (`python build.py`) was verified at the resource enumeration level via `tests/test_packaging.py`; no full frozen `.exe` distribution build was executed on this machine.
- Live Ollama model inference was offline during `doctor.py` checks (`127.0.0.1:11434` unreachable); channel delegation and package tests used local deterministic/loopback harnesses.
- User's pre-existing uncommitted working-tree edits (`router.py`, `healing.py`, `orchestrator.py`, `app.js`, `index.html`, `atelier*.css`, `activity.*`, `icons/*`, `sw.js`, `THIRD_PARTY_NOTICES.md`, `smoke_*.py`, `test_privacy.py`, `repair-round1.test.cjs`, `docs/screenshots/*`) remain untouched outside the Phase 6 commit so they stay cleanly reviewable.

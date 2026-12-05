# Phase 3: REA Reverse-Engineering Toolset — checkpoint

2026-12-05. Branch `feature/team-agent`. Every REA static analyzer operates strictly inside the validated workspace root (blocking `.git`, `.env*`, credential files, symlinks, and reparse points), blocks cloud disclosure unless `allow_workspace_content=True`, gates persistent finding writes behind exact-action approvals, and explicitly attaches cryptographic evidence and limitations.

## Built

- **REA Evidence-First Static Analysis & Store ([rea_tools.py](../../backend/core/rea_tools.py))**:
  - Added `rea.sqlite3` (`PRAGMA user_version = 1`) with `rea_cases`, `rea_artifacts`, and `rea_findings`.
  - Implemented `inspect_binary` (PE/COFF, .NET CLR COM Descriptor metadata detection, ELF32/ELF64, Mach-O headers, section entropy, import hints, SHA-256), `extract_strings` (bounded printable ASCII & UTF-16LE extraction with exact hex byte offsets), `inspect_package` (Electron `.asar` header index, ZIP/APK/JAR manifests & native `.so` entries, JS/`package.json` metadata, and firmware block entropy + embedded container signatures), and `inspect_web_capture` (HAR network capture & HTML DOM summaries with sensitive auth/cookie/secret header redaction).
- **ToolRegistry, Cloud Guard & API ([tool_registry.py](../../backend/core/tool_registry.py), [runs.py](../../backend/core/runs.py), [rea_routes.py](../../backend/api/rea_routes.py), [main.py](../../backend/api/main.py), [doctor.py](../../scripts/doctor.py))**:
  - Registered `rea_inspect_binary`, `rea_strings_search`, `rea_inspect_package`, `rea_inspect_web_capture`, and approval-gated `rea_save_finding` under `_HERMES_TOOL_NAMES` and the cloud workspace disclosure gate.
  - Added `/api/rea/status`, `/api/rea/cases`, `/api/rea/cases/{id}`, and `/api/rea/cases/{id}/inspect` with workspace path containment (`403` on escape attempts).
  - Updated `scripts/doctor.py` to verify `rea.sqlite3` schema integrity when initialized.
- **REA Inspector UI, Verification & Docs ([rea.js](../../frontend/rea.js), [rea.css](../../frontend/rea.css), [index.html](../../frontend/index.html), [test_phase3_rea.py](../../tests/test_phase3_rea.py))**:
  - Added the Right Inspector `REA` tab (`Evidence`, `Imports & Strings`, `Limitations` sub-tabs) wired to `/api/rea/*`.
  - Verified interoperability with workspace model-catalog, NVIDIA authorization (`NvidiaAuthorizationError` fallback import in [healing.py](../../backend/core/healing.py) for isolated router mocks), Atelier theme tokens, Activity tool filter bar, and updated [CODEMAP.md](CODEMAP.md) / [RUNNING.md](../RUNNING.md).

## Verified

- **Full Python & Playwright regression (`.\.venv\Scripts\python.exe -m pytest -q`)**: `623 passed, 1 skipped, 4 warnings, 172 subtests passed` in `323.81s` (sole skip: `tests/test_packaging.py:62` Windows symlink privilege; includes `test_phase3_rea.py`, `test_run_review.py`, `test_privacy.py`, `test_activity_browser.py`, `test_hermes_browser.py`, and `test_mausbot_browser.py`).
- **Frontend Node contract suite (`node --test tests\*.test.cjs`)**: `65 passed, 0 failed` (`10.89s`).
- **Static skills inventory (`.\.venv\Scripts\python.exe scripts\audit_skills.py`)**: `Static-only skill inventory: 141 skills` (`exit 0`).
- **Diagnostics (`.\.venv\Scripts\python.exe scripts\doctor.py --doctor`)**: `Verified runs.sqlite3(v0), hermes_sessions.sqlite3(v1)` (`PASS`, with `ollama WARN` offline).

## Explicitly not verified / Limits

- External `npx rea-agents` CLI MCP bridging was not spawned or live-tested (optional host CLI detection is reported passively via `GET /api/rea/status`).
- Analysis is bounded to workspace files (`<= 50 MiB` hashing, `<= 4 MiB` header/string/signature scans) and performs structural static inspection without disassembly, unpacking, or live target execution.
- Shared/user-edited files (`frontend/index.html`, `frontend/app.js`, `backend/core/router.py`, `backend/core/healing.py`, `backend/core/orchestrator.py`, `frontend/atelier*.css`, `frontend/activity.*`, `frontend/icons/*`, `frontend/sw.js`, `THIRD_PARTY_NOTICES.md`, `scripts/smoke_*.py`, `tests/test_privacy.py`, `tests/repair-round1.test.cjs`, and `docs/screenshots/*`) remain in the working tree awaiting confirmation on commit grouping.

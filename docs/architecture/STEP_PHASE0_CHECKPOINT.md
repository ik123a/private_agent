# Phase 0: Clean Windows install, doctor diagnostics, and codebase map — checkpoint

2026-12-05. Branch `feature/team-agent` created and baselined. No new cloud providers or unapproved host authority added.

## Built

- **Clean Windows launcher & environment bootstrapping**:
  - Updated [Start_Agent.bat](../../Start_Agent.bat) to resolve Python in order: `.venv\Scripts\python.exe`, `py -3.10`, then `python` on `PATH` (with actionable install guidance if absent), auto-create `data/`, wire `--doctor` cleanly (`%2..%9` after `--doctor`), and retain `--preflight`.
  - Updated [paths.py](../../backend/core/paths.py) to load `.env` early (`load_dotenv(..., override=False)`) before reading `PRIVATE_AGENT_DATA_DIR`, `PRIVATE_AGENT_WORKSPACE`, `PRIVATE_AGENT_API_TOKEN`, `PRIVATE_AGENT_ARTIFACTS_ENABLED`, or other runtime flags, and ensure `DATA_DIR` exists cleanly on fresh checkouts.
  - Removed hardcoded `C:/Users/SKV/...` default workspace strings from [index.html](../../frontend/index.html), [app.js](../../frontend/app.js), and [RUNNING.md](../RUNNING.md).
- **Diagnostics CLI (`scripts/doctor.py`)**:
  - Added [doctor.py](../../scripts/doctor.py) checking Python version (`>=3.10`), `.venv` presence, `requirements.txt` SHA-256 + installed packages, Node.js, Ollama reachability, SQLite schema/integrity (`runs.sqlite3`, `hermes_sessions.sqlite3`, `hermes_kanban.sqlite3`, `mausbot.sqlite3`), loopback port `8002` availability, and Windows DPAPI protected storage (`data/credentials.dat`) readability without exposing secrets.
  - Added unit tests in [test_doctor.py](../../tests/test_doctor.py).
- **Documentation**:
  - Created [CODEMAP.md](CODEMAP.md) mapping every backend module, API route, SQLite database/table, frontend module, SSE contract, exact-action approval path, MCP registration flow, and memory/skill system.
  - Updated [RUNNING.md](../RUNNING.md) with clean Windows install steps, `--doctor`, `.env` load order, and current Hermes/MausBot surfaces.

## Verified

- **Clean venv install**: Created a fresh virtual environment in `%TEMP%\pa_clean_install_test\.venv` using system Python 3.12 and ran `pip install -r requirements.txt` cleanly with zero wheel/build errors.
- **Diagnostics (`Start_Agent.bat --doctor`)**: Verified table output (`python_version PASS`, `virtualenv PASS`, `requirements PASS`, `node PASS`, `ollama WARN` offline, `sqlite_schemas PASS`, `port_8002 PASS`, `protected_storage PASS`).
- **Full Python / Playwright regression (`pytest -q`)**: `606 passed, 1 skipped, 172 subtests passed` in `227.87s` (sole skip: `tests/test_packaging.py:62` Windows symlink privilege).
- **Frontend Node contract suite (`node --test tests\*.test.cjs`)**: `65 passed, 0 failed` in `9.62s`.
- **Static skills inventory (`scripts\audit_skills.py`)**: `Static-only skill inventory: 141 skills` (`exit 0`).

## Explicitly not verified / Limits

- Local Ollama daemon was stopped during `doctor` execution (`ollama WARN` rather than `PASS`), so live local Ollama inference was not executed in Phase 0.
- `py -3.10` fallback branch in `Start_Agent.bat` was not live-tested because only Python 3.12 (system) and `.venv` Python 3.13.17 were installed on this host.
- `node_modules` for Phase 3 REA CLI integration and downstream Phase 1–6 upgrades await explicit approval per phase.

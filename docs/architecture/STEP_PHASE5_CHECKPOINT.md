# Phase 5: Local Windows SAPI Voice, Responsive E2E & Integration Hardening — checkpoint

2026-12-05. Branch `feature/team-agent`. Local Windows SAPI TTS synthesizes speech offline inside an isolated PowerShell subprocess using environment variables (never raw string interpolation into shell commands), keeping cloud voice keys opt-in and all loopback/approval boundaries intact.

## Built

- **Offline Windows SAPI Voice Synthesis ([connectors.py](../../backend/core/connectors.py), [connector_routes.py](../../backend/api/connector_routes.py), [maus.js](../../frontend/maus.js))**:
  - Implemented `synthesize_local_sapi_wav()` via `System.Speech.Synthesis.SpeechSynthesizer` inside `powershell.exe -NoProfile -NonInteractive`, passing bounded text (`<= 1200` chars) via sanitized `PRIVATE_AGENT_TTS_*` env vars, verifying `RIFF` WAV headers, and failing closed (`501`) on non-Windows or unavailable hosts.
  - Added `POST /api/connectors/voice/synthesize` returning `audio/wav`.
  - Updated `speakText()` and `stopSpeech()` in `frontend/maus.js` to honor the active bot's `voice_profile` (`sapi` plays local WAV audio with browser Web Speech fallback; `none` mutes playback cleanly).
- **Responsive E2E & Docs ([test_phase5_e2e.py](../../tests/test_phase5_e2e.py), [CODEMAP.md](CODEMAP.md), [RUNNING.md](../RUNNING.md))**:
  - Verified live Windows `RIFF` WAV synthesis, direct CLI JSON commands (`--direct --json`), collapsible Chief of Staff `"Who did what"` delegation rendering, and mobile (`390x844`) collapsed sidebar overflow (`<= 1px`) in headless Edge.

## Verified

- **Full Python & Playwright regression (`.\.venv\Scripts\python.exe -m pytest -q`)**: `629 passed, 1 skipped, 4 warnings, 172 subtests passed` in `800.63s` (sole skip: `tests/test_packaging.py:62` Windows symlink privilege).
- **Frontend Node contract suite (`node --test tests\*.test.cjs`)**: `65 passed, 0 failed` (`14.05s`).
- **Static skills inventory (`.\.venv\Scripts\python.exe scripts\audit_skills.py`)**: `Static-only skill inventory: 141 skills` (`exit 0`).
- **Diagnostics (`.\.venv\Scripts\python.exe scripts\doctor.py --doctor`)**: `Verified runs.sqlite3(v0), hermes_sessions.sqlite3(v1)` (`PASS`, with `ollama WARN` offline).

## Explicitly not verified / Limits

- Audio speaker output was not played interactively in headless tests (verified WAV `RIFF` byte response from Windows `System.Speech` and audio playback wiring in JS).
- Cloud TTS profiles (`openai`, `elevenlabs`) remain key-gated and were not called over the network.
- User's uncommitted working-tree changes (`router.py`, `healing.py`, `orchestrator.py`, `app.js`, `index.html`, `atelier*.css`, `activity.*`, `icons/*`, `sw.js`, `THIRD_PARTY_NOTICES.md`, `smoke_*.py`, `test_privacy.py`, `repair-round1.test.cjs`, `docs/screenshots/*`) remain clean and verified alongside `feature/team-agent`.

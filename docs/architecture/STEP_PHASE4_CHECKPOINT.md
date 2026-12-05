# Phase 4: Messaging UI polish, Computer panel, Gateways, Connected Apps, CLI & Stdio MCP — checkpoint

2026-12-05. Branch `feature/team-agent`. All external gateway webhooks fail closed with HTTP `501` until configured (or `401` on bad HMAC/token signatures), connector secrets are write-only in DPAPI `CredentialStore`, and the stdio MCP control plane never bypasses exact-action approvals.

## Built

- **Connected Apps & DPAPI Secret Storage ([connectors.py](../../backend/core/connectors.py), [credentials.py](../../backend/core/credentials.py), [connector_routes.py](../../backend/api/connector_routes.py), [main.py](../../backend/api/main.py))**:
  - Extended `SECRET_FIELDS` with `slackSigningSecret`, `slackBotToken`, `composioApiKey`, `githubToken`, `linearToken`, and `elevenlabsApiKey`.
  - Exposed `/api/connectors` and `/api/connectors/{connector_id}/configure`, returning `{id, name, category, configured: bool}` without ever returning secret values.
- **Messaging Gateways ([slack_connector.py](../../backend/gateway/slack_connector.py), [discord_connector.py](../../backend/gateway/discord_connector.py))**:
  - `/webhook/slack`: supports URL challenge, verifies `X-Slack-Signature` (`v0=` HMAC-SHA256 + 300s timestamp replay window), fails closed (`501` unconfigured / `401` invalid), and bridges accepted events into the target MausBot channel via durable runs.
  - `/webhook/discord`: preserves `501` when unconfigured, verifies `X-Discord-Secret` / `Authorization: Bearer`, answers ping (`type: 1`), and bridges messages into the target MausBot channel.
- **Messaging UI, Live Computer Panel & Voice Profile Controls ([maus.js](../../frontend/maus.js), [maus.css](../../frontend/maus.css))**:
  - Added collapsible `<details class="maus-who-did-what">` cards for Chief of Staff `"Who did what"` synthesis messages.
  - Upgraded the Right Inspector `Bot` tab with live `Refresh` Computer workspace preview, per-bot Connected Apps checkboxes synced with `/api/connectors`, and per-bot `Voice Profile` selection (`browser`, `sapi`, `openai`, `elevenlabs`, `none`).
- **Headless CLI & Stdio MCP Control Plane ([cli.py](../../scripts/cli.py), [Start_Agent.bat](../../Start_Agent.bat), [mcp_stdio.py](../../backend/core/mcp_stdio.py))**:
  - Added `Start_Agent.bat --cli <doctor|bots|channels|connectors|send|run|rea|automations> [--direct] [--json]`.
  - Implemented `backend/core/mcp_stdio.py` (`initialize`, `tools/list`, `tools/call` for `list_bots`, `list_channels`, `list_connectors`, `list_automations`, `list_rea_cases`, `rea_inspect_binary` workspace-scoped, and `create_run` local-only queued without bypassing approvals).
  - Added [test_phase4_platform.py](../../tests/test_phase4_platform.py), extended [test_mausbot_browser.py](../../tests/test_mausbot_browser.py), and updated [CODEMAP.md](CODEMAP.md) / [RUNNING.md](../RUNNING.md).

## Verified

- **Headless CLI (`.\Start_Agent.bat --cli automations parse --sentence "Every Monday at 9am check logs" --json`)**: returned parsed `0 9 * * 1` cron payload (`exit 0`).
- **Full Python & Playwright regression (`.\.venv\Scripts\python.exe -m pytest -q`)**: `626 passed, 1 skipped, 4 warnings, 172 subtests passed` in `336.77s` (sole skip: `tests/test_packaging.py:62` Windows symlink privilege).
- **Frontend Node contract suite (`node --test tests\*.test.cjs`)**: `65 passed, 0 failed` (`11.02s`).
- **Static skills inventory (`.\.venv\Scripts\python.exe scripts\audit_skills.py`)**: `Static-only skill inventory: 141 skills` (`exit 0`).
- **Diagnostics (`.\.venv\Scripts\python.exe scripts\doctor.py --doctor`)**: `Verified runs.sqlite3(v0), hermes_sessions.sqlite3(v1)` (`PASS`, with `ollama WARN` offline).

## Explicitly not verified / Limits

- External live Slack/Discord SaaS webhook deliveries and Composer/Composio/ElevenLabs cloud API calls were tested locally via `TestClient` with signed/mocked settings rather than remote live accounts.
- `mcp_stdio.py` JSON-RPC handler (`handle_rpc_request`) was verified directly in unit tests; spawning a full interactive stdin/stdout child loop across an external MCP host was not run separately.
- User's uncommitted catalog/Atelier/activity/screenshot working-tree changes remain unstaged cleanly for explicit commit grouping if desired.

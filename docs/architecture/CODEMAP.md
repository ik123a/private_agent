# Private Agent Codebase Map (`docs/architecture/CODEMAP.md`)

Verified source map of `private_agent` on branch `feature/team-agent`. Every path, route, table, and flow below was inspected directly in the repository.

---

## 1. Backend Packages & Modules

### `backend/api/` (FastAPI Entrypoint, Security, Routers)
- `backend/api/main.py`: FastAPI application (`app`), CORS (`127.0.0.1:8002` / `localhost:8002`), startup/shutdown lifecycle (`cron_scheduler`, `run_store.recover_interrupted`, `plugin_manager`, `mcp_manager`, `preview_manager`), legacy routes (`/health`, `/api/models`, `/api/settings`, `/api/chat`, `/api/commands/{id}/approve|reject`, `/api/conversations`, `/api/memories`, `/api/documents`, `/api/notes`, `/api/tasks`, `/api/compare`, `/api/research`, `/api/skills`, `/api/media`, `/api/schedules`, `/api/subagents`), static mount (`/`, `/media`), and sub-router mounts.
- `backend/api/security.py`: `LocalSecurityMiddleware` — enforces loopback `Host` (`localhost`, `127.0.0.1`, `[::1]`), same-origin / non-cross-site headers, loopback peer or `Bearer` `PRIVATE_AGENT_API_TOKEN`, `POST /api/session` HttpOnly SameSite=Strict session cookie, security headers, and strict CSP (`default-src 'self'`).
- `backend/api/run_routes.py`: `run_router` (`/api/runs/*`) — durable `RunStore` + `RunEngine` lifecycle, child worker creation/results (`/children`), exact-action approvals (`/approval`), SSE streaming (`/stream`), capability registry (`/capabilities`), and tool schemas (`/tools`).
- `backend/api/artifact_routes.py`: `build_artifact_router` (`/api/artifacts/*`) — immutable multi-version artifact inspection, version creation, restore, downloads, and opt-in QuickJS/WASM preview activation.
- `backend/api/mcp_routes.py`: `build_mcp_router` (`/api/mcp/*`) — loopback HTTP MCP server registration, connect/disconnect, and tool catalogue inspection.
- `backend/api/preview_assets.py`: Dedicated cookie-free preview listener (`127.0.0.2`) serving bounded preview assets when `PRIVATE_AGENT_ARTIFACTS_ENABLED=true` and `PRIVATE_AGENT_PREVIEWS_ENABLED=true`.
- `backend/api/orchestrator_routes.py`: `orchestrator_router` (`/api/orchestrator/*`) — task routing & lifecycle endpoints (fail-closed if unsupported execution).
- `backend/api/hermes_routes.py`: `hermes_router` (`/api/hermes/*`) — slash command dispatcher (`/api/hermes/slash`), personalities, `SOUL.md`/`MEMORY.md`/`USER.md` file editor, workspace context discovery (`AGENTS.md`/`CLAUDE.md`/`.private_agent/CONTEXT.md`), FTS5 session search & summarization, memory nudges, context compression, skills & proposal approvals, Kanban board, terminal backends, and workspace files.
- `backend/api/automation_routes.py`: `automation_router` (`/api/automations/*`, `/api/import/*`) — Phase 2 cron + one-sentence natural-language automations and external agent config importer (`claude-code`, `codex`, `cursor`, `hermes`, `openclaw`).
- `backend/api/rea_routes.py`: `rea_router` (`/api/rea/*`) — Phase 3 workspace-scoped REA investigation cases, evidence/limitations static inspection endpoints, and host CLI status check.
- `backend/api/connector_routes.py`: `connector_router` (`/api/connectors/*`) — Phase 4 Connected Apps & Gateway credential registry backed by write-only DPAPI storage (`backend/core/connectors.py`).
- `backend/api/maus_routes.py`: `maus_router` (`/api/maus/*`) — legacy/extended MausBot triggers (`/hooks/{slug}`), BotMRR Markdown v2 playbooks, and legacy permission/thread helpers.
- `backend/api/team_routes.py`: `team_router` (`/api/contexts`, `/api/bots/*`, `/api/channels/*`, `/api/packages/*`) — Phase 1 multi-bot contacts roster, workspace contexts, channel members, durable `/api/runs` dispatch & Chief of Staff `create_child` delegation, auto decision-model routing, `/api/channels/{id}/stream` SSE fan-in, and Phase 6 curated team package discovery/installation.
- `backend/bots/builtin/chief_of_staff.md`: Built-in Chief of Staff persona (`SOUL.md`-style instructions) seeded into `chief` (`persona_md`).

### `backend/core/` (Runtime, Storage, Providers, Security)
- `paths.py`: Early `.env` load (`override=False`), `PROJECT_ROOT`, `RESOURCE_ROOT`, auto-created `DATA_DIR`, `FRONTEND_DIR`, `PLUGINS_DIR`, `workspace_root()`.
- `credentials.py`: Windows DPAPI `CredentialStore` (`data/credentials.dat`) for `SECRET_FIELDS`; `load_settings()` merges `data/settings.json` + decrypted secrets without returning plaintext secrets to API clients.
- `runs.py`: Durable `RunStore` + `RunEngine` (`STATES`: `QUEUED`, `PLANNING`, `RUNNING`, `VERIFYING`, `RECOVERING`, `PAUSED`, `BLOCKED`, `WAITING_FOR_APPROVAL`, `WAITING_FOR_EXTERNAL_RESOURCE`, `COMPLETED`, `FAILED`, `CANCELLED`), bounded concurrency & budgets, parent-child delegation DAG, atomic checkpoints/events.
- `approval_policy.py`: Shared 15-minute `APPROVAL_TTL_SECONDS` and `approval_is_current()` admission checks.
- `action_protocol.py` & `tool_receipts.py`: Pydantic action validation, `ToolReceipt`, `ToolFailure`, digest verification.
- `tool_registry.py`: `ToolRegistry` scoped to `workspace_root()`, blocking `.git`, `.env*`, credential extensions, symlinks/reparse points. Four base tools (`read_file`, `list_files`, `write_file`, `git_status`) when `hermes_tools_enabled=False`; opt-in Hermes + MausBot tools when `hermes_tools_enabled=True`; artifact & MCP tools when authorized.
- `execution_model.py`, `providers.py`, `provider_policy.py`, `router.py`, `ollama_adapter.py`: Model routing, provider adapters (Ollama local, NVIDIA NIM 1M-context catalog, OpenAI, Anthropic, Together, Custom), routing policies (`local_only`, `balanced`, `nvidia_only`, `selected_model`, `custom_chain`).
- `capabilities.py` & `capability_probe.py`: SQLite capability records (`verification_status`: `unverified`, `configured`, `probed`) & shared 20-request probe budget.
- `streaming.py`, `stream_transport.py`, `stream_redaction.py`: Bounded SSE/NDJSON frame parser, provisional `FinalStringProjector`, `TurnAssembler`, and secret stream redaction.
- `artifact_models.py`, `artifact_schema.py`, `artifact_service.py`, `artifact_store.py`, `artifact_visuals.py`: Immutable artifact versioning, chart/diagram schemas, quotas.
- `mcp_client.py`: Loopback-only HTTP MCP client (`VERSION = '2025-03-26'`, `Draft202012Validator` checked subset, never spawns child processes).
- `scheduler.py` & `backend/scheduler/cron_service.py`: `CronScheduler` (interval jobs) and `AutomationService` (5-field cron expressions, one-sentence NLP parser `parse_nl_schedule`, missed-run coalescing, durable `RunEngine` dispatch).
- `terminal_backends.py`: Multi-backend approved terminal runner (`powershell` default on Windows, plus optional `docker`, `wsl`, `ssh`).
- `rea_tools.py`: Phase 3 workspace-scoped REA static analyzers (`inspect_binary` for PE/COFF/.NET CLR/ELF/Mach-O, `extract_strings`, `inspect_package` for ZIP/APK/ASAR/JS/firmware entropy, `inspect_web_capture` for HAR/DOM with header redaction, and `ReaStore` in `rea.sqlite3`).
- `connectors.py` & `mcp_stdio.py`: Phase 4 DPAPI-backed Connected Apps catalog (`github`, `slack`, `discord`, `linear`, `composio`, `elevenlabs`, `rea`) returning `configured` booleans only, plus stdio JSON-RPC 2.0 MCP control plane (`python -m backend.core.mcp_stdio`).
- `orchestrator.py`, `healing.py`, `command_manager.py`, `subagents.py`, `documents.py`, `media.py`, `research.py`, `research_evidence.py`, `notes_tasks.py`, `plugin_manager.py`, `preview_sessions.py`, `goal_acceptance.py`: Legacy chat agent loop, error healing, command approval queue, worker threads, workspace docs, FLUX/Cosmos media, research reports, notes/tasks, plugin skill discovery, preview origins.
- `hermes_memory.py`, `hermes_sessions.py`, `hermes_skills.py`, `hermes_runtime.py`: Hermes curated `§`-delimited `MEMORY.md`/`USER.md` + `SOUL.md` + `AGENTS.md`/`CLAUDE.md`/`.private_agent/CONTEXT.md` discovery, FTS5 search across chats & channel messages + `summarize_session`, `memory_nudges`, skill draft/patch self-improvement proposals, 15 personalities, `PersistentTodoStore`, context compressor, and `KanbanBoard`.
- `maus_bot.py` & `team_packages.py`: `MausBotStore` for bot contacts, per-bot sandboxes, department channels, `@mention`/auto decision routing, permission broker + allow rules, SHA-256 webhook triggers, and secret-scrubbed BotMRR Markdown v2 playbooks, plus Phase 6 `list_team_packages` / idempotent `install_team_package` from `backend/bots/packages/*.md`.
- `ads.py`, `licensing.py`, `persona.py`, `refusal.py`, `subscription.py`, `model_registry.py`, `lifecycle_manager.py`, `task_router.py`, `sequential_orchestrator.py`: Licensing/persona helpers and orchestration catalog/router modules.

### `backend/agents/`, `backend/gateway/`, `backend/memory/`
- `backend/agents/`: `base.py`, `github_agent.py`.
- `backend/gateway/`: Signed/authenticated Slack & Discord webhook channel bridges: `slack_connector.py` (`/webhook/slack`, HMAC-SHA256 `X-Slack-Signature` verified), `discord_connector.py` (`/webhook/discord`, bearer/`X-Discord-Secret` verified; both return HTTP `501` if unconfigured).
- `backend/memory/`: `local_store.py` (SQLite `lessons` table), `vector_store.py` (`MemoryStore` backed by Chroma in `chroma_db/`).

---

## 2. API Routes Inventory

- **Core & Session**: `GET /health`, `POST /api/session` (handled by `LocalSecurityMiddleware`), `GET /api/models`, `GET|POST /api/settings`, `GET /api/git/status`, `GET /api/git/diff`.
- **Legacy Chat & Commands**: `POST /api/chat` (SSE), `POST /api/commands/{command_id}/approve`, `POST /api/commands/{command_id}/reject`, `GET|POST /api/conversations`.
- **Durable Runs (`/api/runs`)**: `GET|POST /api/runs`, `GET /api/runs/tools`, `GET|PUT /api/runs/capabilities`, `GET /api/runs/{run_id}`, `GET /api/runs/{run_id}/events`, `GET /api/runs/{run_id}/stream` (SSE), `POST /api/runs/{run_id}/approval`, `POST /api/runs/{run_id}/rpc` (read-only loopback tool RPC during `execute_code`), `POST /api/runs/{run_id}/{pause|resume|cancel|start}`, `GET|POST /api/runs/{parent_id}/children`, `GET /api/runs/{run_id}/pending-artifact`.
- **Artifacts (`/api/artifacts`)**: `GET /api/artifacts`, `GET /api/artifacts/capabilities`, `GET /api/artifacts/{identifier}`, `GET|POST /api/artifacts/{identifier}/versions`, `GET /api/artifacts/{identifier}/versions/{version}`, `GET /api/artifacts/{identifier}/versions/{version}/download`, `POST /api/artifacts/{identifier}/versions/{version}/preview`, `POST /api/artifacts/{identifier}/restore`.
- **MCP (`/api/mcp`)**: `GET|POST /api/mcp/servers`, `DELETE /api/mcp/servers/{server_id}`, `POST /api/mcp/servers/{server_id}/connect|disconnect`, `GET /api/mcp/servers/{server_id}/tools`.
- **Hermes (`/api/hermes`)**: `GET /api/hermes/status`, `GET /api/hermes/commands`, `POST /api/hermes/slash`, `GET|POST /api/hermes/memory`, `GET|PUT /api/hermes/memory/files`, `GET /api/hermes/memory/nudges`, `POST /api/hermes/memory/pending/{pending_id}/{decision}`, `GET /api/hermes/context-files`, `GET /api/hermes/terminal-backends`, `GET|PUT /api/hermes/soul`, `GET /api/hermes/personalities`, `POST /api/hermes/personality`, `GET /api/hermes/sessions/search`, `POST /api/hermes/sessions/summarize`, `GET /api/hermes/sessions/{session_id}`, `GET /api/hermes/insights`, `POST /api/hermes/context/metrics|compress`, `GET|POST /api/hermes/skills`, `GET /api/hermes/skills/proposals`, `POST /api/hermes/skills/proposals/{proposal_id}/{approve|reject}`, `GET /api/hermes/skills/{name}`, `POST /api/hermes/skills/{name}/{action}`, `GET|PUT /api/hermes/todos`, `GET|POST /api/hermes/kanban`, `PATCH|DELETE /api/hermes/kanban/{task_id}`, `POST /api/hermes/kanban/{task_id}/dispatch`, `GET /api/hermes/workspace/files|file`.
- **Automations & Importer (`/api/automations`, `/api/import`)**: `GET|POST /api/automations`, `POST /api/automations/parse`, `PATCH|DELETE /api/automations/{id}`, `POST /api/automations/{id}/{toggle|run}`, `GET /api/automations/{id}/history`, `POST /api/import/{preview|apply}`.
- **REA Static Analysis & Connectors (`/api/rea`, `/api/connectors`)**: `GET /api/rea/status`, `GET|POST /api/rea/cases`, `GET|DELETE /api/rea/cases/{case_id}`, `POST /api/rea/cases/{case_id}/inspect`, `GET /api/connectors`, `POST /api/connectors/{connector_id}/configure`, `POST /api/connectors/voice/synthesize` (Windows SAPI offline WAV).
- **Team & Channels (`/api`, `team_routes.py`)**: `GET|POST /api/contexts`, `PATCH|DELETE /api/contexts/{context_id}`, `GET|POST /api/bots`, `GET|PATCH|DELETE /api/bots/{bot_id}`, `POST /api/bots/{bot_id}/{model|duplicate|hide|pin|unread}`, `GET|POST /api/channels`, `GET|PATCH|DELETE /api/channels/{channel_id}`, `GET|POST /api/channels/{channel_id}/members`, `DELETE /api/channels/{channel_id}/members/{bot_id}`, `GET|POST /api/channels/{channel_id}/messages`, `GET /api/channels/{channel_id}/stream` (SSE fan-in), `GET /api/packages`, `POST /api/packages/{package_id}/install`.
- **MausBot Legacy/Triggers (`/api/maus`)**: `GET /api/maus/state`, `GET|POST /api/maus/bots`, `PATCH|DELETE /api/maus/bots/{bot_id}`, `POST /api/maus/bots/{bot_id}/duplicate`, `GET /api/maus/bots/{bot_id}/computer|export`, `GET|POST /api/maus/channels`, `PATCH|DELETE /api/maus/channels/{channel_id}`, `GET /api/maus/channels/{channel_id}/export`, `GET|DELETE /api/maus/threads/{thread_key}`, `POST /api/maus/route-preview`, `POST /api/maus/send`, `GET|POST /api/maus/approvals`, `POST /api/maus/approvals/{approval_id}/decide`, `GET|POST /api/maus/triggers`, `DELETE /api/maus/triggers/{trigger_id}`, `POST /api/maus/triggers/{trigger_id}/{toggle|rotate-secret|run}`, `POST /api/maus/hooks/{slug}`, `POST /api/maus/playbooks/{preview|import}`.
- **Documents, Memory, Notes, Tasks, Research, Media, Schedules, Subagents, Gateways**:
  - `/api/documents`, `/api/documents/ai-edit`, `/api/documents/{name}`
  - `/api/memories`, `/api/memories/search`, `/api/memories/stats`, `/api/memories/export`, `/api/memories/import`, `/api/memories/{memory_id}`
  - `/api/notes`, `/api/notes/{note_id}`, `/api/tasks`, `/api/tasks/{task_id}`
  - `/api/compare`, `/api/compare/vote`, `/api/compare/history`
  - `/api/research/start`, `/api/research/status/{task_id}`, `/api/research/reports`
  - `/api/media/generate-image`, `/api/media/generate-video`, `/api/media/gallery`
  - `/api/skills`, `/api/schedules`, `/api/schedules/{job_id}`, `/api/schedules/{job_id}/enabled`, `/api/schedules/{job_id}/occurrences/{occurrence_id}/{operation}`
  - `/api/subagents/{list|spawn|{agent_id}|{agent_id}/message}`
  - `/api/orchestrator/{catalog|execute|lifecycle|lifecycle/prepare|lifecycle/unload|route}`
  - `/webhook/slack`, `/webhook/discord`.

---

## 3. SQLite Databases & Tables

| Database file (under `DATA_DIR`) | Owner Module | Tables |
|---|---|---|
| `runs.sqlite3` | `backend/core/runs.py`, `scheduler.py`, `cron_service.py`, `artifact_schema.py` | `runs`, `events`, `schedule_jobs`, `schedule_occurrences`, `schedule_migrations`, `automations`, `automation_runs`, `artifact_schema`, `artifact_conversations`, `artifacts`, `artifact_versions`, `artifact_files`, `artifact_drafts`, `artifact_mutations`, `artifact_render_results`, `artifact_user_mutations` |
| `hermes_sessions.sqlite3` | `backend/core/hermes_sessions.py` (`user_version = 1`) | `sessions`, `session_messages`, `session_messages_fts` (FTS5 virtual table), `usage_events`, `memory_nudges`, `skill_patch_proposals` |
| `hermes_kanban.sqlite3` | `backend/core/hermes_runtime.py` | `kanban_tasks` |
| `mausbot.sqlite3` | `backend/core/maus_bot.py` (`user_version = 2`) | `contexts`, `bots`, `channels`, `channel_members`, `channel_messages`, `maus_messages`, `maus_approvals`, `maus_allow_rules`, `maus_triggers`, `maus_trigger_runs` |
| `rea.sqlite3` | `backend/core/rea_tools.py` (`user_version = 1`) | `rea_cases`, `rea_artifacts`, `rea_findings` |
| `model_capabilities.sqlite3` | `backend/core/capabilities.py` | `models` |
| `a2_probe_budget.sqlite3` | `backend/core/capability_probe.py` | `budget` |
| `local_memory.sqlite3` | `backend/memory/local_store.py` | `lessons` |

*(Semantic embeddings live in Chroma under `PRIVATE_AGENT_MEMORY_DIR` / `chroma_db/`, separate from transactional SQLite stores.)*

---

## 4. Frontend Modules (`frontend/`)

- `index.html` + `style.css` + `atelier-tokens.css` + `atelier.css` + `workspace.css` + `activity.css` + `artifact.css` + `hermes.css` + `maus.css` + `rea.css`: Static local UI stylesheets (zero external CDN URLs), dark/light Obsidian Atelier tokens, offline FontAwesome / Marked / DOMPurify / artifact bundles under `frontend/vendor/`.
- `security.js`: `window.privateAgentReady` session bootstrap & token/cookie prompt.
- `app.js`: Primary chat loop, model selector, Compare, Orchestrator, Documents, Notes/Tasks, Memory/Skills, Settings modal, Right Details panel tabs.
- `shell.js`: Accessible nav rail, `Ctrl/Cmd+K` command dialog, resizable right inspector (`280–560px`), focus trapping, code block copy buttons, narrow-screen collapse.
- `workspace.js`, `activity-state.js`, `activity.js`: Durable `/api/runs` control pane, Execution summary display (`Off|Compact|Standard|Verbose`), child worker drawer, SSE event reduction.
- `artifact-state.js`, `artifact-approval.js`, `artifact-editor.js`, `artifact-panel.js`, `artifact-integration.js`, `artifact-chat.js`: Bounded artifact task mode, immutable version editor/diff/restore, preview frame lifecycle.
- `hermes.js`: `/` slash command popover, `1M CTX` indicator, personality selector, standing goal & prompt queue strips, Right Inspector workspace file/diff browser & curated memory approvals, Command Center / Kanban & Cron / Skills & Soul overlays.
- `maus.js`: Sidebar Bots & Rooms roster + context menus, `#mausTargetBar` per-bot model switcher, inline Approval/Question/Trigger cards, offline Web Speech/Windows SAPI TTS & Mic dictation, Bot & Computer inspector tab, and Triggers/Webhooks & Playbooks overlay with one-click Curated Team Packages installer.
- `rea.js`: Right Inspector `REA` tab (`detailsTabBtn-rea`) for creating investigation cases, running static binary/package/strings/HAR inspections, and reviewing `Evidence`, `Imports & Strings`, and `Limitations`.
- `sw.js`: Service worker with explicit refresh notifications (never auto-reloads an active workspace).

---

## 5. Key Runtime & Security Flows

### SSE Event Contract (`/api/runs/{run_id}/stream`)
- Supports cursor resumption via `Last-Event-ID` or `?after=<id>`, emitting `id: <event.id>\ndata: <json>\n\n` plus `: heartbeat`.
- Clients deduplicate by `event.id`, group streaming `model_token` / `model_reasoning_delta` deltas by `payload.attempt_id` (provisional), and commit on `model_completed` / terminal snapshot events (`run_queued`, `planning_started`, `model_selected`, `model_retry`, `tool_requested`, `approval_required`, `tool_started`, `tool_completed`, `tool_failed`, `permission_denied`, `approval_expired`, `protocol_failed`, `provider_failed`, `provider_rate_limited`, `checkpoint_saved`, `run_paused`, `run_blocked`, `run_completed`, `run_failed`, `run_cancelled`, `run_interrupted`).
- `/api/chat` provides a separate legacy SSE stream (`{"draft": ..., "final_response": ..., "pending_command": ..., "done": true}`).

### Exact-Action Approval Flow
- **Durable Runs (`runs.py`)**: Mutating tools (`write_file`, `patch_file`, `memory_manage`, `skill_manage`, `maus_delegate`, `artifact_create/update`, and every `mcp_call`) pause in `WAITING_FOR_APPROVAL` with a 15-minute `APPROVAL_TTL_SECONDS` expiry enforced by `approval_is_current()` before dispatch; `POST /api/runs/{id}/approval` approves/rejects by exact `action_id` and digest.
- **Legacy Chat (`command_manager.py`)**: Shell proposals halt and surface `pending_command` until `/api/commands/{id}/approve|reject`.
- **MausBot Broker (`maus_bot.py`)**: Bot actions under `access_mode='ask'` create persistent `maus_approvals` inline cards (`allow`, `always_allow` allowlist, `deny`, or `answer`), optionally chaining approved legacy `CommandManager` commands.

### MCP Server Registration Path
- `POST /api/mcp/servers` validates strict loopback HTTP URLs (`endpoint_url`: `http://127.0.0.1:<port>` or `[::1]`, no remote hosts, credentials, or query strings).
- `POST /api/mcp/servers/{id}/connect` opens an in-task `httpx` JSON RPC session (`initialize`, `notifications/initialized`, `tools/list`), validates tool schemas via `checked_schema()`, stores schema SHA-256 digests (`mcp_servers.json` + in-memory catalogue), and gates every invocation behind durable approval.

### Memory & Skills System
- **Semantic Memory**: Chroma vector DB (`backend/memory/vector_store.py`) + SQLite `lessons` (`local_store.py`).
- **Curated Hermes Memory & Persona**: `MEMORY.md` / `USER.md` (`backend/core/hermes_memory.py`, `§`-delimited + threat scanner + optional write gate), `SOUL.md` & 15 personalities (`hermes_runtime.py`), and FTS5 transcript search (`hermes_sessions.py`).
- **Skills**: `hermes_skill_engine` reads `data/hermes_skills/`, `plugins/skills/`, and `data/generated_skills/`; static offline audit via `scripts/audit_skills.py`.

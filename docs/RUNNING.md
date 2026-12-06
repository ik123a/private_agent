# Running Private Agent

## Interactive artifacts (F1-F5, opt-in)

Set PRIVATE_AGENT_ARTIFACTS_ENABLED=true before starting the backend to enable
immutable artifacts in its existing runs.sqlite3. Set PRIVATE_AGENT_PREVIEWS_ENABLED=true
as a separate opt-in for restricted previews. Both default false. Keep the main
server bound to 127.0.0.1 using the startup instructions below. Preview assets use
a separate lazy cookie-free127.0.0.2 listener.
Generated JavaScript executes only in bounded QuickJS/WASM with a finite broker.
There is no unrestricted browser-JavaScript fallback or runtime CDN.

In Chat, select **Artifact task**, choose a model and enter a text task. Ordinary
chat remains on its existing path when this option is off. The mode is saved per
conversation. Cloud source disclosure requires its own checkbox; workspace-file
access is a separate permission and is not implied. Attachments are not supported
by this bounded composer mode. Local-only routing remains the default.

Creation and model updates require exact source approval in task activity. Open
an artifact from its metadata card: Code is the default; Preview starts explicitly.
Supported structured charts: bar/line/scatter with point/legend interactions.
Structured diagrams offer node selection and fit controls. Guest dashboards can
use only the closed chart/diagram data bridge; library APIs/plugins/imports and
raw SVG/Mermaid are not accepted. Export image is an explicit parent command.

Edit source, Save new version, Version, Compare and Restore preserve immutable
history. Conflicts retain the in-memory draft. Restore requires confirmation and
creates another version. Save, switching history and reload never start a preview.
Drafts are not autosaved: closing/reloading discards unsaved editor text. Copy
source copies the current editor file when editing. Downloads use the selected
saved version; image export uses the first live visual in a multi-visual dashboard.
File/type/title/source quotas remain enforced; title/type identity stays fixed in
this bounded source editor. No automatic merge, deletion or quota pruning.

At narrow widths, Conversation/Artifact tabs preserve the mounted composer;
returning to Conversation stops the preview. Desktop artifact width is separate
from Context width and leaves at least360px for chat; maximum artifact width960px.
Metadata heads reconcile on focus, including edits after a run completes. Selected
version references restore without fetching/executing source automatically.

API clients use POST /api/runs with allow_artifacts and a synchronized conversation_id.
Optional artifact_ids grant existing ID scopes; artifact_references:[{artifact_id,
version}] additionally bounds source reads to selected revisions (and versions
created by that run). Typed create/read/update reuse the existing runner. Direct
user POST /api/artifacts/{id}/versions and /restore require expected_version and
request_id; confirmed restore appends. Authenticated JSON/source/ZIP responses
remain no-store/nosniff; no artifact delete or publishing endpoint exists.

Limits:8 files,16KiB/file,32KiB/version,48KiB canonical arguments,96KiB body,
depth12,100 artifacts/conversation,1000/workspace,50 versions/artifact,
256MiB retained source/drafts and2GiB shared-database refusal threshold. Committed
drafts remain retained and count toward quota. Artifact-enabled turns withhold
provisional source-bearing output; non-artifact streaming remains unchanged.

Trusted assets and dependency notices are under frontend/vendor/artifacts.
Rebuild with node scripts/preview_probe/build-production.mjs after changing preview
source; dependency acquisition is separate and must be authorized. Lockfile and
manifest retain exact provenance. The pinned flowchart/dagre-only Mermaid build
excludes unused renderers/ELK; dependency updates require reviewing its allowlist.

Rollback: stop backend, turn the two flags off, restart, and retain all data.
Re-enable with a compatible schema2 build to retrieve versions. Do not downgrade
to a schema1-only binary or drop tables. Exported source executes outside this
isolation if opened elsewhere; downloads are never opened automatically here.

Verification/limits: architecture/STEP_F2_CHECKPOINT.md, STEP_F3_CHECKPOINT.md,
STEP_F4_CHECKPOINT.md and STEP_F5_CHECKPOINT.md. Headless visibility tests exercise
real handlers through synthetic signals, not native OS background throttling.
No manual preview, universal no-egress, browser/VM zero-day, cross-browser,
frozen-executable, multi-tab conversation conflict or real-provider certification.

## Step E Workspace

The vanilla workspace uses Obsidian Atelier dark/light themes. Search workspace
opens command navigation (also Ctrl/Cmd K). Research opens the existing Documents
research tab; Models opens the existing searchable selector. No model probe or
inference runs from those navigation actions. Existing custom themes are retained.

Chat code blocks have copy controls, including restored conversations. Scrolling
away from the bottom keeps the reading position when a new message arrives.
The composer remains in the flex layout above the viewport edge.

The context-panel toggle opens real system/task/memory context. Its left resize
handle supports pointer drag, Left/Right arrows and Home/End; width is stored at
280-560px. Narrow screens use an overlay; mobile navigation collapses without
overwriting the desktop preference. Escape closes Settings and open menus;
Settings keeps keyboard focus inside while open. Artifacts use their own explicit Preview action and preserve the Context width. See architecture/STEP_E_CHECKPOINT.md
for workspace verification scope and limits.

## Step C Activity

Agent Workspace displays the run's collapsible Execution summary. Display mode
is Off, Compact, Standard or Verbose; mandatory approvals/errors remain visible.
Pause, Resume, Interrupt and exact-action approvals use existing backend routes.
Copy diagnostics omits private conversation history and provider reasoning.

In Chat, Run task opens the existing run form for review. Starting from Chat
returns to that run's monitor; Open in chat attaches an existing workspace run.
The composer remains usable and the last monitored task restores on reload.
Legacy Chat/Agent send behavior stays on /api/chat; detailed activity requires
a durable run, not invented telemetry for old requests.

Allow provider reasoning at task creation is disabled without exact-model
capability/display permission. Provider reasoning visibility in the panel is
separate and defaults off. Only real authorized reasoning deltas are shown.
Effort controls are hidden because the backend cannot apply effort settings.
No live model or capability was verified by C. See architecture/SLICE_2_C.md.

## Step B Streaming

POST /api/runs now accepts streaming=true (default) and
allow_provider_reasoning=false (default). Streaming also requires an
evidence-backed streaming=supported capability for the exact provider/model.
Unknown capabilities use non-streaming; no probe or network test runs at startup.
Do not label a capability live-probed without actual provider evidence.

Consume /api/runs/{id}/stream with Last-Event-ID (or after query cursor).
Deduplicate by event.id, group model deltas by payload.attempt_id, and treat
delta text as provisional until model_completed. Committed final_response
replaces provisional text. Replay does not restart work. Step C now provides
the activity projection without replacing legacy chat/provider paths.

Pause/cancel closes the in-flight provider HTTP stream. A browser disconnect
only detaches that subscriber; use the existing run controls to stop execution.
Uncertain interrupted tool effects remain blocked for inspection. Reasoning
needs both capability/display permission and explicit per-run opt-in. It is
never mixed into tool arguments. Details: architecture/SLICE_2_B.md.

## Slice 2 / A2 explicit capability probes

Offline implementation is available; live NVIDIA verification is deferred.
No model has been selected for evaluation. Probes never run at app startup.
The opt-in CLI captures inherited NVIDIA_API_KEY presence before any backend
imports; it does not use dotenv/protected storage to substitute that prerequisite.
Do not paste credentials into the command line or chat.

```powershell
python scripts/probe_models.py --provider nvidia --allow-network --list-models
python scripts/probe_models.py --provider nvidia --allow-network --model EXACT_PROVIDER_ID
```

Use exact provider IDs, without the runtime nvidia/ prefix. At most three
explicit models per invocation; no auto-selection. Listing and probe requests
share data/a2_probe_budget.sqlite3, capped at 20 across invocations including
failures. No retries on rate limits. Results go to docs/evals/a2_probe.json and
per-model evidence to data/model_capabilities.sqlite3. A failed probe can have
partial evidence; inspect checks, not just verification_status=probed.

Custom runtime uses settingBaseCustom and CUSTOM_API_KEY (then protected
settingKeyCustom). Credential-bearing configured destinations require an exact
settingTrustedCustomEndpoints entry. HTTPS is required except explicit loopback
HTTP. Custom CLI probes require --provider custom --base-url URL; --key-env
accepts an environment-variable NAME, never a secret value. Redirects and
environment proxies are disabled. See architecture/SLICE_2_A2.md for limits.

## Slice 2 / A1 NVIDIA configuration

The default routing policy is unchanged. Explicitly select NVIDIA Only in
Agent Workspace, or create a run with routing_policy=nvidia_only and a model
ID of nvidia/<exact provider model ID>. Selecting a family does not select a
different provider: NVIDIA may host many families. No model is auto-downloaded
or inferred tool-capable by name. Model IDs and base URLs remain configurable.

The task sends your entered goal to the selected provider. The separate Allow
workspace content for this task checkbox authorizes workspace observations;
without it, cloud file/directory/Git reads are blocked before execution.
Writing a new file still requires its own exact-action approval. Legacy chat
requires allow_private_context=true to attach memory/history to a cloud task.

NVIDIA_API_KEY is read from the environment first, then the existing protected
credential configuration. Never put keys in goals, model records or source.
The default endpoint is https://integrate.api.nvidia.com/v1/chat/completions.
settingBaseNvidia overrides its base; nonstandard HTTPS destinations additionally
require an exact entry in settingTrustedNvidiaEndpoints to receive credentials.

GET /api/runs/capabilities lists configured records. PUT accepts a full
ModelCapabilities record with provider, exact model_id, evidence_source and
verification_status=configured. Unspecified capabilities remain unknown.
Set native_tool_calling=supported only with actual supporting evidence; manual
configuration is labeled configured, not a successful capability probe.
No native-capable production model is seeded. A2 provides explicit probes.

Custom Fallback Chain accepts explicit same-provider IDs. A different cloud
provider is never silently selected. The API's allow_cross_provider_fallback
permission does not imply that a compatible adapter exists; unsupported
structured cross-provider chains fail closed in A1. HTTP 429 never triggers a
fallback to evade quotas; resume is gated by the provider's Retry-After.

No live-model verification was performed in A1 or the offline A2 continuation.

## Windows Launch, Environment & Diagnostics

From PowerShell in the project directory:

```powershell
# 1. Create and populate the virtual environment (once)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Verify environment readiness (Python, venv, requirements hash, Node, Ollama, SQLite, port 8002, DPAPI)
.\Start_Agent.bat --doctor

# 3. Launch Private Agent at http://127.0.0.1:8002/
.\Start_Agent.bat
```

`Start_Agent.bat` resolves Python in strict order: `.venv\Scripts\python.exe`, then `py -3.10`, then `python` on `PATH`, auto-creating `data/` before running `scripts/preflight.py` (or `scripts/doctor.py --doctor` when `--doctor` is passed). `.env` is loaded automatically in `backend/core/paths.py` (`override=False`) before any runtime path, token, or feature flag (`PRIVATE_AGENT_DATA_DIR`, `PRIVATE_AGENT_WORKSPACE`, `PRIVATE_AGENT_API_TOKEN`, `PRIVATE_AGENT_ARTIFACTS_ENABLED`, `PRIVATE_AGENT_PREVIEWS_ENABLED`, `PRIVATE_AGENT_ALLOW_HOST_COMMANDS`) is read, without overriding explicit shell variables. No dependency installation occurs automatically during startup or build.

### Desktop mode

Run `.\Start_Agent.bat --desktop` with port 8002 free. The notification-area
icon opens the browser workspace. Use **Ctrl+Alt+Space** or double-click the
icon. The icon menu still works if another application owns the shortcut.
**Exit Private Agent** shuts down the local server. Start desktop mode manually
when you need it.

Use **Agent Workspace → Start run** or the terminal assistant to ask the
configured model to open Calculator, Notepad, or File Explorer. Approve the
specific app in the pending action. The launch receipt records whether Windows
accepted the process launch. Window visibility depends on the Windows session.

### Terminal mode

With the server running, use `.\Start_Agent.bat --terminal` from a second terminal.
It defaults to NVIDIA Nemotron and uses the server's `NVIDIA_API_KEY` or saved
NVIDIA credential. Pass `--model` to select another NVIDIA model. Each entered
task starts its own durable run. Approval requires typing `yes` for the displayed action.
`/follow ID`, `/resume ID`, and `/cancel ID` control saved runs. During a run,
Ctrl+C detaches the terminal from that run. Use `/quit` to close the terminal
client. The terminal uses the same local session endpoint as the browser.

### Draft a plan

Choose **Plan** in Agent Workspace or type `/plan GOAL` in the terminal. The
model can inspect permitted workspace files and return proposed steps. Pending
actions that would make changes are blocked in Plan mode. On a completed plan,
**Use plan** copies the goal and proposed steps into an editable Run draft.
**Start run** submits that draft as a separate task with its own approvals.
For scripts, pass `--mode plan` to `Start_Agent.bat --cli run --goal "…"`.

### Include workspace files

In **Workspace files**, browse the server's workspace or enter a relative path.
A task captures the first 1,000 characters of up to four UTF-8 files and keeps
those excerpts when it resumes. Open **Workspace evidence** beside the result
in Chat or Agent Workspace to inspect the captured text and its SHA-256 digest.
Select **Allow workspace content to selected providers** before submitting
files to a cloud model.

In the terminal, use `/file PATH` to add a file to the next task and `/files`
or `/clear-files` to review or clear the selection. For scripted runs, repeat
`--workspace-file PATH` for each file. Pass `--allow-workspace-content` with
the selected cloud model and routing policy when the task needs cloud access.
Use `/evidence ID` to inspect the contents captured for a saved run.

### Branch a saved task

Choose **Branch task** on a saved task to open a draft with its goal. Edit the
draft and submit it to start a new run. The new run links to its source and
starts with fresh approvals and tool state. **Use plan** also records its source.
In the terminal, use `/branch ID GOAL` or pass `--from-run ID` to the scripted
run command. **View source task** opens the source from a branch.

After a restart, workspace inspections with a matching interrupted receipt
can resume explicitly. If a tool's effect is uncertain, open **Inspect
unresolved tool action** to see the tool and its arguments in the workspace.
The terminal prints the same information on a blocked task.

### Find a task or command

Press **Ctrl+K** or **Cmd+K** to search commands and the latest 100 tasks by
goal, run ID, mode, or status. Use the arrow keys to select a result and
**Enter** to open it. Opening a task shows its saved activity.

To run `doctor.py` directly with JSON output:

```powershell
.\.venv\Scripts\python.exe scripts\doctor.py --json
```

To use a different port:

```powershell
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8003
```

## Execution and privacy
Default model traffic is local-only. Configure Ollama and enter its actual
installed model identifier (ollama/your-model) in Agent Workspace. The example
llama3.2 is not downloaded or guaranteed installed by this project.

In Agent Workspace, **Routing for this task** controls the current draft.
Choose **Save as default** to also change the routing default used by Chat and
new tasks. A new run asks for its own workspace disclosure permission. API run
requests may specify fallback models explicitly. Local-only runs accept Ollama
IDs only.
Provider availability and advertised catalog metadata are not benchmark results.

The browser and terminal load full arguments for the pending action before
offering approval. Long or multiline input appears in a scrollable preview.
Artifact requests use **Review source** in the browser.
Filter **Task history** by **Needs approval**, **In progress**, or **Blocked**
to find tasks that need attention.

Set PRIVATE_AGENT_WORKSPACE to choose the permitted filesystem root. New-file
writes require approval and cannot overwrite files. Protected application state,
credential files and linked paths are excluded. General host shell execution
is disabled unless PRIVATE_AGENT_ALLOW_HOST_COMMANDS=true is explicitly set.
That switch enables approved legacy host commands; it is NOT an OS sandbox.

PRIVATE_AGENT_API_TOKEN optionally requires a bearer token for bootstrap/clients.
The browser asks once and retains only an HttpOnly session cookie. Remote peers
require the configured token even if they send a localhost Host header. Remote
hosting/TLS/reverse-proxy deployment is not certified; retain loopback binding.

Saved provider keys use Windows DPAPI in data/credentials.dat. They are not
returned by the settings API. Existing browser keys migrate after a successful
protected save. Existing plaintext settings migrate on save; .env remains an
explicitly supported credential source and is never removed. On other OSes use
environment credentials; protected persistence currently fails closed.

PRIVATE_AGENT_DATA_DIR and PRIVATE_AGENT_MEMORY_DIR select isolated state paths.
Existing default data and chroma_db paths are preserved. Do not copy a DPAPI
file to a different Windows account expecting it to decrypt there.

## Verification
Install requirements-dev.txt for test/build tooling. Then:

```powershell
python -m pytest -q
node --test tests\*.test.cjs
python scripts\audit_skills.py
python scripts\smoke_workspace.py
```

## Hermes & MausBot Surfaces (Obsidian Atelier)

- **Hermes Learning Loop & Automations (`/api/hermes/*`, `/api/automations/*`, `/api/import/*`, `scripts/import_agent.py`)**: `/` composer slash-command autocomplete, Command Center (`/insights`, FTS5 cross-session search across chats and channels, `/api/hermes/sessions/summarize`), `Kanban & Cron` overlay with one-sentence natural-language automation builder (`POST /api/automations/parse` + `/api/automations`) and 7-day calendar strip, `Skills & Soul` overlay with `MEMORY.md`/`USER.md`/`SOUL.md` file editor, detected workspace context files (`AGENTS.md`, `CLAUDE.md`, `.private_agent/CONTEXT.md`), autonomous skill drafts (`>=8` tool calls or `>=3` tools) and failure-triggered `SKILL.md` diff approval cards (`/api/hermes/skills/proposals`), `PRIVATE_AGENT_MEMORY_NUDGE_INTERVAL` (default `10` tool calls), `execute_code` read-only loopback RPC (`POST /api/runs/{id}/rpc`), multi-backend approved `run_terminal` (`powershell` default on Windows, optional `docker`, `wsl`, `ssh`), and `scripts/import_agent.py --from claude-code|codex|cursor|hermes|openclaw [--dry-run]`.
- **MausBot, Team Channels & Curated Packages (`/api/contexts`, `/api/bots/*`, `/api/channels/*`, `/api/packages/*`, `/api/maus/*`)**: Sidebar **Bots & Rooms** contact roster filtered by Context pills (`All`, `Work`, `Personal`, custom contexts) and `Hidden (N)` toggle, right-click/`...` 7-action bot context menu (`Pin`, `Mark unread`, `Edit profile & Computer`, `Duplicate`, `Copy conversation ID`, `Hide`, `Delete` with confirm), durable channel dispatch (`POST /api/channels/{id}/messages` -> `/api/runs` + Chief of Staff `create_child` delegation with `"Who did what"` synthesis), `@handle` mention routing, optional local `<4B` decision-model routing (`settingUseDecisionModel`, `settingDecisionModel`, default `ollama/qwen2.5:3b` with <500ms lead fallback), `GET /api/channels/{id}/stream` SSE fan-in (`event.id` dedupe & `attempt_id` provisional grouping), mid-conversation model switching (`POST /api/bots/{id}/model`, recording a system notice in the channel), inline Permission Broker cards, Schedule/Webhook triggers, BotMRR Markdown v2 playbooks, and built-in **Curated Team Packages** (`backend/bots/packages/*.md`: `engineering-sprint`, `reverse-engineering-lab`, `research-desk`) installable idempotently via `GET /api/packages`, `POST /api/packages/{id}/install`, or the Playbooks overlay. Seeded bots and packages default to local Ollama (`local_only` / `ollama/qwen2.5:3b`); built-in Chief of Staff persona lives in `backend/bots/builtin/chief_of_staff.md`.
- **REA Static Analysis (`/api/rea/*`, Right Inspector `REA` tab)**: Workspace-scoped evidence-first inspection (`rea_inspect_binary` for PE/COFF/.NET CLR/ELF/Mach-O headers, `rea_strings_search` for ASCII/UTF-16LE offset extraction, `rea_inspect_package` for ZIP/APK/ASAR/JS/firmware entropy, `rea_inspect_web_capture` for HAR/DOM snapshots with sensitive header redaction, and `rea_save_finding` behind exact-action approval). Every result explicitly reports SHA-256 evidence and limitations and enforces workspace containment + cloud disclosure consent.
- **Gateways, Connected Apps, Headless CLI & Stdio MCP (`/api/connectors/*`, `/webhook/*`, `Start_Agent.bat --cli`, `backend.core.mcp_stdio`)**: Signed Slack (`slackSigningSecret`, `X-Slack-Signature`) and Discord (`discordBotToken`, `X-Discord-Secret`) webhooks forward messages into `general` (or `settingSlackChannelId` / `settingDiscordChannelId`) as durable runs and fail closed with HTTP `501` until configured; DPAPI connector secrets never leave the backend (`configured` boolean only); Bot Inspector includes live Computer preview refresh, Voice profile (`browser`, `sapi` via local `POST /api/connectors/voice/synthesize` WAV synthesis, `openai`, `elevenlabs`, `none`), Connected Apps toggles, and collapsible `"Who did what"` delegation cards; headless CLI runs via `.\Start_Agent.bat --cli <doctor|bots|channels|connectors|send|run|rea|automations> [--direct] [--json]` and stdio MCP via `.\.venv\Scripts\python.exe -m backend.core.mcp_stdio`. See `docs/architecture/CODEMAP.md` for the full route and SQLite schema inventory.

The browser smoke uses installed Microsoft Edge and Playwright, temporary state,
a simulated loopback model provider and actual filesystem tools. It does not
demonstrate a real language model. Screenshots are in docs/screenshots.
Windows asyncio requires loopback sockets; a restricted execution sandbox can
hang before async tests begin. Run the test process with authorized loopback
access. Tests use temporary stores, not real conversations or memories.

## Packaging
Install requirements-dev.txt, then run python build.py. The spec enumerates
frontend and plugin resources without bundling user data/.env. This session
tests resource enumeration but does not certify a standalone executable.

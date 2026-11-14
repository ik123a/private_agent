## Current research update — 2026-11-06

Background research now retains bounded search snippets with URLs, retrieval times and hashes; rejects no-evidence or invalid-reference completion; and exposes retained sources safely. These are search snippets, not visited source pages. Citation checks do not verify claim truth. Legacy reports remain unverified; inline-chat research and durable background recovery remain partial. See [the current checkpoint](architecture/STEP_RESEARCH_EVIDENCE_R1.md) and [evidence](architecture/RESEARCH_EVIDENCE_R1.json). Historical audit/checkpoint narratives below are superseded for this bounded slice.

## Post-audit repair round1 — current state

Current registry: **138 capabilities**. Implementation: 97 IMPLEMENTED, 26 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 70 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 53 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. Counts are computed from JSON, not passing-test totals. No live model/provider or individual skill workflow certification.

Full Python/browser: **276 passed, 1 skipped, 5 warnings in 285.82s**. Full Node: **73 passed, 0 failed**. Final source snapshot: **177 files**, unchanged since final full-run start.

The seven requested defect groups are repaired or truthfully unavailable. Browser profiles are persistent labels with shared backend state. Output checks verify specified file/artifact results; answer-only completion does not certify the goal. Multiple tabs, PDF export, sharing and structured research sections remain unavailable. See [the current checkpoint](architecture/STEP_REPAIR_R1_CHECKPOINT.md) and [current capability matrix](architecture/COMPLETE_CAPABILITY_MATRIX.md). The original audit narrative below describes the historical pre-repair state and is superseded for these specific findings.

---

# What Private Agent can actually do

Audit finalized 2026-11-06. This describes the current dirty working tree, not a roadmap. No production code, tests, security settings or real user data were changed. No cloud inference, commits, pushes or publishing occurred. All fixture checks use disposable local state. Full per-capability source references and evidence are in [the matrix](architecture/COMPLETE_CAPABILITY_MATRIX.md), [machine registry](architecture/COMPLETE_CAPABILITY_MATRIX.json), and [evidence bundle](architecture/CAPABILITY_VERIFICATION_EVIDENCE.json).

## Executive summary

Unique capabilities: **138**. Implementation: 90 IMPLEMENTED, 25 PARTIAL, 3 MOCKED, 8 BROKEN, 9 MISSING, 3 DISABLED.

Verification: 0 LIVE VERIFIED, 59 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 54 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 10 FAILED VERIFICATION.

Counts are generated from `COMPLETE_CAPABILITY_MATRIX.json`. The two status axes are independent. There is no completion percentage. Individual skill packages and UI variants are not inflated into separate working integrations.

Zero UNVERIFIED registry rows means the listed implementation behavior was at least inspected; it does **not** mean every real deployment works. All seven provider/media health records and all141 individual skill workflows remain UNVERIFIED in their separate inventories. A SOURCE VERIFIED integration is not an executed integration.

Discovery covers **84 registered route objects**, one middleware session endpoint, **10 typed tool definitions**, **361 UI control/variant rows**, and **141 SKILL.md files**. Registration/enumeration is source coverage, not proof of successful execution.


### Verification by category

- **Artifacts (11)**: 11 INTEGRATION VERIFIED.
- **Autonomy (3)**: 2 INTEGRATION VERIFIED, 1 FAILED VERIFICATION.
- **Configuration (1)**: 1 INTEGRATION VERIFIED.
- **Conversation (5)**: 3 INTEGRATION VERIFIED, 2 SOURCE VERIFIED.
- **Developer/internal (3)**: 3 SOURCE VERIFIED.
- **Documents (5)**: 1 INTEGRATION VERIFIED, 2 SOURCE VERIFIED, 2 FAILED VERIFICATION.
- **Durable execution (6)**: 6 INTEGRATION VERIFIED.
- **Frontend and preferences (12)**: 2 INTEGRATION VERIFIED, 8 SOURCE VERIFIED, 2 FAILED VERIFICATION.
- **Git (4)**: 3 SOURCE VERIFIED, 1 INTEGRATION VERIFIED.
- **MCP (6)**: 5 INTEGRATION VERIFIED, 1 SOURCE VERIFIED.
- **Media (5)**: 4 SOURCE VERIFIED, 1 FAILED VERIFICATION.
- **Memory (7)**: 7 SOURCE VERIFIED.
- **Model comparison (2)**: 1 SOURCE VERIFIED, 1 INTEGRATION VERIFIED.
- **Models and routing (16)**: 3 SOURCE VERIFIED, 7 UNIT VERIFIED, 6 INTEGRATION VERIFIED.
- **Notes and tasks (2)**: 2 INTEGRATION VERIFIED.
- **Plugins and gateways (6)**: 6 SOURCE VERIFIED.
- **Research (8)**: 5 SOURCE VERIFIED, 3 FAILED VERIFICATION.
- **Scheduling (4)**: 4 INTEGRATION VERIFIED.
- **Security (5)**: 4 INTEGRATION VERIFIED, 1 SOURCE VERIFIED.
- **Skills (9)**: 4 UNIT VERIFIED, 4 SOURCE VERIFIED, 1 INTEGRATION VERIFIED.
- **Streaming (1)**: 1 INTEGRATION VERIFIED.
- **Subagents (4)**: 3 INTEGRATION VERIFIED, 1 SOURCE VERIFIED.
- **Terminal (3)**: 1 INTEGRATION VERIFIED, 1 SOURCE VERIFIED, 1 FAILED VERIFICATION.
- **Tools (6)**: 4 INTEGRATION VERIFIED, 2 SOURCE VERIFIED.
- **Windows and developer tooling (4)**: 4 UNIT VERIFIED.

## A. What is Private Agent?

A local web application with the Obsidian Atelier workspace, a Python API, model adapters, persistent conversations and documents, a bounded durable agent engine, interval scheduling, approved loopback MCP tools, and isolated immutable artifacts. It also contains older chat/XML-agent paths, partly wired settings, research/media integrations and instruction packages. These paths have different guarantees. It is a functional local agent harness with demonstrated controlled workflows; real model intelligence and every advertised interface have not been demonstrated.

## B. What can I do with it right now?

With an allowed working model configured, use chat for explanations and conversation continuity, or Agent Workspace for explicit durable tasks. Type “Read source.py in the approved workspace and explain its function.” The controlled audit actually read a file in chunks, inspected Git status, requested approval to create report.txt, reopened persisted state, approved the same action and verified the resulting bytes (`AUD-WORKFLOW-001`). The decisions were scripted; the model's ability to devise them is unverified.

Use “Create report.txt with this text in my approved workspace” for a new file, review exact approval, then inspect the receipt. Existing-file modification is not a typed tool. “List files in this directory” is bounded and nonrecursive. “Inspect Git status” is read-only. “Search every file for TODO” and “Patch this existing project” have no dedicated typed implementation today.

Document/note/task CRUD and comparison votes were freshly exercised against actual disposable filesystem managers. This proves persistence code, not every UI path. Model comparison, AI document revision, memory and research need separate real-model/environment verification. Do not rely on currently broken document tabs, duplicate, research export/share/sections or spawn modal buttons.

When artifact flags are enabled, “Create an interactive bar chart from these values” or “Build a flowchart of this process” can enter validated immutable artifact workflows. Controlled end-to-end tests demonstrate creation, interactive rendering, exact approved updates, version conflict detection, history/restore, conversation cards and downloads. Real model source generation is not live certified.

For schedules, “Run this local task every interval” uses the schedule form/API rather than expecting chat to create schedules automatically. Scheduled occurrences use the same durable RunEngine: one occurrence identity, exact approval, no same-job overlap, cancellation, retained history and explicit recovery. After restart, inspect and resume paused work; blocked uncertain effects need inspection.

## C. What does each workspace section do?

- **Chat:** stored conversations, model selection, prompt modes/templates, attachment forwarding, session search/filter/export/continue. Legacy chat emits progress SSE and a final buffered answer; durable task streams provide provider token events. Templates currently insert escaped newline text.
- **Agent Workspace / Activity:** bounded typed tasks, plan/action/event display, exact approvals, pause/resume/cancel, durable replay and artifact context. A COMPLETED label is a model claim, not independent proof that the user's goal was met.
- **Models / comparison:** provider catalogue, capability configuration/probes, comparison requests and vote history. Catalogue labels and health of the backend process do not establish provider readiness.
- **Research:** background task/status/report paths plus search/snippet and synthesis code; several report/start controls are broken. No end-to-end citation correctness or contradiction detection is proven.
- **Documents:** markdown/text CRUD and AI revision APIs plus USER.md/MEMORY.md documents. Several tab/duplicate controls lack handlers. Saving a file named MEMORY.md does not prove automatic semantic-memory ingestion.
- **Notes/tasks:** local CRUD, note colors, task priority/completion; manager persistence freshly verified.
- **Memory / Brain:** Chroma lesson storage, listing/filter/search/edit/import/export code. Several Brain controls do nothing and Audit all skills reports canned health. This is not a reliable readiness dashboard.
- **Skills / plugins:** browse installed instructions; exact-name legacy activation loads registered text. Executable files are not automatically safe available tools. Individual workflows remain unverified.
- **Media Studio / gallery:** NVIDIA image/video request paths, gallery and Desktop copies, and a still-image pan/zoom fallback. Cosmos successful-response persistence is broken; no actual cloud generation was run.
- **Artifacts:** validated HTML apps, markdown, code, structured charts/diagrams, restricted dashboards, source/download/history/editor/restore/conversation panels; flags required. Guest JavaScript stays in the restricted VM.
- **Settings:** provider credentials/base URLs, global instructions, schedules, guarded MCP registration, themes and display preferences. Backend settings persistence is real; several dedicated local saves/backup/profile/proxy/updater/folder controls overstate their effect. Eight settings panels and bounded mobile layout were probed, not every action.
- **Other/developer:** read-only Git routes, terminal requests behind default-disabled host execution, authenticated OpenAPI/API docs, source launcher, packaging configuration and probe CLIs. Slack/Discord execution and GitHub remote operations are not working integrations.

## D. What can the agent do on my computer?

The ten typed definitions are read_file, list_files, write_file, git_status, mcp_list_servers, mcp_list_tools, mcp_call, artifact_create, artifact_read and artifact_update. Actual exposure depends on context/configuration. UTF-8 file reads are workspace-contained, bounded and paginated (5 MB file maximum, 3,000 characters per page); listings cap at 200 entries. New-file writes are exclusive-create and SHA256 verified, require an existing parent directory and exact approval, and cannot overwrite source files. Protected paths such as traversal, .env and .git/config were rejected in fresh fixtures.

There is no typed repository text search, project patch tool, Git mutation or general desktop/browser-control tool. The legacy Git API uses process cwd rather than the same workspace contract and ignores error codes. Terminal requests create in-memory pending approvals; host subprocess execution is off unless explicitly enabled. It is not an OS sandbox. A concurrent legacy approval race can execute twice when enabled; only a mocked executor was used to reproduce it. Pending terminal requests do not survive restart. Do not use unrestricted host execution as a substitute for safe typed capabilities.

## E. How intelligent and autonomous is it?

Proven deterministic mechanics include sequential typed tools, stored plans/observations, budgets, bounded protocol/error recovery, cancellation of actual worker requests, durable exact approvals, independent concurrent runs and restart replay. Scheduled tasks reuse that engine. Controlled tests cover approval after restart, overlap prevention and blocking uncertain side effects without replay. Different jobs may progress independently; one job's nonterminal occurrence prevents overlap. Legacy interval records are retained and disabled for review, not silently executed.

The engine accepts model-provided plans and actions; it has not demonstrated general intelligent task decomposition, good tool choice, replanning or long-horizon problem solving with a real model. Native multi-call batches are rejected. Subagent spawn/follow-up/cancel/result paths have controlled tests, but UI launch is broken, legacy parent delegation uses NVIDIA default, and saved subagents are not durably hydrated/recovered. It is not a unified durable parallel supervisor.

Completion is a concrete limitation: a scripted answer claiming to create a nonexistent file was accepted as COMPLETED (`AUD-SEMANTIC-001`). File-tool receipts verify bytes; arbitrary model claims do not. Retry is bounded and conservative: uncertain writes/MCP effects block, rather than being repeated. Restart does not automatically resume every task. Approval and budget stops are intended intervention points, not autonomous progress failures.

## F. Which AI models can I use?

Source supports Ollama, NVIDIA, OpenAI, Anthropic and custom OpenAI-compatible endpoints. Actual configured endpoints and secret values were intentionally not inspected; all real provider health is **UNVERIFIED**. Local-only routing defaults constrain allowed destinations; selecting a cloud model requires the corresponding explicit policy/credential configuration. Scheduled model execution currently uses local Ollama.

- **Ollama:** local tag discovery; legacy completion and structured NDJSON/native-tool path. Controlled wire fixtures verify stream parsing and capability gates; actual local model/download/readiness/context capacity unknown. Legacy endpoint behavior has limitations detailed in MODEL-005.
- **NVIDIA:** legacy completions/discovery and capability-gated structured OpenAI-compatible tools/SSE/reasoning fields; credential destination trust for alternate structured endpoints. Synthetic transport evidence only.
- **OpenAI:** legacy completion adapter with unit evidence. Do not assume the full durable native-tool/stream path merely because the legacy provider exists.
- **Anthropic:** legacy completion adapter with unit evidence; same scope distinction. No real Claude call verified.
- **Custom compatible:** legacy completion plus capability-gated structured tools/SSE and JSON-action fallback; compatibility depends on actual protocol evidence and endpoint configuration.
- **DeepSeek, GLM and other family labels:** may be available through compatible hosts/catalogues; names/icons are not independent adapters or verified model compatibility. No family intelligence benchmark was run.

Structured capability records require evidence and have explicit probes; fabricated capability claims are rejected in tests. Reasoning display is separately consented/gated, ephemeral and redacted. Reasoning-effort and structured-output metadata are not fully implemented dispatch controls. Cancellation/retry/fallback are route-specific, bounded behavior, not cross-provider guarantees. Provider-by-provider endpoint defaults, feature fields, context/retry limitations and verification are in the JSON provider_details; a backend health response is not model health.

## G. What can it remember?

Conversations are JSON-persisted and controlled browser tests verify restoration. Durable runs/events/approvals, schedule occurrences, artifact versions, documents/notes/tasks and comparison votes have separate storage. Backend settings use server persistence; browser layout/theme preferences use localStorage. Environment profiles are not real durable isolated profiles today.

Chroma code stores/retrieves lessons with metadata and semantic search and exposes memory CRUD/import/export. Those memory workflows are source verified here: embedding cache, first offline startup, restart retrieval and telemetry/network behavior were not freshly demonstrated. A persistent directory alone does not prove usable retrieval. Legacy orchestration skips history/memory for cloud unless private-context permission allows it, but configured global/system instructions still enter the prompt; do not treat that permission as stripping every custom instruction. USER.md/MEMORY.md documents are not automatically guaranteed prompt context.

## H. What can it create?

Demonstrated with controlled local components: text documents/notes/tasks, new workspace files with exact approval, immutable artifacts and new artifact versions. Artifact types are html_app, markdown, code, chart and diagram. Charts support bar/line/scatter; structured diagrams and dashboard event bridges are interactive. These are constrained renderers and a restricted QuickJS VM, not arbitrary web development with imported packages/network access. Source edits use optimistic version checks; restore appends a version with confirmation. Model updates require exact approval and preserve earlier bytes.

Research-report synthesis/save exists but evidence attribution is partial. AI document editing/comparison need working providers. Image generation and still-animation fallback exist but are not live verified. A still-image pan/zoom is not equivalent to a generative video model. Cosmos successful-response code returned a media URL/gallery record without creating its file in the audit fixture; do not rely on that branch until repaired.

## I. What integrations work?

The guarded MCP client actually initializes, discovers paginated tools, validates supported schemas, and calls exactly approved tools against controlled loopback HTTP servers. Registration persists but restart stays disconnected. It supports a JSON HTTP protocol subset (2025-03-26), not arbitrary stdio/remote/SSE transports, sampling, roots, elicitation or full Streamable HTTP interoperability. A successful receipt proves protocol completion; it cannot prove a server's claimed external effect. The server keeps its own host/network authority.

Skills are instruction packages: 141 SKILL.md files, 139 accepted loader entries and 140 direct-child dashboard entries. The root/child AlphaFold normalized-name collision explains the difference. 102 are instruction-only; 39 contain executable assets. Zero individual practical skill workflows were verified. General discovery/selection/quarantine tests do not certify every integration. All packages, dependencies, reference candidates and host-tool mismatches are listed individually in the skills inventory. humanizer was preserved.

Local Git status was exercised through the typed dispatcher. GitHub remote operations are unavailable; Slack challenge handling is partial and Slack/Discord event execution unavailable. Plugin downloading and automatic dependency installation are intentionally disabled. No real browser-computer automation integration was demonstrated or found in the bounded source scope.

## J. What does not work yet?

The reproduced failures are concurrent terminal approval serialization, Cosmos file persistence, profile reload persistence, template line breaks, and missing document/research/subagent UI globals. Semantic goal completion can be falsely claimed. Brain/skill health and frontend-error acknowledgement include canned behavior. Backend working APIs should not be mistaken for functional buttons.

Partial areas include traceable research, persistent subagent recovery, legacy Git correctness, memory statistics, provider effort/output controls, context/vision paths and settings save/backup/proxy/updater/folder behavior. Missing areas include typed project search/patch/Git mutations, general MCP transports, GitHub/Slack/Discord agent execution and OS/network containment. Disabled abilities include host commands by default, plugin downloading and dependency installation. See every status/requirement separately in the matrix; not every partial capability is broken in every scenario.

## K. What limitations should I know?

Authentication/session, Host/Origin checks, workspace containment, exact durable approvals, publication redaction, immutable storage and restricted artifact isolation have specific automated evidence. They are application protections, not complete security certification. Recognized secret fields use Windows DPAPI; ordinary files, environment variables and custom text have different protections. Loopback trust is an operational assumption, not process isolation. Approved tools and servers can have outside authority. Skill/MCP/research text remains untrusted prompt input.

Artifact flags default false and require explicit enablement. Preview bounds include limited source/assets, VM time/memory and disposal. Actual deployment flag state is unknown. Headless browser tests exercise visibility handlers with synthetic events; native hidden/background-tab behavior is not fully verified. Browser/VM exploits and downloaded source opened outside the preview are outside certified scope.

One backend owner is assumed for the scheduler/run engine; no multi-process distributed execution guarantee. Interval schedules coalesce missed times and retain history; they are not calendar cron. External exactly-once side effects are not guaranteed. Cancellation cannot roll back provider/server effects. Frozen Windows installation/startup and actual offline embedding/provider readiness remain unverified.

## L. What would make it substantially more capable?

1. Atomically serialize legacy terminal approvals; then persist/verify Cosmos bytes and repair dead document/research/spawn controls. Remove fake health/logging success claims.
2. Define task acceptance evidence so completed means more than a final model sentence; capture research sources and verify citations/claims.
3. Unify provider-correct delegation with durable child recovery/result collection, preserving tested cancellation and uncertain-effect stops.
4. Add bounded workspace text search and hash-based approved patches, then narrowly scoped Git operations, rather than expanding host access.
5. Make settings/profile/backup contracts honest and durable; select a few skills for actual host-compatible workflow verification and repair loader collisions/references.
6. With explicit authorization, verify a real local model and offline memory environment, then selected real provider/model configurations. Do not infer readiness from labels or synthetic tests.

These are proposed development priorities, not changes made or authorized by this audit.

## Complete grouped ability inventory

**Artifacts**

- ART-001: Immutable artifact creation — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-002: Artifact source/metadata browsing and download — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-003: Versioned source edits and conflict handling — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-004: Restore and compare artifact versions — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-005: Model-driven selected artifact updates — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-006: Conversation artifact cards and task restoration — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-007: Restricted HTML/CSS/JavaScript preview — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-008: Interactive charts — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-009: Interactive structured diagrams — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-010: VM-only interactive dashboards — IMPLEMENTED; INTEGRATION VERIFIED.
- ART-011: Preview disposal and resource limits — IMPLEMENTED; INTEGRATION VERIFIED.

**Autonomy**

- RUN-002: Store plan and choose sequential actions — IMPLEMENTED; INTEGRATION VERIFIED.
- RUN-008: Concurrent independent runs — IMPLEMENTED; INTEGRATION VERIFIED.
- RUN-009: Goal completion claims — PARTIAL; FAILED VERIFICATION.

**Configuration**

- SYS-001: Authenticated backend settings persistence — IMPLEMENTED; INTEGRATION VERIFIED.

**Conversation**

- CHAT-001: Ordinary chat and bounded legacy agent mode — IMPLEMENTED; INTEGRATION VERIFIED.
- CHAT-002: Conversation storage and reload — IMPLEMENTED; INTEGRATION VERIFIED.
- CHAT-003: Legacy chat progress SSE — PARTIAL; INTEGRATION VERIFIED.
- CHAT-004: Prompt-engineer instruction mode — IMPLEMENTED; SOURCE VERIFIED.
- CHAT-005: Legacy attachment/vision request forwarding — PARTIAL; SOURCE VERIFIED.

**Developer/internal**

- SYS-002: Backend process health — IMPLEMENTED; SOURCE VERIFIED.
- SYS-003: Frontend error acknowledgement — MOCKED; SOURCE VERIFIED.
- SYS-004: OpenAPI and interactive API documentation — IMPLEMENTED; SOURCE VERIFIED.

**Documents**

- DOC-001: Markdown/text document CRUD — IMPLEMENTED; INTEGRATION VERIFIED.
- DOC-002: AI document revision — IMPLEMENTED; SOURCE VERIFIED.
- DOC-003: Profile/system markdown documents — IMPLEMENTED; SOURCE VERIFIED.
- DOC-006: Document tab controls — BROKEN; FAILED VERIFICATION.
- DOC-007: Duplicate document — BROKEN; FAILED VERIFICATION.

**Durable execution**

- RUN-001: Create bounded durable tasks — IMPLEMENTED; INTEGRATION VERIFIED.
- RUN-003: Exact action approval and rejection — IMPLEMENTED; INTEGRATION VERIFIED.
- RUN-004: Pause, resume and cancellation — IMPLEMENTED; INTEGRATION VERIFIED.
- RUN-005: Restart recovery and replay — IMPLEMENTED; INTEGRATION VERIFIED.
- RUN-006: Execution budgets and bounded protocol recovery — IMPLEMENTED; INTEGRATION VERIFIED.
- RUN-007: Uncertain side-effect protection — IMPLEMENTED; INTEGRATION VERIFIED.

**Frontend and preferences**

- UI-001: Navigation, settings tabs and command search — IMPLEMENTED; INTEGRATION VERIFIED.
- UI-002: Theme presets, custom colors and import/export — IMPLEMENTED; INTEGRATION VERIFIED.
- UI-003: Sidebar and context layout preferences — IMPLEMENTED; SOURCE VERIFIED.
- UI-004: Prompt templates — PARTIAL; FAILED VERIFICATION.
- UI-005: Session search, date filter, export and continuation — IMPLEMENTED; SOURCE VERIFIED.
- UI-006: Environment profiles — BROKEN; FAILED VERIFICATION.
- UI-007: Settings backup and restore — PARTIAL; SOURCE VERIFIED.
- UI-008: Backend connection, proxy and updater preferences — PARTIAL; SOURCE VERIFIED.
- UI-009: Profile instructions and toolset preference save flows — PARTIAL; SOURCE VERIFIED.
- UI-010: Brain configuration and selection controls — MOCKED; SOURCE VERIFIED.
- UI-011: Folder picker workspace indicator — PARTIAL; SOURCE VERIFIED.
- UI-013: Activity presentation and copy preferences — IMPLEMENTED; SOURCE VERIFIED.

**Git**

- GIT-001: Legacy Git status/branch API — PARTIAL; SOURCE VERIFIED.
- GIT-002: Legacy Git diff API — PARTIAL; SOURCE VERIFIED.
- GIT-003: Typed Git mutations — MISSING; SOURCE VERIFIED.
- TOOL-004: Inspect Git status through typed dispatcher — IMPLEMENTED; INTEGRATION VERIFIED.

**MCP**

- MCP-001: Register and retain loopback MCP endpoints — IMPLEMENTED; INTEGRATION VERIFIED.
- MCP-002: Connect and discover MCP tools — IMPLEMENTED; INTEGRATION VERIFIED.
- MCP-003: Invoke approved MCP tools and collect responses — IMPLEMENTED; INTEGRATION VERIFIED.
- MCP-004: Reject stale/invalid MCP calls — IMPLEMENTED; INTEGRATION VERIFIED.
- MCP-005: Disconnect/remove MCP connections — IMPLEMENTED; INTEGRATION VERIFIED.
- MCP-006: General MCP transports and server capabilities — MISSING; SOURCE VERIFIED.

**Media**

- MEDIA-001: NVIDIA image generation — PARTIAL; SOURCE VERIFIED.
- MEDIA-002: Cosmos NIM video response persistence — BROKEN; FAILED VERIFICATION.
- MEDIA-003: Still-image pan/zoom video fallback — PARTIAL; SOURCE VERIFIED.
- MEDIA-004: Media gallery/preview — IMPLEMENTED; SOURCE VERIFIED.
- MEDIA-005: Media Desktop copy — IMPLEMENTED; SOURCE VERIFIED.

**Memory**

- MEM-001: Chroma lesson persistence/retrieval — IMPLEMENTED; SOURCE VERIFIED.
- MEM-002: Memory list/filter — IMPLEMENTED; SOURCE VERIFIED.
- MEM-003: Memory CRUD — IMPLEMENTED; SOURCE VERIFIED.
- MEM-004: Memory semantic search — IMPLEMENTED; SOURCE VERIFIED.
- MEM-005: Memory import/export — IMPLEMENTED; SOURCE VERIFIED.
- MEM-006: Memory statistics — PARTIAL; SOURCE VERIFIED.
- MEM-007: MemoryAgent compatibility bridge — IMPLEMENTED; SOURCE VERIFIED.

**Model comparison**

- DOC-004: Parallel model comparison — IMPLEMENTED; SOURCE VERIFIED.
- DOC-005: Comparison vote history — IMPLEMENTED; INTEGRATION VERIFIED.

**Models and routing**

- MODEL-001: Model catalogue/discovery — IMPLEMENTED; SOURCE VERIFIED.
- MODEL-002: NVIDIA legacy completions — IMPLEMENTED; UNIT VERIFIED.
- MODEL-003: OpenAI legacy completions — IMPLEMENTED; UNIT VERIFIED.
- MODEL-004: Anthropic legacy completions — IMPLEMENTED; UNIT VERIFIED.
- MODEL-005: Ollama legacy completions — PARTIAL; UNIT VERIFIED.
- MODEL-006: Custom legacy completions — IMPLEMENTED; UNIT VERIFIED.
- MODEL-007: Provider-scoped routing policy — IMPLEMENTED; UNIT VERIFIED.
- MODEL-008: Bounded legacy recovery — IMPLEMENTED; UNIT VERIFIED.
- MODEL-009: Evidence-backed capability registry — IMPLEMENTED; INTEGRATION VERIFIED.
- MODEL-010: Structured NVIDIA/custom turns — IMPLEMENTED; INTEGRATION VERIFIED.
- MODEL-011: NVIDIA/custom SSE transport — IMPLEMENTED; INTEGRATION VERIFIED.
- MODEL-012: Ollama NDJSON/native adapter — IMPLEMENTED; INTEGRATION VERIFIED.
- MODEL-013: Provider reasoning isolation/display — IMPLEMENTED; INTEGRATION VERIFIED.
- MODEL-014: Reasoning-effort/structured-output controls — PARTIAL; SOURCE VERIFIED.
- MODEL-015: Provider health reporting — PARTIAL; SOURCE VERIFIED.
- MODEL-016: Explicit capability probes — IMPLEMENTED; INTEGRATION VERIFIED.

**Notes and tasks**

- NOTE-001: Notes CRUD/colors — IMPLEMENTED; INTEGRATION VERIFIED.
- NOTE-002: Task CRUD/completion/priority — IMPLEMENTED; INTEGRATION VERIFIED.

**Plugins and gateways**

- PLUGIN-001: Local plugin discovery — IMPLEMENTED; SOURCE VERIFIED.
- PLUGIN-002: Repository plugin ZIP downloads — DISABLED; SOURCE VERIFIED.
- PLUGIN-003: Automatic plugin dependency installation — DISABLED; SOURCE VERIFIED.
- PLUGIN-005: Slack challenge handshake — PARTIAL; SOURCE VERIFIED.
- PLUGIN-006: Slack/Discord event execution — MISSING; SOURCE VERIFIED.
- PLUGIN-007: GitHub remote operations adapter — MISSING; SOURCE VERIFIED.

**Research**

- RES-001: Background research lifecycle — PARTIAL; SOURCE VERIFIED.
- RES-002: Research planning and snippet gathering — PARTIAL; SOURCE VERIFIED.
- RES-003: Research synthesis/report persistence — PARTIAL; SOURCE VERIFIED.
- RES-004: Inline chat research — PARTIAL; SOURCE VERIFIED.
- RES-005: Standalone ResearchAgent — MOCKED; SOURCE VERIFIED.
- RES-006: Export research as Markdown/PDF — BROKEN; FAILED VERIFICATION.
- RES-007: Share research report — BROKEN; FAILED VERIFICATION.
- RES-008: Research report section switching — BROKEN; FAILED VERIFICATION.

**Scheduling**

- AUTO-001: Create, enable and archive schedules — IMPLEMENTED; INTEGRATION VERIFIED.
- AUTO-002: Atomic scheduled occurrences and overlap prevention — IMPLEMENTED; INTEGRATION VERIFIED.
- AUTO-003: Scheduled approvals, budgets and recovery — IMPLEMENTED; INTEGRATION VERIFIED.
- AUTO-004: Legacy schedule migration and history — IMPLEMENTED; INTEGRATION VERIFIED.

**Security**

- SEC-001: API session authentication and origin/host boundary — IMPLEMENTED; INTEGRATION VERIFIED.
- SEC-002: Credential vault and public settings filtering — IMPLEMENTED; INTEGRATION VERIFIED.
- SEC-003: Workspace/protected-path restrictions — IMPLEMENTED; INTEGRATION VERIFIED.
- SEC-004: Streaming redaction and bounded publication — IMPLEMENTED; INTEGRATION VERIFIED.
- SEC-005: OS/network sandbox or unrestricted computer agent — MISSING; SOURCE VERIFIED.

**Skills**

- SKILL-001: Recursive instruction catalogue and YAML discovery — IMPLEMENTED; UNIT VERIFIED.
- SKILL-002: Normalized collision rejection and exact activation — IMPLEMENTED; UNIT VERIFIED.
- SKILL-003: Legacy chat loads selected instructions — IMPLEMENTED; UNIT VERIFIED.
- SKILL-004: Dashboard catalogue matches activation catalogue — PARTIAL; SOURCE VERIFIED.
- SKILL-006: Generated skills quarantine and overwrite rejection — IMPLEMENTED; INTEGRATION VERIFIED.
- SKILL-007: Generated skill review/promotion and enforced metadata policy — MISSING; SOURCE VERIFIED.
- SKILL-008: Plugin download/dependency lifecycle — PARTIAL; SOURCE VERIFIED.
- SKILL-009: Offline static skill auditor — IMPLEMENTED; UNIT VERIFIED.
- SKILL-010: Per-skill executable/API capability verification — MISSING; SOURCE VERIFIED.

**Streaming**

- STREAM-001: Durable provider-token stream and activity — IMPLEMENTED; INTEGRATION VERIFIED.

**Subagents**

- SUB-001: Async subagent spawn/list — PARTIAL; INTEGRATION VERIFIED.
- SUB-002: Subagent follow-up — IMPLEMENTED; INTEGRATION VERIFIED.
- SUB-003: Subagent cancellation — IMPLEMENTED; INTEGRATION VERIFIED.
- SUB-004: Subagent persistence/recovery — PARTIAL; SOURCE VERIFIED.

**Terminal**

- TERM-001: Request and reject terminal operations — IMPLEMENTED; INTEGRATION VERIFIED.
- TERM-002: Opt-in host command execution — DISABLED; SOURCE VERIFIED.
- TERM-003: Concurrent terminal approval serialization — BROKEN; FAILED VERIFICATION.

**Tools**

- RUN-010: Typed action schemas and legacy adapter — IMPLEMENTED; INTEGRATION VERIFIED.
- TOOL-001: Read approved workspace files in chunks — IMPLEMENTED; INTEGRATION VERIFIED.
- TOOL-002: List approved workspace directory — IMPLEMENTED; INTEGRATION VERIFIED.
- TOOL-003: Create and verify a new workspace file — IMPLEMENTED; INTEGRATION VERIFIED.
- TOOL-005: Workspace text search tool — MISSING; SOURCE VERIFIED.
- TOOL-006: Existing project file modification — MISSING; SOURCE VERIFIED.

**Windows and developer tooling**

- DEV-001: Portable Windows source launcher — IMPLEMENTED; UNIT VERIFIED.
- DEV-002: PyInstaller build configuration — IMPLEMENTED; UNIT VERIFIED.
- DEV-003: Bundle resource/state separation — IMPLEMENTED; UNIT VERIFIED.
- DEV-004: Developer probe/smoke CLIs — IMPLEMENTED; UNIT VERIFIED.

## Evidence and reproducibility

Latest attributable checkpoint: **256 Python passed, 1 skipped, 5 existing warnings (681.90 seconds); 67 Node passed**. This supersedes the older 242-test checkpoint. All **171** recorded source hashes and all three checkpoint-log digests match. The full regression suite was not rerun because production source did not change. The evidence bundle lists each testcase; each matrix row maps only relevant source/tests/probes.

Fresh checks: actual disposable RunEngine/SQLite/read/Git/write with restart and exact approval; path rejection; unsupported completion claim; concurrent command approval using mocked executor; actual document/note/task/vote filesystem persistence; synthetic Cosmos successful-response persistence; and a disposable Edge desktop/390px browser probe with scripted local model and blocked external requests. Browser scope includes Documents command navigation, eight settings panels, theme reload, profile failure, template text and missing-global resolution. Zero page errors/external requests in the safe successful-action probe is not proof every control works. No real user-data stores, skills or host commands were executed. No provider live inference was attempted.

The skills inventory and UI audit give per-package/control details; the gaps report gives failure reproductions, severities, smallest proposed repairs and remaining security limitations. The graph was stale, so current source/AST and missed-range fallback supplied evidence; no formal exhaustive graph-completeness claim is made.

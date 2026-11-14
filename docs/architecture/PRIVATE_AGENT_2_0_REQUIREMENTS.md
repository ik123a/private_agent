# MASTER CODEX PROMPT — PRIVATE AGENT 2.0
## Upgrade the Existing Local-First AI Workspace into a Reliable Autonomous Agent Platform

### ROLE

You are acting as the principal software architect, senior full-stack engineer, AI agent systems engineer, security engineer, QA automation engineer, and technical reviewer for my existing project, **Private Agent**.

Your objective is to progressively transform the current application into **Private Agent 2.0**, a sophisticated local-first AI workspace capable of autonomous coding, bounded computer automation, advanced research, persistent memory, multi-agent orchestration, multimodal workflows, and verifiable task execution.

You must **implement functionality, not merely produce plans, mocks, placeholder buttons, or impressive-looking demonstrations**.

Work directly inside the existing repository.

**Repository location:**

`C:\Users\SKV\Desktop\private_agent`

Resolve the actual repository path at runtime. Do not assume that this path exists in every environment.

---

# PART 1 — NON-NEGOTIABLE ENGINEERING RULES

## 1. Preserve the Existing Application

The existing application already contains meaningful infrastructure.

Preserve, reuse, and extend:

- Python FastAPI backend
- HTML/CSS/vanilla JavaScript frontend
- Existing `RunEngine`
- Durable task execution
- Existing SQLite persistence
- Provider adapters and routing
- Ollama, NVIDIA, OpenAI, Anthropic, and custom provider support
- Authentication and credential handling
- MCP client architecture
- Tool registry and typed action protocol
- Subagent infrastructure
- Scheduling
- Artifact creation and restricted preview runtime
- Research evidence infrastructure
- Chroma-backed memory where usable
- Existing UI themes, layout, and design language
- Existing tests, audit records, and documentation

**Do not rewrite the application in React, Electron, Next.js, or another framework merely for convenience.**

New frameworks or execution environments are acceptable only for a specific, justified, isolated subsystem.

Prefer targeted changes over unnecessary rewrites.

Do not delete existing features to simplify implementation.

Do not silently change existing security defaults.

## 2. Treat the Audit as a Baseline, Not Ground Truth

The last supplied audit is dated November 6, 2026.

It reported:

- 138 tracked capabilities
- 98 implemented
- 25 partial
- 11 missing
- 3 disabled
- 1 mocked
- 0 live verified

These numbers are historical, not an assertion about the repository today.

Inspect the current source, tests, configuration, and documentation.

Classify each relevant capability as:

- Implemented
- Partial
- Missing
- Disabled
- Mocked
- Broken

Separately report verification as:

- Live verified
- Integration verified
- Unit verified
- Source verified
- Documented only
- Unverified
- Failed verification

A passing mock-based test must never be presented as live provider certification.

Do not inflate capability counts by splitting one behavior into meaningless entries.

## 3. Core Execution Principles

1. Local-first by default.
2. No unapproved cloud inference.
3. No unapproved external network traffic.
4. No provider API calls during offline test suites.
5. No unapproved shell execution on the host.
6. No unapproved Git push, publishing, or deployment.
7. No automatic dependency installation without authorization.
8. No automatic plugin downloads without authorization.
9. No silent modification of sensitive files.
10. No access outside explicitly authorized workspace roots.
11. No fabricated test outcomes or task success.
12. No unrestricted execution of model-generated code.
13. No hidden persistence of credentials or sensitive data.
14. No permission escalation through plugins, skills, subagents, or MCP.
15. No claims that sandboxing is complete without relevant adversarial verification.

Before modifying a file, inspect its current content and relevant dependencies.

Before destructive operations, preserve recoverable state and obtain the required approval.

Use scoped, auditable operations and explicit failure states.

## 4. Preserve Development History

Before making changes:

- Inspect `git status`.
- Identify pre-existing uncommitted changes.
- Do not discard or overwrite user modifications.
- Do not run destructive Git reset/clean operations.
- Avoid changing unrelated modules.
- Preserve existing reports and implementation history.
- Record modifications in a development ledger.
- Do not commit or push unless explicitly authorized.

Prefer working branches or isolated Git worktrees for substantial changes, but create them only when repository policy and user authorization permit.

---

# PART 2 — INITIAL REPOSITORY DISCOVERY

Start by inspecting the actual repository.

Prioritize the following known files where present:

### Core backend

- `backend/api/main.py`
- `backend/api/run_routes.py`
- `backend/api/security.py`
- `backend/core/runs.py`
- `backend/core/action_protocol.py`
- `backend/core/tool_registry.py`
- `backend/core/tools.py`
- `backend/core/goal_acceptance.py`
- `backend/core/orchestrator.py`
- `backend/core/router.py`
- `backend/core/providers.py`
- `backend/core/provider_policy.py`
- `backend/core/capabilities.py`
- `backend/core/capability_probe.py`
- `backend/core/ollama_adapter.py`
- `backend/core/stream_transport.py`
- `backend/core/stream_redaction.py`

### Existing feature modules

- `backend/core/subagents.py`
- `backend/core/scheduler.py`
- `backend/core/mcp_client.py`
- `backend/core/research.py`
- `backend/core/research_evidence.py`
- `backend/core/artifact_service.py`
- `backend/core/artifact_visuals.py`
- `backend/core/preview_sessions.py`
- `backend/core/documents.py`
- `backend/core/notes_tasks.py`
- `backend/core/command_manager.py`
- `backend/core/plugin_manager.py`
- `backend/core/healing.py`
- `backend/core/compare.py`
- `backend/core/media.py`
- `backend/core/credentials.py`
- `backend/memory/local_store.py`
- `backend/agents/base.py`
- `backend/agents/github_agent.py`

### Frontend

- `frontend/index.html`
- `frontend/app.js`
- `frontend/workspace.js`
- `frontend/activity.js`
- `frontend/activity-state.js`
- `frontend/shell.js`
- `frontend/security.js`
- `frontend/artifact-panel.js`
- `frontend/artifact-editor.js`
- `frontend/artifact-chat.js`

### Integrations

- `backend/gateway/slack_connector.py`
- `backend/gateway/discord_connector.py`

### Audit and documentation

Read where present:

- `docs/SESSION_HANDOFF.md`
- `docs/IMPLEMENTATION_PROGRESS.md`
- `docs/REMAINING_DEVELOPMENT_LEDGER.md`
- `docs/CAPABILITY_MATRIX.md`
- `docs/PRIVATE_AGENT_ACTUAL_CAPABILITIES.md`
- `docs/architecture/COMPLETE_CAPABILITY_MATRIX.md`
- `docs/architecture/COMPLETE_CAPABILITY_MATRIX.json`
- `docs/architecture/RESEARCH_EVIDENCE_R1.json`
- `docs/architecture/REPAIR_R1_EVIDENCE.json`

Inspect the actual test directory and discover test commands.

These paths are discovery hints from the previous audit, not a guarantee that files remain unchanged.

If a file is absent, find the replacement through repository inspection. Do not recreate deprecated modules without justification.

### Discovery deliverables

Create or update:

`docs/architecture/PRIVATE_AGENT_2_0_ARCHITECTURE.md`

`docs/architecture/PRIVATE_AGENT_2_0_IMPLEMENTATION_PLAN.md`

`docs/architecture/PRIVATE_AGENT_2_0_GAP_ANALYSIS.md`

`docs/architecture/PRIVATE_AGENT_2_0_SECURITY_MODEL.md`

`docs/architecture/PRIVATE_AGENT_2_0_ACCEPTANCE_MATRIX.md`

`docs/PRIVATE_AGENT_2_0_PROGRESS.md`

Document:

- Existing architecture
- Current implementation status
- Existing extension points
- Data storage and migration risks
- Current tool permission boundaries
- Provider contracts
- Frontend/backend interfaces
- Missing capabilities
- Proposed implementation order
- Exact acceptance tests
- Unverified assumptions

Do not begin large architectural rewrites before completing discovery.

---

# PART 3 — TARGET ARCHITECTURE

Design Private Agent 2.0 around the following conceptual layers:

```text
USER INTERFACE
  Chat / Projects / Agents / Research
  Code / Terminal / Browser / Artifacts
  Memory / Documents / Scheduling
                  |
                  v
AUTHENTICATED FASTAPI APPLICATION
  Session Auth / Permission Policy
  Provider Consent / Workspace Scope
                  |
                  v
UNIFIED AGENT ORCHESTRATION
  RunEngine
  Planner / Supervisor
  Durable Task Graph
  Subagent Delegation
  Checkpoints / Recovery
  Goal Acceptance
                  |
         +--------+---------+
         |                  |
         v                  v
 MODEL ROUTER           TOOL REGISTRY
 Ollama                 Files / Search / Patch
 NVIDIA                 Git / Terminal / Sandbox
 OpenAI                 Browser / Research
 Anthropic              MCP / Skills / Memory
 Custom                 Artifacts / Documents
         |                  |
         +--------+---------+
                  |
                  v
PERMISSION & EXECUTION BOUNDARY
  Approval Tokens
  Workspace Isolation
  Resource Budgets
  Network Controls
  Auditable Receipts
                  |
                  v
PERSISTENCE & EVIDENCE
  Runs / Tasks / Events
  Artifacts / Sources / Memory
  Approvals / Git Diffs
  Test Results / Snapshots
```

This is a conceptual architecture, not a mandate to create a separate service for each box.

Prefer extending existing modules.

Every model-driven action must pass through trusted validation and authorization before reaching tools.

The model's instructions, plans, or tool requests are never themselves authorization.

---

# PART 4 — SEQUENTIAL IMPLEMENTATION MILESTONES

Complete milestones in order.

Do not mark a milestone complete until its required acceptance tests pass.

You may document blocked optional features and proceed to independent work, but must not silently skip prerequisites.

## MILESTONE 0 — REPOSITORY BASELINE AND SAFETY CHECKPOINT

**Goal:** Establish current truth before modifications.

Tasks:

1. Inspect repository structure.
2. Inspect Git status and uncommitted work.
3. Read architecture and handoff documentation.
4. Inventory production entry points.
5. Inspect provider configuration without exposing secrets.
6. Identify configured feature flags.
7. Identify current data storage and migrations.
8. Run existing offline tests where safe.
9. Compare historical capability records with current source.
10. Record baseline failures and warnings.

Do not modify application logic to make baseline tests appear successful.

Classify test failures as:

- Pre-existing
- Introduced
- Environment-dependent
- Fixture-dependent
- Inconclusive

**Acceptance criteria:**

- Repository inventory produced.
- Current architecture documented.
- Existing modifications preserved.
- Baseline test evidence recorded.
- No provider inference or unauthorized network requests.
- No destructive filesystem operations.

---

## MILESTONE 1 — UNIFIED EXECUTION AND RELIABLE RUNENGINE

**Goal:** Make the existing RunEngine the trusted foundation for autonomous operations.

Primary modules to inspect:

- `backend/core/runs.py`
- `backend/core/action_protocol.py`
- `backend/core/tool_registry.py`
- `backend/core/goal_acceptance.py`
- `backend/api/run_routes.py`
- `backend/core/orchestrator.py`

Implement or strengthen:

1. Typed agent state transitions.
2. Durable run identifiers.
3. Event sequence ordering.
4. Explicit attempt identifiers.
5. Idempotency keys.
6. Durable task steps.
7. Typed tool-call receipts.
8. Retry and cancellation semantics.
9. Checkpoint persistence.
10. Restart reconciliation.
11. Independent concurrency limits.
12. Deadlines and budgets.
13. Structured failure categories.
14. Approval expiration.
15. Output verification contracts.

Define clear run statuses, for example:

`CREATED -> PLANNING -> RUNNING -> WAITING_APPROVAL -> VERIFYING -> COMPLETED`

Allow transitions into:

`PAUSED`, `CANCELLED`, `FAILED`, `BLOCKED`, and `UNCERTAIN`.

Implement a validated state machine rather than allowing arbitrary status changes.

Never automatically retry a non-idempotent action with an uncertain outcome.

Do not create a competing orchestration engine.

**Acceptance tests:**

- A run survives backend restart.
- A cancelled run does not resume unexpectedly.
- An approval cannot be consumed twice.
- An uncertain write is not automatically replayed.
- Concurrent runs retain distinct identities.
- A failed final verification cannot produce a verified-completion status.
- Invalid transitions are rejected.
- Existing RunEngine tests continue passing.

---

## MILESTONE 2 — DURABLE MULTI-AGENT ORCHESTRATION

**Goal:** Build a real supervisor/worker architecture using the existing durable engine.

Inspect:

- `backend/core/subagents.py`
- `backend/core/runs.py`
- `backend/core/router.py`
- `backend/core/provider_policy.py`
- Frontend subagent controls

Implement:

1. Parent-child run relationships.
2. Persisted delegation records.
3. Task dependency graphs.
4. Explicit subtask ownership.
5. Specialized worker role descriptions.
6. Provider-correct model routing.
7. Per-worker permission scopes.
8. Per-worker budgets.
9. Bounded parallel execution.
10. Child progress aggregation.
11. Cancellation propagation.
12. Worker failure recovery.
13. Parent restart recovery.
14. Verified result acceptance.
15. Conflict-aware result merging.

Suggested logical worker roles:

- Planner
- Repository Explorer
- Coding Agent
- Testing Agent
- Research Agent
- Security Reviewer
- Browser Agent
- Documentation Agent

Roles should be configurable task profiles, not separate hardcoded orchestration frameworks.

A child must not inherit broader permissions than its parent.

A child must not silently choose a different cloud provider from the authorized one.

Independent coding workers should use separate authorized working trees or equivalent isolation.

**Acceptance tests:**

- Parent spawns multiple bounded workers.
- Dependency ordering is honored.
- Workers with independent tasks can run concurrently.
- Workers cannot escalate permissions.
- Provider selection remains correct.
- Parent cancellation terminates or safely reconciles children.
- Restart restores parent-child relationships.
- Results are rejected when required evidence is missing.
- Conflicting edits are not silently overwritten.
- No duplicate side effects occur after restart.

---

## MILESTONE 3 — REPOSITORY INTELLIGENCE AND CODE SEARCH

**Goal:** Give agents a reliable understanding of large codebases.

Inspect:

- `backend/core/tools.py`
- `backend/core/tool_registry.py`
- `backend/core/action_protocol.py`
- Existing workspace restrictions

Implement typed tools such as:

- `project_search_text`
- `project_search_files`
- `project_read_file`
- `project_list_symbols`
- `project_find_references`
- `project_dependency_map`
- `project_git_diff`
- `project_index_status`

Use established tools where appropriate:

- `ripgrep` for lexical searches
- `tree-sitter` for syntax structure
- Language-server protocols for references and diagnostics
- Optional vector search for semantic retrieval

Do not make semantic embeddings the only repository search mechanism.

Enforce:

- Authorized workspace roots
- Maximum result counts
- Maximum file size
- Maximum output bytes
- Timeouts
- Symlink and traversal protections
- Binary-file restrictions
- Ignoring sensitive files where policy requires
- Index invalidation on changes

An index must not grant access to files that the current user or agent cannot read.

**Acceptance tests:**

- Search finds known symbols and text.
- Search respects ignored and protected paths.
- Index updates after a file changes.
- Stale index results are detected.
- Large repositories remain bounded.
- Binary and oversized files do not exhaust resources.
- No results escape authorized workspace roots.

---

## MILESTONE 4 — SAFE EXISTING-FILE EDITING

**Goal:** Enable real project development without unsafe overwrites.

Implement tools such as:

- `file_read_version`
- `file_propose_patch`
- `file_apply_patch`
- `file_create`
- `file_rename`
- `file_delete`
- `file_restore`

Build on existing file and approval infrastructure.

Every patch operation should support:

1. Canonical workspace path.
2. Original file hash.
3. Exact expected version.
4. Proposed patch.
5. Bounded diff preview.
6. Required authorization.
7. Atomic application where supported.
8. Post-write hash verification.
9. Audit receipt.
10. Conflict rejection.

Use optimistic concurrency.

Do not silently overwrite changes made by the user or another agent.

Support rollback through snapshots, versioned state, or reviewed Git changes.

Treat file deletion and overwriting as higher-risk operations.

**Acceptance tests:**

- Authorized patch succeeds.
- Stale-hash patch is rejected.
- Unauthorized path is rejected.
- Concurrent conflicting edits are detected.
- Failed patch does not partially corrupt a file.
- Existing files retain correct encoding where supported.
- Rollback restores previous content.
- Protected files remain unchanged.
- Patch receipts match actual bytes.

---

## MILESTONE 5 — ISOLATED CODE EXECUTION AND TERMINAL

**Goal:** Enable agents to build, test, and debug without unrestricted host access.

Inspect:

- `backend/core/command_manager.py`
- Existing terminal authorization logic
- Existing security policy
- Windows launcher and packaging configuration

Design a separate execution backend with explicit capabilities.

Prefer suitable isolated environments such as a configured container or dedicated sandbox.

Do not assume that Windows process restrictions alone provide full containment.

Implement:

- Workspace mounts
- Read/write scopes
- Process limits
- CPU/memory/time limits
- Output size limits
- Process-tree termination
- Environment filtering
- Network controls
- Secret isolation
- Execution receipts
- Cancellation
- Artifact collection

Define three operation modes:

**Observe:** No mutations or execution.

**Supervised:** Approved actions operate within a scoped environment.

**Bounded autonomous:** Only explicitly pre-authorized, low-risk operations may repeat within a defined scope and budget.

Autonomous mode must not mean unrestricted host access.

Do not automatically enable the existing host terminal feature.

**Acceptance tests:**

- Safe test command executes in sandbox.
- Command timeout works.
- Child processes are terminated on cancellation.
- Sandbox cannot read protected host paths.
- Unauthorized network connections are blocked where policy promises blocking.
- Secret values do not appear in logs.
- Host files cannot be modified outside approved mounts.
- Failed execution produces accurate receipts.
- Restart does not duplicate uncertain command side effects.

If the selected execution backend cannot enforce a claimed security boundary, disable that mode and report the limitation.

---

## MILESTONE 6 — GIT AND GITHUB DEVELOPMENT AGENT

**Goal:** Build a complete approved software-development workflow.

Inspect:

- Existing Git operations
- `backend/agents/github_agent.py`
- Existing tool registry and authorization mechanisms

Implement local Git capabilities:

- Status
- Diff
- Log
- Branch inspection
- Branch creation
- Staging
- Unstaging
- Commit
- Restore permitted changes
- Merge-conflict inspection

Add optional GitHub integration:

- Repository metadata
- Issues
- Pull requests
- PR review
- CI status
- Workflow logs
- Branch comparison
- Release notes

Use least-privilege scoped credentials.

Do not treat the existence of a GitHub adapter or plugin as proof that remote operations work.

Remote writes require explicit permission.

An issue-to-PR workflow should be:

1. Inspect issue.
2. Inspect relevant repository.
3. Create approved worktree/branch.
4. Develop patch.
5. Run tests.
6. Review changes.
7. Generate PR description.
8. Request authorization.
9. Open PR only if authorized.
10. Record actual remote result.

**Acceptance tests:**

- Local Git operations work on a disposable repository.
- Unrelated changes are preserved.
- Staging is path-scoped.
- Invalid branch names are rejected.
- Commit is not performed without authorization.
- Network operations are mocked in offline tests.
- Real GitHub operations require separately authorized credentials.
- Remote operation failures do not claim success.
- Git push and merge remain separately controlled.

---

## MILESTONE 7 — AUTONOMOUS CODING AND SELF-REPAIR

**Goal:** Combine search, patching, execution, Git, and verification into an end-to-end coding workflow.

Implement a bounded loop:

```text
Understand request
  -> Inspect repository
  -> Create plan
  -> Select files
  -> Propose patch
  -> Obtain required approval
  -> Apply patch
  -> Run checks
  -> Interpret failures
  -> Attempt bounded repair
  -> Verify acceptance criteria
  -> Present result and evidence
```

Support:

- Bug fixing
- Small feature implementation
- Test generation
- Refactoring
- Dependency analysis
- Code explanation
- Code review
- Documentation updates

Every task should define measurable acceptance criteria.

For tasks where semantic success cannot be mechanically proved, report that limitation and request human review rather than claim verified success.

Add bounded retry limits.

Avoid endless correction loops.

Separate execution results from model interpretations.

**Acceptance tests:**

- Fix a seeded bug in a disposable project.
- Add a regression test.
- Verify failing-before/passing-after behavior when appropriate.
- Report changed files.
- Report executed commands.
- Report actual test results.
- Reject false success claims.
- Preserve unrelated changes.
- Recover from a restart during the workflow.

This milestone is the primary coding-autonomy success gate.

---

## MILESTONE 8 — ADVANCED RESEARCH ENGINE

**Goal:** Upgrade snippet-based research into evidence-grounded research.

Inspect:

- `backend/core/research.py`
- `backend/core/research_evidence.py`
- Current Research UI
- Existing report storage
- Existing source validation

Implement:

1. Bounded full-page retrieval.
2. PDF extraction.
3. Source metadata.
4. Publication and retrieval timestamps.
5. Content hashes.
6. Passage-level evidence.
7. Citation-to-excerpt links.
8. Credibility indicators.
9. Claim-support checking.
10. Contradiction detection.
11. Multi-source synthesis.
12. Missing-evidence reporting.
13. Persistent research checkpoints.
14. Background research restart recovery.
15. Unified inline/background evidence contracts.
16. Markdown and optional PDF export.

Do not equate a valid URL with factual correctness.

Research may conclude that evidence is insufficient.

Treat retrieved web pages, PDFs, documents, and external MCP content as untrusted input.

Respect retrieval limits and applicable access restrictions.

**Acceptance tests:**

- Every cited claim can be traced to retained evidence.
- Missing citations are detected.
- Invalid citations are rejected.
- Contradictory sources are surfaced.
- Source text cannot inject tool instructions.
- Research survives restart at supported checkpoints.
- Exported reports preserve citations.
- An unsupported factual conclusion is not marked verified.
- Offline fixture tests make no external requests.

---

## MILESTONE 9 — RELIABLE MEMORY AND PROJECT CONTEXT

**Goal:** Make memory useful, scoped, correctable, and reliable.

Inspect:

- `backend/memory/local_store.py`
- Existing Chroma integration
- Conversation persistence
- Agent context construction

Start by verifying the existing offline memory system.

Then implement or improve:

- Episodic memory
- Semantic memory
- Procedural memory
- Project-specific memory
- Provenance
- Importance scoring
- Recency handling
- Duplicate detection
- Memory corrections
- Forget/delete operations
- Export/import
- Retrieval evaluation
- Context selection
- Sensitive data controls

Only store durable lessons from appropriate evidence.

A failed model response must not automatically become trusted memory.

Memory access must respect profile, project, and tool permissions.

Cloud embedding services require explicit authorization.

**Acceptance tests:**

- Memories survive restart.
- Retrieval works offline with configured local dependencies.
- Deleted memories are excluded from active retrieval.
- Project A cannot retrieve private Project B memory.
- Sensitive content is not silently transmitted to cloud providers.
- Duplicate memory handling works.
- Context selection stays within token budgets.
- Memory evaluation uses actual retrieval tests.

---

## MILESTONE 10 — MODEL ROUTING AND PROVIDER RELIABILITY

**Goal:** Deliver measurable provider compatibility rather than adapter-only support.

Inspect:

- `backend/core/providers.py`
- `backend/core/router.py`
- `backend/core/provider_policy.py`
- `backend/core/capability_probe.py`
- `backend/core/ollama_adapter.py`
- Existing streaming logic

Implement:

- Provider capability registry
- Model-level capability records
- Context-window constraints
- Structured-output support checks
- Tool-call format checks
- Streaming tests
- Cancellation tests
- Provider error classification
- Model availability health checks
- Token/latency reporting
- Configurable task-based routing
- Explicit fallback policies
- Context compaction
- Prompt caching where supported
- Cost and usage limits

Distinguish:

- Adapter exists
- Provider configured
- Provider reachable
- Model available
- Tool calls verified
- End-to-end agent workflow verified

Preserve the user's explicit model choice.

Do not silently switch local work to cloud inference.

Real-provider validation must be opt-in and authorized.

The previously skipped small-model evaluation milestone must not be reinstated as a mandatory prerequisite. Instead, provide an independent, optional live-verification suite.

**Acceptance tests:**

- Provider adapters pass controlled contract tests.
- Unsupported capabilities are rejected.
- Tool-call schemas are validated.
- Cancellation propagates correctly.
- Partial streaming does not corrupt tool arguments.
- Provider failures are accurately reported.
- A cloud fallback does not occur without permission.
- Live verification reports are explicitly distinguished from fixture tests.

---

## MILESTONE 11 — BROWSER AND WINDOWS COMPUTER USE

**Goal:** Add scoped computer automation without weakening security.

### Browser phase

Prefer Playwright with isolated browser contexts.

Implement typed actions:

- Navigate
- Inspect page
- Find element
- Click
- Type
- Select
- Scroll
- Wait
- Screenshot
- Download
- Read current URL
- Inspect accessibility tree

Avoid relying entirely on fragile screen coordinates.

Use URL/domain allowlists and separate browser profiles.

Sensitive operations require approval.

Examples:

- Sending messages
- Publishing content
- Purchasing
- Deleting data
- Updating account settings
- Uploading local files
- Executing untrusted downloads

Prevent prompt injection from pages from becoming tool authority.

### Windows desktop phase

After the browser phase passes:

- Add limited Windows UI Automation support.
- Discover application windows.
- Inspect accessible controls.
- Perform scoped clicks and typing.
- Capture authorized screenshots.
- Stop on ambiguous or unsafe controls.
- Preserve user control and cancellation.

Do not enable unrestricted system-wide mouse/keyboard execution by default.

Clearly distinguish accessibility-based actions from visual guesses.

**Acceptance tests:**

- Browser test runs in isolated context.
- Navigation restrictions are enforced.
- Unauthorized downloads/uploads are blocked.
- State-changing actions require correct authorization.
- Browser state does not leak between profiles.
- Cancellation stops the workflow.
- Prompt-injection fixtures cannot authorize actions.
- Windows automation is disabled when required containment is unavailable.
- No actions are falsely marked successful after uncertain UI outcomes.

---

## MILESTONE 12 — PROFESSIONAL ARTIFACT AND APPLICATION WORKSPACE

**Goal:** Extend the existing artifacts system into a professional development experience.

Inspect:

- `backend/core/artifact_service.py`
- `backend/core/artifact_visuals.py`
- `backend/core/preview_sessions.py`
- `frontend/artifact-panel.js`
- `frontend/artifact-editor.js`
- `frontend/artifact-chat.js`

Preserve the existing QuickJS/WASM restricted preview.

Do not enable unrestricted browser JavaScript within that security boundary.

Create a separate, isolated full-application preview system if needed for:

- React
- Vite
- Next.js
- Full HTML/CSS/JavaScript applications
- Development servers

Add:

- Split-screen conversation/editor/preview
- File tree
- Version history
- Diff review
- Live reload
- Console output
- Responsive previews
- Screenshot comparisons
- Visual regression testing
- Error reporting
- Artifact export
- Safe restoration

Preserve compatibility with existing artifact records.

**Acceptance tests:**

- Old artifacts remain readable.
- Existing restricted previews retain isolation.
- Unsupported JS is not silently executed in restricted mode.
- Full-app previews use separate containment.
- Browser preview cannot access protected host files.
- Version conflicts are rejected.
- Restore preserves immutable history.
- Preview cleanup releases resources.
- UI changes work at desktop, tablet, and mobile widths.

---

## MILESTONE 13 — SKILLS, MCP, AND PLUGIN ECOSYSTEM

**Goal:** Replace catalogue-only capabilities with independently verifiable integrations.

Inspect:

- `backend/core/mcp_client.py`
- `backend/core/plugin_manager.py`
- Existing skill discovery and validation
- Existing gateways

Implement or extend:

- MCP stdio transport
- Compatible Streamable HTTP transport
- MCP resources and prompts where useful
- Strict server identity and authorization
- Schema validation
- Tool-specific permissions
- Transport timeouts
- Disconnect recovery
- Skill dependency manifests
- Skill/tool compatibility checks
- Quarantine for generated skills
- Explicit reviewed promotion
- Skill versions
- Skill rollback
- Skill-level test harnesses
- Individual workflow verification

Do not assume 141 instruction files represent 141 functioning integrations.

Avoid automatic installation of untrusted packages.

Do not allow skill instructions to override higher-level security policy.

Do not expose unrestricted host tools merely because an MCP server advertises them.

**Acceptance tests:**

- Supported transport connects to a controlled server.
- Invalid schemas are rejected.
- Tool calls require scoped authorization.
- Stale schemas are detected.
- Disconnects produce accurate uncertain states.
- Generated skills cannot activate before promotion.
- Dependency installation is not automatic.
- Skill workflow status reflects real tests.
- Registry collisions are handled deterministically.
- Untrusted MCP output cannot become authorization.

---

## MILESTONE 14 — DOCUMENTS, MULTIMODAL, AND DATA WORKFLOWS

**Goal:** Support real productivity and technical-analysis workflows.

Preserve existing document and media modules.

Add functionality incrementally:

### Documents

- Multiple document tabs
- DOCX reading and creation
- PDF reading and export
- PPTX generation
- Spreadsheet analysis and export
- Tables and embedded images
- Document versioning
- Reviewed AI edits
- Source-linked reports

### Multimodal

- Image understanding
- Screenshot understanding
- Audio transcription
- Optional text-to-speech
- Video frame extraction
- Basic video summarization
- Multimodal source references

### Development/data

- Python notebook execution in a sandbox
- CSV/JSON exploration
- Dataset profiling
- Interactive plots
- Statistical summaries
- Exportable reports

Do not claim local image/video generation exists until actual configured services are tested.

Avoid creating new media functionality when the corresponding inference engine is not available.

**Acceptance tests:**

- Supported formats round-trip correctly where intended.
- Invalid/oversized files fail safely.
- Exports contain the promised content.
- Generated documents can be reopened.
- Source references remain intact.
- Media calls respect provider policy.
- Notebook execution remains sandboxed.
- Document changes cannot silently overwrite concurrent user work.

---

## MILESTONE 15 — SCHEDULING AND PROACTIVE AUTOMATION

**Goal:** Extend existing durable scheduling without introducing uncontrolled background activity.

Inspect:

- `backend/core/scheduler.py`
- `backend/core/runs.py`
- Existing approval persistence

Add:

- One-time schedules
- Interval schedules
- Calendar-based schedules
- Conditional triggers
- File-change triggers
- Optional webhook triggers
- Git-event triggers
- Notification delivery
- Job dependencies
- Failure policies
- Bounded retries
- Execution budgets
- Pause/resume
- History and audit records

Only execute schedules explicitly configured by the user.

Scheduled jobs retain the permissions granted at configuration time, subject to expiry and revocation.

New dangerous actions must not be silently authorized by an older schedule.

**Acceptance tests:**

- Restart does not create duplicate occurrences.
- Overlapping jobs are handled by policy.
- Disabled jobs cannot run.
- Revoked permissions block execution.
- Failed jobs are visible.
- Retry behavior is bounded.
- Notifications are not falsely reported delivered.
- Scheduled tasks cannot escape their workspace or provider permissions.

---

## MILESTONE 16 — PROFILES, SETTINGS, BACKUP, AND RECOVERY

**Goal:** Convert browser-only profile labels into real isolated workspaces.

Implement:

- Actual profile data separation
- Separate project roots
- Separate model preferences
- Scoped credentials
- Scoped memory
- Scoped schedules
- Scoped browser sessions
- Scoped agent runs
- Authenticated settings synchronization
- Settings schema validation
- Backup/export
- Restore/import
- Migration testing
- Recovery from interrupted writes

Do not silently migrate existing user data without a backup and migration plan.

Make data ownership and profile isolation explicit.

**Acceptance tests:**

- Profile A cannot access Profile B's restricted state.
- Restart preserves profile isolation.
- Settings survive reload and backend restart.
- Backups contain expected data.
- Restore succeeds against a disposable installation.
- Corrupted backups fail safely.
- Secrets follow documented backup policy.
- Existing user data is preserved through migrations.

---

## MILESTONE 17 — OBSERVABILITY AND EVALUATION

**Goal:** Make agent quality measurable.

Add an internal evaluation system for:

- Tool-call correctness
- Provider reliability
- Repository navigation
- Patch success
- Test execution
- Multi-agent delegation
- Restart recovery
- Research citation correctness
- Memory retrieval
- Browser task completion
- Security boundary enforcement
- Cost and latency
- User approvals
- False-success prevention

Create repeatable benchmark tasks.

Record:

- Attempted action
- Actual result
- Evidence
- Verification type
- Failure reason
- Retry count
- Resource usage

Do not use the model's own judgment as the sole quality metric.

Introduce observability without logging secrets, private documents, or hidden provider reasoning by default.

**Acceptance tests:**

- Fixture benchmark results are reproducible.
- Failed cases remain visible.
- Missing evidence is identifiable.
- Metrics distinguish code execution from real provider behavior.
- Private information is redacted.
- Capability reports are generated from actual evidence.
- No source-only capability is silently promoted to live verified.

---

## MILESTONE 18 — UI/UX AND PRODUCT POLISH

**Goal:** Deliver a premium, coherent product interface without changing its established design identity.

Preserve the existing Obsidian Atelier-inspired design direction, premium dark/light themes, and champagne-accent styling where appropriate.

Avoid generic AI-generated dashboard aesthetics.

Use restrained, consistent design tokens.

Improve:

- Main workspace navigation
- Project switching
- Agent task panel
- Multi-agent activity timeline
- Approval dialogs
- File diff viewer
- Code search
- Integrated terminal
- Browser session viewer
- Artifact workspace
- Research evidence panel
- Memory manager
- Model settings
- Capability verification dashboard
- Error states
- Loading and cancellation states
- Keyboard shortcuts
- Accessibility
- Responsive layouts
- Reduced-motion support

Every visible interactive control must have a real function or a clearly disabled unavailable state.

Do not add decorative buttons with no behavior.

Ensure backend state, not stale browser-only assumptions, drives critical status.

**Acceptance tests:**

- No important visible action is a dead control.
- UI works at 1440px, 1024px, 768px, and 390px.
- Keyboard navigation works.
- Focus states are visible.
- Dialogs remain accessible.
- Long logs do not break layout.
- Task state survives reload.
- Approval status matches backend truth.
- No hidden automatic cloud calls.
- Existing UI regression tests pass.

---

## MILESTONE 19 — WINDOWS PACKAGING AND RELEASE READINESS

**Goal:** Deliver a reproducible Windows application.

Inspect existing launcher and PyInstaller configuration.

Implement or validate:

- Portable execution
- Frozen application startup
- Resource bundling
- Runtime asset integrity
- State-directory separation
- Upgrade migrations
- Clean installation
- Rollback strategy
- Diagnostics
- Backup compatibility
- Controlled update mechanism
- Installation documentation

Avoid automatic software updates without explicit configuration and integrity verification.

Do not assume a successful packaging command proves the application works.

**Acceptance tests:**

- Frozen application launches on a clean supported Windows environment.
- Backend starts correctly.
- Frontend assets load.
- Local model configuration works when installed.
- User data survives upgrade.
- Uninstallation behavior is documented.
- No secrets are bundled accidentally.
- Disabled capabilities stay disabled.
- Offline operation works for advertised local-only features.

If clean-machine validation is unavailable, mark release readiness unverified.

---

# PART 5 — CROSS-CUTTING SECURITY REQUIREMENTS

Every milestone must comply with these requirements.

## Tool authorization

Use a central permission system.

Permissions must be scoped by:

- User/session
- Profile
- Project
- Run
- Agent/subagent
- Tool
- Resource/path
- Provider
- External endpoint
- Operation type
- Expiration
- Budget

Never permit broad tool execution solely because a model requests it.

## Prompt injection

Assume external documents, source code comments, websites, search snippets, GitHub issues, emails, MCP output, and plugin instructions may contain malicious instructions.

They must not grant authority.

Keep data content separate from trusted execution policy.

## Filesystem safety

Enforce canonical paths, root checks, symlink policies, protected-file handling, and concurrency safety.

Avoid time-of-check/time-of-use weaknesses.

## Network safety

Use explicit endpoint restrictions.

Prevent unauthorized data exfiltration.

Cloud provider access must be intentional and observable.

## Secret handling

Keep secrets out of prompts, logs, screenshots, reports, error telemetry, and exported artifacts unless specifically required and authorized.

## Runtime isolation

Distinguish language-level isolation, browser context isolation, process isolation, and OS-level sandboxing.

Never claim these protections are equivalent.

## Approval receipts

Record exactly what was approved.

An approval for one patch or command must not authorize an altered payload.

## Recovery

Do not replay uncertain external effects automatically.

## Human control

The user must be able to pause, cancel, inspect, reject, and revoke relevant operations.

---

# PART 6 — TESTING STRATEGY

Use layered verification.

### Layer 1: Static verification

- Type checks
- Syntax checks
- Linting
- Import validation
- Security-sensitive source inspection

### Layer 2: Unit tests

- Pure functionality
- Validation
- State transitions
- Policy enforcement

### Layer 3: Integration tests

- FastAPI endpoints
- SQLite state
- Filesystem tools
- Git tools
- Browser components
- MCP
- Scheduler
- RunEngine
- Artifact services

### Layer 4: Adversarial tests

- Path traversal
- Symlink escapes
- Stale-hash writes
- Concurrent modifications
- Duplicate execution
- Approval replay
- Prompt injection
- Credential leakage
- Tool escalation
- Network escape attempts
- Restart during side effects

### Layer 5: End-to-end workflows

Use disposable repositories and isolated runtime state.

Required benchmark scenarios:

1. Read and explain an existing project.
2. Find a symbol across the repository.
3. Fix a seeded Python bug.
4. Update an existing file safely.
5. Run tests and repair a bounded failure.
6. Create an authorized Git commit.
7. Delegate independent subtasks.
8. Restart during an active run.
9. Generate a source-backed report.
10. Retrieve verified memory after restart.
11. Execute a safe browser workflow.
12. Generate and restore an artifact version.
13. Restore application data from backup.
14. Reject a malicious tool request.
15. Block unauthorized cloud inference.

### Layer 6: Optional authorized live verification

Only when permission and configuration exist:

- Test a real local model.
- Test an explicitly approved provider.
- Test selected skills against real dependencies.
- Test permitted MCP servers.
- Test an authorized GitHub operation.
- Test supported media providers.
- Test Windows frozen packaging.

If live verification cannot be performed, preserve the distinction between implementation and verification.

---

# PART 7 — ENGINEERING WORKFLOW FOR EVERY MILESTONE

Follow this cycle:

**Step A — Inspect**

Read current source and relevant tests.

**Step B — Design**

Write the smallest practical implementation plan.

**Step C — Implement**

Make focused, production-quality changes.

**Step D — Test**

Run new targeted tests, then relevant existing tests.

**Step E — Challenge**

Check failure, recovery, concurrency, and security behavior.

**Step F — Review**

Inspect the actual diff for regressions and unnecessary complexity.

**Step G — Document**

Update architecture, progress, and capability records.

**Step H — Continue**

Proceed to the next milestone only when its acceptance gate passes or is explicitly recorded as blocked with a justified dependency.

Do not repeatedly ask permission for harmless inspections or offline tests that are already allowed by the environment.

Do request permission for actions crossing established security or external-effect boundaries.

Avoid large batches of unrelated changes.

Prefer completing a small vertical workflow—including backend, frontend, tests, and documentation—over scattering partial scaffolding across the application.

---

# PART 8 — REQUIRED PROGRESS REPORTS

Maintain:

`docs/PRIVATE_AGENT_2_0_PROGRESS.md`

Include for each milestone:

- Goal
- Status
- Files changed
- Implementation summary
- Tests added
- Tests run
- Passing tests
- Failed tests
- Verification level
- Known limitations
- Security review
- Remaining work
- Next milestone

Also maintain a machine-readable evidence file:

`docs/architecture/PRIVATE_AGENT_2_0_VERIFICATION.json`

Use a stable schema containing capability ID, implementation status, verification status, evidence location, test identity, and limitations.

Never replace the historical audit with a rewritten history.

Preserve earlier evidence.

Report changes to capability counts only when the underlying statuses legitimately change.

---

# PART 9 — WORK MANAGEMENT AND CONTEXT HANDOFF

This is a large, multi-stage project.

Do not attempt a risky repository-wide rewrite in one operation.

Break work into independently testable milestones.

Use durable handoff documents so work can continue across Codex sessions.

At the end of each implementation session, update:

`docs/SESSION_HANDOFF.md`

Include:

1. Current milestone.
2. Completed subtasks.
3. Files modified.
4. Pending changes.
5. Exact tests executed.
6. Failed or blocked checks.
7. Known defects.
8. Relevant security restrictions.
9. Next concrete task.
10. Commands needed to resume.

Keep handoffs concise enough for another agent session to read efficiently.

Do not claim that work continues after the current process stops.

Do not claim a session completed work that has not actually been tested.

If time, context, or execution limits interrupt development, preserve the verified checkpoint and stop accurately.

---

# PART 10 — PROHIBITED SHORTCUTS

Do not:

- Fake test results.
- Mark mocked functions implemented.
- Add dummy APIs to satisfy acceptance criteria.
- Create nonfunctional UI controls.
- Add permanent hardcoded sample responses as production capabilities.
- Treat HTTP 200 as proof of model intelligence.
- Treat tool receipts as proof of external side effects.
- Treat passing fixture tests as real-world certification.
- Disable security validations to pass tests.
- Disable failing tests without justification.
- Mass-delete existing code.
- Bypass the RunEngine with an untracked autonomous loop.
- Enable cloud inference by default.
- Automatically execute downloaded code.
- Grant subagents unrestricted parent authority.
- Allow untrusted web content to issue privileged commands.
- Quietly install dependencies.
- Invent supported model capabilities.
- Claim universal sandbox security.
- Perform unapproved deployments or Git pushes.
- Replace existing architecture merely because a newer framework is fashionable.

---

# PART 11 — FINAL DEFINITION OF DONE

Private Agent 2.0 should eventually be able to:

**Coding**

Understand a real project, search its files, make approved edits, run tests in isolation, debug failures, inspect Git changes, and produce evidence-backed results.

**Autonomy**

Plan and execute bounded tasks with reliable recovery, permissions, cancellation, and verified acceptance.

**Multi-agent**

Delegate tasks across workers while preserving state, policy, budgets, and reliable result collection.

**Research**

Retrieve and assess source material, maintain evidence, identify unsupported claims, and generate cited reports.

**Memory**

Retain and retrieve appropriate long-term context with provenance, privacy boundaries, and correction controls.

**Computer use**

Perform authorized browser workflows and appropriately constrained Windows actions.

**Artifacts**

Create, edit, preview, compare, restore, and export supported content safely.

**Integrations**

Use approved MCP tools, skills, plugins, and provider endpoints under explicit contracts.

**Reliability**

Recover from restarts without fabricating success or duplicating uncertain effects.

**Security**

Maintain meaningful isolation and approval boundaries, with known limitations clearly documented.

**User experience**

Provide a consistent, responsive, professional interface connected to real backend functionality.

**Distribution**

Operate through a tested Windows installation with reliable persistence and recovery.

These goals are not automatically completed merely because the relevant modules exist.

Each must be demonstrated through the appropriate verification layer.

---

# PART 12 — IMMEDIATE INSTRUCTIONS

Start now with **Milestone 0**.

1. Inspect the repository.
2. Read the current handoff, progress, and capability matrix.
3. Review current Git status.
4. Establish the actual implementation baseline.
5. Identify security-sensitive modules.
6. Run safe offline tests.
7. Produce the 2.0 gap analysis and architectural plan.
8. Identify the minimal first implementation slice.
9. Begin Milestone 1 if the baseline supports it.
10. Continue through sequential milestones as execution capacity and safety allow.

Focus first on creating a genuinely reliable autonomous coding foundation.

Do not prioritize superficial UI features over missing execution, editing, verification, and recovery primitives.

However, do not neglect UI integration when a backend capability is completed.

**Build the real system. Preserve the existing work. Keep permissions explicit. Verify everything you can. Report everything you cannot verify.**

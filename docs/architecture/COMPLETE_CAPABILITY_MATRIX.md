## Phase 0 live verification checkpoint — 2026-12-04

Reproduced a clean Windows `.venv` install from pinned `requirements.txt`, added `scripts/preflight.py` wired into `Start_Agent.bat`, and executed `scripts/smoke_live.py` against a live local Ollama daemon (`ollama/qwen2.5:3b`). Updated **138-capability** registry verification totals from [COMPLETE_CAPABILITY_MATRIX.json](COMPLETE_CAPABILITY_MATRIX.json): **8 LIVE VERIFIED** (`CHAT-001`, `DEV-004`, `MODEL-005`, `MODEL-012`, `RUN-001`, `RUN-003`, `TOOL-001`, `TOOL-003`), **67 INTEGRATION VERIFIED** (including `DEV-001`), **12 UNIT VERIFIED**, **51 SOURCE VERIFIED**, **0 DOCUMENTED ONLY**, **0 UNVERIFIED**, **0 FAILED VERIFICATION**. Exact live run log and receipt digests: [PHASE0_LIVE_EVIDENCE.json](PHASE0_LIVE_EVIDENCE.json). Earlier checkpoint sections below remain historical.

## Current research evidence checkpoint — 2026-11-06

**292 distinct Python cases verified: full run291 passed/1 fixture failure/1 skipped (338.40s), corrected ordered rerun18 passed (40.60s); 5 existing warnings; 73 Node passed.** Current138-capability registry: 98 IMPLEMENTED, 25 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 72 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 51 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. These are capability statuses, not test counts or a security certification.

Background reports now retain bounded search-snippet provenance, validate references mechanically and expose a text-safe Sources view. No-source/invalid-reference drafts cannot claim completed research. Only search endpoints were accessed in the implementation; no target-page fetch was added. All tests intercepted external search/model traffic. Source pages, semantic claims, contradiction analysis, real-model quality and restart-resumable background research remain unverified/partial. Inline chat research is unchanged. Legacy reports retain data and receive an unverified notice; unretained links and embedded media are disabled in research display.

Exact evidence/source/test files/limits: [STEP_RESEARCH_EVIDENCE_R1.md](STEP_RESEARCH_EVIDENCE_R1.md) and [RESEARCH_EVIDENCE_R1.json](RESEARCH_EVIDENCE_R1.json). Earlier audit/checkpoint statements below remain historical and are superseded only for RES-001/002/003/008.

## Latest bounded challenge checkpoint — 2026-11-06

Full Python/browser: **279 passed, 1 skipped, 5 existing warnings in 271.31s**. Unchanged Node73 evidence reused by source hashes. HC-001 corrected unsupported-effect completion after an MCP receipt. RUN-009 remains PARTIAL; MCP-003 remains IMPLEMENTED. No capability counts promoted and no new authority. See [HARNESS_CHALLENGE_R1.md](HARNESS_CHALLENGE_R1.md) and [evidence](HARNESS_CHALLENGE_R1_EVIDENCE.json). Earlier checkpoint summaries below are historical.

# Complete capability matrix

Current after post-audit repair round1 (2026-11-06).

Current registry: **138 capabilities**. Implementation: 97 IMPLEMENTED, 26 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 70 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 53 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. Counts are computed from JSON, not passing-test totals. No live model/provider or individual skill workflow certification.

Full Python/browser: **276 passed, 1 skipped, 5 warnings in 285.82s**. Full Node: **73 passed, 0 failed**. Final source snapshot: **177 files**, unchanged since final full-run start.

Original audit evidence is preserved, including its pre-repair failures. Current row descriptions/statuses supersede historical entries. Unmodified numerical source references in changed files are explicitly marked as pre-repair; current repair references use refreshed symbols/lines.

## Status definitions


Implementation

- **IMPLEMENTED**: Production behavior exists and is connected to the stated workflow, subject to requirements.
- **PARTIAL**: Essential portions remain absent or not connected.
- **MOCKED**: Simulated, stubbed or canned result.
- **BROKEN**: Intended behavior fails in a reproducible scenario.
- **MISSING**: No implementation found in the stated bounded current source scope.
- **DISABLED**: Code exists but is intentionally unavailable by default/configuration/permissions.

Verification

- **LIVE VERIFIED**: Executed against an intended real local deployment or authorized real provider.
- **INTEGRATION VERIFIED**: Actual components executed with controlled services/fixtures/isolated state.
- **UNIT VERIFIED**: Only unit-level execution evidence.
- **SOURCE VERIFIED**: Current source inspected, specific execution not established.
- **DOCUMENTED ONLY**: Documentation claim without source/execution evidence.
- **UNVERIFIED**: Insufficient evidence.
- **FAILED VERIFICATION**: Attempted intended behavior failed; not a passing negative security test.

## Verification by category

- **Artifacts (11)**: 11 INTEGRATION VERIFIED
- **Autonomy (3)**: 3 INTEGRATION VERIFIED
- **Configuration (1)**: 1 INTEGRATION VERIFIED
- **Conversation (5)**: 3 INTEGRATION VERIFIED, 2 SOURCE VERIFIED
- **Developer/internal (3)**: 2 SOURCE VERIFIED, 1 INTEGRATION VERIFIED
- **Documents (5)**: 2 INTEGRATION VERIFIED, 3 SOURCE VERIFIED
- **Durable execution (6)**: 6 INTEGRATION VERIFIED
- **Frontend and preferences (12)**: 5 INTEGRATION VERIFIED, 7 SOURCE VERIFIED
- **Git (4)**: 3 SOURCE VERIFIED, 1 INTEGRATION VERIFIED
- **MCP (6)**: 5 INTEGRATION VERIFIED, 1 SOURCE VERIFIED
- **Media (5)**: 4 SOURCE VERIFIED, 1 INTEGRATION VERIFIED
- **Memory (7)**: 7 SOURCE VERIFIED
- **Model comparison (2)**: 1 SOURCE VERIFIED, 1 INTEGRATION VERIFIED
- **Models and routing (16)**: 3 SOURCE VERIFIED, 7 UNIT VERIFIED, 6 INTEGRATION VERIFIED
- **Notes and tasks (2)**: 2 INTEGRATION VERIFIED
- **Plugins and gateways (6)**: 6 SOURCE VERIFIED
- **Research (8)**: 3 INTEGRATION VERIFIED, 5 SOURCE VERIFIED
- **Scheduling (4)**: 4 INTEGRATION VERIFIED
- **Security (5)**: 4 INTEGRATION VERIFIED, 1 SOURCE VERIFIED
- **Skills (9)**: 4 UNIT VERIFIED, 4 SOURCE VERIFIED, 1 INTEGRATION VERIFIED
- **Streaming (1)**: 1 INTEGRATION VERIFIED
- **Subagents (4)**: 3 INTEGRATION VERIFIED, 1 SOURCE VERIFIED
- **Terminal (3)**: 2 INTEGRATION VERIFIED, 1 SOURCE VERIFIED
- **Tools (6)**: 4 INTEGRATION VERIFIED, 2 SOURCE VERIFIED
- **Windows and developer tooling (4)**: 4 UNIT VERIFIED

## Artifacts

### ART-001 — Immutable artifact creation

- **Category:** Artifacts
- **Description:** Creates validated html_app, markdown, code, chart or diagram manifests/files as immutable versions.
- **Entry Points:** artifact_create; Artifact task
- **Backend:** {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.prepare", "line": 93, "end_line": 112}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.prepare", "line": 93}, "scope": "Creates validated html_app, markdown, code, chart or diagram manifests/files as immutable versions."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_dispatch.ArtifactDispatchTests::test_create_approve_then_final_without_source_persistence", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** At most8 files,16KiB/file,32KiB/source; five closed artifact types; exact source approval.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local immutable storage; cloud source disclosure requires separate explicit consent.
- **User Approval:** Model create/update requires exact source approval; user saves/restores are explicit UI commands.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-002 — Artifact source/metadata browsing and download

- **Category:** Artifacts
- **Description:** Lists conversation artifacts, version metadata and authenticated inert JSON source; downloads a selected immutable version.
- **Entry Points:** Code view; GET /api/artifacts and version/download APIs
- **Backend:** {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.download", "line": 337, "end_line": 345}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.download", "line": 337}, "scope": "Lists conversation artifacts, version metadata and authenticated inert JSON source; downloads a selected immutable version."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_api.ArtifactApiTests::test_json_retrieval_metadata_and_download", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Download is not automatically opened; exported source is outside VM isolation if run elsewhere.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local immutable storage; cloud source disclosure requires separate explicit consent.
- **User Approval:** Model create/update requires exact source approval; user saves/restores are explicit UI commands.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-003 — Versioned source edits and conflict handling

- **Category:** Artifacts
- **Description:** Appends optimistic user edits with request receipts, immutable history and stale-head conflict protection.
- **Entry Points:** Source editor Save; POST versions
- **Backend:** {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.user_mutation", "line": 222, "end_line": 254}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "save", "line": 76, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-editor.js", "symbol": "createBuffer", "line": 4, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.user_mutation", "line": 222}, "scope": "Appends optimistic user edits with request receipts, immutable history and stale-head conflict protection."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_versions.ArtifactVersionTests::test_user_update_replay_conflict_and_immutable_history", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_versions.ArtifactVersionTests::test_competing_writes_only_one_new_head", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Fixed type/title; drafts in memory until Save; no generic project file editing.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local immutable storage; cloud source disclosure requires separate explicit consent.
- **User Approval:** Model create/update requires exact source approval; user saves/restores are explicit UI commands.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-004 — Restore and compare artifact versions

- **Category:** Artifacts
- **Description:** Reads previous versions, compares source and restores by appending a confirmed new version.
- **Entry Points:** Version/Compare/Restore controls
- **Backend:** {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.user_mutation", "line": 222, "end_line": 254}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "compare", "line": 83, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-panel.js", "symbol": "restore", "line": 88, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.user_mutation", "line": 222}, "scope": "Reads previous versions, compares source and restores by appending a confirmed new version."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_versions.ArtifactVersionTests::test_confirmed_restore_creates_new_version_with_receipt", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_visual_browser.VisualBrowserTests::test_version_editor_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Restore is append-only, not deletion/rewind; requires explicit confirmation.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local immutable storage; cloud source disclosure requires separate explicit consent.
- **User Approval:** Model create/update requires exact source approval; user saves/restores are explicit UI commands.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-005 — Model-driven selected artifact updates

- **Category:** Artifacts
- **Description:** Uses scoped selected-version references and exact approval for full replacement versions.
- **Entry Points:** artifact_read/artifact_update; Artifact task selected version
- **Backend:** {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.prepare", "line": 93, "end_line": 112}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.prepare", "line": 93}, "scope": "Uses scoped selected-version references and exact approval for full replacement versions."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_versions.ArtifactVersionTests::test_model_update_requires_selected_scope_and_exact_head", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_chat.ArtifactChatTests::test_selected_version_references_are_durable_and_bound_source_reads", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No unselected artifact reads; stale heads reject; source disclosure has separate consent.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local immutable storage; cloud source disclosure requires separate explicit consent.
- **User Approval:** Model create/update requires exact source approval; user saves/restores are explicit UI commands.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-006 — Conversation artifact cards and task restoration

- **Category:** Artifacts
- **Description:** Binds tasks/references/cards to conversation, restores metadata safely and separates narrow Conversation/Artifact views.
- **Entry Points:** Artifact task opt-in; Artifact metadata tray
- **Backend:** {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.validate_binding", "line": 47, "end_line": 59}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_service.py", "symbol": "ArtifactService.validate_binding", "line": 47}, "scope": "Binds tasks/references/cards to conversation, restores metadata safely and separates narrow Conversation/Artifact views."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_chat.ArtifactChatTests::test_composer_conversation_artifact_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_chat.ArtifactChatTests::test_foreign_missing_and_unopted_references_fail_before_dispatch", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Attachments rejected in bounded artifact task mode; reload/restoration does not preview or resume automatically.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local immutable storage; cloud source disclosure requires separate explicit consent.
- **User Approval:** Model create/update requires exact source approval; user saves/restores are explicit UI commands.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-007 — Restricted HTML/CSS/JavaScript preview

- **Category:** Artifacts
- **Description:** Runs guest JavaScript in bounded QuickJS/WASM worker behind finite DOM/event/form/canvas broker, opaque frame and separate loopback assets.
- **Entry Points:** Explicit Preview/Refresh
- **Backend:** {"path": "backend/core/preview_sessions.py", "symbol": "PreviewManager.open", "line": 45, "end_line": 72}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding; PRIVATE_AGENT_PREVIEWS_ENABLED=true; Installed integrity-matched assets/runtime
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/preview_sessions.py", "symbol": "PreviewManager.open", "line": 45}, "scope": "Runs guest JavaScript in bounded QuickJS/WASM worker behind finite DOM/event/form/canvas broker, opaque frame and separate loopback assets."}; {"kind": "checkpoint_test", "ref": "tests.test_preview_runtime.ProductionPreviewTests::test_production_browser_preview", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No unrestricted browser JS/imports/network/desktop APIs. Fixture isolation evidence, not universal OS/browser security.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Main authenticated source, cookie-free loopback127.0.0.2 assets; no runtime CDN.
- **User Approval:** Explicit preview, separate from source approval.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-008 — Interactive charts

- **Category:** Artifacts
- **Description:** Renders validated bar/line/scatter data with point/legend interactions and explicit image export.
- **Entry Points:** Chart artifact preview; Parent export controls
- **Backend:** {"path": "backend/core/artifact_visuals.py", "symbol": "parse_visual", "line": 87, "end_line": 96}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding; Previews enabled
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_visuals.py", "symbol": "parse_visual", "line": 87}, "scope": "Renders validated bar/line/scatter data with point/legend interactions and explicit image export."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_visual_browser.VisualBrowserTests::test_chart_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Finite schema,1–8 series,1000 combined points; arbitrary library options/callback source unsupported.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-009 — Interactive structured diagrams

- **Category:** Artifacts
- **Description:** Renders validated nodes/edges with node selection, fit and explicit export through trusted renderer.
- **Entry Points:** Diagram artifact preview
- **Backend:** {"path": "backend/core/artifact_visuals.py", "symbol": "parse_visual", "line": 87, "end_line": 96}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding; Previews enabled
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/artifact_visuals.py", "symbol": "parse_visual", "line": 87}, "scope": "Renders validated nodes/edges with node selection, fit and explicit export through trusted renderer."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_visual_browser.VisualBrowserTests::test_diagram_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** 100 nodes/200 edges; no raw Mermaid/SVG/directives/external links.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-010 — VM-only interactive dashboards

- **Category:** Artifacts
- **Description:** Guest callbacks update/select/create/destroy charts/diagrams through validated bridge while callback references stay in QuickJS.
- **Entry Points:** html_app dashboard preview
- **Backend:** {"path": "backend/core/preview_sessions.py", "symbol": "PreviewManager.open", "line": 45, "end_line": 72}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** PRIVATE_AGENT_ARTIFACTS_ENABLED=true; Explicit task opt-in/conversation binding; Previews enabled
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/preview_sessions.py", "symbol": "PreviewManager.open", "line": 45}, "scope": "Guest callbacks update/select/create/destroy charts/diagrams through validated bridge while callback references stay in QuickJS."}; {"kind": "checkpoint_test", "ref": "tests.test_preview_runtime.ProductionPreviewTests::test_vm_broker_contract", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_preview_runtime.ProductionPreviewTests::test_production_browser_preview", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Restricted runtime subset, not arbitrary React/browser JavaScript or plugin loading.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### ART-011 — Preview disposal and resource limits

- **Category:** Artifacts
- **Description:** Disposes workers/ports/listeners on close/error/lease expiry, uses deadlines and VM/broker limits.
- **Entry Points:** Code/Close/Refresh/visibility/lifecycle
- **Backend:** {"path": "backend/core/preview_sessions.py", "symbol": "PreviewManager.close", "line": 81, "end_line": 85}
- **Frontend:** {"path": "frontend/artifact-panel.js", "symbol": "open", "line": 148, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/artifact-chat.js", "symbol": "submit", "line": 45, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Enabled preview
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/preview_sessions.py", "symbol": "PreviewManager.close", "line": 81}, "scope": "Disposes workers/ports/listeners on close/error/lease expiry, uses deadlines and VM/broker limits."}; {"kind": "checkpoint_test", "ref": "tests.test_preview_runtime.ProductionPreviewTests::test_production_browser_preview", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Headless visibility uses synthetic signals, not native OS tab suspension. No universal renderer-resource/zero-day guarantee.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.


## Autonomy

### RUN-002 — Store plan and choose sequential actions

- **Category:** Autonomy
- **Description:** Accepts a model-supplied plan and validates one tool action per turn, recording tool observations for subsequent decisions.
- **Entry Points:** Durable run loop
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 541, "end_line": 713}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 537}, "scope": "Accepts a model-supplied plan and validates one tool action per turn, recording tool observations for subsequent decisions."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_real_read_and_event_replay", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "fresh_audit_probe", "ref": "AUD-WORKFLOW-001", "file": "build/audit-discovery.json", "scope": "Actual RunEngine/SQLite/filesystem/Git with scripted model decisions; not model intelligence"}
- **Limitations:** Engine does not independently invent, score or prove plan quality. Native multi-call batches are rejected. Real-model tool selection/replanning not demonstrated.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### RUN-008 — Concurrent independent runs

- **Category:** Autonomy
- **Description:** Engine can hold independent tasks concurrently; scheduler can dispatch different jobs without waiting for each model result.
- **Entry Points:** Multiple Agent Workspace tasks; Different scheduled jobs
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunEngine.start", "line": 399, "end_line": 398}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunEngine.start", "line": 396}, "scope": "Engine can hold independent tasks concurrently; scheduler can dispatch different jobs without waiting for each model result."}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_invalid_prompt_cannot_starve_other_jobs", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Not a supervisor that automatically decomposes a goal or aggregates parallel tool-capable workers.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### RUN-009 — Bounded output acceptance and response-only completion

- **Category:** Autonomy
- **Description:** Persists caller-defined file_created/path/optional-SHA256 and artifact_created acceptance checks, adds a narrow English file/artifact convenience grammar, checks current file bytes against same-run receipts, and blocks missing/changed/unsupported claimed effects. Answer-only completion explicitly records response_only with completion_verified=false.
- **Entry Points:** Final model response
- **Backend:** {"path": "backend/core/goal_acceptance.py", "symbol": "verify_outputs", "line": 42}; {"path": "backend/core/goal_acceptance.py", "symbol": "checks_for", "line": 23}; {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 541}; {"path": "backend/api/run_routes.py", "symbol": "RunRequest", "line": 34}
- **Frontend:** {"path": "frontend/activity.js", "symbol": null, "line": 192}; {"path": "frontend/activity-state.js", "symbol": "applySnapshot", "line": 67}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** PARTIAL
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 537}, "scope": "Marks a run COMPLETED when a valid final answer arrives; tool receipts are validated separately.", "historical_pre_repair": true}; {"kind": "fresh_audit_probe", "ref": "AUD-SEMANTIC-001", "file": "build/audit-discovery.json", "scope": "Scripted false completion accepted without independent goal validation", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_acceptance_check_cannot_read_protected_path", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_equivalent_workspace_paths_match_the_write_receipt", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_explanation_of_past_effect_is_not_an_execution_claim", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_explicit_hash_mismatch_and_artifact_absence_block_completion", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_explicit_output_check_survives_restart_and_requires_run_receipt", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_missing_requested_file_is_not_completed", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_unsupported_effect_claim_without_receipt_is_blocked", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_valid_file_and_answer_only_have_accurate_completion_basis", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.GoalAcceptanceTests::test_verified_write_is_rechecked_at_final", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Not arbitrary language or semantic correctness verification. Convenience inference covers only a narrow grammar; use explicit API acceptance_checks for reliable specified outputs. Artifact checks establish a committed artifact/version receipt, not correctness of its contents. MCP receipts do not prove external effects.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.


## Configuration

### SYS-001 — Authenticated backend settings persistence

- **Category:** Configuration
- **Description:** Loads/saves non-secret settings JSON and routes recognized credentials to vault; allows explicit routing/model endpoint configuration.
- **Entry Points:** GET/POST /api/settings; Settings modal
- **Backend:** {"path": "backend/api/main.py", "symbol": "save_settings", "line": 165, "end_line": 185}
- **Frontend:** {"path": "frontend/app.js", "symbol": "syncSettingsToBackend", "line": 3834, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "save_settings", "line": 165}, "scope": "Loads/saves non-secret settings JSON and routes recognized credentials to vault; allows explicit routing/model endpoint configuration."}; {"kind": "checkpoint_test", "ref": "tests.test_api.ApiTests::test_settings_never_returns_key_and_preserves_it_on_empty_save", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Not every visible frontend preference is used by backend. Real user configuration was not read in this audit.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local settings; selected endpoints and policy determine later transmission.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.


## Conversation

### CHAT-001 — Ordinary chat and bounded legacy agent mode

- **Category:** Conversation
- **Description:** Accepts messages/history/images and runs one chat turn or at most six XML-agent turns. Real inference depends on configured provider.
- **Entry Points:** Chat send; POST /api/chat
- **Backend:** {"path": "backend/core/orchestrator.py", "symbol": "AgentOrchestrator.process_message", "line": 35, "end_line": 285}
- **Frontend:** {"path": "frontend/app.js", "symbol": "appendMessage", "line": 445, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/workspace.js", "symbol": "mountChatRun", "line": 117, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Configured allowed provider/model
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/orchestrator.py", "symbol": "AgentOrchestrator.process_message", "line": 35}, "scope": "Accepts messages/history/images and runs one chat turn or at most six XML-agent turns. Real inference depends on configured provider."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_chat.ArtifactChatTests::test_composer_conversation_artifact_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Synthetic provider browser evidence, not a live model. Separate from durable RunEngine; legacy requests lack durable restart continuation.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local with loopback Ollama; prompts/images and authorized context leave computer for cloud providers.
- **User Approval:** Provider choice/privacy policy; terminal requests require separate approval.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### CHAT-002 — Conversation storage and reload

- **Category:** Conversation
- **Description:** Reads/writes JSON conversation records; frontend restores conversation content and artifact mode/reference metadata.
- **Entry Points:** Chat conversation sidebar; GET/POST /api/conversations
- **Backend:** {"path": "backend/api/main.py", "symbol": "save_conversations", "line": 201, "end_line": 210}
- **Frontend:** {"path": "frontend/app.js", "symbol": "appendMessage", "line": 445, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/workspace.js", "symbol": "mountChatRun", "line": 117, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "save_conversations", "line": 201}, "scope": "Reads/writes JSON conversation records; frontend restores conversation content and artifact mode/reference metadata."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_chat.ArtifactChatTests::test_composer_conversation_artifact_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Legacy conversation JSON lacks multi-process/multi-tab conflict guarantees; not semantic memory.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Stored in local data directory; model history disclosure depends task policy.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### CHAT-003 — Legacy chat progress SSE

- **Category:** Conversation
- **Description:** Streams execution draft/status updates and emits final_response after orchestration finishes.
- **Entry Points:** POST /api/chat
- **Backend:** {"path": "backend/api/main.py", "symbol": "chat", "line": 315, "end_line": 375}
- **Frontend:** {"path": "frontend/app.js", "symbol": "appendMessage", "line": 445, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/workspace.js", "symbol": "mountChatRun", "line": 117, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** PARTIAL
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "chat", "line": 315}, "scope": "Streams execution draft/status updates and emits final_response after orchestration finishes."}; {"kind": "checkpoint_test", "ref": "tests.test_artifact_chat.ArtifactChatTests::test_composer_conversation_artifact_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Not provider-token streaming. Final response is buffered; frontend suppresses legacy draft/think content. Durable run stream is a different workflow.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Same routing as chat.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### CHAT-004 — Prompt-engineer instruction mode

- **Category:** Conversation
- **Description:** Adds a prompt-architect instruction to the system context.
- **Entry Points:** Chat prompt-engineer toggle; ChatRequest.prompt_engineer
- **Backend:** {"path": "backend/core/orchestrator.py", "symbol": "AgentOrchestrator.process_message", "line": 35, "end_line": 285}
- **Frontend:** {"path": "frontend/app.js", "symbol": "appendMessage", "line": 445, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/workspace.js", "symbol": "mountChatRun", "line": 117, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/orchestrator.py", "symbol": "AgentOrchestrator.process_message", "line": 35}, "scope": "Adds a prompt-architect instruction to the system context."}
- **Limitations:** Instruction change only; no measured quality gain or separate prompt-generation engine.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Included in selected model request.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Unknown / not independently established.

### CHAT-005 — Legacy attachment/vision request forwarding

- **Category:** Conversation
- **Description:** ChatRequest accepts images; orchestration forwards images to provider recovery calls.
- **Entry Points:** Ordinary chat attachments; POST /api/chat
- **Backend:** {"path": "backend/api/main.py", "symbol": "ChatRequest", "line": 66, "end_line": 77}
- **Frontend:** {"path": "frontend/app.js", "symbol": "appendMessage", "line": 445, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/workspace.js", "symbol": "mountChatRun", "line": 117, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Compatible model and request format
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "ChatRequest", "line": 66}, "scope": "ChatRequest accepts images; orchestration forwards images to provider recovery calls."}
- **Limitations:** Provider/image wire support is model-specific and not live verified. Artifact-task composer rejects attachments. Upload parsing is not broad document ingestion.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Images can leave machine when selected cloud path permits inference.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Unknown / not independently established.


## Developer/internal

### SYS-002 — Backend process health

- **Category:** Developer/internal
- **Description:** Returns static backend health/version/path information; does not test model readiness or inference.
- **Entry Points:** GET /health
- **Backend:** {"path": "backend/api/main.py", "symbol": "health_check", "line": 140, "end_line": 147}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "health_check", "line": 140}, "scope": "Returns static backend health/version/path information; does not test model readiness or inference."}
- **Limitations:** A200 does not establish Ollama/NVIDIA/model health.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local response.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Unknown / not independently established.

### SYS-003 — Reject unsupported frontend diagnostic storage

- **Category:** Developer/internal
- **Description:** FRONTEND_ERROR/FRONTEND_REJECTION requests return explicit HTTP400 saying reports are not stored; they do not claim logging success or invoke inference.
- **Entry Points:** POST /api/chat diagnostic message
- **Backend:** {"path": "backend/api/main.py", "symbol": "chat", "line": 315}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "chat", "line": 315}, "scope": "Special FRONTEND_ERROR/FRONTEND_REJECTION messages receive a canned logged-success response before orchestration.", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_api.RepairApiTests::test_frontend_diagnostics_are_not_falsely_acknowledged_or_forwarded", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_api.RepairApiTests::test_output_contract_is_validated_and_persisted_before_dispatch", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_api.RepairApiTests::test_uncertain_terminal_result_does_not_continue_model", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No server-side telemetry/diagnostic persistence service was added. Browser console remains the diagnostic source.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### SYS-004 — OpenAPI and interactive API documentation

- **Category:** Developer/internal
- **Description:** FastAPI registers OpenAPI, Swagger and ReDoc routes behind local security middleware.
- **Entry Points:** /openapi.json; /docs; /redoc
- **Backend:** {"path": "backend/api/main.py", "symbol": "app", "line": 33}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "app", "line": 33}, "scope": "FastAPI registers OpenAPI, Swagger and ReDoc routes behind local security middleware."}
- **Limitations:** API schema describes declared endpoints, not proof their side effects succeed. Runtime discovery captured84 route objects including mounts/docs.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Unknown / not independently established.


## Documents

### DOC-001 — Markdown/text document CRUD

- **Category:** Documents
- **Description:** List/read/create/overwrite/delete local .md/.txt files.
- **Entry Points:** GET/POST /api/documents; GET/DELETE /api/documents/{name}
- **Backend:** {"path": "backend/core/documents.py", "symbol": "DocumentsManager", "line": 10, "end_line": 80}
- **Frontend:** {"path": "frontend/app.js", "lines": [2350, 2505], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/documents.py", "scope": "DocumentsManager"}; {"kind": "fresh_local_workflow", "ref": "audit-int-crud-2026-11-04", "scope": "Actual disposable filesystem; manager operations, not browser/API end-to-end"}
- **Limitations:** Fresh actual temporary filesystem manager workflow passed; no browser workflow; no version/concurrency protection.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local plaintext content/metadata retained; AI document edit or comparison explicitly sends supplied content to selected model.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### DOC-002 — AI document revision

- **Category:** Documents
- **Description:** Sends supplied content/instruction to selected model and returns revised text.
- **Entry Points:** POST /api/documents/ai-edit
- **Backend:** {"path": "backend/core/documents.py", "symbol": "ai_edit", "line": 64, "end_line": 80}
- **Frontend:** {"path": "frontend/app.js", "lines": [2350, 2505], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/documents.py", "scope": "ai_edit"}
- **Limitations:** Full content disclosed to model; no output diff validation or automatic persistence; no live edit called.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local plaintext content/metadata retained; AI document edit or comparison explicitly sends supplied content to selected model.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### DOC-003 — Profile/system markdown documents

- **Category:** Documents
- **Description:** Seeds missing user/system markdown and UI can edit as documents.
- **Entry Points:** Startup USER.md/MEMORY.md seeding; profile UI
- **Backend:** {"path": "backend/api/main.py", "symbol": "startup_event", "line": 83, "end_line": 129}
- **Frontend:** {"path": "frontend/app.js", "lines": [2350, 2505], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/api/main.py", "scope": "startup_event"}
- **Limitations:** MEMORY.md seed contains fixed original workspace path and generic claims; separate from Chroma vector memory.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local plaintext content/metadata retained; AI document edit or comparison explicitly sends supplied content to selected model.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### DOC-006 — Multiple document tabs unavailable

- **Category:** Documents
- **Description:** The two nonfunctional tab controls are disabled with explicit explanations; the supported single-editor/document-library flow remains.
- **Entry Points:** Documents/Research inline control: addDocTab / closeDocTab
- **Backend:** None.
- **Frontend:** {"path": "frontend/index.html", "symbol": null, "line": 548}
- **Requirements:** Missing frontend handler implementation
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Undefined runtime global addDocTab / closeDocTab; source handler inventory agrees. No destructive clicks.", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** Multi-document tabs were not implemented in this repair. Disabled UI is truthful unavailability, not delivered tab functionality.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** No working action to certify.
- **User Approval:** User click does not repair or grant missing functionality.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### DOC-007 — Duplicate document as an unsaved draft

- **Category:** Documents
- **Description:** Copies current text into a new unsaved draft with a copy title and clears the source document identity. Explicit existing Save creates the second document through the actual backend.
- **Entry Points:** Documents/Research inline control: duplicateDocument
- **Backend:** {"path": "backend/api/main.py", "symbol": "save_document", "line": 503}
- **Frontend:** {"path": "frontend/app.js", "symbol": "duplicateDocument", "line": 2406}
- **Requirements:** Missing frontend handler implementation
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Undefined runtime global duplicateDocument; source handler inventory agrees. No destructive clicks.", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** Duplicate does not save automatically. Existing document Save semantics still apply; this is not a new exclusive-create backend contract.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** No working action to certify.
- **User Approval:** User click does not repair or grant missing functionality.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.


## Durable execution

### RUN-001 — Create bounded durable tasks

- **Category:** Durable execution
- **Description:** Creates SQLite run snapshots and executes model/tool turns in the existing engine.
- **Entry Points:** Agent Workspace; Run task; POST /api/runs
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 541, "end_line": 713}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Allowed model; Approved workspace
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 537}, "scope": "Creates SQLite run snapshots and executes model/tool turns in the existing engine."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_real_read_and_event_replay", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "fresh_audit_probe", "ref": "AUD-WORKFLOW-001", "file": "build/audit-discovery.json", "scope": "Actual RunEngine/SQLite/filesystem/Git with scripted model decisions; not model intelligence"}
- **Limitations:** Controlled scripted decisions verify engine, not model intelligence or arbitrary goals.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Task prompt reaches selected model; workspace/source disclosure has additional checks.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### RUN-003 — Exact action approval and rejection

- **Category:** Durable execution
- **Description:** Persistently binds approval to one action identity; rejection cancels and delayed approval does not authorize another proposal.
- **Entry Points:** Activity approval UI; POST /api/runs/{run_id}/approval
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunStore.decide_approval", "line": 324, "end_line": 337}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunStore.decide_approval", "line": 321}, "scope": "Persistently binds approval to one action identity; rejection cancels and delayed approval does not authorize another proposal."}; {"kind": "checkpoint_test", "ref": "tests.test_run_review::test_delayed_approval_does_not_authorize_next_action", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_write_waits_for_durable_approval_then_resume", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** None.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Required for write_file, every mcp_call and model artifact mutations; source preview before approval.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### RUN-004 — Pause, resume and cancellation

- **Category:** Durable execution
- **Description:** Cancels the actual worker request, persists lifecycle state and serializes concurrent start/stop controls.
- **Entry Points:** Activity controls; POST /api/runs/{run_id}/{operation}
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunEngine.stop", "line": 418, "end_line": 417}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunEngine.stop", "line": 415}, "scope": "Cancels the actual worker request, persists lifecycle state and serializes concurrent start/stop controls."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_cancel_propagates_to_model", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_concurrent_resume_cannot_replace_a_cancelling_worker", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Cancellation cannot promise provider/server rollback. In-flight non-read effects remain BLOCKED.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Explicit user control; not permission to replay uncertain actions.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### RUN-005 — Restart recovery and replay

- **Category:** Durable execution
- **Description:** Recovers existing runs as paused or blocked, retains pending approvals and replays persistent events without executing them.
- **Entry Points:** Startup; GET /api/runs/{run_id}/events; Explicit Resume
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunStore.recover_interrupted", "line": 342, "end_line": 358}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunStore.recover_interrupted", "line": 339}, "scope": "Recovers existing runs as paused or blocked, retains pending approvals and replays persistent events without executing them."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_restart_pauses_running_task", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_waiting_approval_survives_restart_and_rejection_is_cancelled", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_streaming_routes.RouteStreamTests::test_cursor_replay_is_read_only_and_includes_run_id", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "fresh_audit_probe", "ref": "AUD-WORKFLOW-001", "file": "build/audit-discovery.json", "scope": "Actual RunEngine/SQLite/filesystem/Git with scripted model decisions; not model intelligence"}
- **Limitations:** No automatic restart continuation; one owning engine/backend process supported.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### RUN-006 — Execution budgets and bounded protocol recovery

- **Category:** Durable execution
- **Description:** Enforces model/tool/time budgets, bounds malformed action recovery and blocks repeated actions lacking new evidence.
- **Entry Points:** Task budgets and engine loop
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 541, "end_line": 713}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunEngine._run", "line": 537}, "scope": "Enforces model/tool/time budgets, bounds malformed action recovery and blocks repeated actions lacking new evidence."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_budget_exhaustion_does_not_claim_completion", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_run_review::test_actual_provider_attempts_obey_model_call_budget", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_invalid_protocol_is_bounded", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_run_review::test_approved_tool_is_bounded_by_remaining_run_time", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Budget pauses preserve consumed budgets; no guarantee the model can solve the goal.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### RUN-007 — Uncertain side-effect protection

- **Category:** Durable execution
- **Description:** Retains in_flight effects on interruption/error and denies automatic replay until inspection.
- **Entry Points:** Tool execution; Startup recovery
- **Backend:** {"path": "backend/core/runs.py", "symbol": "RunEngine._execute", "line": 473, "end_line": 535}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/runs.py", "symbol": "RunEngine._execute", "line": 469}, "scope": "Retains in_flight effects on interruption/error and denies automatic replay until inspection."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_uncertain_side_effect_is_blocked_not_replayed", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_uncertain_tool_effect_blocks_restart_retry_and_future_occurrences", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_disconnect_blocks_uncertain_durable_action_without_replay", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Conservative blocking, not exactly-once external execution or rollback.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.


## Frontend and preferences

### UI-001 — Navigation, settings tabs and command search

- **Category:** Frontend and preferences
- **Description:** View switching and command filtering navigate native app views; eight settings destinations select panels.
- **Entry Points:** sidebar navigation; Ctrl+K / Search workspace; Settings menu
- **Backend:** None.
- **Frontend:** {"path": "frontend/shell.js", "line": 22}; {"path": "frontend/shell.js", "line": 71}; {"path": "frontend/app.js", "line": 2040, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 3761, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/shell.js:22"}; {"kind": "source_or_probe", "ref": "frontend/shell.js:71"}; {"kind": "source_or_probe", "ref": "frontend/app.js:2040"}; {"kind": "source_or_probe", "ref": "frontend/app.js:3761"}; {"kind": "source_or_probe", "ref": "build/audit-ui-browser.json"}
- **Limitations:** Search workspace searches commands, not files/messages or backend content. Disposable integration probe verifies only Documents command navigation, eight settings panel visibility, light-theme reload persistence, and the stated desktop/mobile layout observations. Other navigation commands, theme presets, custom colors, imports and exports remain source-only.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-002 — Theme presets, custom colors and import/export

- **Category:** Frontend and preferences
- **Description:** Six presets, custom CSS colors, JSON import/export and reset persist private-agent-theme.
- **Entry Points:** theme sidebar toggle; Settings / General
- **Backend:** None.
- **Frontend:** {"path": "frontend/app.js", "line": 3329, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 3425, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 3455, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 3490, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 3512, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:3329"}; {"kind": "source_or_probe", "ref": "frontend/app.js:3425"}; {"kind": "source_or_probe", "ref": "frontend/app.js:3455"}; {"kind": "source_or_probe", "ref": "frontend/app.js:3490"}; {"kind": "source_or_probe", "ref": "frontend/app.js:3512"}; {"kind": "source_or_probe", "ref": "build/audit-ui-browser.json"}
- **Limitations:** Export not downloaded; import required keys only, no comprehensive color/schema validation. Disposable integration probe verifies only Documents command navigation, eight settings panel visibility, light-theme reload persistence, and the stated desktop/mobile layout observations. Other navigation commands, theme presets, custom colors, imports and exports remain source-only.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-003 — Sidebar and context layout preferences

- **Category:** Frontend and preferences
- **Description:** Collapse state, active details tab and inspector width persist; narrow view collapses sidebars.
- **Entry Points:** Collapse Sidebar; Toggle context panel; Resize context panel; details tabs
- **Backend:** None.
- **Frontend:** {"path": "frontend/app.js", "line": 4331, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 4341, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 4406, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/shell.js", "line": 36}; {"path": "frontend/shell.js", "line": 58}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:4331"}; {"kind": "source_or_probe", "ref": "frontend/app.js:4341"}; {"kind": "source_or_probe", "ref": "frontend/app.js:4406"}; {"kind": "source_or_probe", "ref": "frontend/shell.js:36"}; {"kind": "source_or_probe", "ref": "frontend/shell.js:58"}
- **Limitations:** Pointer and keyboard resize not independently exercised in this audit.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-004 — Prompt templates with real line breaks

- **Category:** Frontend and preferences
- **Description:** Applies existing prompt templates with actual line breaks rather than escaped literal text.
- **Entry Points:** Prompt Templates modal / Write Code / Debug / Refactor / Explain
- **Backend:** None.
- **Frontend:** {"path": "frontend/app.js", "symbol": "selectPromptTemplate", "line": 330}; {"path": "frontend/app.js", "symbol": null, "line": 322}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:309", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/app.js:322", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/app.js:330", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "build/audit-ui-browser.json", "historical_pre_repair": true}; {"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Template application produces literal backslash-n instead of line breaks.", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** Template application verified; output quality of a real model is unverified.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### UI-005 — Session search, date filter, export and continuation

- **Category:** Frontend and preferences
- **Description:** Locally filters conversation title/message text/date; continue selects chat; export constructs JSON download.
- **Entry Points:** Documents / Sessions; session detail dialog
- **Backend:** {"path": "backend/api/main.py", "symbol": "get_conversations", "line": 190, "end_line": 198}; {"path": "backend/api/main.py", "symbol": "save_conversations", "line": 201, "end_line": 210}
- **Frontend:** {"path": "frontend/app.js", "line": 1562, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 1626, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 1678, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 1685, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:1562"}; {"kind": "source_or_probe", "ref": "frontend/app.js:1626"}; {"kind": "source_or_probe", "ref": "frontend/app.js:1678"}; {"kind": "source_or_probe", "ref": "frontend/app.js:1685"}
- **Limitations:** Does not prove backend session retrieval or export file correctness; download intentionally not exercised.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-006 — Persistent browser profile labels

- **Category:** Frontend and preferences
- **Description:** Persists validated named browser label records and reconstructs options before selection. Reload and actual backend restart retain selection. Labels explicitly share backend settings, credentials and data.
- **Entry Points:** Settings / Memory / Active Profile / Create
- **Backend:** None.
- **Frontend:** {"path": "frontend/app.js", "symbol": "createNewProfile", "line": 4304}; {"path": "frontend/app.js", "symbol": "loadBrowserProfiles", "line": 4284}; {"path": "frontend/app.js", "symbol": "switchProfile", "line": 4278}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/index.html:1521", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/app.js:4242", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/app.js:4248", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "build/audit-ui-browser.json", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** Browser localStorage only; this does not implement isolated environments, accounts, per-profile credentials or backend state. Browser-origin/data removal loses labels.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### UI-007 — Settings backup and restore

- **Category:** Frontend and preferences
- **Description:** Exports allowlisted noncredential localStorage keys and imports arbitrary nonnull JSON keys.
- **Entry Points:** Settings / Credentials / Backup / Restore
- **Backend:** {"path": "backend/api/main.py", "symbol": "get_settings", "line": 158, "end_line": 162}; {"path": "backend/api/main.py", "symbol": "save_settings", "line": 165, "end_line": 185}
- **Frontend:** {"path": "frontend/app.js", "line": 4263, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 4297, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/security.js", "line": 3}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:4263"}; {"kind": "source_or_probe", "ref": "frontend/app.js:4297"}; {"kind": "source_or_probe", "ref": "frontend/security.js:3"}
- **Limitations:** Restore writes browser state and calls loadAllSettings without backend sync. Actual server schedules/MCP catalogue are not included; stale cronJobs/mcpServers local keys are exported. Base URL override keys omitted from backup.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-008 — Backend connection, proxy and updater preferences

- **Category:** Frontend and preferences
- **Description:** Stores preferences and POSTs settings; remote selection reveals URL/token fields.
- **Entry Points:** Settings / General / Backend Connection / HTTP Proxy / Auto-updates
- **Backend:** {"path": "backend/api/main.py", "symbol": "save_settings", "line": 165, "end_line": 185}
- **Frontend:** {"path": "frontend/app.js", "line": 3982, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 3798, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/security.js", "line": 34}; {"path": "frontend/index.html", "line": 1638, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:3982"}; {"kind": "source_or_probe", "ref": "frontend/app.js:3798"}; {"kind": "source_or_probe", "ref": "frontend/security.js:34"}; {"kind": "source_or_probe", "ref": "frontend/index.html:1638"}
- **Limitations:** Frontend fetch enforces same origin; saved remote URL does not route API requests. Proxy/auto-update preferences have no consuming source reference found in frontend/backend bounded search; SW update registration is independent.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-009 — Profile instructions and toolset preference save flows

- **Category:** Frontend and preferences
- **Description:** Local preferences are written; soul/system instructions have backend consumers after settings reach server.
- **Entry Points:** Settings / Memory / Save Customizations; Settings / Tools / toggles
- **Backend:** {"path": "backend/api/main.py", "symbol": "save_settings", "line": 165, "end_line": 185}
- **Frontend:** {"path": "frontend/app.js", "line": 4022, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 4032, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 3798, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:4022"}; {"kind": "source_or_probe", "ref": "frontend/app.js:4032"}; {"kind": "source_or_probe", "ref": "frontend/app.js:3798"}; {"kind": "source_or_probe", "ref": "backend/core/orchestrator.py:319"}
- **Limitations:** These dedicated handlers do not call syncSettingsToBackend. Reopening loadAllSettings may overwrite local edits with server values; unrelated general/credential/model save can later sync these values.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-010 — Truthful Brain control availability

- **Category:** Frontend and preferences
- **Description:** Runtime health action reports unavailable; disconnected configuration/selection controls are explicitly disabled. No fabricated confidence or healthy status is emitted.
- **Entry Points:** Memory & Skills / enable switches / settings / Select / Audit all / skill menu
- **Backend:** None.
- **Frontend:** {"path": "frontend/app.js", "symbol": "auditAllSkills", "line": 3109}; {"path": "frontend/index.html", "symbol": null, "line": 781}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** PARTIAL
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/index.html:783", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/index.html:794", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/index.html:811", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/index.html:823", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/index.html:886", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/index.html:900", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/index.html:915", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/index.html:927", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/app.js:3065", "historical_pre_repair": true}; {"kind": "source_or_probe", "ref": "frontend/app.js:3070", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** No genuine runtime skill-health auditing, extraction controls or bulk selection added. Metadata listing is separate from verified skill execution.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### UI-011 — Folder picker workspace indicator

- **Category:** Frontend and preferences
- **Description:** Folder picker derives display folder/path labels from first selected relative filename.
- **Entry Points:** Creative tools / Select workspace
- **Backend:** None.
- **Frontend:** {"path": "frontend/app.js", "line": 274, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 282, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/app.js:274"}; {"kind": "source_or_probe", "ref": "frontend/app.js:282"}
- **Limitations:** Does not submit directory files, change backend PRIVATE_AGENT_WORKSPACE or persist workspace selection.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.

### UI-013 — Activity presentation and copy preferences

- **Category:** Frontend and preferences
- **Description:** Local display/collapse preferences persist; diagnostics copy reports clipboard unavailable; reasoning display is opt-in.
- **Entry Points:** activity Display mode; Collapse activity; Copy diagnostics; Provider reasoning disclosure
- **Backend:** None.
- **Frontend:** {"path": "frontend/activity.js", "line": 110, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/activity.js", "line": 132, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/activity.js", "line": 143, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Native browser; application bootstrap succeeds
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source_or_probe", "ref": "frontend/activity.js:110"}; {"kind": "source_or_probe", "ref": "frontend/activity.js:132"}; {"kind": "source_or_probe", "ref": "frontend/activity.js:143"}
- **Limitations:** Actual run execution/approval semantics owned by run audit.
- **Failure Behavior:** See controls and findings; browser failures must not be inferred from source-only enumeration.
- **Privacy:** Browser preference state is localStorage; credentials intercepted by security.js transient map. Backend settings and conversations have separate server persistence.
- **User Approval:** User activates control; no external action performed by this audit.
- **Confidence:** {"level": "medium", "reason": "high for cited source, bounded for unexercised behavior"}
- **Next Action:** Review associated finding where present; otherwise retain current behavior.


## Git

### GIT-001 — Legacy Git status/branch API

- **Category:** Git
- **Description:** Runs git status and branch in server process cwd.
- **Entry Points:** GET /api/git/status
- **Backend:** {"path": "backend/api/main.py", "symbol": "api_git_status", "line": 885, "end_line": 892}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "api_git_status", "line": 885}, "scope": "Runs git status and branch in server process cwd."}
- **Limitations:** Not bound to approved workspace; ignores nonzero Git return codes; subprocess blocks async handler.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local Git metadata returned to authenticated caller.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Use shared bounded workspace Git implementation.

### GIT-002 — Legacy Git diff API

- **Category:** Git
- **Description:** Returns git diff text from server cwd.
- **Entry Points:** GET /api/git/diff
- **Backend:** {"path": "backend/api/main.py", "symbol": "api_git_diff", "line": 895, "end_line": 901}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "symbol": "api_git_diff", "line": 895}, "scope": "Returns git diff text from server cwd."}
- **Limitations:** Ignores exit codes and lacks output cap/workspace binding; no mutation.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** May expose tracked diffs to authenticated caller; not automatic cloud disclosure.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Unknown / not independently established.

### GIT-003 — Typed Git mutations

- **Category:** Git
- **Description:** No commit/stage/branch/push action is present in the durable tool registry.
- **Entry Points:** Requested Git mutation workflow
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}, "scope": "No commit/stage/branch/push action is present in the durable tool registry."}
- **Limitations:** Optional arbitrary host execution is a different permission boundary.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Implement narrowly scoped approved operations in disposable Git tests before release.

### TOOL-004 — Inspect Git status through typed dispatcher

- **Category:** Git
- **Description:** Runs actual git status in the configured workspace with timeout and bounded output.
- **Entry Points:** git_status tool
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119, "end_line": 185}
- **Frontend:** {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119}, "scope": "Runs actual git status in the configured workspace with timeout and bounded output."}; {"kind": "fresh_audit_probe", "ref": "AUD-WORKFLOW-001", "file": "build/audit-discovery.json", "scope": "Actual RunEngine/SQLite/filesystem/Git with scripted model decisions; not model intelligence"}
- **Limitations:** Requires installed Git/repository. No commit, branch mutation, push or PR operation.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local subprocess; controlled temporary Git repo used.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.


## MCP

### MCP-001 — Register and retain loopback MCP endpoints

- **Category:** MCP
- **Description:** Stores operator-registered literal loopback HTTP endpoints; restart retains registration but does not reconnect.
- **Entry Points:** Settings MCP; GET/POST /api/mcp/servers
- **Backend:** {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.register", "line": 176, "end_line": 185}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderMcpServers", "line": 4207, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Already running trusted local server
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.register", "line": 176}, "scope": "Stores operator-registered literal loopback HTTP endpoints; restart retains registration but does not reconnect."}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_endpoints_are_literal_loopback_and_records_restart_disconnected", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** None.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Client requests go only to registered literal loopback endpoint; server may itself use network.
- **User Approval:** Explicit registration and connect; legacy browser commands remain inert.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### MCP-002 — Connect and discover MCP tools

- **Category:** MCP
- **Description:** Performs real initialize/initialized and bounded paginated tools/list against JSON HTTP MCP servers.
- **Entry Points:** POST /api/mcp/servers/{server_id}/connect; Show tools; mcp_list_servers; mcp_list_tools
- **Backend:** {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.connect", "line": 223, "end_line": 245}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderMcpServers", "line": 4207, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Registered compatible local server
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.connect", "line": 223}, "scope": "Performs real initialize/initialized and bounded paginated tools/list against JSON HTTP MCP servers."}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_real_handshake_discovery_approval_and_call", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_pagination_and_unsafe_schema", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Protocol2025-03-26 JSON replies only; no general Streamable HTTP compliance. Finite JSON Schema subset.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local HTTP; discovered metadata untrusted.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### MCP-003 — Invoke approved MCP tools and collect responses

- **Category:** MCP
- **Description:** Routes mcp_call through durable exact approval bound to endpoint/session/catalogue/schema/arguments.
- **Entry Points:** mcp_call typed tool; Activity approval
- **Backend:** {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.call", "line": 262, "end_line": 277}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderMcpServers", "line": 4207, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.call", "line": 262}, "scope": "Routes mcp_call through durable exact approval bound to endpoint/session/catalogue/schema/arguments."}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_durable_run_waits_then_collects_result", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_browser.MCPBrowserTests::test_real_settings_and_approved_protocol_call", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Synthetic server evidence. verified means protocol receipt, not proof of a remote real-world effect.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Arguments sent to local server; server authority is independent.
- **User Approval:** Every invocation requires exact approval even if marked read-only.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### MCP-004 — Reject stale/invalid MCP calls

- **Category:** MCP
- **Description:** Checks arguments and fresh catalogue before dispatch; rejects changed generations/schema and invalid/oversized/error replies.
- **Entry Points:** mcp_call validation
- **Backend:** {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.validate_call", "line": 247, "end_line": 260}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderMcpServers", "line": 4207, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.validate_call", "line": 247}, "scope": "Checks arguments and fresh catalogue before dispatch; rejects changed generations/schema and invalid/oversized/error replies."}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_invalid_arguments_and_stale_catalogue_do_not_call", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_remote_schema_change_after_approval_prevents_dispatch", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_protocol_error_size_limit_and_tool_error", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Server can change behavior independently of schema; validation is not trust or containment.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### MCP-005 — Disconnect/remove MCP connections

- **Category:** MCP
- **Description:** Cancels/awaits active client RPCs, removes sessions and blocks uncertain durable calls; removing registration does not delete server data.
- **Entry Points:** Disconnect; DELETE /api/mcp/servers/{server_id}
- **Backend:** {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.disconnect", "line": 279, "end_line": 282}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderMcpServers", "line": 4207, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/mcp_client.py", "symbol": "MCPManager.disconnect", "line": 279}, "scope": "Cancels/awaits active client RPCs, removes sessions and blocks uncertain durable calls; removing registration does not delete server data."}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_disconnect_cancels_active_call", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_mcp_client.MCPTests::test_disconnect_blocks_uncertain_durable_action_without_replay", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Server-side work may continue after client disconnect; no automatic retry.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### MCP-006 — General MCP transports and server capabilities

- **Category:** MCP
- **Description:** Stdio, remote endpoints, SSE responses, sampling, roots, elicitation and arbitrary resource subscriptions are unsupported.
- **Entry Points:** Requested broader MCP integrations
- **Backend:** {"path": "backend/core/mcp_client.py", "symbol": "_Session._rpc", "line": 100, "end_line": 145}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/mcp_client.py", "symbol": "_Session._rpc", "line": 100}, "scope": "Stdio, remote endpoints, SSE responses, sampling, roots, elicitation and arbitrary resource subscriptions are unsupported."}
- **Limitations:** No package/server process launch, ambient auth or transparent reconnect. Do not import legacy command strings as authority.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Separate reviewed transport/authority design if needed.


## Media

### MEDIA-001 — NVIDIA image generation

- **Category:** Media
- **Description:** Requested and fixed fallback models, artifact decoding and black-image rejection.
- **Entry Points:** POST /api/media/generate-image
- **Backend:** {"path": "backend/core/media.py", "symbol": "generate_image", "line": 81, "end_line": 194}
- **Frontend:** {"path": "frontend/app.js", "lines": [4610, 4730], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Balanced routing policy; Declared PIL/numpy/httpx/imageio/FFmpeg dependencies; NVIDIA credentials for cloud image path
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/media.py", "scope": "generate_image"}
- **Limitations:** aspect_ratio and seed accepted but not transmitted; content-filtered result triggers another model; actual endpoint unverified.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts sent to configured NIM/NVIDIA endpoint; media/gallery retained locally with attempted Desktop copy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### MEDIA-002 — Cosmos response byte persistence

- **Category:** Media
- **Description:** Strictly decodes successful NIM bytes, exclusively writes and fsyncs the output, verifies bytes, and requires a nonempty persisted file before gallery success. Records digest, size and actual Cosmos/still-animation generation method; invalid successful payloads do not silently fall back.
- **Entry Points:** POST /api/media/generate-video
- **Backend:** {"path": "backend/core/media.py", "symbol": "MediaEngine.generate_video", "line": 199}
- **Frontend:** {"path": "frontend/app.js", "lines": [4610, 4730], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Balanced routing policy; Declared PIL/numpy/httpx/imageio/FFmpeg dependencies; NVIDIA credentials for cloud image path
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/media.py", "scope": "generate_video", "historical_pre_repair": true}; {"kind": "fresh_synthetic_failure", "ref": "audit-int-cosmos-2026-11-04", "scope": "Actual manager/gallery code, mocked HTTP success only; no real provider", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.VideoPersistenceTests::test_cosmos_bytes_persist_before_gallery_success", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.VideoPersistenceTests::test_invalid_success_payload_does_not_fallback_or_record_success", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.VideoPersistenceTests::test_persistence_failure_never_records_gallery_success", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Synthetic NIM response verified through actual persistence code; no live Cosmos readiness or codec/playback validation. Desktop copy remains optional and reports absence on copy failure.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Prompts sent to configured NIM/NVIDIA endpoint; media/gallery retained locally with attempted Desktop copy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### MEDIA-003 — Still-image pan/zoom video fallback

- **Category:** Media
- **Description:** Cloud image plus local H.264 pan/zoom encoding when NIM yields no video.
- **Entry Points:** POST /api/media/generate-video fallback
- **Backend:** {"path": "backend/core/media.py", "symbol": "generate_video", "line": 199, "end_line": 330}
- **Frontend:** {"path": "frontend/app.js", "lines": [4610, 4730], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Balanced routing policy; Declared PIL/numpy/httpx/imageio/FFmpeg dependencies; NVIDIA credentials for cloud image path
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/media.py", "scope": "generate_video"}
- **Limitations:** Still-image animation is not generative physical video; actual encoder/cloud path not run.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts sent to configured NIM/NVIDIA endpoint; media/gallery retained locally with attempted Desktop copy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### MEDIA-004 — Media gallery/preview

- **Category:** Media
- **Description:** Reads up to 200 indexed image/video records and UI previews URLs.
- **Entry Points:** GET /api/media/gallery; /media static files
- **Backend:** {"path": "backend/core/media.py", "symbol": "get_gallery", "line": 359, "end_line": 340}
- **Frontend:** {"path": "frontend/app.js", "lines": [4610, 4730], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Balanced routing policy; Declared PIL/numpy/httpx/imageio/FFmpeg dependencies; NVIDIA credentials for cloud image path
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/media.py", "scope": "get_gallery"}
- **Limitations:** Cap does not delete files; Cosmos branch can index nonexistent output; corrupt gallery resets empty.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts sent to configured NIM/NVIDIA endpoint; media/gallery retained locally with attempted Desktop copy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### MEDIA-005 — Media Desktop copy

- **Category:** Media
- **Description:** Attempts second save under USERPROFILE/Desktop.
- **Entry Points:** Image/video generation
- **Backend:** {"path": "backend/core/media.py", "symbol": "_get_desktop_dir", "line": 60, "end_line": 63}
- **Frontend:** {"path": "frontend/app.js", "lines": [4610, 4730], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Balanced routing policy; Declared PIL/numpy/httpx/imageio/FFmpeg dependencies; NVIDIA credentials for cloud image path
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/media.py", "scope": "_get_desktop_dir"}
- **Limitations:** Errors suppressed; returned desktop_path does not prove copy succeeded.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts sent to configured NIM/NVIDIA endpoint; media/gallery retained locally with attempted Desktop copy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.


## Memory

### MEM-001 — Chroma lesson persistence/retrieval

- **Category:** Memory
- **Description:** Embedded Chroma collection stores lessons/source/tags/time and similarity matches.
- **Entry Points:** LocalMemoryStore; MemoryAgent.run
- **Backend:** {"path": "backend/memory/local_store.py", "symbol": "LocalMemoryStore", "line": 7, "end_line": 50}
- **Frontend:** {"path": "frontend/app.js", "lines": [2810, 3060], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** chromadb and writable persistent memory directory; Embedding operations require usable embedding model; no downloads performed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/memory/local_store.py", "scope": "LocalMemoryStore"}
- **Limitations:** Import constructs persistent client; embedding add/query may need default model download; no real user store/query used.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Plaintext lesson content and metadata stored locally in Chroma; retrieval may feed authorized model context.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### MEM-002 — Memory list/filter

- **Category:** Memory
- **Description:** Collection enumeration with source/tag filters.
- **Entry Points:** GET /api/memories
- **Backend:** {"path": "backend/api/main.py", "symbol": "get_memories", "line": 580, "end_line": 608}
- **Frontend:** {"path": "frontend/app.js", "lines": [2810, 3060], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** chromadb and writable persistent memory directory; Embedding operations require usable embedding model; no downloads performed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/api/main.py", "scope": "get_memories"}
- **Limitations:** Loads all records before filtering; no pagination; failures become error object.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Plaintext lesson content and metadata stored locally in Chroma; retrieval may feed authorized model context.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### MEM-003 — Memory CRUD

- **Category:** Memory
- **Description:** Add/update/delete Chroma records.
- **Entry Points:** POST /api/memories; PUT/DELETE /api/memories/{memory_id}
- **Backend:** {"path": "backend/api/main.py", "symbol": "update_memory", "line": 649, "end_line": 664}
- **Frontend:** {"path": "frontend/app.js", "lines": [2810, 3060], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** chromadb and writable persistent memory directory; Embedding operations require usable embedding model; no downloads performed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/api/main.py", "scope": "update_memory"}
- **Limitations:** Update replaces metadata and loses previous created_at; no actual embedding write exercised.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Plaintext lesson content and metadata stored locally in Chroma; retrieval may feed authorized model context.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### MEM-004 — Memory semantic search

- **Category:** Memory
- **Description:** Bounded 1..25 results with text and distances; empty collection fast path.
- **Entry Points:** POST /api/memories/search
- **Backend:** {"path": "backend/api/main.py", "symbol": "search_memories", "line": 676, "end_line": 697}
- **Frontend:** {"path": "frontend/app.js", "lines": [2810, 3060], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** chromadb and writable persistent memory directory; Embedding operations require usable embedding model; no downloads performed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/api/main.py", "scope": "search_memories"}
- **Limitations:** Embedding-backed query not executed in audit.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Plaintext lesson content and metadata stored locally in Chroma; retrieval may feed authorized model context.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### MEM-005 — Memory import/export

- **Category:** Memory
- **Description:** Exports text/source/tags; imports nonempty text.
- **Entry Points:** GET /api/memories/export; POST /api/memories/import
- **Backend:** {"path": "backend/api/main.py", "symbol": "import_memories", "line": 725, "end_line": 737}
- **Frontend:** {"path": "frontend/app.js", "lines": [2810, 3060], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** chromadb and writable persistent memory directory; Embedding operations require usable embedding model; no downloads performed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/api/main.py", "scope": "import_memories"}
- **Limitations:** New IDs, no deduplication; partial writes may precede later failure.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Plaintext lesson content and metadata stored locally in Chroma; retrieval may feed authorized model context.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### MEM-006 — Memory statistics

- **Category:** Memory
- **Description:** Count and source breakdown with approximate size.
- **Entry Points:** GET /api/memories/stats
- **Backend:** {"path": "backend/api/main.py", "symbol": "get_memory_stats", "line": 611, "end_line": 637}
- **Frontend:** {"path": "frontend/app.js", "lines": [2810, 3060], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** chromadb and writable persistent memory directory; Embedding operations require usable embedding model; no downloads performed
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/api/main.py", "scope": "get_memory_stats"}
- **Limitations:** total_size_bytes uses Python character length, not UTF-8 byte size; loads full collection.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Plaintext lesson content and metadata stored locally in Chroma; retrieval may feed authorized model context.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### MEM-007 — MemoryAgent compatibility bridge

- **Category:** Memory
- **Description:** Retrieves four lessons; older VectorStore forwards add/query.
- **Entry Points:** MemoryAgent.run; backend.memory.vector_store.VectorStore
- **Backend:** {"path": "backend/agents/base.py", "symbol": "MemoryAgent", "line": 18, "end_line": 28}
- **Frontend:** {"path": "frontend/app.js", "lines": [2810, 3060], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** chromadb and writable persistent memory directory; Embedding operations require usable embedding model; no downloads performed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/agents/base.py", "scope": "MemoryAgent"}
- **Limitations:** Profile markdown documents are separate memory system; no real embeddings run.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Plaintext lesson content and metadata stored locally in Chroma; retrieval may feed authorized model context.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.


## Model comparison

### DOC-004 — Parallel model comparison

- **Category:** Model comparison
- **Description:** Runs two selected models concurrently and returns results or errors.
- **Entry Points:** POST /api/compare
- **Backend:** {"path": "backend/core/compare.py", "symbol": "compare", "line": 13, "end_line": 32}
- **Frontend:** {"path": "frontend/app.js", "lines": [2245, 2350], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/compare.py", "scope": "compare"}
- **Limitations:** No actual provider comparison run; no blinded identity or correctness judgement.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local plaintext content/metadata retained; AI document edit or comparison explicitly sends supplied content to selected model.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### DOC-005 — Comparison vote history

- **Category:** Model comparison
- **Description:** Append vote/model/prompt metadata to local JSON and list history.
- **Entry Points:** POST /api/compare/vote; GET /api/compare/history
- **Backend:** {"path": "backend/core/compare.py", "symbol": "record_vote", "line": 35, "end_line": 61}
- **Frontend:** {"path": "frontend/app.js", "lines": [2245, 2350], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/compare.py", "scope": "record_vote"}; {"kind": "fresh_local_workflow", "ref": "audit-int-crud-2026-11-04", "scope": "Actual disposable filesystem; manager operations, not browser/API end-to-end"}
- **Limitations:** Fresh temp persistence passed; arbitrary winner/client comparison metadata accepted; corrupt JSON resets empty.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local plaintext content/metadata retained; AI document edit or comparison explicitly sends supplied content to selected model.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.


## Models and routing

### MODEL-001 — Model catalogue/discovery

- **Category:** Models and routing
- **Description:** Built-in NVIDIA, conditional OpenAI/Anthropic/custom and Ollama tag discovery.
- **Entry Points:** GET /api/models
- **Backend:** {"path": "backend/core/router.py", "symbol": "get_available_models", "line": 79, "end_line": 171}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/router.py", "scope": "get_available_models"}
- **Limitations:** Catalogue availability and context/type labels do not establish model readiness or capability.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### MODEL-002 — NVIDIA legacy completions

- **Category:** Models and routing
- **Description:** NVIDIA OpenAI-compatible text and image payload dispatch.
- **Entry Points:** ModelRouter.call_model
- **Backend:** {"path": "backend/core/router.py", "symbol": "_call_nvidia", "line": 262, "end_line": 325}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/router.py", "scope": "_call_nvidia"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_provider_http_errors_do_not_expose_body", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_provider_http_errors_do_not_expose_body", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Live endpoint/model/authentication unverified.; Source inspection and synthetic/local tests do not prove external service readiness.; UNIT VERIFIED covers mocked legacy dispatch and 429/500 error handling; successful real completion and live model compatibility remain UNVERIFIED.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-003 — OpenAI legacy completions

- **Category:** Models and routing
- **Description:** OpenAI chat completions with optional image payload.
- **Entry Points:** ModelRouter.call_model
- **Backend:** {"path": "backend/core/router.py", "symbol": "_call_openai", "line": 327, "end_line": 371}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/router.py", "scope": "_call_openai"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.AdapterTests.test_old_openai_and_anthropic_dispatch_still_used", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.AdapterTests::test_old_openai_and_anthropic_dispatch_still_used", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_provider_http_errors_do_not_expose_body", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_provider_http_errors_do_not_expose_body", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Default execution path is legacy plain-text completion; native tools/streaming unavailable.; Source inspection and synthetic/local tests do not prove external service readiness.; UNIT VERIFIED covers mocked legacy dispatch and 429/500 error handling; successful real completion and live model compatibility remain UNVERIFIED.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-004 — Anthropic legacy completions

- **Category:** Models and routing
- **Description:** Messages API with text prompt and separate system field.
- **Entry Points:** ModelRouter.call_model
- **Backend:** {"path": "backend/core/router.py", "symbol": "_call_anthropic", "line": 373, "end_line": 405}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/router.py", "scope": "_call_anthropic"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.AdapterTests.test_old_openai_and_anthropic_dispatch_still_used", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.AdapterTests::test_old_openai_and_anthropic_dispatch_still_used", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_provider_http_errors_do_not_expose_body", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_provider_http_errors_do_not_expose_body", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Returns first text block only; temperature not transmitted; no image/native-tool/stream path.; Source inspection and synthetic/local tests do not prove external service readiness.; UNIT VERIFIED covers mocked legacy dispatch and 429/500 error handling; successful real completion and live model compatibility remain UNVERIFIED.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-005 — Ollama legacy completions

- **Category:** Models and routing
- **Description:** OpenAI-compatible local text chat request.
- **Entry Points:** ModelRouter.call_model
- **Backend:** {"path": "backend/core/router.py", "symbol": "_call_ollama", "line": 407, "end_line": 436}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** PARTIAL
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/router.py", "scope": "_call_ollama"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_local_ollama_and_explicitly_trusted_custom", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_local_ollama_and_explicitly_trusted_custom", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_provider_http_errors_do_not_expose_body", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_provider_http_errors_do_not_expose_body", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** images accepted by signature but not serialized; actual local model not called.; Source inspection and synthetic/local tests do not prove external service readiness.; UNIT VERIFIED covers mocked legacy dispatch and 429/500 error handling; successful real completion and live model compatibility remain UNVERIFIED.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### MODEL-006 — Custom legacy completions

- **Category:** Models and routing
- **Description:** Configured OpenAI-compatible text endpoint.
- **Entry Points:** ModelRouter.call_model
- **Backend:** {"path": "backend/core/router.py", "symbol": "_call_custom", "line": 438, "end_line": 473}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/router.py", "scope": "_call_custom"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_local_ollama_and_explicitly_trusted_custom", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_local_ollama_and_explicitly_trusted_custom", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_provider_http_errors_do_not_expose_body", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_provider_http_errors_do_not_expose_body", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No default endpoint; no images or native protocol through legacy method.; Source inspection and synthetic/local tests do not prove external service readiness.; UNIT VERIFIED covers mocked legacy dispatch and 429/500 error handling; successful real completion and live model compatibility remain UNVERIFIED.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-007 — Provider-scoped routing policy

- **Category:** Models and routing
- **Description:** Explicit provider/model identity and task policy validate selected/fallback chain.
- **Entry Points:** ExecutionModel.__call__; HealingModule.invoke_with_healing
- **Backend:** {"path": "backend/core/provider_policy.py", "symbol": "check_provider_chain", "line": 12, "end_line": 26}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/provider_policy.py", "scope": "check_provider_chain"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_router_policy.RouterPolicyTests.test_default_policy_is_local_only", "outcome": "PASSED", "test_id": "tests.test_router_policy.RouterPolicyTests::test_default_policy_is_local_only", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.RegistryTests.test_provider_policy_is_independent_of_model_family", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.RegistryTests::test_provider_policy_is_independent_of_model_family", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Structured adapter path rejects cross-provider candidates even if cross-provider permission flag true.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-008 — Bounded legacy recovery

- **Category:** Models and routing
- **Description:** Deduplicated four-model maximum and three retries per model, cancellation and bounded backoff.
- **Entry Points:** HealingModule.invoke_with_healing
- **Backend:** {"path": "backend/core/healing.py", "symbol": "invoke_with_healing", "line": 11, "end_line": 62}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/healing.py", "scope": "invoke_with_healing"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_healing.HealingTests.test_explicit_fallbacks_are_deduplicated_and_capped", "outcome": "PASSED", "test_id": "tests.test_healing.HealingTests::test_explicit_fallbacks_are_deduplicated_and_capped", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_healing.HealingTests.test_rate_limit_reaches_explicit_fallback_and_preserves_inputs", "outcome": "PASSED", "test_id": "tests.test_healing.HealingTests::test_rate_limit_reaches_explicit_fallback_and_preserves_inputs", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Legacy explicit fallback may follow rate limit; structured adapter rate limit stops without fallback.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-009 — Evidence-backed capability registry

- **Category:** Models and routing
- **Description:** SQLite provider/model records default unknown; known fields require evidence and provenance.
- **Entry Points:** GET/PUT /api/runs/capabilities
- **Backend:** {"path": "backend/core/capabilities.py", "symbol": "CapabilityRegistry", "line": 56, "end_line": 76}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/capabilities.py", "scope": "CapabilityRegistry"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.RegistryTests.test_known_capabilities_without_evidence_are_rejected", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.RegistryTests::test_known_capabilities_without_evidence_are_rejected", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_api.ApiTests.test_capability_config_is_not_misrepresented_as_probe_evidence", "outcome": "PASSED", "test_id": "tests.test_api.ApiTests::test_capability_config_is_not_misrepresented_as_probe_evidence", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Manual configured entries are not probe observations.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-010 — Structured NVIDIA/custom turns

- **Category:** Models and routing
- **Description:** Capability-gated native tools or bounded JSON action repair and schema validation.
- **Entry Points:** ExecutionModel.__call__
- **Backend:** {"path": "backend/core/providers.py", "symbol": "OpenAICompatibleAdapter", "line": 73, "end_line": 314}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/providers.py", "scope": "OpenAICompatibleAdapter"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.AdapterTests.test_native_roundtrip_uses_shared_permissions_and_original_id", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.AdapterTests::test_native_roundtrip_uses_shared_permissions_and_original_id", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.AdapterTests.test_json_fallback_executes_same_dispatcher", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.AdapterTests::test_json_fallback_executes_same_dispatcher", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.AdapterTests.test_json_schema_repair_is_once_and_budgeted", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.AdapterTests::test_json_schema_repair_is_once_and_budgeted", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Synthetic HTTP only; multiple calls return feedback errors with no partial execution.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-011 — NVIDIA/custom SSE transport

- **Category:** Models and routing
- **Description:** Capability-gated SSE, cancellation, narrow unsupported-stream fallback and observer events.
- **Entry Points:** ExecutionModel.__call__(streaming=True)
- **Backend:** {"path": "backend/core/providers.py", "symbol": "OpenAICompatibleAdapter.complete", "line": 176, "end_line": 232}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/providers.py", "scope": "complete"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_streaming_providers.StreamingProviderTests.test_streams_and_redacts_before_delivery", "outcome": "PASSED", "test_id": "tests.test_streaming_providers.StreamingProviderTests::test_streams_and_redacts_before_delivery", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_streaming_providers.StreamingProviderTests.test_premature_eof_never_completes", "outcome": "PASSED", "test_id": "tests.test_streaming_providers.StreamingProviderTests::test_premature_eof_never_completes", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Synthetic streamed HTTP tests do not establish live streaming health.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-012 — Ollama NDJSON/native adapter

- **Category:** Models and routing
- **Description:** Loopback /api/chat normalizes tool IDs and thinking into shared provider turn.
- **Entry Points:** ExecutionModel.__call__ with observer and supported streaming record
- **Backend:** {"path": "backend/core/ollama_adapter.py", "symbol": "OllamaAdapter", "line": 10, "end_line": 35}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Configured provider destination and required credentials; Compatible routing policy and declared Python requirements
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/ollama_adapter.py", "scope": "OllamaAdapter"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_streaming_ollama.OllamaTests.test_ndjson_real_stream_and_reasoning_gates", "outcome": "PASSED", "test_id": "tests.test_streaming_ollama.OllamaTests::test_ndjson_real_stream_and_reasoning_gates", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** ExecutionModel chooses this lazily only with observer and supported streaming capability; tests synthetic.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Prompts and explicit request content sent to selected provider under routing policy.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-013 — Provider reasoning isolation/display

- **Category:** Models and routing
- **Description:** Reasoning separate from arguments/history and display requires request opt-in plus supported and allowed record.
- **Entry Points:** ProviderTurn.reasoning; OpenAICompatibleAdapter.complete
- **Backend:** {"path": "backend/core/providers.py", "symbol": "ProviderTurn", "line": 41, "end_line": 52}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/providers.py", "scope": "ProviderTurn"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_provider_adapters.AdapterTests.test_native_reasoning_is_not_an_argument_and_id_is_preserved", "outcome": "PASSED", "test_id": "tests.test_provider_adapters.AdapterTests::test_native_reasoning_is_not_an_argument_and_id_is_preserved", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_streaming_providers.StreamingProviderTests.test_reasoning_requires_all_gates", "outcome": "PASSED", "test_id": "tests.test_streaming_providers.StreamingProviderTests::test_reasoning_requires_all_gates", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No real reasoning provider verified; provider reasoning is not validated explanation.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### MODEL-014 — Reasoning-effort/structured-output controls

- **Category:** Models and routing
- **Description:** Registry fields exist for reasoning effort and structured output support.
- **Entry Points:** Capability registry
- **Backend:** {"path": "backend/core/capabilities.py", "symbol": "ModelCapabilities", "line": 22, "end_line": 53}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/capabilities.py", "scope": "ModelCapabilities"}
- **Limitations:** Reviewed runtime payload builders do not transmit reasoning_effort or response_format controls.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### MODEL-015 — Provider health reporting

- **Category:** Models and routing
- **Description:** Static application health and storage paths.
- **Entry Points:** GET /health
- **Backend:** {"path": "backend/api/main.py", "symbol": "health_check", "line": 140, "end_line": 147}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/api/main.py", "scope": "health_check"}
- **Limitations:** Application ok does not establish provider readiness; all actual provider health UNVERIFIED.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### MODEL-016 — Explicit capability probes

- **Category:** Models and routing
- **Description:** Synthetic echo/roundtrip/multiple-call/stream checks and persistent 20-request budget.
- **Entry Points:** scripts/probe_models.py --allow-network --model / --list-models
- **Backend:** {"path": "backend/core/capability_probe.py", "symbol": "CapabilityProbe", "line": 72, "end_line": 157}
- **Frontend:** {"path": "frontend/app.js", "lines": [1734, 1783], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/capability_probe.py", "scope": "CapabilityProbe"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_probe_a2.ProbeTests.test_probe_records_roundtrip_stream_and_multiple_call_evidence", "outcome": "PASSED", "test_id": "tests.test_probe_a2.ProbeTests::test_probe_records_roundtrip_stream_and_multiple_call_evidence", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_probe_a2.ProbeTests.test_request_budget_persists_and_includes_listing", "outcome": "PASSED", "test_id": "tests.test_probe_a2.ProbeTests::test_request_budget_persists_and_includes_listing", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Tests synthetic; unknown stays unknown on negative observations; actual probe CLI not network-run.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** CLI requires --allow-network and explicit selected models or listing.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.


## Notes and tasks

### NOTE-001 — Notes CRUD/colors

- **Category:** Notes and tasks
- **Description:** Local JSON note IDs, title/content/color/timestamps and updates/deletes.
- **Entry Points:** GET/POST /api/notes; DELETE /api/notes/{note_id}
- **Backend:** {"path": "backend/core/notes_tasks.py", "symbol": "save_note", "line": 25, "end_line": 57}
- **Frontend:** {"path": "frontend/app.js", "lines": [2506, 2570], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/notes_tasks.py", "scope": "save_note"}; {"kind": "fresh_local_workflow", "ref": "audit-int-crud-2026-11-04", "scope": "Actual disposable filesystem; manager operations, not browser/API end-to-end"}
- **Limitations:** Fresh temp CRUD passed; corrupt/unreadable file treated empty; whole-file writes lack locking/atomic replace.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** Read failure/corrupt JSON becomes empty; later writes can replace prior file.
- **Privacy:** Local plaintext content/metadata retained; AI document edit or comparison explicitly sends supplied content to selected model.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### NOTE-002 — Task CRUD/completion/priority

- **Category:** Notes and tasks
- **Description:** Local JSON task text/completion/priority used in task/details UI.
- **Entry Points:** GET/POST /api/tasks; DELETE /api/tasks/{task_id}
- **Backend:** {"path": "backend/core/notes_tasks.py", "symbol": "save_task", "line": 80, "end_line": 111}
- **Frontend:** {"path": "frontend/app.js", "lines": [2572, 2640], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/notes_tasks.py", "scope": "save_task"}; {"kind": "fresh_local_workflow", "ref": "audit-int-crud-2026-11-04", "scope": "Actual disposable filesystem; manager operations, not browser/API end-to-end"}
- **Limitations:** Fresh temp CRUD passed; distinct from scheduled agent runs; whole-file writes lack locking/atomic replace.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** Read failure/corrupt JSON becomes empty; later writes can replace prior file.
- **Privacy:** Local plaintext content/metadata retained; AI document edit or comparison explicitly sends supplied content to selected model.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.


## Plugins and gateways

### PLUGIN-001 — Local plugin discovery

- **Category:** Plugins and gateways
- **Description:** Counts local SKILL.md files.
- **Entry Points:** App startup
- **Backend:** {"path": "backend/core/plugin_manager.py", "symbol": "initialize_plugins", "line": 18, "end_line": 30}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/plugin_manager.py", "scope": "initialize_plugins"}
- **Limitations:** Count is not execution or dependency readiness; skill loading/execution owned by tools inventory.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### PLUGIN-002 — Repository plugin ZIP downloads

- **Category:** Plugins and gateways
- **Description:** Optional explicit environment opt-in downloads and extracts ZIP repositories.
- **Entry Points:** PRIVATE_AGENT_PLUGIN_REPOS; PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS=true
- **Backend:** {"path": "backend/core/plugin_manager.py", "symbol": "download_and_extract", "line": 32, "end_line": 47}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** DISABLED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/plugin_manager.py", "scope": "download_and_extract"}
- **Limitations:** Disabled by default, configured state unknown; extraction/repository-name parsing lack dedicated validation/timeouts in this method; not network-run.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Environment opt-in required for startup downloads.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### PLUGIN-003 — Automatic plugin dependency installation

- **Category:** Plugins and gateways
- **Description:** Method prints that automatic dependency installation is disabled.
- **Entry Points:** PluginManager.install_dependencies
- **Backend:** {"path": "backend/core/plugin_manager.py", "symbol": "install_dependencies", "line": 49, "end_line": 50}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** DISABLED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/plugin_manager.py", "scope": "install_dependencies"}
- **Limitations:** Dependencies require manual installation.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Add targeted local/synthetic behavioral coverage before claiming workflow verification.

### PLUGIN-005 — Slack challenge handshake

- **Category:** Plugins and gateways
- **Description:** Returns Slack challenge field for setup.
- **Entry Points:** POST /webhook/slack
- **Backend:** {"path": "backend/gateway/slack_connector.py", "symbol": "slack_webhook", "line": 6, "end_line": 23}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/gateway/slack_connector.py", "scope": "slack_webhook"}
- **Limitations:** No live Slack setup verification; event execution returns 501.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### PLUGIN-006 — Slack/Discord event execution

- **Category:** Plugins and gateways
- **Description:** Included route stubs explicitly reject event execution.
- **Entry Points:** POST /webhook/discord; POST /webhook/slack
- **Backend:** {"path": "backend/gateway/discord_connector.py", "symbol": "discord_webhook", "line": 6, "end_line": 15}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/gateway/discord_connector.py", "scope": "discord_webhook"}
- **Limitations:** HTTP 501; no bot/event forwarding or remote delivery.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** HTTP 501 explicit unavailable.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Implement permissioned integration before advertising feature.

### PLUGIN-007 — GitHub remote operations adapter

- **Category:** Plugins and gateways
- **Description:** Explicit unavailable response.
- **Entry Points:** GitHubAgent.run
- **Backend:** {"path": "backend/agents/github_agent.py", "symbol": "GitHubAgent", "line": 4, "end_line": 10}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/agents/github_agent.py", "scope": "GitHubAgent"}
- **Limitations:** No remote clone/PR actions implemented.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Implement permissioned integration before advertising feature.


## Research

### RES-001 — Background research with inspectable evidence state

- **Category:** Research
- **Description:** Existing start/status/report APIs expose retained evidence and validation state. Input bounds/403 privacy errors/UUID report lookup prevent misleading behavior; successful and invalid-draft records survive disk readback.
- **Entry Points:** ["POST /api/research/start", "GET /api/research/status/{task_id}"]
- **Backend:** [{"path": "backend/core/research.py", "symbol": "DeepResearchManager", "line": 17}, {"path": "backend/core/research_evidence.py", "symbol": "collect_evidence", "line": 84}, {"path": "backend/core/research_evidence.py", "symbol": "reference_check", "line": 139}, {"path": "backend/api/main.py", "symbol": "start_research", "line": 461}]
- **Frontend:** [{"path": "frontend/app.js", "symbol": "showResearchReport", "line": 2180}, {"path": "frontend/app.js", "symbol": "showReportSection", "line": 2219}]
- **Requirements:** ["Existing balanced routing policy for web research", "Selected permitted model", "Reachable fixed search endpoints", "Writable report storage"]
- **Implementation Status:** PARTIAL
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** [{"kind": "source", "ref": "backend/core/research.py", "scope": "start_research", "historical_pre_repair": true}, {"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Runtime global resolution: startNewResearch undefined; not a successful UI workflow.", "historical_pre_repair": true}, {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}, {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}, {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_api.RepairApiTests::test_research_privacy_denial_and_input_limits", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_credential_query_is_rejected_before_planning_or_dispatch", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_no_evidence_cannot_complete_or_invent_a_report", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_non_http_markdown_citations_cannot_pass", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_queries_and_response_bytes_are_bounded", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_reference_urls_preserve_parentheses_and_punctuation", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_report_lookup_cannot_traverse_or_read_other_json", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_retained_evidence_hashes_urls_and_restart_readback", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_routing_revocation_stops_further_web_requests", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_search_queries_are_encoded_and_redirects_not_followed", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unknown_and_missing_citations_cannot_claim_success", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unretrieved_report_urls_fail_reference_check", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unsafe_result_links_are_not_retained", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}]
- **Limitations:** ["Background tasks remain in-process and are not durably resumed after restart; completed/draft records persist. Live search/model readiness unknown."]
- **Failure Behavior:** No evidence/invalid citations/interruption/persistence failure is error, never sourced success. Invalid drafts and retained evidence remain inspectable when saved.
- **Privacy:** Explicit web research sends bounded queries only to existing fixed search destinations; synthesis goes to selected allowed provider. Target pages are not fetched. Tests intercepted all external search/model traffic.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Actual manager/HTTP parser/filesystem/API plus disposable browser fixtures; live and semantic limits retained."}
- **Next Action:** Background tasks remain in-process and are not durably resumed after restart; completed/draft records persist. Live search/model readiness unknown.

### RES-002 — Bounded search and retained snippet provenance

- **Category:** Research
- **Description:** Collects up to15 deduplicated snippets through fixed Wikipedia/DDG search destinations with encoded bounded queries, response limits, UTC metadata, target URLs and reproducible hashes.
- **Entry Points:** ["DeepResearchManager._run_research_loop"]
- **Backend:** [{"path": "backend/core/research.py", "symbol": "DeepResearchManager", "line": 17}, {"path": "backend/core/research_evidence.py", "symbol": "collect_evidence", "line": 84}, {"path": "backend/core/research_evidence.py", "symbol": "reference_check", "line": 139}, {"path": "backend/api/main.py", "symbol": "start_research", "line": 461}]
- **Frontend:** [{"path": "frontend/app.js", "symbol": "showResearchReport", "line": 2180}, {"path": "frontend/app.js", "symbol": "showReportSection", "line": 2219}]
- **Requirements:** ["Existing balanced routing policy for web research", "Selected permitted model", "Reachable fixed search endpoints", "Writable report storage"]
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** [{"kind": "source", "ref": "backend/core/research.py", "scope": "_run_research_loop"}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_api.RepairApiTests::test_research_privacy_denial_and_input_limits", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_credential_query_is_rejected_before_planning_or_dispatch", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_no_evidence_cannot_complete_or_invent_a_report", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_non_http_markdown_citations_cannot_pass", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_queries_and_response_bytes_are_bounded", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_reference_urls_preserve_parentheses_and_punctuation", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_report_lookup_cannot_traverse_or_read_other_json", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_retained_evidence_hashes_urls_and_restart_readback", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_routing_revocation_stops_further_web_requests", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_search_queries_are_encoded_and_redirects_not_followed", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unknown_and_missing_citations_cannot_claim_success", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unretrieved_report_urls_fail_reference_check", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unsafe_result_links_are_not_retained", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}]
- **Limitations:** ["These are search snippets, not fetched target pages or factual validation. Fixed search providers may change HTML/API behavior; live readiness unverified."]
- **Failure Behavior:** No evidence/invalid citations/interruption/persistence failure is error, never sourced success. Invalid drafts and retained evidence remain inspectable when saved.
- **Privacy:** Explicit web research sends bounded queries only to existing fixed search destinations; synthesis goes to selected allowed provider. Target pages are not fetched. Tests intercepted all external search/model traffic.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Actual manager/HTTP parser/filesystem/API plus disposable browser fixtures; live and semantic limits retained."}
- **Next Action:** These are search snippets, not fetched target pages or factual validation. Fixed search providers may change HTML/API behavior; live readiness unverified.

### RES-003 — Synthesis with mechanical references and persistent drafts

- **Category:** Research
- **Description:** Requires retrieved evidence before synthesis and checks[S#]/URL references against retained records. Invalid/uncited drafts use error status; reports carry explicit scope and source appendix.
- **Entry Points:** ["GET /api/research/status/{task_id}", "GET /api/research/reports"]
- **Backend:** [{"path": "backend/core/research.py", "symbol": "DeepResearchManager", "line": 17}, {"path": "backend/core/research_evidence.py", "symbol": "collect_evidence", "line": 84}, {"path": "backend/core/research_evidence.py", "symbol": "reference_check", "line": 139}, {"path": "backend/api/main.py", "symbol": "start_research", "line": 461}]
- **Frontend:** [{"path": "frontend/app.js", "symbol": "showResearchReport", "line": 2180}, {"path": "frontend/app.js", "symbol": "showReportSection", "line": 2219}]
- **Requirements:** ["Existing balanced routing policy for web research", "Selected permitted model", "Reachable fixed search endpoints", "Writable report storage"]
- **Implementation Status:** PARTIAL
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** [{"kind": "source", "ref": "backend/core/research.py", "scope": "get_status"}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_api.RepairApiTests::test_research_privacy_denial_and_input_limits", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_credential_query_is_rejected_before_planning_or_dispatch", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_no_evidence_cannot_complete_or_invent_a_report", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_non_http_markdown_citations_cannot_pass", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_queries_and_response_bytes_are_bounded", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_reference_urls_preserve_parentheses_and_punctuation", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_report_lookup_cannot_traverse_or_read_other_json", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_retained_evidence_hashes_urls_and_restart_readback", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_routing_revocation_stops_further_web_requests", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_search_queries_are_encoded_and_redirects_not_followed", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unknown_and_missing_citations_cannot_claim_success", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unretrieved_report_urls_fail_reference_check", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unsafe_result_links_are_not_retained", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}]
- **Limitations:** ["Matching references does not establish claim truth, semantic support, contradictions or source credibility. Citation grammar is bounded, not a universal Markdown/factual verifier."]
- **Failure Behavior:** No evidence/invalid citations/interruption/persistence failure is error, never sourced success. Invalid drafts and retained evidence remain inspectable when saved.
- **Privacy:** Explicit web research sends bounded queries only to existing fixed search destinations; synthesis goes to selected allowed provider. Target pages are not fetched. Tests intercepted all external search/model traffic.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Actual manager/HTTP parser/filesystem/API plus disposable browser fixtures; live and semantic limits retained."}
- **Next Action:** Matching references does not establish claim truth, semantic support, contradictions or source credibility. Citation grammar is bounded, not a universal Markdown/factual verifier.

### RES-004 — Inline chat research

- **Category:** Research
- **Description:** Separate Wikipedia-only inline planning/snippet/synthesis path.
- **Entry Points:** ChatRequest.deep_research
- **Backend:** {"path": "backend/core/orchestrator.py", "symbol": "_run_inline_research", "line": 398, "end_line": 431}
- **Frontend:** {"path": "frontend/app.js", "lines": [2080, 2240], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/orchestrator.py", "scope": "_run_inline_research"}
- **Limitations:** No durable background report or validated citations; live external workflow not run.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** Source fetch errors become progress entries or internal-knowledge fallback; outer failures recorded as error.
- **Privacy:** Search terms sent to Wikipedia/DuckDuckGo; selected model receives query/snippets; completed task JSON retained locally.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.

### RES-005 — Standalone ResearchAgent

- **Category:** Research
- **Description:** Returns fixed researched-prefix plus goal.
- **Entry Points:** ResearchAgent.run
- **Backend:** {"path": "backend/agents/base.py", "symbol": "ResearchAgent", "line": 11, "end_line": 16}
- **Frontend:** {"path": "frontend/app.js", "lines": [2080, 2240], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** MOCKED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/agents/base.py", "scope": "ResearchAgent"}
- **Limitations:** No search or model operation performed.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** Source fetch errors become progress entries or internal-knowledge fallback; outer failures recorded as error.
- **Privacy:** Search terms sent to Wikipedia/DuckDuckGo; selected model receives query/snippets; completed task JSON retained locally.
- **User Approval:** Explicit feature request and compatible policy; actual credentials/endpoints unknown.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Replace placeholder success with measured behavior or truthful unavailable state.

### RES-006 — Markdown research export; PDF unavailable

- **Category:** Research
- **Description:** Downloads the actual current Markdown report bytes. PDF export is disabled and clearly labelled unavailable.
- **Entry Points:** Documents/Research inline control: exportReport
- **Backend:** None.
- **Frontend:** {"path": "frontend/app.js", "symbol": "exportReport", "line": 2199}; {"path": "frontend/index.html", "symbol": null, "line": 667}
- **Requirements:** Missing frontend handler implementation
- **Implementation Status:** PARTIAL
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Undefined runtime global exportReport; source handler inventory agrees. No destructive clicks.", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** No PDF rendering backend was added. Synthetic report response/export was tested, not real research or citations.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** No working action to certify.
- **User Approval:** User click does not repair or grant missing functionality.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### RES-007 — Report sharing unavailable

- **Category:** Research
- **Description:** Sharing control is disabled with an explicit unavailable explanation.
- **Entry Points:** Documents/Research inline control: shareReport
- **Backend:** None.
- **Frontend:** {"path": "frontend/index.html", "symbol": null, "line": 668}
- **Requirements:** Missing frontend handler implementation
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Undefined runtime global shareReport; source handler inventory agrees. No destructive clicks.", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** No publishing/sharing backend exists or was added.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** No working action to certify.
- **User Approval:** User click does not repair or grant missing functionality.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### RES-008 — Full report and retained source inspection

- **Category:** Research
- **Description:** Full report and Sources views display evidence scope. Sources is enabled for retained metadata and uses text nodes. Inert Markdown rendering prevents remote media and disables unretained/unsafe links.
- **Entry Points:** ["Documents/Research inline control: showReportSection"]
- **Backend:** [{"path": "backend/core/research.py", "symbol": "DeepResearchManager", "line": 17}, {"path": "backend/core/research_evidence.py", "symbol": "collect_evidence", "line": 84}, {"path": "backend/core/research_evidence.py", "symbol": "reference_check", "line": 139}, {"path": "backend/api/main.py", "symbol": "start_research", "line": 461}]
- **Frontend:** [{"path": "frontend/app.js", "symbol": "showResearchReport", "line": 2180}, {"path": "frontend/app.js", "symbol": "showReportSection", "line": 2219}]
- **Requirements:** ["Existing balanced routing policy for web research", "Selected permitted model", "Reachable fixed search endpoints", "Writable report storage"]
- **Implementation Status:** PARTIAL
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** [{"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Undefined runtime global showReportSection; source handler inventory agrees. No destructive clicks.", "historical_pre_repair": true}, {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}, {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}, {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_api.RepairApiTests::test_research_privacy_denial_and_input_limits", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_credential_query_is_rejected_before_planning_or_dispatch", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_no_evidence_cannot_complete_or_invent_a_report", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_non_http_markdown_citations_cannot_pass", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_queries_and_response_bytes_are_bounded", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_reference_urls_preserve_parentheses_and_punctuation", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_report_lookup_cannot_traverse_or_read_other_json", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_retained_evidence_hashes_urls_and_restart_readback", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_routing_revocation_stops_further_web_requests", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_search_queries_are_encoded_and_redirects_not_followed", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unknown_and_missing_citations_cannot_claim_success", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unretrieved_report_urls_fail_reference_check", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_research_evidence.ResearchEvidenceTests::test_unsafe_result_links_are_not_retained", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}, {"kind": "research_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/RESEARCH_EVIDENCE_R1.json", "scope": "Synthetic HTTP/model responses and disposable state, not live search or semantic correctness."}]
- **Limitations:** ["Sources remains unavailable for legacy reports with no metadata. Separate structured Findings/Timeline remain unavailable. Source inspection is not semantic claim verification."]
- **Failure Behavior:** No evidence/invalid citations/interruption/persistence failure is error, never sourced success. Invalid drafts and retained evidence remain inspectable when saved.
- **Privacy:** Explicit web research sends bounded queries only to existing fixed search destinations; synthesis goes to selected allowed provider. Target pages are not fetched. Tests intercepted all external search/model traffic.
- **User Approval:** User click does not repair or grant missing functionality.
- **Confidence:** {"level": "high", "reason": "Actual manager/HTTP parser/filesystem/API plus disposable browser fixtures; live and semantic limits retained."}
- **Next Action:** Sources remains unavailable for legacy reports with no metadata. Separate structured Findings/Timeline remain unavailable. Source inspection is not semantic claim verification.

## Scheduling

### AUTO-001 — Create, enable and archive schedules

- **Category:** Scheduling
- **Description:** Persists interval jobs and budgets in run SQLite database; disable/archive stop future dispatch and retain records.
- **Entry Points:** Schedules settings; GET/POST/DELETE /api/schedules; POST enabled
- **Backend:** {"path": "backend/core/scheduler.py", "symbol": "CronScheduler.add_job", "line": 94, "end_line": 103}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderCronJobs", "line": 4097, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/app.js", "symbol": "scheduleRefresh", "line": 4113, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Explicit local Ollama model; 10–604800 second interval
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/scheduler.py", "symbol": "CronScheduler.add_job", "line": 94}, "scope": "Persists interval jobs and budgets in run SQLite database; disable/archive stop future dispatch and retain records."}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_api.SchedulerAPITests::test_local_only_configuration_disable_and_archive_keep_records", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** One owning backend/data directory; elapsed intervals, not calendar cron. Archive does not automatically cancel active occurrence.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### AUTO-002 — Atomic scheduled occurrences and overlap prevention

- **Category:** Scheduling
- **Description:** Atomically creates stable occurrence/run association and advances next time; unresolved states forbid later same-job occurrences.
- **Entry Points:** Background interval loop
- **Backend:** {"path": "backend/core/scheduler.py", "symbol": "CronScheduler._claim", "line": 144, "end_line": 168}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderCronJobs", "line": 4097, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/app.js", "symbol": "scheduleRefresh", "line": 4113, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/scheduler.py", "symbol": "CronScheduler._claim", "line": 144}, "scope": "Atomically creates stable occurrence/run association and advances next time; unresolved states forbid later same-job occurrences."}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_restart_and_overlap_keep_one_occurrence_and_one_run", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_claim_transaction_rolls_back_then_retries_same_due_time", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_invalid_prompt_cannot_starve_other_jobs", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Missed ticks coalesced; no active-active worker certification or supported same-job parallel policy.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### AUTO-003 — Scheduled approvals, budgets and recovery

- **Category:** Scheduling
- **Description:** Runs the existing engine, retains exact approvals on restart, resumes same paused run and blocks uncertain effects.
- **Entry Points:** Occurrence Review/Pause/Resume/Cancel
- **Backend:** {"path": "backend/core/scheduler.py", "symbol": "CronScheduler.control", "line": 192, "end_line": 205}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderCronJobs", "line": 4097, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/app.js", "symbol": "scheduleRefresh", "line": 4113, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/scheduler.py", "symbol": "CronScheduler.control", "line": 192}, "scope": "Runs the existing engine, retains exact approvals on restart, resumes same paused run and blocks uncertain effects."}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_browser.SchedulerBrowserTests::test_production_schedule_restart_and_approval", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_atomic_dispatch_failure_preserves_occurrence_for_explicit_retry", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_budget_pause_and_local_only_validation", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_uncertain_tool_effect_blocks_restart_retry_and_future_occurrences", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Explicit action required after interrupted/uncertain work; no automatic replay/approval.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Shared exact-action activity approval for writes/MCP.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### AUTO-004 — Legacy schedule migration and history

- **Category:** Scheduling
- **Description:** Imports original JSON/history once, retains duplicate/invalid entries disabled, requires review to enable and preserves original file bytes.
- **Entry Points:** Startup migration; Schedule history
- **Backend:** {"path": "backend/core/scheduler.py", "symbol": "CronScheduler._migrate", "line": 63, "end_line": 92}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderCronJobs", "line": 4097, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/app.js", "symbol": "scheduleRefresh", "line": 4113, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/scheduler.py", "symbol": "CronScheduler._migrate", "line": 63}, "scope": "Imports original JSON/history once, retains duplicate/invalid entries disabled, requires review to enable and preserves original file bytes."}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_legacy_migration_retains_bytes_history_and_requires_review", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_duplicate_legacy_ids_and_invalid_rows_are_retained_disabled", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Invalid/cloud records require valid local replacement. Latest20 occurrences displayed; complete history stays SQLite.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.


## Security

### SEC-001 — API session authentication and origin/host boundary

- **Category:** Security
- **Description:** Checks local peer or bearer token, Host/Origin/cross-site headers and HttpOnly SameSite session cookie.
- **Entry Points:** All /api,/webhook,/media,/docs,/openapi; POST /api/session middleware
- **Backend:** {"path": "backend/api/security.py", "symbol": "LocalSecurityMiddleware.dispatch", "line": 18, "end_line": 68}
- **Frontend:** {"path": "frontend/security.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/security.py", "symbol": "LocalSecurityMiddleware.dispatch", "line": 18}, "scope": "Checks local peer or bearer token, Host/Origin/cross-site headers and HttpOnly SameSite session cookie."}; {"kind": "checkpoint_test", "ref": "tests.test_security.SecurityTests::test_sensitive_endpoint_requires_auth", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_security.SecurityTests::test_host_and_cross_site_are_rejected_even_with_token", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_run_review::test_configured_bearer_cannot_be_bypassed_by_session_bootstrap", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_security.SecurityTests::test_same_origin_session_cookie_is_httponly", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** With no configured API token a same-origin loopback caller may bootstrap a session. This is not multi-user auth or OS-user isolation.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### SEC-002 — Credential vault and public settings filtering

- **Category:** Security
- **Description:** Stores recognized credential fields with Windows DPAPI and avoids returning raw configured keys in settings response.
- **Entry Points:** Settings credential save; GET /api/settings configured flags
- **Backend:** {"path": "backend/core/credentials.py", "symbol": "CredentialStore.set_many", "line": 50, "end_line": 56}
- **Frontend:** {"path": "frontend/security.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Windows DPAPI for saved credentials
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/credentials.py", "symbol": "CredentialStore.set_many", "line": 50}, "scope": "Stores recognized credential fields with Windows DPAPI and avoids returning raw configured keys in settings response."}; {"kind": "checkpoint_test", "ref": "tests.test_security.SecurityTests::test_credential_roundtrip_and_no_plaintext_on_disk", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_api.ApiTests::test_settings_never_returns_key_and_preserves_it_on_empty_save", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Windows user DPAPI boundary; .env/environment and host-process authority remain outside it.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Credentials stored locally; transmitted to provider only under routing/trust policies.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### SEC-003 — Workspace/protected-path restrictions

- **Category:** Security
- **Description:** Rejects paths outside approved root, protected app/credential paths and linked/reparse aliases.
- **Entry Points:** Workspace tools
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.path", "line": 72, "end_line": 92}
- **Frontend:** {"path": "frontend/security.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.path", "line": 72}, "scope": "Rejects paths outside approved root, protected app/credential paths and linked/reparse aliases."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.ToolTests::test_paths_and_secret_locations_are_denied", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_run_review::test_python310_rejects_inside_workspace_junction", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "fresh_audit_probe", "ref": "AUD-PATH-001", "file": "build/audit-discovery.json", "scope": null}
- **Limitations:** Application-level file policy; not an OS sandbox or all-filesystem attack certification.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### SEC-004 — Streaming redaction and bounded publication

- **Category:** Security
- **Description:** Redacts known credential patterns/values and bounds durable stream framing/publication; failures abort provisional turns.
- **Entry Points:** Durable task SSE/activity diagnostics
- **Backend:** {"path": "backend/core/stream_redaction.py", "symbol": "RedactionPolicy.project", "line": 24, "end_line": 29}
- **Frontend:** {"path": "frontend/security.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/stream_redaction.py", "symbol": "RedactionPolicy.project", "line": 24}, "scope": "Redacts known credential patterns/values and bounds durable stream framing/publication; failures abort provisional turns."}; {"kind": "checkpoint_test", "ref": "tests.test_streaming_providers.StreamingProviderTests::test_streams_and_redacts_before_delivery", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_streaming_store.StoreStreamTests::test_no_secrets_persist_and_sensitive_actions_rejected", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_stream_redaction.RedactionTests::test_repeated_secret_at_publication_cut", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Cannot detect every secret or prompt injection; hostile source/skill/tool text still reaches models as data.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Intended to reduce secret publication, not guarantee zero disclosure.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### SEC-005 — OS/network sandbox or unrestricted computer agent

- **Category:** Security
- **Description:** No complete OS process/filesystem/network sandbox or general desktop/browser automation interface is registered.
- **Entry Points:** Requested computer-control workflow
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}, "scope": "No complete OS process/filesystem/network sandbox or general desktop/browser automation interface is registered."}
- **Limitations:** Artifact VM is narrower and separate. Host commands/MCP servers can use their independent authority when permitted.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Define containment and narrow control adapters before stronger security/computer-control claims.


## Skills

### SKILL-001 — Recursive instruction catalogue and YAML discovery

- **Category:** Skills
- **Description:** Recursively sorted **/SKILL.md; safe_load mapping, restricted name, inside-root check; only name/description/path retained.
- **Entry Points:** Legacy /api/chat: <execute_skill name="exact-registered-name">query</execute_skill>; SkillManager.get_skill_tools_format (schema only)
- **Backend:** {"path": "backend/core/tools.py", "line": 15}
- **Frontend:** {"path": "frontend/app.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row.", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Readable installed SKILL.md files; PyYAML for loader
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tools.py", "line": 15}}; {"kind": "checkpoint_test", "ref": "tests.test_harness_round1.SkillSelectionTests::test_frontmatter_name_resolves_nested_catalogue_entry", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Invalid names/metadata and normalized collisions are omitted by loader; unregistered/outside-root instruction load rejected; legacy orchestration returns unavailable text.
- **Privacy:** Loader reads local instruction text. Instructions may direct network/API or local file operations; no per-skill privacy certification. Audit read no credential values or user-data stores.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-002 — Normalized collision rejection and exact activation

- **Category:** Skills
- **Description:** Hyphen/underscore collisions remove every conflicting entry; exact registered names only, resolved path checked again.
- **Entry Points:** Legacy /api/chat: <execute_skill name="exact-registered-name">query</execute_skill>; SkillManager.get_skill_tools_format (schema only)
- **Backend:** {"path": "backend/core/tools.py", "line": 41}; {"path": "backend/core/tools.py", "line": 45}
- **Frontend:** {"path": "frontend/app.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row.", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Readable installed SKILL.md files; PyYAML for loader
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tools.py", "line": 41}}; {"kind": "source", "ref": {"path": "backend/core/tools.py", "line": 45}}; {"kind": "checkpoint_test", "ref": "tests.test_harness_round1.SkillSelectionTests::test_ambiguous_tool_names_are_not_advertised_or_loaded", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_harness_round1.SkillSelectionTests::test_catalogue_does_not_read_retargeted_path_outside_root", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Invalid names/metadata and normalized collisions are omitted by loader; unregistered/outside-root instruction load rejected; legacy orchestration returns unavailable text.
- **Privacy:** Loader reads local instruction text. Instructions may direct network/API or local file operations; no per-skill privacy certification. Audit read no credential values or user-data stores.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-003 — Legacy chat loads selected instructions

- **Category:** Skills
- **Description:** XML execute_skill loads Markdown into conversation; test uses mocked model. Skill scripts are not executed by this branch.
- **Entry Points:** Legacy /api/chat: <execute_skill name="exact-registered-name">query</execute_skill>; SkillManager.get_skill_tools_format (schema only)
- **Backend:** {"path": "backend/core/orchestrator.py", "line": 233}; {"path": "backend/core/orchestrator.py", "line": 303}
- **Frontend:** {"path": "frontend/app.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row.", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Readable installed SKILL.md files; PyYAML for loader
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/orchestrator.py", "line": 233}}; {"kind": "source", "ref": {"path": "backend/core/orchestrator.py", "line": 303}}; {"kind": "checkpoint_test", "ref": "tests.test_harness_round1.SkillOrchestrationTests::test_model_sees_exact_names_and_loads_registered_instructions", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Invalid names/metadata and normalized collisions are omitted by loader; unregistered/outside-root instruction load rejected; legacy orchestration returns unavailable text.
- **Privacy:** Loader reads local instruction text. Instructions may direct network/API or local file operations; no per-skill privacy certification. Audit read no credential values or user-data stores.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-004 — Dashboard catalogue matches activation catalogue

- **Category:** Skills
- **Description:** GET enumerates immediate child folders separately from recursive loader; does not apply collision/name filters. Root-level entry omitted from UI.
- **Entry Points:** GET /api/skills
- **Backend:** {"path": "backend/api/main.py", "line": 213, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "frontend/app.js", "line": 2946, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Frontend:** {"path": "frontend/app.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row.", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Readable installed SKILL.md files; PyYAML for loader
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "line": 213}}; {"kind": "source", "ref": {"path": "frontend/app.js", "line": 2946}}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Invalid names/metadata and normalized collisions are omitted by loader; unregistered/outside-root instruction load rejected; legacy orchestration returns unavailable text.
- **Privacy:** Loader reads local instruction text. Instructions may direct network/API or local file operations; no per-skill privacy certification. Audit read no credential values or user-data stores.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-006 — Generated skills quarantine and overwrite rejection

- **Category:** Skills
- **Description:** POST writes exclusive-create SKILL.md under DATA_DIR/generated_skills; pending_review; duplicate returns 409; catalogue remains plugins/skills.
- **Entry Points:** POST /api/skills
- **Backend:** {"path": "backend/api/main.py", "line": 268, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Frontend:** {"path": "frontend/app.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row.", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Authenticated local API session; Writable DATA_DIR/generated_skills
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "line": 268}}; {"kind": "checkpoint_test", "ref": "tests.test_api.ApiTests::test_new_skill_is_quarantined_and_cannot_overwrite", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Existing draft raises 409; other handler exceptions become 500; raw YAML interpolation is not validated.
- **Privacy:** Submitted name/description/instructions/tags persist in local quarantine. No publish/download in this handler.
- **User Approval:** Explicit user/API POST creates draft; handler returns pending_review. Separate promotion/approval implementation not present in bounded source.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-007 — Generated skill review/promotion and enforced metadata policy

- **Category:** Skills
- **Description:** Examined skills API/loader has no approve/promote route or execution policy for allowed-tools, agent, compatibility metadata; drafts remain outside loader. YAML generation uses raw interpolated request strings.
- **Entry Points:** POST /api/skills
- **Backend:** {"path": "backend/api/main.py", "line": 268, "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}; {"path": "backend/core/tools.py", "line": 31}
- **Frontend:** {"path": "frontend/app.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row.", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Readable installed SKILL.md files; PyYAML for loader
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/api/main.py", "line": 268}}; {"kind": "source", "ref": {"path": "backend/core/tools.py", "line": 31}}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** No bounded API promotion route identified; generated draft remains outside installed catalogue.
- **Privacy:** Loader reads local instruction text. Instructions may direct network/API or local file operations; no per-skill privacy certification. Audit read no credential values or user-data stores.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-008 — Plugin download/dependency lifecycle

- **Category:** Skills
- **Description:** Downloads require PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS=true plus PRIVATE_AGENT_PLUGIN_REPOS. Dependencies explicitly manual. Opt-in requests.get has no timeout/size pinning/signature or package trust validation in this code; no downloads tested.
- **Entry Points:** PluginManager.initialize_plugins at backend startup
- **Backend:** {"path": "backend/core/plugin_manager.py", "line": 18}; {"path": "backend/core/plugin_manager.py", "line": 32}; {"path": "backend/core/plugin_manager.py", "line": 49}
- **Frontend:** {"path": "frontend/app.js", "symbol": null, "line": null, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row.", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS=true to opt in; PRIVATE_AGENT_PLUGIN_REPOS repository URL list; requests; zipfile; Manual plugin dependency installation
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/plugin_manager.py", "line": 18}}; {"kind": "source", "ref": {"path": "backend/core/plugin_manager.py", "line": 32}}; {"kind": "source", "ref": {"path": "backend/core/plugin_manager.py", "line": 49}}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Existing target skipped; download exceptions printed; unbounded synchronous HTTP request may block; dependencies never installed automatically.
- **Privacy:** Loader reads local instruction text. Instructions may direct network/API or local file operations; no per-skill privacy certification. Audit read no credential values or user-data stores.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-009 — Offline static skill auditor

- **Category:** Skills
- **Description:** Inventory never executes/imports plugins; validates YAML, references and Python AST; skips .env and caches. Runtime readiness remains unknown.
- **Entry Points:** scripts/audit_skills.py (offline CLI)
- **Backend:** {"path": "scripts/audit_skills.py", "line": 116}
- **Frontend:** None.
- **Requirements:** Readable installed SKILL.md files; PyYAML for loader
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "scripts/audit_skills.py", "line": 116}}; {"kind": "checkpoint_test", "ref": "tests.test_packaging.SkillAuditTests::test_environment_files_are_never_opened", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_packaging.SkillAuditTests::test_inventory_yaml_references_duplicates_and_credentials", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_packaging.SkillAuditTests::test_nested_skills_own_their_files_and_duplicate_yaml_is_flagged", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_packaging.SkillAuditTests::test_unsafe_yaml_is_reported_not_executed", "status": "passed", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Unreadable files, invalid YAML, Python syntax errors and missing reference candidates are recorded as issues rather than executing content.
- **Privacy:** Offline static auditor skips .env, .git, hidden/cache content and symlinks; reports credential-indicator locations rather than values.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.

### SKILL-010 — Per-skill executable/API capability verification

- **Category:** Skills
- **Description:** Installed instructions/scripts do not establish 140+ operational integrations. No exact individual skill execution evidence located in bounded loader/API/audit tests.
- **Entry Points:** Legacy /api/chat: <execute_skill name="exact-registered-name">query</execute_skill>; SkillManager.get_skill_tools_format (schema only)
- **Backend:** {"path": "backend/core/orchestrator.py", "line": 233}; {"path": "backend/core/tools.py", "line": 45}
- **Frontend:** None.
- **Requirements:** Readable installed SKILL.md files; PyYAML for loader
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/orchestrator.py", "line": 233}}; {"kind": "source", "ref": {"path": "backend/core/tools.py", "line": 45}}
- **Limitations:** No individual plugin runtime, network/API success or external host compatibility established.
- **Failure Behavior:** Invalid names/metadata and normalized collisions are omitted by loader; unregistered/outside-root instruction load rejected; legacy orchestration returns unavailable text.
- **Privacy:** Loader reads local instruction text. Instructions may direct network/API or local file operations; no per-skill privacy certification. Audit read no credential values or user-data stores.
- **User Approval:** Instruction loading has no approval gate. Downstream effect approvals depend on host tools; loader does not enforce metadata allowed-tools.
- **Confidence:** {"level": "high", "reason": "Current source plus exact historical tests where mapped; runtime of individual skills remains unknown."}
- **Next Action:** Review external references and declared tool/dependency compatibility; verify an individual skill only in isolated synthetic scope with explicit dependency/network authorization.


## Streaming

### STREAM-001 — Durable provider-token stream and activity

- **Category:** Streaming
- **Description:** Publishes provider answer tokens and eligible provider reasoning with bounded events/cursors, attempt IDs and frontend activity monitor.
- **Entry Points:** GET /api/runs/{run_id}/stream; Activity/thinking panel
- **Backend:** {"path": "backend/core/stream_transport.py", "symbol": "read_stream", "line": 14, "end_line": 70}
- **Frontend:** {"path": "frontend/activity.js", "symbol": "feedFor", "line": 104, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/stream_transport.py", "symbol": "read_stream", "line": 14}, "scope": "Publishes provider answer tokens and eligible provider reasoning with bounded events/cursors, attempt IDs and frontend activity monitor."}; {"kind": "checkpoint_test", "ref": "tests.test_streaming_ollama.OllamaTests::test_ndjson_real_stream_and_reasoning_gates", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_activity_browser.ActivityBrowserTests::test_isolated_activity_browser", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Only verified-supported adapter/model paths stream; reasoning needs explicit capability/consent. Not legacy chat streaming, and not a trustworthy internal thought transcript.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.


## Subagents

### SUB-001 — Subagent UI spawn/list

- **Category:** Subagents
- **Description:** Prompts for role/task, confirms selected model and non-durable lifecycle, invokes the real spawn API using that model, refreshes worker list and reports request failures.
- **Entry Points:** POST /api/subagents/spawn; GET /api/subagents/list
- **Backend:** {"path": "backend/api/main.py", "symbol": "api_spawn_subagent", "line": 804}
- **Frontend:** {"path": "frontend/app.js", "symbol": "showSpawnSubagentModal", "line": 4811}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/subagents.py", "scope": "spawn", "historical_pre_repair": true}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_harness_round1.SubagentFollowupTests.test_followup_collects_persists_result_and_context", "outcome": "PASSED", "test_id": "tests.test_harness_round1.SubagentFollowupTests::test_followup_collects_persists_result_and_context", "historical_pre_repair": true, "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "audit_probe", "ref": "build/audit-ui-browser.json", "scope": "Runtime global resolution: showSpawnSubagentModal undefined; not a successful UI workflow.", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_isolated_repair_browser", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_frontend.RepairFrontendTests::test_node_repair_contracts", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "browser_fixture", "ref": "build/repair-r1-browser.json", "scope": ["Document duplicate draft + explicit Save: two actual files, original unchanged", "Research new/start/status/full-report/Markdown download through controlled response contract", "Subagent launch: selected local model, actual API/router, synthetic HTTP result collected", "Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call", "Profile label retained across reload and actual backend process restart; shared backend semantics explicit"]}
- **Limitations:** Actual local router was exercised against a synthetic HTTP provider. No real-model delegation intelligence, durable supervisor or restart recovery is established.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.

### SUB-002 — Subagent follow-up

- **Category:** Subagents
- **Description:** Idle agent receives previous task/result plus new instruction; overlapping request rejected.
- **Entry Points:** POST /api/subagents/{agent_id}/message
- **Backend:** {"path": "backend/core/subagents.py", "symbol": "send_message", "line": 110, "end_line": 129}
- **Frontend:** {"path": "frontend/app.js", "lines": [4730, 4785], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/subagents.py", "scope": "send_message"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_harness_round1.SubagentFollowupTests.test_followup_collects_persists_result_and_context", "outcome": "PASSED", "test_id": "tests.test_harness_round1.SubagentFollowupTests::test_followup_collects_persists_result_and_context", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_harness_round1.SubagentFollowupTests.test_followup_cancellation_reaches_model_and_rejects_overlap", "outcome": "PASSED", "test_id": "tests.test_harness_round1.SubagentFollowupTests::test_followup_cancellation_reaches_model_and_rejects_overlap", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Previous full conversation not retained; model synthetic in tests.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### SUB-003 — Subagent cancellation

- **Category:** Subagents
- **Description:** Cancels tracked task and marks killed.
- **Entry Points:** DELETE /api/subagents/{agent_id}
- **Backend:** {"path": "backend/core/subagents.py", "symbol": "kill", "line": 97, "end_line": 107}
- **Frontend:** {"path": "frontend/app.js", "lines": [4730, 4785], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/subagents.py", "scope": "kill"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_integrations.LifecycleTests.test_subagent_kill_cancels_actual_task", "outcome": "PASSED", "test_id": "tests.test_integrations.LifecycleTests::test_subagent_kill_cancels_actual_task", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Synthetic coroutine cancellation verified; live provider-side cancellation unverified.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### SUB-004 — Subagent persistence/recovery

- **Category:** Subagents
- **Description:** Atomically replaces snapshot JSON.
- **Entry Points:** Subagent lifecycle
- **Backend:** {"path": "backend/core/subagents.py", "symbol": "_persist", "line": 132, "end_line": 139}
- **Frontend:** {"path": "frontend/app.js", "lines": [4730, 4785], "scope": "Relevant UI area read; exact route reachability not browser verified", "line_snapshot": "pre-repair audit; use symbol/current repair refs for shifted code"}
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** PARTIAL
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": "backend/core/subagents.py", "scope": "_persist"}
- **Limitations:** Snapshots never loaded/restored at startup; persistence failures swallowed; no supervisor aggregation despite class description.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Resolve stated limitation and add bounded behavioral verification.


## Terminal

### TERM-001 — Request and reject terminal operations

- **Category:** Terminal
- **Description:** Legacy terminal mode/XML requests create in-memory pending commands for approval/rejection.
- **Entry Points:** Terminal mode; POST /api/commands/{command_id}/reject
- **Backend:** {"path": "backend/core/command_manager.py", "symbol": "CommandManager.create_pending", "line": 53, "end_line": 78}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderPendingCommand", "line": 1014, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/command_manager.py", "symbol": "CommandManager.create_pending", "line": 51}, "scope": "Legacy terminal mode/XML requests create in-memory pending commands for approval/rejection."}; {"kind": "checkpoint_test", "ref": "tests.test_api.ApiTests::test_terminal_requests_approval_without_execution", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Pending commands are not durable across backend restart; terminal execution is disabled by default.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** User review required; auto-approve parameter does not create an OS sandbox.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### TERM-002 — Opt-in host command execution

- **Category:** Terminal
- **Description:** Host subprocess execution exists behind PRIVATE_AGENT_ALLOW_HOST_COMMANDS=true with supplemental validation/timeouts.
- **Entry Points:** POST /api/commands/{command_id}/approve
- **Backend:** {"path": "backend/core/command_manager.py", "symbol": "CommandManager.execute", "line": 171, "end_line": 248}
- **Frontend:** {"path": "frontend/app.js", "symbol": "renderPendingCommand", "line": 1014, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Explicit host-command environment opt-in; Approval; Installed command
- **Implementation Status:** DISABLED
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/command_manager.py", "symbol": "CommandManager.execute", "line": 153}, "scope": "Host subprocess execution exists behind PRIVATE_AGENT_ALLOW_HOST_COMMANDS=true with supplemental validation/timeouts."}
- **Limitations:** Disabled by default. Shell/argument filters and restricted environment are not OS/network containment. No host execution was enabled in audit.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Enabled commands inherit host authority and can affect files/processes/network.
- **User Approval:** Pending command approval plus operator host-execution opt-in.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Unknown / not independently established.

### TERM-003 — Atomic terminal approval claim

- **Category:** Terminal
- **Description:** Synchronously claims a pending command under a process-local thread lock before awaiting dispatch. Concurrent approval/rejection cannot dispatch it again; cancelled, failed or timed-out outcomes stay blocked and cannot continue the model automatically.
- **Entry Points:** Concurrent POST command approvals
- **Backend:** {"path": "backend/core/command_manager.py", "symbol": "CommandManager.approve", "line": 102}; {"path": "backend/api/main.py", "symbol": "approve_command", "line": 378}
- **Frontend:** {"path": "frontend/app.js", "symbol": "approveCommand", "line": 1029}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/command_manager.py", "symbol": "CommandManager.approve", "line": 98}, "scope": "Approval looks up pending command then awaits execution before removing it, allowing concurrent approvals to enter the executor twice.", "historical_pre_repair": true}; {"kind": "fresh_audit_probe", "ref": "AUD-COMMAND-001", "file": "build/audit-discovery.json", "scope": "Concurrent approvals with mocked command executor; no host commands enabled or executed", "historical_pre_repair": true}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.CommandClaimTests::test_cancelled_dispatch_is_uncertain_and_not_retryable", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.CommandClaimTests::test_concurrent_approval_dispatches_once", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "repair_checkpoint_test", "ref": "tests.test_repair_round1.CommandClaimTests::test_timeout_or_executor_exception_never_reopens_approval", "status": "passed", "checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json", "scope": "Temporary state/synthetic provider or bounded Node/browser regression; never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** At-most-once dispatch per in-memory action ID within one process. Pending records are not durable; restarting loses diagnostics but the old ID is unavailable. No OS containment, rollback or proof of external exactly-once effects.
- **Failure Behavior:** Output/request/control failure is reported or blocked; no successful action is inferred from absent evidence.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Bounded current-source review, named regression tests and controlled fixtures; limits explicitly retained."}
- **Next Action:** See remaining limitations and next priority in STEP_REPAIR_R1_CHECKPOINT.md.


## Tools

### RUN-010 — Typed action schemas and legacy adapter

- **Category:** Tools
- **Description:** Closed Pydantic tool schemas reject unknown arguments/tools; bounded JSON and a limited file-action XML adapter parse decisions.
- **Entry Points:** GET /api/runs/tools; Provider tool calls; JSON action fallback
- **Backend:** {"path": "backend/core/action_protocol.py", "symbol": "parse_action", "line": 26, "end_line": 46}
- **Frontend:** {"path": "frontend/workspace.js", "symbol": "refresh", "line": 32, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}; {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/action_protocol.py", "symbol": "parse_action", "line": 26}, "scope": "Closed Pydantic tool schemas reject unknown arguments/tools; bounded JSON and a limited file-action XML adapter parse decisions."}; {"kind": "checkpoint_test", "ref": "tests.test_integrations.ProtocolTests::test_legacy_read_adapter_and_unknown_tag", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "checkpoint_test", "ref": "tests.test_runs.RunTests::test_invalid_protocol_is_bounded", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Ten registered definitions; conditional tools are exposed only with appropriate context/connection. Arbitrary skill or shell actions are not durable tools.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### TOOL-001 — Read approved workspace files in chunks

- **Category:** Tools
- **Description:** Reads UTF-8 files up to 5MB with character offsets, at most3000 characters per page, hash and continuation metadata.
- **Entry Points:** read_file tool; Legacy permitted read
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119, "end_line": 185}
- **Frontend:** {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Workspace-contained permitted path
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119}, "scope": "Reads UTF-8 files up to 5MB with character offsets, at most3000 characters per page, hash and continuation metadata."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.ToolTests::test_large_read_has_explicit_continuation", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "fresh_audit_probe", "ref": "AUD-WORKFLOW-001", "file": "build/audit-discovery.json", "scope": "Actual RunEngine/SQLite/filesystem/Git with scripted model decisions; not model intelligence"}
- **Limitations:** None.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local read; subsequent model disclosure follows run policy.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### TOOL-002 — List approved workspace directory

- **Category:** Tools
- **Description:** Lists one directory, filtering protected paths and limiting results to200 entries.
- **Entry Points:** list_files tool
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119, "end_line": 185}
- **Frontend:** {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119}, "scope": "Lists one directory, filtering protected paths and limiting results to200 entries."}; {"kind": "checkpoint_test", "ref": "tests.test_scheduler_durable.DurableSchedulerTests::test_budget_pause_and_local_only_validation", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Non-recursive listing; no integrated glob or content search.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local metadata; cloud disclosure requires workspace consent.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### TOOL-003 — Create and verify a new workspace file

- **Category:** Tools
- **Description:** Exclusive-create writes a bounded UTF-8 file and verifies bytes by SHA256.
- **Entry Points:** write_file tool
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119, "end_line": 185}
- **Frontend:** {"path": "frontend/activity.js", "symbol": "api", "line": 18, "scope": "Shared frontend consumer/presentation; specific workflow reachability and verification are limited by this row."}
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** INTEGRATION VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.execute", "line": 119}, "scope": "Exclusive-create writes a bounded UTF-8 file and verifies bytes by SHA256."}; {"kind": "checkpoint_test", "ref": "tests.test_runs.ToolTests::test_write_requires_approval_and_verifies_bytes", "status": "passed", "checkpoint": "docs/architecture/HARNESS_ROUND2_EVIDENCE.json", "scope": "Read the named test/source; controlled or unit evidence, never live model health.", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "fresh_audit_probe", "ref": "AUD-WORKFLOW-001", "file": "build/audit-discovery.json", "scope": "Actual RunEngine/SQLite/filesystem/Git with scripted model decisions; not model intelligence"}
- **Limitations:** Cannot overwrite/edit existing project files; parent directory must already exist.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Local workspace side effect.
- **User Approval:** Exact durable action approval required.
- **Confidence:** {"level": "high", "reason": "Exact current source plus attributed named tests/probe"}
- **Next Action:** Unknown / not independently established.

### TOOL-005 — Workspace text search tool

- **Category:** Tools
- **Description:** No registered typed text-search action exists; model can read bounded files or request optional host commands.
- **Entry Points:** Requested project text-search workflow
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}, "scope": "No registered typed text-search action exists; model can read bounded files or request optional host commands."}
- **Limitations:** UI workspace search is navigation, not repository text search.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Add a bounded workspace-scoped search tool behind existing policies.

### TOOL-006 — Existing project file modification

- **Category:** Tools
- **Description:** Typed dispatcher does not support patching/overwriting existing workspace files. Artifact version editing is separate.
- **Entry Points:** Requested code modification workflow
- **Backend:** {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}
- **Frontend:** None.
- **Requirements:** Unknown / not independently established.
- **Implementation Status:** MISSING
- **Verification Status:** SOURCE VERIFIED
- **Evidence:** {"kind": "source", "ref": {"path": "backend/core/tool_registry.py", "symbol": "ToolRegistry.definitions", "line": 51}, "scope": "Typed dispatcher does not support patching/overwriting existing workspace files. Artifact version editing is separate."}
- **Limitations:** Optional host commands could modify files if separately enabled/approved; not a safe typed editor.
- **Failure Behavior:** Unknown / not independently established.
- **Privacy:** Unknown / not independently established.
- **User Approval:** Unknown / not independently established.
- **Confidence:** {"level": "medium", "reason": "Current source inspection; workflow execution not established"}
- **Next Action:** Design reviewed patch actions with base hash/conflict checks.


## Windows and developer tooling

### DEV-001 — Portable Windows source launcher

- **Category:** Windows and developer tooling
- **Description:** Project-relative virtualenv or PATH interpreter; loopback app startup and exit status.
- **Entry Points:** Start_Agent.bat
- **Backend:** {"path": "Start_Agent.bat", "symbol": "launcher", "lines": [1, 20]}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "Start_Agent.bat", "scope": "launcher"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_packaging.PackagingTests.test_launcher_is_portable", "outcome": "PASSED", "test_id": "tests.test_packaging.PackagingTests::test_launcher_is_portable", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Static assertions only; no fresh interactive Windows launch.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### DEV-002 — PyInstaller build configuration

- **Category:** Windows and developer tooling
- **Description:** Current interpreter invokes checked-in spec including frontend/plugin resources.
- **Entry Points:** python build.py; PrivateAgent.spec
- **Backend:** {"path": "build.py", "symbol": "build_executable", "line": 33, "end_line": 38}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "build.py", "scope": "build_executable"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_packaging.PackagingTests.test_build_uses_spec_without_installing", "outcome": "PASSED", "test_id": "tests.test_packaging.PackagingTests::test_build_uses_spec_without_installing", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_packaging.PackagingTests.test_spec_packages_expected_resources", "outcome": "PASSED", "test_id": "tests.test_packaging.PackagingTests::test_spec_packages_expected_resources", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Mocked subprocess/spec tests; no fresh frozen executable build or deployment smoke.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### DEV-003 — Bundle resource/state separation

- **Category:** Windows and developer tooling
- **Description:** Excludes data/secrets/dotfiles/symlinks and separates frozen resources/state paths.
- **Entry Points:** build.resource_files; backend.core.paths
- **Backend:** {"path": "build.py", "symbol": "resource_files", "line": 12, "end_line": 30}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "build.py", "scope": "resource_files"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_packaging.PackagingTests.test_resources_exclude_secrets_user_data_and_symlinks", "outcome": "PASSED", "test_id": "tests.test_packaging.PackagingTests::test_resources_exclude_secrets_user_data_and_symlinks", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_packaging.PackagingTests.test_resource_contract_source_and_frozen", "outcome": "PASSED", "test_id": "tests.test_packaging.PackagingTests::test_resource_contract_source_and_frozen", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Actual symlink creation test skipped; state defaults beside executable/project and write permissions may vary.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

### DEV-004 — Developer probe/smoke CLIs

- **Category:** Windows and developer tooling
- **Description:** Explicit model probes and bounded smoke scripts.
- **Entry Points:** scripts/probe_models.py; scripts/smoke_*.py; python -m backend.api.main
- **Backend:** {"path": "scripts/probe_models.py", "symbol": "arguments", "line": 10, "end_line": 26}
- **Frontend:** None.
- **Requirements:** Declared Python requirements and writable temporary/local app state where needed
- **Implementation Status:** IMPLEMENTED
- **Verification Status:** UNIT VERIFIED
- **Evidence:** {"kind": "source", "ref": "scripts/probe_models.py", "scope": "arguments"}; {"kind": "prior_test_result", "ref": "build/harness-round2.xml", "scope": "tests.test_probe_a2.ProbeTests.test_cli_without_network_permission_makes_no_requests", "outcome": "PASSED", "test_id": "tests.test_probe_a2.ProbeTests::test_cli_without_network_permission_makes_no_requests", "also_passed_current_checkpoint": "docs/architecture/REPAIR_R1_EVIDENCE.json"}
- **Limitations:** Not a packaged general user CLI; live network probes not run; server startup fixed to loopback port 8002.; Source inspection and synthetic/local tests do not prove external service readiness.
- **Failure Behavior:** See source and stated limitations; no independent live readiness claim.
- **Privacy:** Local app state and requested integration destinations; no credential values inspected.
- **User Approval:** Explicit user operation; audit made no production changes.
- **Confidence:** {"level": "high", "reason": "Current direct source fallback read; any test claim bounded by named synthetic/local testcase or fresh workflow. Stale graph does not establish exhaustive completeness."}
- **Next Action:** Retain regression coverage; perform explicit authorized live validation only if needed.

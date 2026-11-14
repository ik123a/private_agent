## Current research evidence checkpoint — 2026-11-06

**292 distinct Python cases verified: full run291 passed/1 fixture failure/1 skipped (338.40s), corrected ordered rerun18 passed (40.60s); 5 existing warnings; 73 Node passed.** Current138-capability registry: 98 IMPLEMENTED, 25 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 72 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 51 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. These are capability statuses, not test counts or a security certification.

Background reports now retain bounded search-snippet provenance, validate references mechanically and expose a text-safe Sources view. No-source/invalid-reference drafts cannot claim completed research. Only search endpoints were accessed in the implementation; no target-page fetch was added. All tests intercepted external search/model traffic. Source pages, semantic claims, contradiction analysis, real-model quality and restart-resumable background research remain unverified/partial. Inline chat research is unchanged. Legacy reports retain data and receive an unverified notice; unretained links and embedded media are disabled in research display.

Exact evidence/source/test files/limits: [STEP_RESEARCH_EVIDENCE_R1.md](STEP_RESEARCH_EVIDENCE_R1.md) and [RESEARCH_EVIDENCE_R1.json](RESEARCH_EVIDENCE_R1.json). Earlier audit/checkpoint statements below remain historical and are superseded only for RES-001/002/003/008.

## Current repair checkpoint — 2026-11-06

Full Python/browser: **276 passed, 1 skipped, 5 warnings in 285.82s**. Full Node: **73 passed, 0 failed**. Final source snapshot: **177 files**, unchanged since final full-run start.

Current registry: **138 capabilities**. Implementation: 97 IMPLEMENTED, 26 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 70 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 53 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. Counts are computed from JSON, not passing-test totals. No live model/provider or individual skill workflow certification.

Terminal duplicate claiming and uncertain continuation, bounded false output completion, Cosmos persistence, supported missing UI actions, browser profile labels, fabricated health/logging acknowledgements and template line breaks are repaired. Seven unsupported controls are deliberately unavailable; missing backend features were not invented. See [the repair checkpoint](STEP_REPAIR_R1_CHECKPOINT.md), [exact evidence](REPAIR_R1_EVIDENCE.json) and current COMPLETE_CAPABILITY_MATRIX.json. Historical audit findings below remain evidence of the pre-repair state; repaired claims are superseded by this checkpoint. Remaining limits: bounded acceptance is not semantic goal verification; no actual Cosmos/provider readiness; browser labels are not backend isolation; research citations and durable subagent recovery remain unverified/partial.

---

# UI functionality audit

Audit finalization note (2026-11-06): source_hashes in the original UI inventory use UTF-8 text with universal newline normalization. CAPABILITY_VERIFICATION_EVIDENCE.json also records exact byte_source_hashes; both were revalidated. The complete 171-file checkpoint compares exact bytes, with no changes or additional source files.

Audit date: 2026-11-04. Audit-only; production and test sources unchanged.

## Evidence and limits

The machine-readable inventory is `build/audit-ui.json`. It records 361 controls or dynamic control variants, including all native controls/click targets parsed from production index.html, root frontend JS markup and manually mapped factory-generated controls. It includes source, handlers, endpoint call sites, static visibility/enabled state, persistence, error behavior, reload/mobile limits and evidence per row. This is a source inventory, not a claim that every control was clicked.

Graph project `private_agent`, generation `2026-10-31T15:47:32Z`, is stale. Search found named settings/theme functions; complete frontend scope coverage returned 51 entries. Current HTML, including every reported missed range, was parsed/read directly, and current JS was inspected. No current-generation Tier 3 graph completeness claim is made. Third-party icon/vendor files and index.html.bak are not native application controls.

The existing Round 2 harness is historical evidence, not per-feature verification: `docs/architecture/HARNESS_ROUND2_EVIDENCE.json`, `build/harness-round2.xml`. Its aggregate pass count is not promoted into UI capability status.

Browser probe: `build/audit_ui_browser.py`, synthetic local provider, temporary DATA/MEMORY/WORKSPACE, service workers blocked, all external browser requests aborted, no downloads or destructive user actions. Only 1440px desktop and 390px mobile; no repeated matrix. The first sandbox launch stalled and was interrupted; this is an execution-environment limitation, not a product failure. Elevated py310 run result, if present, is included in `build/audit-ui-browser.json`.

## Frontend capabilities

### UI-001 Navigation, settings tabs and command search

IMPLEMENTED / INTEGRATION VERIFIED. View switching and command filtering navigate native app views; eight settings destinations select panels.

Entry: sidebar navigation, Ctrl+K / Search workspace, Settings menu. Backend: none.

Search workspace searches commands, not files/messages or backend content. Disposable integration probe verifies only Documents command navigation, eight settings panel visibility, light-theme reload persistence, and the stated desktop/mobile layout observations. Other navigation commands, theme presets, custom colors, imports and exports remain source-only.

Evidence: frontend/shell.js:22, frontend/shell.js:71, frontend/app.js:2040, frontend/app.js:3761, build/audit-ui-browser.json.

### UI-002 Theme presets, custom colors and import/export

IMPLEMENTED / INTEGRATION VERIFIED. Six presets, custom CSS colors, JSON import/export and reset persist private-agent-theme.

Entry: theme sidebar toggle, Settings / General. Backend: none.

Export not downloaded; import required keys only, no comprehensive color/schema validation. Disposable integration probe verifies only Documents command navigation, eight settings panel visibility, light-theme reload persistence, and the stated desktop/mobile layout observations. Other navigation commands, theme presets, custom colors, imports and exports remain source-only.

Evidence: frontend/app.js:3329, frontend/app.js:3425, frontend/app.js:3455, frontend/app.js:3490, frontend/app.js:3512, build/audit-ui-browser.json.

### UI-003 Sidebar and context layout preferences

IMPLEMENTED / SOURCE VERIFIED. Collapse state, active details tab and inspector width persist; narrow view collapses sidebars.

Entry: Collapse Sidebar, Toggle context panel, Resize context panel, details tabs. Backend: none.

Pointer and keyboard resize not independently exercised in this audit.

Evidence: frontend/app.js:4331, frontend/app.js:4341, frontend/app.js:4406, frontend/shell.js:36, frontend/shell.js:58.

### UI-004 Prompt templates

PARTIAL / SOURCE VERIFIED. Injects selected canned prompt into composer and closes modal.

Entry: Prompt Templates modal / Write Code / Debug / Refactor / Explain. Backend: none.

Template strings contain literal backslash-n sequences; modal uses show class while generic Escape hides style display, so reopen interaction needs review.

Evidence: frontend/app.js:309, frontend/app.js:322, frontend/app.js:330, build/audit-ui-browser.json.

### UI-005 Session search, date filter, export and continuation

IMPLEMENTED / SOURCE VERIFIED. Locally filters conversation title/message text/date; continue selects chat; export constructs JSON download.

Entry: Documents / Sessions, session detail dialog. Backend: Uses conversations loaded/synced by /api/conversations; search/filter/export run in frontend..

Does not prove backend session retrieval or export file correctness; download intentionally not exercised.

Evidence: frontend/app.js:1562, frontend/app.js:1626, frontend/app.js:1678, frontend/app.js:1685.

### UI-006 Environment profiles

BROKEN / FAILED VERIFICATION. Switch stores selected name and alerts; Create appends DOM option only.

Entry: Settings / Memory / Active Profile / Create. Backend: none.

No profile-specific settings isolation; created option list lost on reload, leaving saved selection with no matching option. Browser observed created profile before reload and missing option afterward.

Evidence: frontend/index.html:1521, frontend/app.js:4242, frontend/app.js:4248, build/audit-ui-browser.json.

### UI-007 Settings backup and restore

PARTIAL / SOURCE VERIFIED. Exports allowlisted noncredential localStorage keys and imports arbitrary nonnull JSON keys.

Entry: Settings / Credentials / Backup / Restore. Backend: /api/settings read/write exist; restore itself does not POST..

Restore writes browser state and calls loadAllSettings without backend sync. Actual server schedules/MCP catalogue are not included; stale cronJobs/mcpServers local keys are exported. Base URL override keys omitted from backup.

Evidence: frontend/app.js:4263, frontend/app.js:4297, frontend/security.js:3.

### UI-008 Backend connection, proxy and updater preferences

PARTIAL / SOURCE VERIFIED. Stores preferences and POSTs settings; remote selection reveals URL/token fields.

Entry: Settings / General / Backend Connection / HTTP Proxy / Auto-updates. Backend: POST /api/settings stores data; source does not establish requested remote/proxy/update effect..

Frontend fetch enforces same origin; saved remote URL does not route API requests. Proxy/auto-update preferences have no consuming source reference found in frontend/backend bounded search; SW update registration is independent.

Evidence: frontend/app.js:3982, frontend/app.js:3798, frontend/security.js:34, frontend/index.html:1638.

### UI-009 Profile instructions and toolset preference save flows

PARTIAL / SOURCE VERIFIED. Local preferences are written; soul/system instructions have backend consumers after settings reach server.

Entry: Settings / Memory / Save Customizations, Settings / Tools / toggles. Backend: Soul/global instructions used by orchestrator from backend settings; dedicated UI save is local only..

These dedicated handlers do not call syncSettingsToBackend. Reopening loadAllSettings may overwrite local edits with server values; unrelated general/credential/model save can later sync these values.

Evidence: frontend/app.js:4022, frontend/app.js:4032, frontend/app.js:3798, backend/core/orchestrator.py:319.

### UI-010 Brain configuration and selection controls

MOCKED / SOURCE VERIFIED. Enable and extraction controls have no event binding; Audit all announces success after a timeout; options menu only displays toast.

Entry: Memory & Skills / enable switches / settings / Select / Audit all / skill menu. Backend: none.

Backend memory/skill capabilities are outside this UI capability; these frontend controls do not invoke them.

Evidence: frontend/index.html:783, frontend/index.html:794, frontend/index.html:811, frontend/index.html:823, frontend/index.html:886, frontend/index.html:900, frontend/index.html:915, frontend/index.html:927, frontend/app.js:3065, frontend/app.js:3070.

### UI-011 Folder picker workspace indicator

PARTIAL / SOURCE VERIFIED. Folder picker derives display folder/path labels from first selected relative filename.

Entry: Creative tools / Select workspace. Backend: none.

Does not submit directory files, change backend PRIVATE_AGENT_WORKSPACE or persist workspace selection.

Evidence: frontend/app.js:274, frontend/app.js:282.

### UI-013 Activity presentation and copy preferences

IMPLEMENTED / SOURCE VERIFIED. Local display/collapse preferences persist; diagnostics copy reports clipboard unavailable; reasoning display is opt-in.

Entry: activity Display mode, Collapse activity, Copy diagnostics, Provider reasoning disclosure. Backend: none.

Actual run execution/approval semantics owned by run audit.

Evidence: frontend/activity.js:110, frontend/activity.js:132, frontend/activity.js:143.

## Findings

### UI-F01 (high) Brain controls are inert and Audit all reports synthetic success

No event bindings for six named fields; Audit all uses setTimeout with a fixed health claim; skill options are toast only.

Evidence: frontend/index.html:783, frontend/index.html:794, frontend/index.html:811, frontend/index.html:823, frontend/index.html:886, frontend/index.html:900, frontend/index.html:915, frontend/index.html:927, frontend/app.js:3070.

### UI-F02 (medium) Profile creation does not survive reload or isolate environment state

Only active name is persisted; created select option is DOM-only.

Evidence: frontend/app.js:4242, frontend/app.js:4248, frontend/index.html:1521, build/audit-ui-browser.json.

### UI-F03 (high) Twelve document/research/spawn controls invoke eight missing globals

Missing live globals: showSpawnSubagentModal, closeDocTab, addDocTab, duplicateDocument, startNewResearch, exportReport (MD/PDF), shareReport, showReportSection (Summary/Findings/Sources/Timeline). Source references exist but no definitions in production frontend. These buttons cannot perform their advertised action.

Evidence: frontend/index.html:207, frontend/index.html:548, frontend/index.html:552, frontend/index.html:560, frontend/index.html:623, frontend/index.html:668, frontend/index.html:674, build/audit-ui-browser.json.

### UI-F04 (medium) Dedicated customization/tool/gateway saves do not sync backend

Local writes may later be included by an unrelated sync; gateway secrets are transient in security.js and therefore can be lost on reload before a backend sync.

Evidence: frontend/app.js:4022, frontend/app.js:4032, frontend/app.js:4039, frontend/app.js:4050, frontend/app.js:3798.

### UI-F05 (medium) Settings sync ignores unsuccessful HTTP responses

syncSettingsToBackend awaits fetch but never checks response.ok; only network exceptions reach console; no user save error status.

Evidence: frontend/app.js:3798.

### UI-F06 (medium) Config backup/restore does not round-trip current server settings resources

Base URL overrides absent; schedules/MCP are server-backed but export uses legacy browser keys; restore never POSTs backend settings.

Evidence: frontend/app.js:4263, frontend/app.js:4297.

### UI-F07 (medium) Remote/proxy/auto-update preference labels exceed wired effect

All frontend fetch is same-origin; no bounded frontend/backend source consumer found for remote URL/proxy/auto-update setting keys beyond saving/loading.

Evidence: frontend/app.js:3982, frontend/security.js:34, frontend/index.html:1638.

### UI-F08 (low) Prompt template line breaks are escaped literal text

Source contains double-backslash newline escapes, producing visible backslash-n in prompt.

Evidence: frontend/app.js:322, build/audit-ui-browser.json.

### UI-F09 (low) Logs Folder displays a fixed developer-specific path

Static path is not derived from app data settings and may misdirect diagnostics.

Evidence: frontend/index.html:1356.

### UI-F10 (low) Workspace folder picker only changes labels

Displayed folder indicator does not change the server workspace or upload selected files.

Evidence: frontend/app.js:282.

## Control coverage by area

- MCP rows: 4 source rows / variants.
- PWA update: 1 source rows / variants.
- activity: 15 source rows / variants.
- artifact approval: 2 source rows / variants.
- artifact chat: 4 source rows / variants.
- artifact workspace: 18 source rows / variants.
- chatView: 36 source rows / variants.
- compareView: 14 source rows / variants.
- conversation/model rows: 9 source rows / variants.
- documentsView: 30 source rows / variants.
- mediaStudioView: 11 source rows / variants.
- memorySkillsView: 34 source rows / variants.
- notesTasksView: 11 source rows / variants.
- promptModal: 5 source rows / variants.
- run workspace: 5 source rows / variants.
- schedule rows: 7 source rows / variants.
- settings-credentials: 12 source rows / variants.
- settings-gateway: 10 source rows / variants.
- settings-general: 20 source rows / variants.
- settings-mcp: 3 source rows / variants.
- settings-memory: 5 source rows / variants.
- settings-models: 7 source rows / variants.
- settings-schedules: 6 source rows / variants.
- settings-tools: 8 source rows / variants.
- settingsModal: 9 source rows / variants.
- shell: 9 source rows / variants.
- shell / dynamic markup: 56 source rows / variants.
- tasks/notes/memory/skills: 10 source rows / variants.

Each row in JSON carries its own handler/endpoint evidence; dynamic rows include run lifecycle, state-dependent approvals, artifact source/version/export/mobile controls, scheduler occurrence controls and MCP connect/disconnect/tools/remove actions. These are enumerated without taking ownership of the separate backend capability findings.

No screenshots were required: findings are exact source/behavior claims, not visual rendering defects. No production fixes were made.

## Bounded integration evidence

The elevated py310 probe completed. Command search navigated to Documents. All eight settings tabs became visible. Light theme survived reload. At 390×844, the composer remained visible, the sidebar collapsed, the document had no horizontal overflow, and the settings panel fit at x=8, width=374. The probe recorded zero page errors and zero attempted external browser requests. These observations verify only the stated interactions.

Creating Audit Profile produced value `audit-profile`; after reload the select value was empty and only the original Default/Work/Personal options remained. The code template inserted literal `\n` characters. Integration inspection found eight missing handler globals across twelve controls; this is a global-availability check, not a claim that the failing buttons were clicked.

Remaining browser actions such as exports, file imports, production credentials, provider inference, destructive operations, scheduler dispatch and artifact editing were deliberately outside this bounded probe. Their rows retain source verification and explicit limitations.

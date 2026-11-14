# Step F1 Checkpoint

Date: 2026-11-01. User authorized F1 only, inline execution. STOP before F2-F5.

## Delivered

Strict html_app/markdown/code schemas; additive versioned SQLite tables in existing
RunStore; immutable v1 with exact source, canonical digest and per-file checksums;
conversation/run provenance; owned inert drafts; exact-action approvals; atomic
version/receipt/run/event transactions; idempotent acknowledgement and recovery.
Typed artifact_create/write and artifact_read/read reuse registry permissions,
budgets and transport. History stores references, materialized only for authorized
provider context. Existing write_file artifact records remain separate.

Authenticated capabilities/list/metadata/version/pending-review/ZIP APIs return
inert data. No preview HTML endpoint, arbitrary-code execution, update/delete or
publishing API. Download metadata is deterministic and warns about external use.
Bounded frontend state tracks metadata only. Exact source review uses textContent
in a native accessible dialog; generated HTML is never mounted or evaluated.

## File Inventory

New production files:
- backend/core/artifact_models.py, artifact_schema.py, artifact_store.py,
  artifact_service.py.
- backend/api/artifact_routes.py.
- frontend/artifact-state.js, frontend/artifact-approval.js.

Modified production files:
- backend/core/runs.py, backend/core/tool_registry.py.
- backend/api/run_routes.py, backend/api/main.py.
- frontend/activity.js, activity.css, index.html, sw.js (cache v50).

Tests and fixtures added:
- tests/test_artifact_models.py, test_artifact_store.py, test_artifact_dispatch.py,
  test_artifact_api.py, test_artifact_hardening.py, test_artifact_review.py,
  test_artifact_frontend.py, test_artifact_browser.py, artifact-state.test.cjs.
- scripts/smoke_artifact_foundation.py; docs/screenshots/f1-source-*.png.

Documentation: this report, STEP_F1_EXECUTION_LEDGER.md,
F1_RUNTIME_FEASIBILITY_REVIEW.md, progress/handoff/running/roadmap, approved
specification status and implementation-plan execution record.
No provider adapter rewrite was needed: history resolution stays in RunEngine,
before the unchanged provider transport. No new dependency or lockfile.

## Verification

Final full suite: **191 passed, 1 skipped, 5 warnings in 145.58s**; zero failures.
Command: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, Python 3.10.20 -m pytest -q.
Skip: Windows symlink creation unavailable (test_packaging.py:62). Five existing
warnings: FastAPI on_event/lifespan deprecations and third-party entry-point API.
Baseline: 151 passed, 1 skipped, 5 existing warnings in 66.08s.
Standalone Node projection suites: 15 passed, 0 failed (11 existing + 4 F1).
JS syntax and backend compileall passed. Full-suite tests include the real local
FastAPI/SQLite/browser source-review workflow with a synthetic loopback provider.
These are offline protocol fixtures, not live provider/model compatibility tests.
Separate smoke_workspace.py, smoke_activity.py and smoke_shell.py passed: original
typed read/approved write/reload, chat, streaming/reasoning controls, interruption,
mandatory approvals in Off mode, navigation, themes and responsive layout.
F1 browser fixture passed 1440/1024/768/390 dark/light; screenshots retained, dark
desktop and light mobile visually reviewed. Source contrast >=4.5 is asserted.
No detected JS errors or unexpected external browser requests. Node v24.18.0,
Windows NT 10.0.26300.0, Edge 156.0.4314.58. git diff --check passed with existing
CRLF notices; humanizer remains its original 1 insertion/1 deletion.
No automated regressions found within this scope. Real-provider request count: 0.

Isolated development server: http://127.0.0.1:8005/, PID23616, fresh state under
D:/Temp/private-agent-f1-preview-bffa0f58bf1949f8a60b4e1551d3cc5e. Health/session/
capabilities verified locally; artifacts enabled, preview_types=[], runtime false.
Plugin downloads disabled; existing 8004 process untouched. This server has no
seeded artifact/run and does not automatically call any model.

## Security Evidence

- Backend auth and Host/Origin rejection independent of frontend; no new CORS or
  cookie privileges. Model read scope bound to selected/created conversation IDs.
  Existing singleton workspace authentication is NOT per-user multi-tenancy.
- Closed schemas/types; UUID identities; Windows-safe flat names; traversal,
  encoded/separator/device/duplicate/export-manifest paths rejected. Parameterized
  SQLite; artifact source is not mapped to arbitrary host filesystem paths.
- File/count/UTF-8/argument/body/depth/storage caps; streamed body size checked
  before JSON parsing; compressed bodies rejected; shared DB quota fail-closed.
- Pending writes require exact approval/digest/action ownership. Concurrency,
  duplicate receipts, corruption, restart and injected transaction faults tested.
  Committed receipts survive recovery; rollback clears uncertain in-flight state
  and retains the approved action for explicit resume, never automatic execution.
- Known synthetic split credentials rejected before source persistence; current
  policy rechecked on retrieval and provider-history rehydration. Source-bearing
  native/JSON actions and rejected batches use references/safe errors in durable
  run/event data. Earlier messages survive reused provider call IDs.
- Source review tested as text, including script payloads, with no execution,
  conversation-HTML retention or unexpected browser requests. Source review light
  contrast regression received an automated threshold test and CSS correction.

F1 conservatively withholds provisional answer/reasoning deltas for artifact-
enabled runs because a native tool response can repeat source in prose. Lifecycle
events and final answers remain available; ordinary B/C runs keep streaming.
This is a documented tradeoff, not a claim of unchanged artifact token delivery.
No reasoning is invented or merged with tool arguments.

## Feasibility Conclusion

See F1_RUNTIME_FEASIBILITY_REVIEW.md for security, compatibility, interactivity,
performance, complexity, dependencies/maintenance and Windows comparison.
No blocker to inert F1 found. Conventional isolated-origin iframe offers stronger
browser compatibility and lower runtime maintenance. QuickJS remains provisional
because finite capabilities and resource termination fit the strict no-host/no-
network policy, but introduces substantial broker/compatibility cost. No probe,
package installation, runtime performance measurement or security escape test
occurred. No production runtime selection is justified by F1 alone.

## Limits And Untested Areas

No preview execution/isolation/network canaries/VM quotas/message bridge/timers/
DOM APIs/chart interactivity tested or implemented. No complete sandbox claim.
No real NVIDIA/Ollama request made; no performance/security certification.
Secret checks cover the configured policy, not arbitrary unknown/transformed
credentials or intentional leakage in every possible final answer. SQLite is not
encrypted; OS-account access to its database remains privileged. Fault injection
does not certify OS power-loss, hardware or hostile database modification safety.
Storage caps do not reserve all future unrelated shared-database growth.
Committed drafts retain a second source copy for history and count toward quota;
no automatic pruning/deletion. Run-create body cap also rejects extreme JSON-
escaped legacy goals above 96 KiB despite their character count fitting 20,000.
API source retrieval exists for trusted authenticated workspace owners, not guests.
Updates/iterative versions remain F4; no F5 composer or split-screen preview yet.

## Rollback And Next Gate

Disable PRIVATE_AGENT_ARTIFACTS_ENABLED and restart: new artifact operations/tools
unavailable, rows remain untouched; re-enable to retrieve exact versions. Failed
schema migration disables artifacts while preserving legacy runs. Tests use only
disposable data, never user database migration/deletion. Existing dirty files,
including plugins/skills/humanizer, are preserved.

Required next decisions: approve F1 checkpoint and explicitly authorize the F2
comparison probe. Then measure both strategies against identical interactive
fixtures and adversarial canaries on Windows; record dependency hashes/licenses,
assets/latency/resource limits and unsupported capabilities. STOP for the runtime
decision before integration. A failed finite DOM contract requires a separately
reviewed compatibility proposal, never weaker isolation or a silent iframe switch.
No F2-F5, cloud calls, commit, push, publication or user-data deletion performed.

# Private Agent 2.0 — M0 and first M1 safety slice

Final verified checkpoint: **310 Python passed,1 skipped,5 existing warnings (382.72s)** across the original 52 test modules; **76 Node passed,0 failed** (5427.3814ms). Final artifact/browser follow-up7 passed (173.66s). Final 194 scoped source hashes match. Concurrent new ad/persona/first-run tests excluded pending safety review; no full-current-tree certification. **M1 remains partial.**

2026-11-11. M0 bounded discovery is complete. M1 is **PARTIAL**, not complete; M2 and later milestones have not been started in this round. The master requirements are retained verbatim in PRIVATE_AGENT_2_0_REQUIREMENTS.md.

## Findings and changes

The inherited working tree had three changed and seven added source/test files compared with the previous 179-file snapshot. Its new sequential pipeline ran generated Python with full builtins, fabricated fallback outputs/verification, bypassed durable RunEngine execution and used caller-controlled paths. Its lifecycle/catalog assertions did not establish measured readiness. Existing Atelier, artifacts, MCP, scheduling, streaming and humanizer work was retained.

- `backend/core/runs.py`: terminal states cannot change to another state through the shared transactional state-event hook. Failed transitions roll back both snapshot and event writes. Terminal metadata updates remain supported. This is a first state-machine constraint, not a complete transition graph.
- `backend/core/sequential_orchestrator.py`: refuse the experimental workflow before model/lifecycle/filesystem effects. Replace host execution in verification with bounded AST parsing. Syntax/test detection reports static-only evidence, zero executed tests and no deterministic pass. Original inactive pipeline source is retained for later integration; its fallback branches are not endorsed or reachable through this entry point.
- `backend/api/orchestrator_routes.py`: unavailable execution returns 503/CODE_EXECUTION_UNAVAILABLE; other execution failures expose a generic error rather than exception text.
- `frontend/index.html`: disable both pipeline entry buttons with explanations; restore unavailable document/report controls and the Sources view contract; disable unsupported Brain switches with truthful explanations. Preserve the new Orchestrator view and styling.
- `tests/test_pa20_execution_safety.py`: terminal rollback/metadata, host-exec trap, static-only evidence, refusal before side effects and redacted API failure regressions.
- `tests/conftest.py`, `tests/test_model_orchestration.py`, `tests/test_vertical_slice.py`: confine the inherited orchestration tests to temporary storage, synthetic HTTP and forbidden inference. Replace fake completion/host-execution assertions with the actual unavailable/static-only contract. No tests silently skipped.
- `tests/repair-round1.test.cjs`: unavailable execution entries and unsupported switches must be disabled, explained and free of onclick handlers.

## Verification evidence

M0: 36 safe Python tests passed, five existing warnings (20.59s); Node 72 passed/one existing missing-handler failure. New unsafe tests were not run unguarded. Logs and baseline source hashes: `build/pa20-m0-*`.

M1 safety RED: five failed/one passed (`build/pa20-m1-red.log`). Initial GREEN with RunStore: 17 passed/five warnings (9.67s). Adapted orchestration/API coverage: 29 passed/five warnings (9.19s), `build/pa20-m1-targeted.log` and XML. One stale API expectation was first reproduced as 503-versus-200 before correction. UI RED retained in `build/pa20-m1-ui-red.log`; full Node GREEN: 74 passed, zero failed (4883.0647ms), `build/pa20-m1-node.log`.

Final integrated results and byte-for-byte source correspondence are recorded in PRIVATE_AGENT_2_0_VERIFICATION.json after execution. No pending run is represented as passed here.

The first RED traversal probe wrote three synthetic JSON outputs to a newly created temporary sibling directory because the fixture's parent boundary was too broad. The fixture was corrected to keep traversal inside its owned temporary root. Exact file names/content/date and absence of symlinks were checked; only the three known generated files and their empty directory were removed. Evidence was retained in `build/pa20-m1-traversal-probe.json`. No user data was deleted and no generated code ran in that probe.

Bounded read-only review found an enabled alternate pipeline button. It was disabled and covered by the UI regression. No other actionable issues were reported in the scoped guard/verifier/API/fixture review. Graph transport was unavailable; exact source and transactional call sites were read directly. No graph completeness claim.

## Limits and next action

No real model/provider/VRAM/skill workflow or clean-machine packaging was verified. Synthetic lifecycle responses are unit fixtures, not measured model isolation. Static hardware/catalog ratings and lifecycle timeout-to-success behavior remain known M10 gaps. Browser tests use headless Edge and disposable local services; headless visibility/focus behavior does not certify an actual human-operated desktop session. No manual preview verification is claimed.

No general OS/network sandbox exists; generated execution is unavailable here. Existing restricted artifact VM and exact MCP approvals remain separate boundaries. RunEngine is single-process. Terminal immutability does not complete nonterminal transition validation, approval expiry/revocation, central concurrency limits, typed effect receipts or power-loss/multi-process recovery. Natural-language goals are not perfectly verifiable. Browser profile labels do not isolate backend data.

**Exact next implementation action:** stay in M1. Read current RunStore/RunEngine transition call sites, write a deterministic illegal nonterminal-transition regression using temporary SQLite state, then introduce one shared transition contract compatible with restart/approval/pause/cancellation paths. Follow with approval deadlines/revocation and receipt/idempotency/concurrency gates before declaring M1 complete or starting durable delegation. Do not enable the experimental pipeline or host execution to satisfy a test.

## Integrated entry-document regression and concurrent work

The first integrated run finished with 300 passed,10 browser failures,1 skipped,5 warnings (265.11s). The inherited HTML had also dropped local security, workspace, artifact and Atelier asset includes/markup, reinstated CDN assets and automatic frontend-error chat requests. Restored local includes, durable workspace/composer/projection markup, same-origin bootstrap and console-only diagnostics; restored MCP loopback endpoint field in place of unsupported process-command inputs. New entry-document regression was RED then GREEN. Full Node now75 passed/0 failed (5483.654ms). Three UI-targeted Python/browser checks passed (74.70s). Remaining affected browser modules rerun separately; exact final results in verification JSON.

Concurrent edits appeared in orchestrator.py/providers.py and six new persona/refusal/licensing/ad source/test files. They are preserved and explicitly outside implementation attribution. Earlier full-run source correspondence no longer applies to those changed modules. No ad service, fingerprint transmission or refusal-recovery behavior was exercised or certified. Current snapshot193 includes the observed concurrent additions, not an endorsement of them. Do not execute their new tests without checking filesystem/network side effects and authorization first.

## Browser follow-up and reproducible commands

The first affected-module rerun was10 passed/5 failed (280.93s). Four preview failures were interrupted fetches during first service-worker activation: the inherited page reloaded automatically on controllerchange. The fifth involved artifact conversation initialization after missing tray-title markup. Added RED/GREEN controller callback test (one automatic reload before fix, zero after); activation/update messages now offer an explicit Refresh action. Restored artifactTrayTitle and truthful browser-profile copy. Full Node 76 passed, 0 failed (5427.3814ms). Existing provider/policy/streaming/RunStore/API/safety rerun68 passed,5 warnings (23.99s) after concurrent core edits. Final five browser cases and final integration gate have separate logs; only completed results count.

Python executable: `C:/Users/SKV/.conda/envs/py310/python.exe`. All pytest runs use `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `-p pytest_asyncio.plugin -o asyncio_default_fixture_loop_scope=function -q --tb=short`, with per-run JUnit output under build. This loads the required async plugin without unrelated auto-loaded plugins.

- Safety/compatibility29: tests/test_pa20_execution_safety.py tests/test_runs.py tests/test_model_orchestration.py tests/test_vertical_slice.py.
- Core 68: tests/test_provider_adapters.py tests/test_streaming_providers.py tests/test_router_policy.py tests/test_runs.py tests/test_api.py tests/test_pa20_execution_safety.py.
- Five-case repair gate: tests/test_artifact_chat.py::ArtifactChatTests::test_composer_conversation_artifact_browser tests/test_artifact_visual_browser.py tests/test_preview_runtime.py.
- Node: `node --test tests/*.test.cjs scripts/preview_probe/*.test.mjs`.
- Source correspondence: `python scripts/check_source_snapshot.py build/pa20-m1-final-source.json` (snapshot scopes backend/frontend/tests/scripts plus named build/config files; not all user data or every root-level concurrent package).

The final broad gate is limited to the original test modules recorded in build/pa20-m1-collected.log. Concurrent test_ads.py, test_persona_refusal_licensing.py and test_firstrun.py are not silently included; their new features/import effects need separate review. This scope restriction is disclosed, not a full-current-tree certification.

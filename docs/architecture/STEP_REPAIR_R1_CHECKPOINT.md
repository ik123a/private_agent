# Post-audit repair round1 — verified checkpoint

2026-11-06. Full Python/browser: **276 passed, 1 skipped, 5 warnings in 285.82s**. Full Node: **73 passed, 0 failed**. Final source snapshot: **177 files**, unchanged since final full-run start.

Current registry: **138 capabilities**. Implementation: 97 IMPLEMENTED, 26 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 70 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 53 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. Counts are computed from JSON, not passing-test totals. No live model/provider or individual skill workflow certification.

## Repairs and RED/GREEN evidence

- P0 terminal: concurrent approval was dispatched twice; cancellation reopened approval and timeout claimed approved. Three deterministic regressions failed, then passed after synchronized claiming. The API no longer continues a model after uncertain outcomes, and the UI does not offer blind retry. IDs are process-local, not durable terminal execution records.
- P0 completion: five initial false/missing/changed-output regressions failed, then passed. Caller-defined file_created/path/optionalsha256 and artifact_created checks persist before dispatch; a narrow English goal grammar infers common file/artifact outputs. Current bytes must match same-run write receipts. Unsupported effect claims block; ordinary answers record response_only and completion_verified=false. The UI preserves and displays this distinction. Reviewer found equivalent-path matching failure (./, nested forward-slash and absolute workspace paths); regression RED, canonical protected Path matching GREEN, reviewed again. This does not verify arbitrary natural-language goals or semantic correctness.
- P1 Cosmos: synthetic success returned no file; three failure/persistence regressions reproduced. Strict decode, exclusive write/fsync, byte verification and nonempty output now precede gallery success, with digest/size/actual-method metadata. Invalid successful payloads do not silently invoke image fallback. No live Cosmos or playback certification.
- P1 UI: all12 audited controls now have genuine handlers (spawn, duplicate draft, new research, Markdown export, full report) or explicit disabled explanations (two tab controls, PDF, share, three structured sections). Research DOM IDs were aligned; selected model is sent; errors stop polling. Browser verified real document Save, actual local subagent API/router with synthetic provider, controlled research status/export and unavailable states. Missing backend features remain unavailable, not counted as implemented.
- P1 profiles: named browser records reconstruct options and preserve selection across reload and actual backend restart. Labels clearly share backend data/settings/credentials; no isolation claim.
- P2 truthfulness: Brain runtime-health action reports unavailable, inert controls explicitly disabled, and diagnostic requests return HTTP400/not stored without inference. No fake health or logging success.
- P2 templates: double escapes replaced with real line breaks; Node/browser regressions pass.

## Exact changed source/test files

- `backend/api/main.py`
- `backend/api/run_routes.py`
- `backend/core/command_manager.py`
- `backend/core/goal_acceptance.py`
- `backend/core/media.py`
- `backend/core/runs.py`
- `frontend/activity-state.js`
- `frontend/activity.js`
- `frontend/app.js`
- `frontend/index.html`
- `scripts/smoke_repair_round1.py`
- `tests/repair-round1.test.cjs`
- `tests/test_repair_api.py`
- `tests/test_repair_frontend.py`
- `tests/test_repair_round1.py`

## Tests and attribution

- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 C:/Users/SKV/.conda/envs/py310/python.exe -u -m pytest -q --tb=short --junitxml=build/repair-r1.xml --durations=8`
- `node --test tests/*.test.cjs scripts/preview_probe/*.test.mjs`
- `C:/Users/SKV/.conda/envs/py310/python.exe -m pytest tests/test_repair_round1.py tests/test_repair_api.py tests/test_repair_frontend.py::RepairFrontendTests::test_node_repair_contracts -q --tb=short`
- `C:/Users/SKV/.conda/envs/py310/python.exe scripts/check_source_snapshot.py build/repair-r1-source-snapshot.json`

Full integrated Python suite includes existing artifact VM/preview, MCP, routing, streaming, durable execution and scheduler browser regressions plus new repair tests. Logs/testcase IDs, hashes, source snapshot and controlled browser observations are in REPAIR_R1_EVIDENCE.json. The pre-fix interrupted full run is retained but not counted as passing. No production/source changes after final run started. Warning categories remain existing FastAPI lifespan deprecations plus environment warning documented in the full log; no warning count is hidden.

## Remaining limits and next priority

- At-most-once local command dispatch per in-memory ID, no durable terminal audit/OS containment
- Output contracts are bounded file/artifact acceptance, not arbitrary semantic goal verification
- Cosmos bytes/persistence verified with synthetic response; actual codec/playback/live readiness unknown
- Seven unsupported UI controls disabled; multi-tabs/PDF/share/structured sections remain unavailable
- Profiles are browser labels sharing backend state
- Research browser path uses controlled responses, no citation verification
- No cloud inference/provider readiness or individual skill workflow verification
- Existing MCP/artifact/scheduler security limits remain; native headless visibility limitation remains

Next recommended round: traceable research evidence/claim checking, then durable provider-correct subagents. The user's latest vision is a much stronger harness inspired by Claude Code, OpenCode, OpenClaw, Hermes, Codex, Antigravity and related systems; record that as future product direction, assess actual implementations before proposing features, and retain exact permissions and bounded verification. This round stops here as requested; no cloud calls, commits, pushes, publishing or user-data changes. Existing humanizer numstat remains1/1.

## Documentation updated

- `docs/architecture/STEP_REPAIR_R1_CHECKPOINT.md`
- `docs/architecture/REPAIR_R1_EVIDENCE.json`
- `docs/architecture/COMPLETE_CAPABILITY_MATRIX.json`
- `docs/architecture/COMPLETE_CAPABILITY_MATRIX.md`
- `docs/architecture/CAPABILITY_VERIFICATION_EVIDENCE.json`
- `docs/architecture/CAPABILITY_AUDIT_GAPS.md`
- `docs/architecture/UI_FUNCTIONALITY_AUDIT.md`
- `docs/architecture/CAPABILITY_MATRIX.md`
- `docs/architecture/REMAINING_DEVELOPMENT_LEDGER.md`
- `docs/PRIVATE_AGENT_ACTUAL_CAPABILITIES.md`
- `docs/SESSION_HANDOFF.md`
- `docs/IMPLEMENTATION_PROGRESS.md`

# Private Agent 2.0 architecture

2026-11-11. Milestone0 discovery complete with bounded offline evidence and known unsafe optional paths. This extends the current FastAPI/vanillaJS application; no replacement framework or competing engine.

## Current architecture and extension points

- Authenticated main application backend/api/main.py registers RunEngine, artifact, MCP, research, document, scheduling, gateway and newly added orchestration routes. LocalSecurityMiddleware checks session/token/Host/Origin; recognized credentials use Windows DPAPI. This is not multi-user/profile or OS containment.
- backend/core/runs.py RunStore/RunEngine and run_routes.py own durable tasks/events/attempts/approvals in runs.sqlite3. Typed tools and provider adapters constrain model actions; provider_policy/capabilities/stream redaction remain trusted boundaries. Extend these components for Milestones1/2/3/4, rather than dispatching outside them.
- Scheduler uses the same store/engine with stable occurrence identities and non-overlap. ArtifactService/Store share SQLite, preserve immutable versions and enforce separate source-disclosure scopes. QuickJS/WASM preview is restricted and separately opted in; it is not a full development-server sandbox.
- Research owns separate JSON records with bounded fixed-destination snippet provenance and mechanical references. Legacy chat/XML, single-model subagents and background research are not unified durable child execution. Chroma retrieval/embedding readiness remains unverified.
- Conversations/documents/notes/tasks/settings/report JSON, SQLite runs/artifacts/schedules, protected credential store, browser localStorage labels/themes and Chroma have separate ownership/migration contracts. Do not silently move or re-key user data. No migration is performed in M0/M1 safety slice.
- New pre-existing model_registry/lifecycle_manager/task_router/sequential_orchestrator and orchestrator_routes create a second non-durable workflow path. The current pipeline fabricates outputs on provider failure and uses full-builtin exec on generated code; lifecycle methods can claim READY/released memory despite failed requests/timeouts. Their static hardware/model scores are estimates, not measured health.
- Frontend app.js/index.html includes new Orchestrator view; older HTML controls were unintentionally re-enabled and researchSourcesTab ID lost. Preserve new styling/content while restoring truthful unavailable controls and current Sources integration.

## Target execution contract

UI -> authenticated FastAPI -> existing RunEngine/RunStore -> typed dispatcher/provider -> bounded execution boundary -> durable receipts/evidence. Untrusted model output, web text, skills and MCP results never create authorization. Parent/child work must inherit narrower permission/provider/budget ceilings. Real sandbox execution is a separate future backend; no exec/eval escape route or language-level-sandbox claim.

## Compatibility and risks

Preserve stored run identifiers/events, artifact references/versions, scheduler identities, current APIs and layout. Non-durable new pipelines must be made safely unavailable until they can reuse trusted execution; do not delete their source or old artifacts. Introduce no destructive migrations. Runtime settings were not read from credential vault; process flags unset and default local-only/off are source defaults, not proof of every actual deployment configuration. All real provider/VRAM/clean-machine readiness remains unverified.

## M1 safety slice disposition (2026-11-11)

The hazard descriptions above record the discovered baseline. Generated host verification is now static-only, the experimental pipeline is unavailable before side effects, and terminal state resurrection is rejected transactionally. Unavailable controls/Sources integration were restored. Scoped Python29 and Node74 pass; full integrated verification is recorded separately in PRIVATE_AGENT_2_0_VERIFICATION.json. M1 remains partial; no live model, VRAM, OS sandbox or manual preview claim. See STEP_PA20_M1_SAFETY_CHECKPOINT.md for exact changes and next action.

Final M1 safety checkpoint: original 52-module Python 310 passed/1 skipped/5 warnings (382.72s); Node 76 passed; final 194 scoped hashes match. Concurrent new ad/persona/first-run tests excluded pending safety review. M1 full gate remains incomplete; next illegal nonterminal-transition RED test precedes one shared transition contract. Full evidence and limitations in PRIVATE_AGENT_2_0_VERIFICATION.json.

## Lifecycle follow-up checkpoint — 2026-11-11

The shared nonterminal/terminal transition contract is now implemented and verified: targeted52 pass; integrated315 pass/1 skip/5 warnings (492.09s);195 scoped source hashes match. Node76 evidence reused by unchanged58 frontend/Node hashes. Earlier missing-transition statements describe the baseline. M1 remains partial for approval expiry, typed receipts/structured failures and concurrency gates. User separately authorized bounded external development-worker probes; all current inference attempts failed/timed out, not a working integration or measured savings. Product local-only unchanged. See STEP_PA20_M1_LIFECYCLE_CHECKPOINT.md and DEVELOPMENT_WORKER_ROUTING.md for exact current scope, evidence, constraints and next action.

## Approval/admission disposition — 2026-11-11

Approval expiry and per-engine admission limits are now implemented/verified. Earlier pending statements are historical. Integrated326 passed/1 skipped/5 warnings, followed by final147 affected passes after3-file guard/native fixes;198 scoped source hashes, Node76 reused by58 unchanged hashes. M1 remains partial for typed receipts/structured failures and final acceptance audit. Detailed limits and next action: STEP_PA20_M1_APPROVAL_ADMISSION_CHECKPOINT.md.

## M1 final acceptance — 2026-11-11

M1 PASSED for the documented single-process contract:368 Python passed/1 skipped/5 warnings (302.54s),201 scoped hashes match; Node76 reused by58 unchanged hashes. See STEP_PA20_M1_CHECKPOINT.md and M1_ACCEPTANCE_AUDIT.md. Earlier M1-partial statements are historical. Plan gate count M0+M1=2/20 (10%); M2 next, later milestones not signed off. No live/OS/whole-tree certification.

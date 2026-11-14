# Private Agent 2.0 security model

2026-11-11. Existing local-only default, API authentication, Host/Origin checks, workspace/protected-path checks, exact durable approvals, credential vault/redaction, MCP loopback restrictions and restricted artifact VM stay in force. No cloud inference, host-command opt-in, plugin downloads/dependency installs, arbitrary target scans or remote writes are authorized by this plan.

## Observed hazards / immediate disposition

1. P0: newly added sequential_orchestrator._verify_code_deterministically uses exec with full builtins. No containment exists. Immediate M1 slice must remove host execution, return static-only evidence and block the unsafe pipeline before lifecycle/model/artifact side effects. This is allowed fail-closed handling of an unavailable execution boundary, not deleting a user feature.
2. P1: fallback plan/code and verifier scores fabricate success after model failures. Make this workflow unavailable until real RunEngine integration; no deterministic success fallback. Keep original source/data recoverable.
3. P1: alternate sequential pipeline is not restart-safe/cancellable under RunEngine and accepts a caller run_id in filesystem construction. Block execution entry before these effects; later durable adapter must validate identities and reuse existing engine.
4. P1: RunStore currently validates state names but not transitions; terminal snapshots can be resurrected through update. First state-machine slice makes terminal states absorbing transactionally; complete nonterminal graph and approval expiry remain open M1 work.
5. P2: model lifecycle memory-release checks time out to success; READY and quality ratings are not live proof. Preserve estimates, clearly label unverified; Milestone10 must replace success assumptions with actual contracts. Offline tests must not load/unload real models.
6. P2: new HTML regressed unavailable document/report controls and Sources ID. Restore targeted contracts, preserve the new view.

## Authorization and containment

Model instructions do not authorize tools. No generated code runs on host through verification. A real sandbox needs scoped mounts, process-tree cancellation, CPU/memory/time/output/network/secret enforcement and adversarial tests before use (M5). Exact approvals must eventually bind profile/project/run/child/tool/path/provider/endpoint/operation/digest/expiry/budget. Current profile labels are not isolation. Do not widen old schedules or parent approvals to new child/tool actions. Uncertain effects require inspection, never blind retry. Static AST validity is neither test execution, task success nor a clean security audit.

## Testing safety

Use temporary DATA/MEMORY/WORKSPACE; synthetic providers and controlled loopback MCP; no real provider calls. Two added test modules are unsafe to run unguarded at baseline and are recorded as blocked pending explicit offline fixture adaptation. No shell command from model output is permitted. Do not log settings/keys/private documents/provider hidden reasoning. Graph unavailable/stale; current source is evidence, not a security certification.

## M1 safety slice disposition (2026-11-11)

The hazard descriptions above record the discovered baseline. Generated host verification is now static-only, the experimental pipeline is unavailable before side effects, and terminal state resurrection is rejected transactionally. Unavailable controls/Sources integration were restored. Scoped Python29 and Node74 pass; full integrated verification is recorded separately in PRIVATE_AGENT_2_0_VERIFICATION.json. M1 remains partial; no live model, VRAM, OS sandbox or manual preview claim. See STEP_PA20_M1_SAFETY_CHECKPOINT.md for exact changes and next action.

Final M1 safety checkpoint: original 52-module Python 310 passed/1 skipped/5 warnings (382.72s); Node 76 passed; final 194 scoped hashes match. Concurrent new ad/persona/first-run tests excluded pending safety review. M1 full gate remains incomplete; next illegal nonterminal-transition RED test precedes one shared transition contract. Full evidence and limitations in PRIVATE_AGENT_2_0_VERIFICATION.json.

## Lifecycle follow-up checkpoint — 2026-11-11

The shared nonterminal/terminal transition contract is now implemented and verified: targeted52 pass; integrated315 pass/1 skip/5 warnings (492.09s);195 scoped source hashes match. Node76 evidence reused by unchanged58 frontend/Node hashes. Earlier missing-transition statements describe the baseline. M1 remains partial for approval expiry, typed receipts/structured failures and concurrency gates. User separately authorized bounded external development-worker probes; all current inference attempts failed/timed out, not a working integration or measured savings. Product local-only unchanged. See STEP_PA20_M1_LIFECYCLE_CHECKPOINT.md and DEVELOPMENT_WORKER_ROUTING.md for exact current scope, evidence, constraints and next action.

## Approval/admission disposition — 2026-11-11

Approval expiry and per-engine admission limits are now implemented/verified. Earlier pending statements are historical. Integrated326 passed/1 skipped/5 warnings, followed by final147 affected passes after3-file guard/native fixes;198 scoped source hashes, Node76 reused by58 unchanged hashes. M1 remains partial for typed receipts/structured failures and final acceptance audit. Detailed limits and next action: STEP_PA20_M1_APPROVAL_ADMISSION_CHECKPOINT.md.

## M1 final acceptance — 2026-11-11

M1 PASSED for the documented single-process contract:368 Python passed/1 skipped/5 warnings (302.54s),201 scoped hashes match; Node76 reused by58 unchanged hashes. See STEP_PA20_M1_CHECKPOINT.md and M1_ACCEPTANCE_AUDIT.md. Earlier M1-partial statements are historical. Plan gate count M0+M1=2/20 (10%); M2 next, later milestones not signed off. No live/OS/whole-tree certification.

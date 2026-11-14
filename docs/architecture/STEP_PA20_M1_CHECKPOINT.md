# M1 unified durable engine checkpoint

2026-11-11. **M1 acceptance PASSED for the documented single-process/event-loop contract.** M0 and M1 are complete within their stated scope; M2–M19 are not complete. This is not a whole-application, live-model or OS-security certification.

Final integrated gate: **368 passed,1 skipped,5 existing warnings in302.54s**, build/pa20-m1-complete.log/XML. Frozen201 scoped source hashes match after completion. Node76-pass evidence reused after all58 frontend/Node evidence-source hashes matched. The skip is Windows packaging symlink availability. Original reviewed52 test modules plus five M1 modules; concurrent ad/persona/first-run test modules remain excluded and unverified by this checkpoint.

## Final receipt/failure slice

- backend/core/tool_receipts.py: strict typed receipt/failure models, finite canonical JSON verification/digests, consistent outcomes and uncertainty/retry flags. A protocol receipt does not certify semantic truth.
- backend/core/runs.py: persist typed receipt start with in-flight dispatch and finish with step/observation/checkpoint in one SQLite transaction. Bind run/action/tool/argument digest and attempt UUID/count. Block completed/dispatched/uncertain identity replay. Explicit confirmed artifact rollback retry receives a new attempt identity. Preserve domain artifact receipts and reconciliation. Strictly reject truthy verification strings/numbers. Record bounded failure categories/codes without raw exception messages.
- tests/test_tool_receipts.py: real temporary engine/workspace with scripted models, bad output, uncertain effects, cancellation, checkpoint-failure rollback, identity replay/binding, corruption isolation, explicit artifact retry and provider-failure redaction.
- tests/test_tool_receipt_models.py:26 pure validation cases, including malformed timestamps, JSON/digest behavior and outcome invariants. Worker owned this pure module/tests; coordinator owned integration. Separate scoped review found no actionable issue.

RED evidence: initial receipt integration5 failed (2.12s); failure categories3 failed/6 passed (2.84s); cross-run binding1 failed/10 passed (3.19s). Targeted integration147 passed (31.42s); final pure/engine-focused39 passed (3.30s). Full acceptance follows the final frozen source above. Prior expiry/admission RED/GREEN and scope-corrected composite evidence remain in STEP_PA20_M1_APPROVAL_ADMISSION_CHECKPOINT.md.

## Acceptance and boundaries

All eight master acceptance conditions map to named regressions in M1_ACCEPTANCE_AUDIT.md: restart survival, cancelled-run non-resurrection, no double approval consumption, no uncertain-write replay, distinct concurrent identities, truthful final verification, invalid-transition rejection and existing-engine compatibility.

Durability uses existing RunStore snapshots/events; no competing execution loop or destructive migration. Tool receipts are digest-only metadata; existing observations/draft stores retain their existing permission/redaction rules. Legacy unknown in-flight records remain blocked rather than fabricated into proof. A receipt means observed execution/verification at that time, not permanent immutability of workspace files. Final output checks still verify supported current files/artifacts.

Single-process deployment remains mandatory; no distributed worker lease or provider-specific quota guarantee. Host clock/database are trusted. Existing call/time/stream budgets are not accurate token/cost accounting. No arbitrary natural-language truth oracle, host sandbox, live-model quality proof, user-profile isolation or manual preview claim. Browser checks are automated headless tests with existing visibility limitations. Product local-only remains default; no external inference, installs, commits/pushes/publishing or user-data changes in this round. humanizer remains inherited1/1. Graph unavailable; direct-source evidence used with limitations disclosed.

## Next: M2

Inspect the legacy SubagentManager/API/frontend contracts and begin the smallest durable delegation slice through the same RunStore/RunEngine. Persist parent/child identities, explicit provider and narrower worker permissions/budgets; preserve legacy JSON history and existing UI. Start with bounded text/report workers and synthetic providers. Do not grant tool/host authority, create another model loop, silently reroute providers or imply executable coding workers exist before search/edit/sandbox prerequisites. M2 must pass its own dependency/cancellation/restart/result/permission gates before M3.

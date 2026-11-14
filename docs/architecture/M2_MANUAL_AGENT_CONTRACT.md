# M2 manual-agent ownership and contract

2026-11-11. User requested copyable tasks for Antigravity/Gemini high, OpenCode/GLM Flash and DeepSeek Flash. These are manual external assignments; do not claim they ran or passed. Existing 2.0 constraints remain in force. M0/M1 gates passed; M2 is in progress.

## Reserved ownership

- Coordinator: backend/core/runs.py, backend/api/run_routes.py and durable-child implementation. Do not edit the manual agents' assigned files while they work.
- Gemini high: backend/core/subagents.py history projection/persistence only; tests/test_subagent_history.py; docs/architecture/reviews/GEMINI_SUBAGENT_HISTORY.md. Do not change spawn/execute/send_message/provider logic or central runtime/API files.
- GLM Flash: tests/test_durable_children.py; docs/architecture/reviews/GLM_DURABLE_CHILDREN.md. Tests only; no product code or stubs.
- DeepSeek Flash: frontend/app.js only loadSubagentsList; tests/subagent-history-ui.test.cjs; docs/architecture/reviews/DEEPSEEK_SUBAGENT_UI.md. No other frontend functions/styles or backend files.

All workers preserve the dirty tree and humanizer; no commits/push/publish/installs, real provider calls, user-data changes, secret/config/vault inspection, architecture replacement or permission changes. Synthetic providers and temporary state only. Use targeted tests and record actual RED/GREEN; do not repeat full suites. Agents are not alone and must not revert others. Graph tools first per AGENTS.md; if unavailable, disclose and use bounded exact-source fallback.

## Frozen first-slice API contract for the test worker

Coordinator will implement:

`RunStore.create_child(parent_id, *, key, role, goal, max_model_calls=2, max_seconds=60, owned_paths=None, required_fields=None) -> (child_snapshot, created_bool)`

- Root must exist, be PAUSED, have no uncertain in_flight action and not itself be a child. No nested delegation in this first slice.
- Stable UUID from parent/key. Identical retry returns the same child and False with no new reservation; changed spec for the same key raises ValueError. Key/role/goal and budgets are bounded; bool is not an integer budget.
- Child.parent_id points to root; root.child_ids includes it once. Child.worker holds key, role, allowed_tools=[], owned_paths and required_fields. All these persist in the same transaction as creation/reservation.
- Child.model and routing_policy equal the parent's. fallback_models=[]; allow_cross_provider_fallback=False; allow_workspace_content=False; no artifact/host/tool authority.
- Reserve model-call cap by reducing parent.max_model_calls, keeping model_call_budget_ceiling and delegated_model_calls_reserved. Leave at least one unused parent call. Insufficient allocation fails without partial writes. Child time cap cannot exceed the parent's unused execution-time budget. No refund in this first conservative slice.
- Owned paths are declarative proposal ownership, not access grants. Overlapping sibling ownership conflicts. No actual file edits by children.
- Children run through the same RunEngine, with no advertised tools. A child tool proposal blocks before dispatch, with no filesystem effect. Existing final-JSON protocol applies; scripted model `{"final":"report"}` works. required_fields means the final report must be a JSON object containing those keys; missing fields block completion. Structural validity is not semantic truth.
- Parent cancellation via the same engine cancels/reconciles owned children. Restart restores relationships and pauses interrupted work without model calls. Parent cannot resume ahead of unresolved children in this first slice. Full DAG/automatic aggregation/legacy UI routing remains later M2 work, not a claim of this slice.

Tests should cover only this contract and avoid exact incidental error text. Before the coordinator lands the helper, AttributeError/RED is expected; do not create fake implementations to make tests pass. Record the pending dependency.

## Legacy history/UI shared presentation contract

Cold saved records absent from active in-memory agents are history_only=True. Their old running state projects as paused; no inference is resumed. Keep original_status for diagnostics. Preserve saved fields/data on disk. Unknown statuses project safely, not as arbitrary HTML or active execution. Active current running entries remain history_only=False. Rendering must treat all role/status/prompt/log values as untrusted and handle malformed fields without losing valid entries. Do not add buttons for unavailable historical resume/follow-up behavior.

The coordinator will read the three reports from the shared tree; workers must not modify SESSION_HANDOFF.md, IMPLEMENTATION_PROGRESS.md or shared ledgers.

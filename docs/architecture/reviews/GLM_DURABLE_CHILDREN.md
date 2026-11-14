## Latest runtime dependency verification — 2026-11-11

The coordinator independently verified the external runtime checkpoint. The earlier missing-create_child RED results below remain historical; the dependency now exists and the unchanged frozen tests pass.

Exact command, from D:/Projects/private_agent with PYTHONDONTWRITEBYTECODE=1:

`C:/Users/SKV/.conda/envs/py310/python.exe -m pytest tests/test_durable_children_boundaries.py tests/test_durable_children.py tests/test_runs.py tests/test_run_capacity.py tests/test_approval_expiry.py tests/test_run_lifecycle.py -q -p no:cacheprovider`

**54 passed in 9.10s**, exit 0. Runtime and both child test modules remained unchanged during the run. Runtime SHA256: `3313ac4fff50c0e4d4485e9ecd02e68a0623e044a1d2f64aae029af0cc56c4b0`. Frozen child tests SHA256: `475d61570ba5232270dedbb322e82a6d933db4c9f4731fee655cd89fd549e521` (matches the corrected tests-only checkpoint).

The boundary suite exercises used-call budget rejection, restart idempotency, cancel-before-start, broken-link rejection, native/batch tool blocking, and unsupported-effect rejection. Its cancellation case is sequential (cancel then attempt start); it does not independently establish a deterministic concurrent cancellation/admission race. Do not promote that stronger claim from the test name or worker report.

This verifies the bounded runtime slice, not full M2. Authenticated child-creation API, legacy production-control integration and final integrated acceptance remain. Separate exact-byte backup hardening is awaiting its own verified checkpoint. No full regressions repeated, no live providers, migrations, product edits, commits or publishing in this verification turn. This report is the only file edited in the turn.

---

## Latest assigned-file review and corrected RED checkpoint — 2026-11-11

This section supersedes the earlier 14-test fixture/coverage descriptions below; the earlier worker report is retained as historical evidence. OpenCode reported its scoped checkpoint complete before these corrections. Only this report and tests/test_durable_children.py were edited. No product changes, fake create_child, skipped assertions or implementation stubs.

### Corrections to latent test defects

- The frozen default child cap is 2. The general store fixture now has 6 parent calls so its independent-sibling checks have a valid budget; the reservation edge test explicitly uses a 3-call parent. The report-completion test explicitly allocates 1 child call to match its asserted 1-call reservation.
- The conflicting-spec case changes max_model_calls to 3 instead of repeating the default 2, which is an identical retry and must not conflict.
- Routing inheritance uses the existing balanced policy rather than an invented test-routing policy. A deterministic RedactionPolicy and disabled artifact/conversation fixtures avoid loading user settings.
- The nesting rejection fixture pauses the child and gives the attempted nested reservation enough budget/time, so a correct nesting guard is tested rather than incidental state/budget rejection.
- The forbidden-tool model is genuinely async. It requests native-turn tooling so the test asserts no advertised tools, requires BLOCKED rather than merely not COMPLETED, checks cleared pending/in-flight action, and spies on dispatch with an AsyncMock that prevents actual file effects if the implementation is wrong. The old synchronous callback could fail before proposing a tool; the former broad state check could accept WAITING_FOR_APPROVAL/FAILED and give false confidence.
- The required-fields success payload is a JSON-object report encoded in the final string, not a summary key outside the existing final-JSON protocol. The incomplete result must be BLOCKED. Report-only completion is explicitly response_only with completion_verified=False, not verified semantic truth.
- Running-child cancellation waits for an explicit model-start event and asserts task cancellation/collection, avoiding a state-poll race before the synthetic request starts.

### Additional cases

18 tests total (10 store, 8 engine). Four added tests cover elapsed parent time (85 of 120 seconds leaves 35), concurrent identical requests with exactly one reservation, clean restart pausing a child without model execution, and parent cancellation of an unstarted child without model calls. The earlier uncertain in-flight restart case remains. UUID syntax is now asserted alongside stable identity. Temporary SQLite/workspaces and synthetic model callables only.

### Exact targeted verification

Workspace: D:/Projects/private_agent. PYTHONDONTWRITEBYTECODE=1.

`C:/Users/SKV/.conda/envs/py310/python.exe -m pytest tests/test_durable_children.py -q --tb=line --no-summary -p no:cacheprovider`

Result: **18 failed, 0 passed in 2.07s**, exit 1. Test SHA256 stayed unchanged during the run.

A second targeted failure-classification run used `pytest.main(['tests/test_durable_children.py','-q','--tb=no','-rN','-p','no:cacheprovider'], plugins=[FailureClassifier()])`; its pytest_runtest_logreport hook checked every failing call report for the missing-method AttributeError. Result: **18 failed in 2.23s**; failed_cases=18, all_missing_create_child=True, other_failure_tests=[].

Test source SHA256: `475d61570ba5232270dedbb322e82a6d933db4c9f4731fee655cd89fd549e521`.

### Evidence limits and exact next action

This is genuine contract-anticipated RED, not a passing or implementation-complete checkpoint. All cases currently stop at RunStore.create_child missing; assertions beyond that dependency have not executed against a real child implementation. Concurrency, cancellation, permission scoping and result acceptance therefore remain unverified. The remaining contract-bound ambiguities in the historical report remain; no length limits, initial child state or unspecified error wording were invented.

Coordinator next implements the frozen helper and existing-engine integration in its reserved files, then reruns this module and resolves actual behavioral failures without weakening the contract. Parent/child atomicity must include durable associations and reservations, not a second execution loop. No full suite, provider/network calls, installs, commits, publishing, migrations, user-data or permission changes in this tests-only round. Preserve the existing humanizer state and all worker edits.

Graph list_projects and check_index_coverage were attempted and returned Transport closed; no claim of current graph index/generation or graph completeness. Bounded exact-source fallback used runs.py, test_runs.py, test_run_capacity.py, stream_redaction.py, tool_registry.py and goal_acceptance.py. Gemini's new preservation-repair attachment was received but not independently recertified as part of this two-file assignment.

---

# GLM durable-children test worker report — M2 first slice

2026-11-11. GLM Flash test worker for the frozen `RunStore.create_child` contract
(docs/architecture/M2_MANUAL_AGENT_CONTRACT.md, design:
M2_DURABLE_DELEGATION_SLICE.md). Tests only; no product code touched, no stubs,
no fake GREEN. Workspace: D:\Projects\private_agent (junction to the C: alias
verified before work started).

## Ownership and files

- `tests/test_durable_children.py` — new file, created this round.
- `docs/architecture/reviews/GLM_DURABLE_CHILDREN.md` — this report.
- Nothing else was created or modified; the dirty tree and humanizer plugin are
  untouched.

## Dependency status (pending coordinator work)

- `RunStore.create_child` is **absent** from `backend/core/runs.py`
  (verified by exact-source search: no `create_child`, no `child_ids`,
  `worker`, `model_call_budget_ceiling` or `delegated_model_calls_reserved`
  fields anywhere in that module). Expected RED.
- `backend/api/run_routes.py` has no child-creation route either (not required
  by this test slice; coordinator owns it).

## Exact commands and results

```
python -m pytest tests/test_durable_children.py -v --tb=line
```

Result: **14 failed, 0 passed (2.27s)**. Every failure is the single pending
dependency:

```
tests/test_durable_children.py:33: AttributeError:
    'RunStore' object has no attribute 'create_child'
```

All 14 tests fail at that one call site (module helper `delegate()`), which is
the genuine RED the contract anticipates ("Before the coordinator lands the
helper, AttributeError/RED is expected"). No assertion was skipped, caught, or
weakened to fake GREEN; assertions on the missing implementation's behavior are
fully written and will exercise it once the helper exists.

Only this targeted module was run; no full suite was repeated.

## Contract coverage map (14 tests, both classes use temp SQLite + synthetic models)

Store-level (`DurableChildStoreTests`):

1. Identical retry idempotency — same child id, `created=False`, no new
   reservation (`test_identical_retry_returns_same_child_without_new_reservation`).
2. Identity scoped to parent; durable UUID across store reopen
   (`test_child_identity_scoped_to_parent_and_durable_across_restart`).
3. Conflicting spec for same key (goal/role/both budgets/owned_paths/
   required_fields) raises `ValueError` with zero partial writes — parent and
   child snapshots byte-equal before/after
   (`test_conflicting_specification_for_same_key_rejected_without_partial_writes`).
4. Atomic reservation: parent `max_model_calls` reduced, ceiling and reserved
   metadata kept, exactly-one unused parent call retained; over-reservation
   rejected without writes
   (`test_reservation_is_atomic_and_keeps_one_unused_parent_call`).
5. Invalid budgets rejected including booleans (`True`/`False` are not integer
   budgets), zero/negative/non-int/huge rejected; child time cap may equal but
   not exceed the parent's unused seconds
   (`test_invalid_budgets_rejected_including_booleans`).
6. Exact model/routing inheritance; child `fallback_models=[]`,
   `allow_cross_provider_fallback=False`, `allow_workspace_content=False`, no
   artifact authority, `worker.allowed_tools=[]` with key/role/owned_paths/
   required_fields echoed
   (`test_exact_model_and_routing_inheritance_with_no_fallback`).
7. Overlapping sibling owned_paths conflict without partial writes;
   non-overlapping accepted; ownership is declarative, not tool/workspace access
   (`test_overlapping_owned_paths_conflict_and_ownership_is_not_access`).
8. Delegation only from a PAUSED root with no uncertain in-flight action, not
   from QUEUED/RUNNING, missing parent rejected, child-as-parent (nesting)
   rejected, and no partial writes leave stray runs
   (`test_delegation_requires_paused_root_without_uncertain_work`).

Engine-level (`DurableChildEngineTests`, IsolatedAsyncioTestCase):

9. Child runs to COMPLETED through the existing `RunEngine` with the final-JSON
   protocol, zero tool calls, and parent reservation unchanged (no refund)
   (`test_child_completes_report_through_existing_engine`).
10. Child tool proposal (`write_file`) blocked before dispatch: file never
    created, `tool_calls==0`, run not COMPLETED, no SUCCEEDED receipt
    (`test_child_tool_proposal_blocked_without_filesystem_effect`).
11. `required_fields` blocks an incomplete final report (not COMPLETED), then
    accepts a complete one on explicit resume; two model calls total
    (`test_required_fields_block_incomplete_report_then_accept_complete`).
12. Parent cancellation via `engine.stop(parent,'CANCELLED')` reconciles the
    running child to CANCELLED without extra model calls
    (`test_parent_cancellation_reconciles_running_child`).
13. Parent cannot resume while a child is unresolved (`ValueError`, no
    inference); after the child completes, parent resume proceeds normally
    (`test_parent_cannot_resume_ahead_of_unresolved_children`).
14. Restart restores parent/child relationships and `worker` metadata,
    pauses interrupted child work to BLOCKED with in-flight retained, and
    performs zero model calls; start is still refused while the uncertain
    in-flight action exists
    (`test_restart_restores_relationships_without_inference`).

## Assertion style

Public behavior only: snapshot fields named in the frozen contract, state
names, counts, filesystem effects (file absence), and provider-call counters.
No exact error strings; `ValueError` is asserted because it is the contract's
named type and matches existing `RunStore.create` budget validation. The
missing-parent case accepts `(ValueError, KeyError)` because the contract only
says "root must exist" and the existing `RunStore.get` raises `KeyError`.

## Contract ambiguities found (for the coordinator to resolve or confirm)

1. Default representation of `owned_paths`/`required_fields` in `child.worker`
   when not provided: the tests accept `None` or `[]` (falsy) rather than
   pinning one representation.
2. Whether `model_call_budget_ceiling` / `delegated_model_calls_reserved` live
   only on the parent (assumed here) or are mirrored on the child snapshot; the
   contract sentence is parent-centric so the tests assert them on the parent.
3. Child's initial state after creation is not stated; tests do not pin it
   (they only require it to be unresolved for the resume-protection test).
4. Exact upper bounds for key/role/goal lengths ("bounded") are unspecified, so
   no boundary test pins them; only budget bounds from the contract's integer
   semantics are tested.
5. The failed-delegation path's own event logging is not asserted: tests assert
   snapshot non-mutation, which is the "no partial writes" public behavior.
6. Missing-parent rejection type is intentionally tolerant (`ValueError` or
   `KeyError`); if the coordinator wants a stricter public type, say so and the
   test will be tightened.

## Limits of this evidence

- Graph/codebase-memory MCP has no index for D:\Projects\private_agent, so a
  bounded exact-source fallback (direct reads of `runs.py`, existing test
  modules, and grep) was used, as documented in the handoff.
- No full regression was run, no real providers/network were contacted, no
  installs, commits, pushes, publishing, user-data or permission changes.
- These RED results do not indicate an M1 gate failure; this is new M2 work
  waiting on the coordinator-owned `create_child` implementation in
  `backend/core/runs.py`.

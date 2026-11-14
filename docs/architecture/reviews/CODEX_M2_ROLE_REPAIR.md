# M2 child role and parent aggregation context repair

2026-11-14. Scoped repair in `D:/Projects/private_agent`; synthetic inference and disposable SQLite state only. This report does not certify the complete M2 gate or live providers.

## Findings and changes

`RunStore.create_child` already validated and persisted the child role, but `RunEngine._context` omitted it. A child with role `SecurityReviewer_7b40ed` and unrelated goal `Summarize supplied findings` reached inference without its specialization. The child context now includes `worker.role` as JSON task data. Static child instructions explain its use without interpolating the role into a privileged instruction. The model also receives its actual required report fields, which were previously enforced without being supplied to inference. Field context is limited to 40 entries and 8,192 serialized ASCII bytes, with an explicit marker if truncated; persisted requirements and final-report validation remain unchanged.

The parent also lacked the child reports already available through `get_child_results`. On explicit root resume, roots with child IDs now receive that real aggregate under `child_results`: report drafts, conflict evidence, child status, failure/blocker evidence, and progress counts. Small aggregates remain exact. Roots without children retain their previous context shape. Child contexts do not receive parent-wide results.

Inference projection of `child_results` is at most 16,384 serialized ASCII bytes. Oversized aggregates preserve overall counts and conflict presence, limit child summaries to 4,000 bytes, conflicts to 4,000 bytes, and reports to 6,000 bytes. Individual large values become marked serialized previews. The projection marks truncation and reports omitted entry counts for each section. Full reports and evidence remain unchanged in SQLite and the existing API; this bounds inference context, not storage/query computation. Static parent instructions identify reports as untrusted drafts and require attention to failures, conflicts, and truncation. The context budget applies to the child-results addition, not the whole existing root context.

No authority changes: child tools remain empty; JSON/native tool rejection, provider/routing inheritance, no fallback escalation, no workspace/artifact access, existing lifecycle, explicit operator start/resume, and response-only acceptance remain intact. Conflicting or failed drafts are available for synthesis; this patch adds no automatic restart, semantic truth oracle, or blanket completion rule.

## Verification

- Initial role RED: **2 failed, 1 passed**, both failures at missing model-context `worker`.
- Extended RED: **3 failed, 2 passed**, missing parent `child_results` in both aggregation fixtures and missing child `required_fields` in the role fixture.
- First combined follow-up: **38 passed, 1 failed** across the two new modules plus `test_durable_children.py`, `test_durable_children_boundaries.py`, and `test_durable_child_dependencies.py`. All 34 cases in the three existing modules passed. The remaining new fixture exceeded the existing 100,000-character final-report limit, so it produced no completed report to truncate. Corrected the fixture to remain within that protocol while still exceeding the projection budget; added an explicit completed-child assertion.
- Final focused GREEN: **5 passed in 4.02s**, exit 0:

  `C:/Users/SKV/.conda/envs/py310/python.exe -m pytest tests/test_durable_child_roles.py tests/test_durable_child_aggregation_context.py -q -p no:cacheprovider`

- `git diff --check` for the source and both new test modules: exit 0.
- Separate read-only reviewer found no blocking source issue and independently exercised the exact `_context` AST with small/large hostile report fixtures, confirming bounded marked projection and unchanged source results. Broader regression belongs to the coordinator; it was not independently repeated here.

Windows restricted execution initially stalled before results; that process was canceled. The reported pytest results used approved elevated execution for Windows asyncio local socket setup. Models were synthetic; no external provider calls or network-dependent verification occurred.

Tests cover persisted specialization after reopening the store, required-field delivery without goal duplication, hostile role JSON escaping and tool denial with no file effects, exact provider inheritance, response-only acceptance, root compatibility, explicit reopened-root report/conflict/failure context, bounded hostile Unicode reports, and unchanged stored results.

## Evidence and limits

Graph discovery was attempted first. Paginated `list_projects` identifies `private_agent` through its known Desktop junction. Generation `2026-10-31T15:47:32Z` is fast-mode; symbol search for the target methods returned no nodes. Coverage marked `runs.py` freshness `not_tracked`, new tests `missing`, and excluded `backend/core/__pycache__`. Exact current source was therefore read for this bounded repair; graph results are not treated as current completeness evidence.

Owned files: `backend/core/runs.py` (context and static instruction wiring only), `tests/test_durable_child_roles.py`, `tests/test_durable_child_aggregation_context.py`, and this report. Other agents' edits, the dirty tree, shared handoff/ledgers, and humanizer were preserved. No installs, commits, publishing, credential inspection, or user-data changes.

Verified source SHA-256: `72BB53D8039B5ED84224BF7DF818BE82BF74BA4451CBD1D64450262882DA073A` (`backend/core/runs.py`). Test SHA-256: `0AF5DF7A9945EC3AEA16DE7912B406B50D8E271DBDDEE3C0FE24051BD198CB63` (roles); `442A81BD0D5D4FE24323305EDF84F62BDEABF54C2ADD9BB7C82CBD559A9F3200` (aggregation).

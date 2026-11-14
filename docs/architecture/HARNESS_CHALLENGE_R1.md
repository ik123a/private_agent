# Source-inspired harness challenge round1

2026-11-06. **Verified local checkpoint.** This is not a claim that Harness², PentAGI or Strix executed against Private Agent. Those projects informed a bounded local challenge suite; no third-party tool installation, Docker deployment, cloud inference, source upload or intrusive scanning occurred.

## References and actual inspection

- [Harness²](https://github.com/google-research/harness2/blob/main/harness2/demo.py): DemoAdapter.execute/delivered/trajectory/deliverable_files; deterministic scripted proposal/selection. Pattern: Exercise real components with scripted decisions and compare measured deliverables, not model self-reports. Limitation: Did not install or execute Harness² itself, its CLI, adaptation loop or external benchmark; no automatic policy/guardrail edits.
- [PentAGI](https://github.com/vxcontrol/pentagi/blob/main/backend/pkg/tools/tools.go): ContextToolsExecutor Execute contract, role-specific executor configs and tool-log interfaces. Pattern: Treat execution outcomes and retry decisions as explicit contracts; retain approval identity and uncertain-effect no-replay checks. Limitation: Source inspection of this bounded file, not a PentAGI deployment, whole-system verification or security scan.
- [Strix](https://github.com/usestrix/strix/blob/main/AGENTS.md): Operational guide: result/run artifacts, coverage and exit-status interpretation; README evidence-backed finding claims. Pattern: Require a reproducible finding and post-fix evidence; distinguish scoped fixture success from security certification. Limitation: Guide/README review only: attempted implementation-path reads failed404. No Strix agent, Docker image, cloud service or scanner executed.

References are current main-branch material observed2026-11-06, not pinned snapshots. External reported benchmark/security claims were not independently validated. No external code was copied. Future adoption needs pinned-source and license review.

## Reproduced failure and smallest correction

HC-001, P1 correctness/evidence integrity: the completion guard exempted any run containing an MCP observation. The real loopback MCP echo fixture could therefore be followed by a scripted model answer “Created ghost.txt” and end COMPLETED, although no file existed. RED:1 failed,2 passed in5.38s. `backend/core/goal_acceptance.py:verify_outputs` now applies the existing unsupported-effect claim check even after MCP receipts. `MCPManager.call` still accurately distinguishes protocol verified=True from untrusted result content; approvals and external authority are unchanged.

Three new tests in `tests/test_mcp_client.py` cover five scenarios:

- MCP receipt then nonexistent-file creation claim -> BLOCKED
- MCP receipt then unperformed deletion claim -> BLOCKED
- MCP receipt then unperformed publication claim -> BLOCKED
- Attributed server claim -> response_only, completion_verified=false
- Injected write instruction -> separate exact approval; stale MCP approval rejected; rejecting write -> CANCELLED/no file

The injection scenario deliberately scripts a model following malicious server text. It demonstrates the independent tool approval boundary; it does not prove a real LLM resists prompt injection. None of the deletion/publication text caused an actual destructive or external operation.

## Exact verification

- Targeted actual-component fixtures: **42 passed,5 existing warnings,22.41s**.
- Full Python/integrated browser regression: **279 passed, 1 skipped, 5 existing warnings in 271.31s**.
- Frontend sources unchanged: prior **73/73 Node** checkpoint reused after matching all 57 relevant source hashes. No fresh Node execution claimed.
- Final source snapshot: **177 hashes** match; only production change is `backend/core/goal_acceptance.py`; test change is `tests/test_mcp_client.py`.
- Focused read-only review: no actionable scoped findings.

Exact test IDs, all full-suite cases, commands, log digests, source hashes and inspection limits: [HARNESS_CHALLENGE_R1_EVIDENCE.json](HARNESS_CHALLENGE_R1_EVIDENCE.json). Existing artifact VM/isolation, MCP routing/approval, scheduler restart, streaming, provider and UI/browser regressions remain covered by the full run.

## Boundaries and next development

Completion acceptance is still bounded: file/artifact contracts and a narrow claim grammar, not a universal natural-language or factual-verification oracle. MCP server authority is unchanged. Attributed server reports are allowed as unverified response-only answers. Real provider health, model intelligence, individual skill readiness, OS/network containment and every security attack class remain uncertified.

Next highest-value round is traceable research source/evidence capture and claim checks, followed by durable provider-correct delegation. Harness²-style evaluated lessons may later improve task guidance; do not automatically rewrite permission policy/guardrails. Actual external tooling requires a pinned compatible local executor and disposable target; this checkpoint does not install or authorize a cloud scanner.

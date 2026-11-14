# Research evidence round1 — verified checkpoint

2026-11-06. **292 distinct Python cases verified: full run291 passed/1 fixture failure/1 skipped (338.40s), corrected ordered rerun18 passed (40.60s); 5 existing warnings; 73 Node passed.** Full Python includes integrated preview, artifact, MCP, scheduler, streaming and browser regressions. The full run's sole failure was a test mock/import-order defect, reproduced with an API pre-import plus the test. Corrected ordered targeted rerun passed18 cases. Production code is unchanged from the full run; only the test's mock target changed.179 hashes match the final snapshot; the full-run snapshot is retained separately. This is composed verification, not a claim of a second clean full-suite execution.

## Delivered behavior

- At most3 string queries of300 characters; fixed Wikipedia and DuckDuckGo HTTPS search endpoints; encoded parameters; no redirects/env-proxy inheritance; response retention refused above1MB
- At most15 deduplicated retained search snippets; targetURL/title/query/UTC/search-request provenance; SHA256 of normalized/redacted snippet and raw bounded response; source_page_fetched=false
- No-source error without synthesis; unknown/missing[S#] IDs, unretained URLs and inline nonHTTP Markdown citations fail completion; saved draft and verification status remain inspectable
- Known credential-bearing input rejected before planning/task dispatch or search; privacy revocation stops further requests while retaining partial records
- UUID-only report lookup; bounded request fields; atomic JSON persistence without deleting/migrating older reports
- Existing Sources control conditionally enabled for retained records; text-only metadata; explicit legacy/scope notices
- Research Markdown parsed in inert template; images/active elements removed; only retained HTTP(S) credential-free links enabled before DOM attachment

## Reproduction and review

- initial_core: 6 failed: no-evidence success, missing provenance, unbounded queries, lookup traversal, routing revocation, missing/invalid citations
- sources_view: 1 browser test failed: missing source view/control
- privacy_revocation: 1 failed: retrieved partial evidence lost on routing revocation
- review: 2 failed: legal URL punctuation rejected, inline nonHTTP Markdown citations accepted
- renderer: 1 browser test failed: javascript href and external image present
- credential_gate: 1 failed: credential-bearing query not rejected before dispatch

Focused reviewer found one URL-punctuation false rejection; reproduced/fixed. Follow-up reviews of inert rendering and credential gate found no actionable scoped issues. Review did not run tests or certify broader security.

Sources metadata and Markdown handling were exercised in a real disposable Edge browser: retained safe links remain, javascript links/images are removed before DOM attachment, injected source text creates no elements, and external browser request count remains zero. Research HTTP/model calls were synthetic; no live provider readiness claim.

## API and saved report contract

POST /api/research/start retains query/model fields (query1-2000 characters, model1-200). Existing balanced policy is required; local_only/credential-bearing queries deny before dispatch. GET status/report metadata retains id/query/status/progress/report and adds source_evidence, retrieval_attempts, retrieval_errors, search_queries and verification. Source records include S# id, stable evidence identity, target URL, retained normalized/redacted snippet/hash, bounded-response hash and UTC retrieval metadata; source_page_fetched is false. Response hashes identify bounded search responses, not retained full HTML bodies. Verification.status is references_valid, references_invalid, uncited, no_evidence or failure state; semantic_claims_verified and source_pages_fetched remain false. Completed means report generated with matching mechanical references, not factual truth.

Invalid/no-evidence output uses error status; source/draft data remains inspectable. Existing old JSON is not deleted/migrated; old reports have no invented provenance. Report lookup accepts canonical UUIDs only. New records persist atomically within the existing report directory; no artifact store/VM or MCP policy changed. Former always-disabled Sources is conditional on retained records; Findings/Timeline/PDF/share/multi-tabs remain unavailable. Inline-chat research remains a separate, unverified path.

## Exact source/test changes

- `backend/api/main.py`
- `backend/core/research.py`
- `backend/core/research_evidence.py`
- `frontend/app.js`
- `frontend/index.html`
- `scripts/smoke_repair_round1.py`
- `tests/test_repair_api.py`
- `tests/test_research_evidence.py`

## Commands

- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 C:/Users/SKV/.conda/envs/py310/python.exe -m pytest tests/test_research_evidence.py tests/test_repair_api.py tests/test_repair_frontend.py -q --tb=short --junitxml=build/research-evidence-targeted.xml`
- `node --test tests/*.test.cjs scripts/preview_probe/*.test.mjs`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 C:/Users/SKV/.conda/envs/py310/python.exe -u -m pytest -q --tb=short --junitxml=build/research-evidence-full.xml --durations=5`

## Remaining limits and next step

- Only search snippets fetched; target source pages are not visited
- Reference existence/URL checks are mechanical; semantic entailment, truth, source credibility and contradiction checking unverified
- Fixed provider fixtures prove parser/contracts; live Wikipedia/DDG availability and real-model report quality unverified
- Existing inline-chat research path unchanged and still lacks this evidence contract
- Background research is still not RunEngine-backed/restart-resumable; completed/draft evidence is disk-persistent
- Legacy reports remain readable without metadata and are labelled unverified; unretained links/embedded images disabled in research display
- No OS/network sandbox certification; artifact/MCP/scheduler boundaries unchanged

Next bounded capability: provider-correct durable child delegation through existing RunEngine/RunStore with exact approvals, cancellation, budgets and uncertain-effect protection. No second agent loop or wider OS/network authority. Existing humanizer work preserved; no cloud inference, external research requests, commits, pushes, publication or user-data edits during this round. Prior repair browser evidence bytes were restored/validated and new evidence uses a separate filename.

Additional limits: credential-pattern filtering can reject token-looking text; reports are ordinary local JSON rather than signed artifact versions. No comprehensive DLP or tamper-proof archival claim.

## Documentation updated

- `docs/architecture/STEP_RESEARCH_EVIDENCE_R1.md`
- `docs/architecture/RESEARCH_EVIDENCE_R1.json`
- `docs/architecture/COMPLETE_CAPABILITY_MATRIX.json`
- `docs/architecture/COMPLETE_CAPABILITY_MATRIX.md`
- `docs/architecture/CAPABILITY_VERIFICATION_EVIDENCE.json`
- `docs/architecture/CAPABILITY_MATRIX.md`
- `docs/architecture/REMAINING_DEVELOPMENT_LEDGER.md`
- `docs/architecture/CAPABILITY_AUDIT_GAPS.md`
- `docs/architecture/UI_FUNCTIONALITY_AUDIT.md`
- `docs/SESSION_HANDOFF.md`
- `docs/IMPLEMENTATION_PROGRESS.md`
- `docs/PRIVATE_AGENT_ACTUAL_CAPABILITIES.md`

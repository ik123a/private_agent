# M3 bounded repository search slice — 2026-11-15

Implement two read-only typed tools in the existing registry and durable engine: project_search_files and project_search_text. Existing approved workspace/read authority remains the boundary; no arbitrary process, root override, model/provider changes, persistent indexing or new network permissions. M2 supported-contract gate is recorded in STEP_PA20_M2_CODEX_CHECKPOINT.md. This slice does not complete all M3 symbols/references/dependencies/index criteria.

Interface frozen for parallel workers:
- async search_files(registry, *, query: str, max_results: int = 50) -> dict
- async search_text(registry, *, query: str, max_results: int = 50) -> dict
- registry supplies root and path(candidate) authorization gate. No circular module import; accept the registry by protocol/duck typing.
- query is a nonempty, at most2000-character literal substring (case sensitive, no regex or shell flags). max_results is a strict int1..100; no booleans/coercions/extra fields.
- result: matches list (files:path; text:path,line,snippet), truncated strict bool, limit_reasons list, verified True meaning execution receipt only. All paths relative to authorized root.
- fixed server-side caps: max2000candidate files, max512KiB each file, max8MiB total read, max32KiB serializedUTF8 output, max5s wall time, snippets max200characters. Mark incomplete search explicitly; never claim exhaustiveness under limits.
- use installed rg (no config, no shell, no follow, ignore-aware) for bounded filename candidate discovery only; validate every candidate with existing registry.path before reading/emitting. Suppress protected names/content/errors. No unfiltered recursive content search. Bound discovery output and clean up rg on timeout/cancellation; absent rg fails honestly without auto-install.
- binary/invalidUTF8/oversized files skipped and disclosed generically without exposing protected paths. Fresh reads on every invocation; file edits appear on next call.
- reuse existing protected paths, credential file rules and linked-path rejection; never follow junctions or symlinks to bypass authority.

Ownership:
A backend/core/project_search.py + tests/test_project_search.py + dedicated implementation report.
B backend/core/tool_registry.py + tests/test_project_search_registry.py + dedicated integration report. Import A functions lazily inside execute or normally without circular dependency; no fake implementation to force tests.
Root backend/core/runs.py narrow cloud-disclosure names + tests/test_project_search_run_boundaries.py, shared docs/checkpoint.

Security: unauthorized cloud run must reject either search before first dispatch (same disclosure class as read_file); authorized cloud fixtures synthetic only. Children still advertise no tools and reject proposals. Keep strict typed receipts, approvals for existing writes, artifact/MCP boundaries unchanged. No installs/inference/commits/publishing. Test RED then GREEN with temporary repositories, ignored/protected/link/binary/Unicode/huge-line/cancellation/limits and real engine observations. Graph index staleOct31; exact-source fallback required.

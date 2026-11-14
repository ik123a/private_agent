# Current State: Private Agent

Inspected 2026-10-31. This is a source-grounded, bounded engineering audit, not
a complete security certification or a live-provider evaluation.

## Baseline
Single FastAPI application, static vanilla JS/HTML/CSS, HTTP model adapters,
Chroma semantic memory, JSON feature stores. Existing features: chat, model
comparison, Markdown/text documents, notes/tasks, memory management, snippet
research, media generation, worker requests, scheduler APIs and settings.

The pre-upgrade orchestrator used regex tags and six iterations; terminal mode
executed immediately, approval continuation referenced a missing method, direct
file actions accepted arbitrary paths, generated skills activated automatically.
Recovery had unsupported is_repair and missing rate-limit fallback paths.
Secrets lived in browser storage/plaintext settings; CORS was wildcard and APIs
had no authentication. GitHub returned fabricated actions. Gateway webhooks only
acknowledged requests. Frontend cron and MCP records were configuration-only.

## Dependency and ownership map
- frontend/index.html -> security.js (session/credential bridge), app.js (legacy
  workspace), workspace.js (durable run controls), local vendor assets.
- backend/api/main.py -> existing core managers; mounts frontend/media; local
  security middleware; run_routes exposes persistent run control/event replay.
- orchestrator.py -> healing/router, MemoryAgent/Chroma, CommandManager,
  instruction-only skills, media and single-request subagents.
- run_routes.py -> RunEngine -> Action protocol -> ToolRegistry; SQLite RunStore
  owns run snapshots, approvals, observations and ordered execution events.
- router.py -> NVIDIA/OpenAI/Anthropic/Ollama/custom HTTP endpoints, subject to
  routing policy; credentials.py merges public settings and protected secrets.
- scheduler.py -> persisted interval jobs -> direct model calls (not yet runs).
- research.py -> Wikipedia/DDG snippets -> model report -> data/reports.
- media.py -> NVIDIA images or local Cosmos endpoint; fallback animates a still.
- paths.py separates bundled resources, persistent data and workspace roots.

## Data preservation
No migration of conversations, notes, tasks, documents or Chroma. New durable
records use data/runs.sqlite3. New saved credentials use Windows DPAPI in
data/credentials.dat. Public settings are atomically replaced only on save;
existing browser credentials migrate only after protected save succeeds.
Generated skills belong in data/generated_skills, outside the active registry.
Original dirty plugins/skills/humanizer is not edited or reverted.

## Audit limits
Graph project private_agent generation 2026-10-31T15:47:32Z was a fast index.
Coverage flagged partial HTML and metadata freshness differences; relevant
source was read directly. Plugin script subtrees excluded by ignore rules were
inventoried using direct filesystem reads. The per-skill static audit is not
proof of safe execution, working dependencies, or valid external credentials.
Tests use isolated state and mocked providers. Production stores and secrets
are not fixtures. Full native tool calling, MCP interoperability and live
small-model benchmarks remain release gates.

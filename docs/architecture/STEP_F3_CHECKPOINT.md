# F3 interactive visuals — checkpoint complete

2026-11-02, existing checkout. F2 evidence is separately preserved in
STEP_F2_CHECKPOINT.md and F2_CHECKPOINT_EVIDENCE.json. No source from F2 was
silently attributed to later test results.

## Implemented bounded vertical slices

Chart and diagram artifacts reuse immutable F1 files and exact approvals. Each
standalone visual is exactly one data.json file. Python validates data before
persistence; shared JavaScript schemas validate every VM/renderer crossing.
Charts accept only bar/line/scatter, 1–8 series, at most 1,000 combined finite
points, bounded plain labels and numeric ranges. Graphs accept at most 100 unique
nodes/200 valid referenced edges. Unknown fields, library options, raw SVG,
Mermaid directives, executable callbacks and external-link/HTML labels fail.

The renderer owns Chart.js and a structured flowchart-only Mermaid adapter.
Guests get only artifact.charts/diagrams.create/update/onSelect/destroy. Callback
references remain in QuickJS. The broker independently checks widget ownership,
8 live widgets, 24,000-character data messages and 20 visual mutations/second.
Standalone visual rendering executes no guest browser JavaScript.

Real interactions: canvas point hover/selection, keyboard point selector,
pixel-changing legend toggles, graph node click/keyboard selection, fit-to-view,
and dashboard selection callbacks that replace structured data and destroy the
visual. Explicit parent toolbar export binds a fresh request ID to the selected
immutable preview. Chart PNG signature/size checked; diagram SVG sanitized in
both renderer and parent. No guest download command, external conversion or
host-object return is exposed.

## Dependencies and budget

User explicitly authorized registry.npmjs.org metadata/downloads for Chart.js and
Mermaid after auto-review rejected the first metadata request. Installed pinned
Chart.js 4.6.1 and Mermaid 12.2.0 using --ignore-scripts --no-audit --no-fund.
Lockfile retains exact transitive versions/integrities. No runtime CDN, inference
or publishing. This is dependency authorization, not general cloud-call consent.

Unrestricted Mermaid bundling measured 5,255,532 bytes by itself, above the whole
preview's 4 MiB ceiling. The installed dependency tree includes EPL-2.0 ELK code;
it is excluded from shipped output. build-production.mjs permits only the pinned
flowchart and dagre dynamic modules, replacing all other Mermaid dynamic modules
with fail-closed stubs. Source graph input cannot choose a renderer/layout.
Shipped dependency inventory is derived from esbuild contributions; unapproved
licenses fail the build. DOMPurify's Apache-2.0 option is selected; all license
texts are retained. Manifest records inputs/build hash, exclusions, notices and
asset hashes. Current total assets approximately 2.52 MB; exact manifest is
frontend/vendor/artifacts/manifest.json. Package updates require reviewing the
exact dynamic allowlist and rerunning functional/security tests.

## Verification and open work

Schema/storage/hardening targeted tests:27 passed. Focused real-browser visual
suite:3 passed in40.40s (chart, diagram and Node schema wrapper). Standalone Node
checkpoint before final review fix:62 passed. Browser tests assert actual canvas
pixels, hover, pointer/keyboard selection, legend pixel change, PNG/SVG download,
structured VM updates and destruction. Chart screenshots retained in
docs/screenshots/f3-chart-{dark,light}-{1440,390}.png; dark desktop inspected.
These are automated disposable loopback fixtures, not manual preview verification.

Full F3 regression: **210 passed,1 skipped,5 existing warnings in189.39 seconds**
(build/f3-checkpoint.xml), before the final review fix below. Focused read-only
reviewer identified one P2:
a queued selection from an older displayed visual can fail after update/destroy.
The broker failure reproduced RED in visual-stale.test.mjs; actual browser race
timing is not claimed. Fixed by per-widget renderer revision tags, stale/destroyed
selection discard in the VM boundary and superseded graph callback suppression.
Production VM/stale Node18/18 passed. Post-fix targeted browser/protocol/assets/
session suite **13 passed in39.84s** (build/f3-postreview.xml). Reviewer follow-up
confirms the finding resolved, with no remaining finding in that focused scope.
Production assets rebuilt. No unchanged full suite repeated for this narrow fix.
F3_CHECKPOINT_EVIDENCE.json records final source hashes, exact files changed since
the full run and post-fix evidence; do not label the pre-fix full run exact-tree
evidence for the final tree. git diff --check passes; humanizer1/1 preserved.

F2 visibility/security limits still apply. Mermaid layout is bounded trusted code
in the isolated frame, not a new OS sandbox or proof against library/browser
zero-days. No complete WCAG, universal network/CPU/memory, packaging or real-model
compatibility claim. No user configuration/data changes, commits/push/publication;
humanizer's original1/1 change remains preserved. F3 is complete within this
bounded tested scope. Next: F4 optimistic immutable version commands and editing;
then F5 explicit conversation/artifact integration. No routine approval pause.

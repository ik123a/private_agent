# Step C / Obsidian Atelier Checkpoint

Scope: functional C activity panel plus its approved premium styling only.
Step D is removed from the required implementation sequence. No benchmark
suite, model comparison, benchmark reports or evaluation-model selection.
Next gates: user approval -> E full UI redesign -> approval -> F artifacts ->
advanced harness improvements. Neither E nor F has started.

## Functional Result

Shared real-event activity in Chat and Agent Workspace reuses B's RunStore,
SSE identities, orchestration and controls. Answer tokens, authorized provider
reasoning, tool previews and execution events remain separate. Reasoning is
off by default and requires capability evidence, display permission and task
opt-in. Approvals/errors remain visible in Off mode. Actual pause, resume,
interrupt, backoff recovery, checkpoints, tool verification and diagnostics
use existing endpoints. Legacy chat remains on its original request path.
No effort selector or fabricated hidden reasoning. See SLICE_2_C.md for limits.

## Design And Sources Actually Used

Reusable frontend/atelier-tokens.css defines exact requested dark surfaces,
champagne accent/hover, technical accent and separate semantic state colors.
Coordinated light ivory/graphite tokens use darker accessible gold. Typography,
spacing, radii, shadow, motion and focus tokens are reusable without changing
the global app theme. Only activity surfaces consume them in C. Thin dividers,
native disclosures, existing Font Awesome icons and restrained active-state
animation avoid nested cards and new dependencies. Reduced motion disables it.

Public read-only references inspected:
- https://ui.watermelon.sh/ and https://ui.watermelon.sh/installation : component
  catalog and React-oriented integration; no framework migration or installation.
- https://github.com/WatermelonCorp/watermelon-platform : repository/license.
- https://raw.githubusercontent.com/WatermelonCorp/watermelon-platform/main/src/styles/theme.css
  : semantic light/dark surface, foreground, border, ring and sidebar roles.
- https://raw.githubusercontent.com/WatermelonCorp/watermelon-platform/main/src/components/ui/accordion.tsx
  : compact divided rows, visible keyboard focus, explicit expanded state,
  disabled treatment and restrained disclosure transitions. Translated patterns
  into the existing native panel, not copied React/Tailwind component code.
- https://ui.watermelon.sh/developers/mcp and https://mcp.watermelon.sh/health :
  availability checked (HTTP 200); no MCP installation/configuration change.

The repository MIT license was inspected. No upstream source/assets were copied;
the app keeps its existing icons and locally available fonts. No additional
Awwwards site was used as a visual reference. Tabs, command palette, dialogs,
toasts, full model selector and split-pane/artifact toolbar remain E/F candidates,
not implemented features of this checkpoint.

## Files

Supplementary refinement: new frontend/atelier-tokens.css; modified
frontend/activity.css, frontend/activity.js (state styling attribute),
frontend/index.html, frontend/sw.js (cache v48), scripts/smoke_activity.py;
docs/ROADMAP.md, docs/IMPLEMENTATION_PROGRESS.md, docs/SESSION_HANDOFF.md,
docs/architecture/SLICE_2_C.md, the C plan and this report. Full functional C
file inventory is in SLICE_2_C.md. No backend/provider behavior changed here.

## Verification

Final full offline suite: **151 passed, 1 skipped, 5 warnings in 46.14s**.
The skip is Windows symlink creation unavailable; warnings are existing FastAPI
lifespan and third-party entry-point deprecations. Zero failing tests. Includes
the Node and real-browser wrappers, including mobile panel scrolling. Standalone
Node: **11 passed, 0 failed**. Standalone activity browser smoke and original
workspace read/approval/write/reload smoke passed. JavaScript syntax, Python
compileall and git diff --check passed (existing LF/CRLF notices only).
Humanizer remains its original 1 insertion/1 deletion.

Before/after checks: the old green accent failed the new exact palette assertion;
the scoped gold tokens pass. Screenshot review then exposed lowercase CSS state
selectors against uppercase run states; a new completed-color assertion failed
before the corrected selectors passed. Earlier functional baseline results
remain in SLICE_2_C.md; final refinement results are recorded below.

Browser uses real FastAPI/RunStore with isolated temporary data and a synthetic
loopback Ollama-wire provider, not a real provider/model or user records.
1440x1000 desktop, 1024x900 tablet and 390x844 mobile screenshots captured and
reviewed. Panel bounds, composer visibility, mobile navigation collapse,
keyboard expansion/visible focus, reduced motion and light/dark contrast checked.
Primary/secondary/completed-status contrast: dark 16.33/6.84/8.58; light
13.35/5.49/6.72, all above 4.5:1. These are panel checks, not a whole-app audit.
Tests also cover live long output, bounded million-character tool preview, XSS,
reasoning gates, approval in Off, replay/reload, external-tab resume and legacy
chat. No browser JavaScript errors or unexpected external browser requests.

Screenshots: docs/screenshots/activity-desktop-dark.png,
activity-workspace-verified.png, activity-chat-desktop.png,
activity-tablet-dark.png, activity-mobile-light.png.

## Remaining Work And Risks

E still owns global sidebar, composer, settings, typography, model/menu/dialog
consistency and existing purple/green visual accents. Legacy action strips can
still clip at narrow widths; the scoped C panel is bounded and scrollable.
F artifact execution/sandboxing, resizable previews and rich output do not exist
yet. No fake preview or placeholder artifact engine was introduced.

No real NVIDIA/Ollama model calls were made. Live compatibility and production
load remain unverified. Recovery snapshot polling is per subscribed run;
multi-run scale is not load-tested. Client history/previews are bounded and may
omit older details; full history remains durable server-side. Graph coverage
was stale/untracked for new UI files, so direct source/tests supplied evidence.
Unknown-secret detection remains best-effort. No new dependency, framework,
license obligation, user data migration, commit, push or publication.

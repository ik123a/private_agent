# Step E / Premium Workspace Checkpoint

## Scope And Outcome

Step C approved; E implemented in the existing vanilla HTML/CSS/JS application.
No React, Next, Vite, Tailwind, new package dependency, backend rewrite, model
selection policy change or artifact engine. D remains removed. Stop here for
approval before F. All earlier uncommitted work, user records/settings and the
humanizer submodule edit are retained.

## What Changed

Obsidian Atelier now covers the application shell, compact navigation,
conversation history, chat, durable execution workspace, model picker, Media
Studio, comparison, Documents/Research, Notes/Tasks, Memory/Skills and Settings.
The active workspace remains the first screen, not a landing page.

Chat has a constrained readable column, quieter role/timestamp distinctions,
unframed assistant messages, compact user messages, coherent Markdown/table/code
surfaces and code-copy buttons. Copy works after conversation HTML restoration.
New messages preserve the reader's position when scrolled away from the bottom.
Composer stays in the flex layout, with bounded textarea height and wrapping
tools; direct attachment control reuses the existing supported picker.

Shared native shell interactions: searchable command navigation (also Ctrl/Cmd K),
Research shortcut to the existing Documents research tab, Models shortcut to the
existing selector, keyboard activation of legacy clickable elements, visible
focus, accessible names, menu Escape/arrow navigation, modal Escape/Tab containment
and focus return, single status toast and reduced-motion behavior. Existing model
and settings actions remain wired to their original handlers.

The real context inspector supports pointer and keyboard resize, 280-560px bounds
and stored width. On smaller screens it overlays the workspace; mobile navigation
collapses without overwriting the desktop preference and restores on widening.
C's streaming/event channels, approval gates, backoff, controls and bounded
previews are unchanged. No fake percentages, reasoning or artifact previews.

## Design System

Requested dark palette retained exactly; ivory/graphite light palette with darker
gold for accessible action text. Success, error, warning and information remain
semantic colors. Shared tokens cover typography, space, radius, shadow, motion,
focus, overlay and on-accent contrast. Native/local fonts and existing icons only.

atelier.css is the canonical scoped layer over the pre-existing large stylesheet.
Layered important rules specifically supersede old ID-based colors; unrelated
legacy CSS and custom presets are retained. Named dark/light presets map to the
new palette at runtime. Custom theme values are honored without silently rewriting
saved custom settings. Theme editor fields now update even without obsolete hex
label nodes. No background/text crossfade that temporarily reduces contrast.

## Sources Actually Studied

- https://ui.watermelon.sh/ and /installation : catalog/layout and integration.
- https://github.com/WatermelonCorp/watermelon-platform : source and MIT license.
- Raw src/styles/theme.css and src/components/ui/{accordion,tabs,dialog,command,
  dropdown-menu,tooltip,sonner}.tsx in that repository: semantic surfaces, compact
  tab states, divided disclosures, keyboard-oriented menus/dialogs, searchable
  command actions, restrained feedback and status toasts. Patterns translated
  into original native CSS/JS; no upstream React/source assets copied.
- https://github.com/INSANE0777/Awwwards-mcp : requested tooling reference.
  Existing Awwwards capture tool lacked its optional Playwright dependency. No
  installation/configuration change; the already-installed local Edge/Playwright
  captured Watermelon's public page instead. Reference screenshot inspected.

No external branding, logos, layout clone, hero animation or marketing imagery
was copied. The public reference's decorative landing-page motion was deliberately
not imported into this operational workspace. No reference motion was reproduced.

## Regressions Found And Fixed

- Legacy flex html/body plus percentage-width root could collapse main content
  to zero width; explicit root viewport sizing fixes it.
- Settings inherited opacity zero from the old animation; made dialogs opaque
  and removed that broken animation. Immediate Escape now refreshes modal state
  synchronously, not only on the next animation frame.
- Old ID-based send/media colors overrode shared controls; priority layer fixes
  primary surfaces/text and small-screen action-strip visibility.
- Sidebar Models initially closed immediately through the old outside-click
  handler; the originating event is now propagated to the existing menu handler.
- Model list no longer invents offline health or a hard-coded NVIDIA endpoint
  for other providers. It shows configured provider identity only.
- Code copy uses delegated events so persisted/restored conversation controls
  work. Model IDs in inline selection handlers and model sender labels escaped.
- Browser errors/rejections no longer auto-submit a cloud-model /api/chat request.
  New handlers log a fixed local diagnostic, not raw error text or credentials.

## Verification Scope

Fresh baseline: 151 passed, 1 skipped, 5 existing warnings in 59.11s.
Final full suite: **151 passed, 1 skipped, 5 warnings in 66.17s**. Zero failures.
The skip is Windows symlink creation unavailable; warnings are pre-existing
FastAPI on_event/lifespan and third-party entry-point deprecations. Final standalone
shell/activity smoke also passed, including explicit Research shortcut checks.
Node reducer contract: 11 passed, 0 failed. JS syntax checks, Python compileall
and git diff --check pass (existing LF/CRLF notices only). Original workspace
smoke passed read -> approval -> verified write -> persisted reload recovery.

Expanded real-browser fixture uses temporary data/workspace, actual FastAPI and
RunStore, and synthetic loopback Ollama wire output. No real-provider/cloud
inference. 1440, 1024, 768 and 390 widths in both dark and light check chat,
composer bounds, navigation/routes, Settings size, actual visible modal opacity,
keyboard dismissal/containment and absence of document-level horizontal overflow.
Also checks command search, code copy/restoration, long-conversation scroll
position, model search/selection/keyboard access, inspector keyboard resize and
custom palette preservation. C tests cover live tokens, authorized reasoning,
pause/resume/interrupt, checkpoints/replay, cross-tab recovery, approval in Off,
large tool preview/XSS and legacy Chat. No page JavaScript errors or unexpected
external browser requests. Synthetic error/rejection handlers send no chat request.

Shell primary/secondary/action contrast: dark 16.33/6.84/7.99; light
13.35/5.49/5.29. C primary/secondary/completed-status: dark 16.33/6.84/8.58;
light 13.35/5.49/6.72. All measured pairs exceed 4.5:1. Focus, reduced motion
and mobile activity scrolling are regression checked, not a complete WCAG audit.

Screenshots in docs/screenshots: step-e-before.png; step-e-chat-{theme}-{width}.png;
route-specific Documents, Media, Compare, Notes/Tasks, Memory/Skills captures;
step-e-settings.png and step-e-settings-mobile-light.png. Also C activity/approval
captures and watermelon-reference.png. Actual app screenshots were reviewed.

## Files

New: frontend/atelier.css, frontend/shell.js, scripts/smoke_shell.py,
docs/superpowers/plans/2026-11-01-step-e-workspace.md and this checkpoint.
Modified in E: frontend/atelier-tokens.css, frontend/index.html, frontend/app.js,
frontend/sw.js (cache v49), scripts/smoke_activity.py; roadmap, running,
implementation progress and session handoff docs. Screenshot evidence added.
No backend/provider/RunStore modifications by E. Humanizer remains original 1/1.

## Limits And F Prerequisites

No live model/media generation, network research, real document AI edits or
cloud comparison was invoked. Route/surface coverage does not establish those
providers' end-to-end compatibility. Existing settings/MCP/gateway capabilities
are not expanded or re-certified. No screen-reader certification, all-custom-theme
contrast guarantee, packaged executable test or production-scale performance
profile. Legacy stylesheet remains large; the new layer is about 27 KB raw CSS,
12 KB raw JS and no package dependencies. Arbitrarily large legacy transcripts
are not virtualized; C's event retention remains bounded as before.

F must separately specify artifact format/provenance/version persistence, trusted
rendering types, sandbox/CSP/network isolation, size/time budgets, safe export and
failure/cancellation/replay semantics. Current inspector sizing, mobile policy and
shared tab/control styles are reusable layout groundwork only. No preview/code
buttons, artifact examples, generation or simulated output were added. F requires
explicit approval; no commits, pushes, publishing or cloud inference in E.

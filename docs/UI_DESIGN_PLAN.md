# UI Design Plan — Private Agent Codex Harness

**Status:** Design Plan v2 (Codex-Style Agent Harness + Live FastAPI Backend Integration)  
**Target Directory:** `web-ui/`  
**Primary Reference:** [`https://github.com/INSANE0777/Awwwards-mcp`](https://github.com/INSANE0777/Awwwards-mcp) (executed directly via stdio MCP server `v1.23.0`)

---

## 1. Product Concept & Core Shift

### Why v2
The v1 *Private Agent Studio* prototype functioned as a 4-tab standalone `localStorage` dashboard rather than a true **ChatGPT Codex-style Agent Harness**, and its `< 1024px` CSS allowed the conversation stream to push the prompt composer below the fold.

### Concept: Private Agent — Codex Glass Harness
**Private Agent** is a clean, glassmorphism **AI Coding & Agent Harness** modeled after ChatGPT Codex's calm 3-zone workbench and wired directly to the existing FastAPI backend (`backend/api/main.py` & `backend/api/run_routes.py`):
1. **Left Thread & Task Rail (`272px` desktop / slide-over drawer `< 960px`)**:
   - Prominent `+ New Thread` action, live search, unified list of **Agent Chat Threads** and **Durable Runs** (`/api/runs`), legacy conversation read-only import (`/api/conversations` without mutating `data/conversations.json`), active Git branch indicator (`/api/git/status`), theme switcher, and `Settings & Models` trigger.
2. **Center Chat & Execution Stage (`100dvh` viewport-locked flex column — composer ALWAYS visible)**:
   - Compact glass header (`56px`): thread title, segmented mode switch (`Agent Chat` | `Durable Run` | `Plan`), live model selector populated from `GET /api/models`, and right-panel toggle (`Diff / Files / Trace`).
   - Independently scrollable conversation & execution stream (`flex: 1 1 auto; min-height: 0; overflow-y: auto`) showing user prompts, collapsible live reasoning/draft timelines, inline tool & terminal approval cards (`/api/commands/{id}/approve|reject` and `/api/runs/{id}/approval`), syntax-labeled Markdown responses, and an inviting Codex-style starter canvas when empty.
   - **Always-pinned floating Tier-2 glass composer** at the bottom (`flex: 0 0 auto`) across **all** viewport sizes (`1440×900`, side-pane `~900px`, and mobile `390×844`): workspace file attachment pills (`GET /api/runs/workspace-files`), harness capability toggles (`Terminal`, `Web Search`, `Auto-Approve`, `Workspace Access`), `Enter` to send / `Stop` control.
3. **Right Collapsible Workbench Inspector (`380px` desktop `>= 1240px`, slide-over glass sheet `< 1240px`)**:
   - **Diff & Git**: Live repository `git status` + colorized `git diff` viewer (`/api/git/status`, `/api/git/diff`) and run workspace evidence excerpts (`/api/runs/{id}/workspace-evidence`).
   - **Files**: Interactive workspace tree browser (`/api/runs/workspace-files`) to preview or attach files directly into the composer.
   - **Run & Trace**: Live durable Run SSE projection (`/api/runs/{id}/stream`), budget meters (`model_calls`, `tool_calls`, `elapsed_seconds`), `Pause` / `Resume` / `Cancel` controls, child subagents (`/api/runs/{id}/children`), and redacted JSON trace export.

---

## 2. Live `Awwwards-mcp` Findings & Design Rules Applied

Actual MCP tool calls executed against the built `Awwwards-mcp` server (`v1.23.0`):
- **`list_categories` & `get_collections`**: Discovered relevant collections (`ai-powered-web-projects`, `ai-tools-for-designers`, `tools-apps-platforms-worth-trying`) and verified tag slugs (`ui-design`, `app-style`, `clean`, `transitions`, `microinteractions`).
- **`search_sites` & `get_site_details`**: Inspected real Awwwards references including `kore-ai`, `aively`, `veo3-ai`, `tirus-voice-notes-tasks`, `pechschwarz`, `spark-plugin`, and SOTD winner `opal-tadpole` (score `7.52`, Design `7.73`, Usability `7.34`, Content `7.64`).
- **`create_design_brief`**: Synthesized structured build constraints:
  - **No `transition: all`** (`audit-rules.ts` `transition-all` ban): every interactive rule declares explicit compositor-safe property lists (`transform`, `opacity`, `background-color`, `border-color`, `box-shadow`, `color`).
  - **No Tier-D layout animations**: drawers, panels, modals, and stage transitions animate strictly via `transform` and `opacity` (never `width`, `height`, `top`, `left`, `margin`, `padding`, `gap`).
  - **Static `backdrop-filter` glassmorphism**: atmospheric canvas uses multi-stop `radial-gradient` light fields + crisp `48px` architectural grid; glass panels use static `backdrop-filter: blur(16px–24px) saturate(145%–165%)` with specular `1px` borders and inset highlights.
  - **Normalized Easings (`easings.ts`)**:
    - `power3.out` -> `cubic-bezier(0.165, 0.84, 0.44, 1)` (`220ms–240ms`) for hover elevation, buttons, cards, and inputs.
    - `power4.out` -> `cubic-bezier(0.23, 1, 0.32, 1)` (`300ms–340ms`) for thread switches, inspector drawers, and modals.
    - `power2.inout` -> `cubic-bezier(0.645, 0.045, 0.355, 1)` (`180ms–200ms`) for segmented toggles and chips.
  - **Accessibility & Reduced Motion**: `<html lang="en">`, single `<main>`, strict `h1`/`h2`/`h3` ladder, WCAG AA contrast over composited glass in both dark (`Obsidian Glass`) and light (`Frosted Ice`) palettes, `:focus-visible` rings, `>= 44px` mobile touch targets, and mandatory `@media (prefers-reduced-motion: reduce)` collapse.

---

## 3. FastAPI Same-Origin Integration & Security Contract

`backend/api/security.py` (`LocalSecurityMiddleware`) enforces:
- Loopback host check (`127.0.0.1`, `localhost`), strict `Origin === scheme://host`, and `sec-fetch-site !== 'cross-site'`.
- `POST /api/session` issues an `HttpOnly; SameSite=Strict` cookie (`private_agent_session`) required for all `/api/*` endpoints.

Therefore:
- `web-ui/vite.config.ts` configures identical `server.proxy` and `preview.proxy` rules for `/api`, `/health`, and `/media` targeting `http://127.0.0.1:8002`, rewriting `Origin` to `http://127.0.0.1:8002` and `sec-fetch-site` to `same-origin` on proxied server-to-server hops.
- On startup, `web-ui` calls `POST /api/session` with `credentials: 'same-origin'` (and supports optional Bearer API token prompt if `401` is returned).
- Existing `data/conversations.json` (`{id, title, html, timestamp}`) is **never overwritten** destructively; `web-ui` reads backend models, settings, runs, git status/diffs, and workspace files live, and stores new Codex thread metadata cleanly alongside `localStorage` (`private-agent-codex:v2`) so user legacy records remain 100% preserved.

---

## 4. Layout Geometry Invariant (Always-Visible Composer)

```text
DESKTOP (>= 1240px) — height: 100dvh, overflow: hidden
+------------------+------------------------------------------+----------------------+
| Glass Rail       | Top Header (56px): Mode | Model | Panel  | Right Workbench      |
| (272px, Tier 1)  +------------------------------------------+ (380px, Tier 1)      |
| [+ New Thread]   | Scrollable Stream (flex: 1, min-h: 0)    | [Diff] [Files] [Run] |
| - Thread / Run   | - Prompt / Activity / Tool Approvals     | - git diff +/- lines |
| - Thread / Run   | - Markdown + Code Blocks                 | - workspace tree     |
|                  +------------------------------------------+ - SSE run inspector  |
| [Branch][Config] | Pinned Tier-2 Glass Composer (always vis)|                      |
+------------------+------------------------------------------+----------------------+

SIDE-PANE / MOBILE (< 960px) — height: 100dvh, overflow: hidden
+-------------------------------------------------------------+
| [Menu] Thread · Mode · Model           [Diff/Files] [Cmd+K] |
+-------------------------------------------------------------+
| Scrollable Stream (flex: 1 1 auto, min-height: 0)           |
+-------------------------------------------------------------+
| Pinned Tier-2 Glass Composer (always visible at bottom!)    |
+-------------------------------------------------------------+
```

# UI Design Plan — Private Agent Studio

**Status:** Approved Baseline (Milestone 1 — authored prior to application code)  
**Target Directory:** `web-ui/`  
**Surface Mode:** Operate (productive task workspace where clarity, scanability, earned familiarity, and glass depth serve real-time local AI control)  
**Primary Reference:** [`https://github.com/INSANE0777/Awwwards-mcp`](https://github.com/INSANE0777/Awwwards-mcp)

---

## 1. Product Concept & Target Audience

### Concept: Private Agent Studio
**Private Agent Studio** is a local-first AI Command & Workspace web application designed for users who run autonomous AI workflows on personal or private hardware. Rather than hiding model routing, tool execution, or memory retrieval behind an opaque chat bubble, the interface brings conversation, live tool-approval gates, execution telemetry, local Markdown knowledge curation, and hardware/privacy controls together inside a calm, translucent **Atmospheric Obsidian Glass** workspace.

The application runs completely standalone in the browser with realistic, stateful workflows persisted under a versioned `localStorage` key (`private-agent-studio:v1`), zero external network dependencies (all fonts and SVG icons bundled locally), and instant keyboard-first navigation.

### Target Audience
- **Local AI developers & power users** inspecting tool-call payloads, token throughput (`tok/s`), and latency across quantized local models.
- **Privacy-conscious researchers & analysts** managing curated Markdown notes in an air-gapped or PII-redacted environment.
- **Technical writers & operators** who want transparent approval gates (`Approve` / `Deny`) before an agent mutates files or accesses external grounding.

---

## 2. How `Awwwards-mcp` Informed Every Design & Engineering Decision

The architecture, visual tokens, motion system, and verification strategy were explicitly shaped by the tools and rules in [`https://github.com/INSANE0777/Awwwards-mcp`](https://github.com/INSANE0777/Awwwards-mcp) (`src/design-brief.ts`, `src/audit-rules.ts`, `src/easings.ts`, `src/choreography.ts`, `src/verify-build.ts`, `src/atlas/vocabulary.ts`, and `README.md`):

1. **Design Brief & DNA Discipline (`create_design_brief` / `src/design-brief.ts`)**
   - Required locking the product `goal`, `audience`, luminance-banded color system (`Obsidian Glass` dark default + `Frosted Ice` light alternate), typography hierarchy (`Plus Jakarta Sans` + `JetBrains Mono`), and a concrete `InteractionPlan` (hover elevation, view transitions, normalized easing curves, duration quartiles, stagger timing, and reduced-motion rules) **before** writing any application source code.
2. **Structure-Before-Pixels & Band-Map Rhythm (`analyze_page_structure` / `src/verify-build.ts` / `src/atlas/vocabulary.ts`)**
   - Enforces a clean semantic landmark skeleton (`<aside>` / `<nav aria-label="Primary navigation">`, `<header>`, single `<main>`, inspector/modal `<dialog>` regions) and consistent structural spacing rhythm across desktop (`1440×900`) and mobile (`390×844`) with **0px horizontal overflow** (`scrollWidth <= innerWidth`), validated via responsive diff checks.
3. **Motion Performance & Anti-Pattern Guardrails (`scanAntiPatterns` / `src/audit-rules.ts`)**
   - **`transition-all` ban:** Never use `transition: all`. Every interactive selector (`.nav-item`, `.btn-primary`, `.btn-ghost`, `.glass-card`, `.view-stage`, `.inspector-drawer`) declares explicit compositor-safe property lists (`transform`, `background-color`, `border-color`, `box-shadow`, `opacity`).
   - **Tier D layout-property ban:** Never animate `width`, `height`, `top`, `left`, `margin`, `padding`, or `gap`. Drawers and stages slide/scale exclusively via `transform` and `opacity`.
   - **Tier F `layout-thrash` ban:** No interleaved DOM geometry reads/writes inside scroll or animation handlers.
   - **Heavy animated `blur-heavy` ban:** Ambient light fields are painted once with layered multi-stop CSS `radial-gradient(...)` surfaces on the background canvas rather than animating huge `filter: blur(>10px)` orbs. Glass surfaces use static `backdrop-filter: blur(calc(... * var(--glass-blur-scale)))` (`12px–30px`) without animating the blur radius.
   - **No off-screen `infinite-animation` loops:** Motion is user-driven (view switching, hover elevation, drawer opening, toast entry/exit, and streaming activity indicators only while a run is actively streaming).
   - **`reduced-motion-missing` guardrail:** Mandatory `@media (prefers-reduced-motion: reduce)` rule collapsing transition and animation durations to `0.01ms` while keeping all content immediately visible (`opacity: 1`).
   - **Progressive-enhancement visibility (`README.md` QA lessons):** Never leave primary content stuck at `opacity: 0` waiting on scroll observers; views default to visible and transition smoothly on state/route switches.
4. **Easing & Choreography Vocabulary (`src/easings.ts` & `src/choreography.ts`)**
   - All motion is normalized to Penner / GSAP-equivalent cubic-bezier curves:
     - `power3.out` (`cubic-bezier(0.165, 0.84, 0.44, 1)`) for hover lift, card elevation, and focus rings (`220ms–260ms`).
     - `power4.out` (`cubic-bezier(0.23, 1, 0.32, 1)`) for view-stage transitions, drawers, modals, and the command palette (`300ms–380ms`).
     - `power2.inout` (`cubic-bezier(0.645, 0.045, 0.355, 1)`) for toggles, segmented pills, and status switches (`200ms`).
   - Sibling entrance choreography uses stepped `45ms` increments capped cleanly so lists stay snappy.
5. **Accessibility Evidence (`analyze_accessibility` / `README.md`)**
   - Body ink over composited glass surfaces maintains `>= 4.5:1` contrast (`>= 3:1` for large headings and controls), `<html lang="en">` is set explicitly, heading levels step cleanly (`h1` -> `h2` -> `h3`), icon-only buttons carry `aria-label`, toggles expose `aria-pressed`, active nav items expose `aria-current="page"`, and keyboard focus uses crisp `:focus-visible` rings.

---

## 3. Information Architecture & 4-View Scope

### Global Shell & Shared Controls
- **Persistent Glass Navigation Rail (`268px` on desktop `>= 1024px`)**:
  - Brand mark (**Private Agent Studio**), 4 primary route links (`Workspace`, `Runs & Telemetry`, `Knowledge Vault`, `Models & Privacy`) synced via `window.location.hash` (`#workspace`, `#runs`, `#vault`, `#models`), active privacy posture badge (`Air-Gapped` / `Hybrid`), active loaded model indicator, and quick `Command Palette` trigger (`Ctrl/Cmd + K`).
  - Below `1024px`, collapses into a compact glass top bar with a `>= 44px` menu button that opens a slide-over navigation drawer with backdrop dismissal, `Escape` handling, and focus restoration.
- **Command Palette (`Ctrl/Cmd + K`)**:
  - Tier-3 glass modal (`role="dialog"`) supporting instant fuzzy search across all 4 views, chat sessions, vault documents, and quick actions (`New Session`, `Toggle Theme`, `Toggle Air-Gapped Mode`, `Export Latest Trace`).
- **Toast Notification Stack**:
  - Non-blocking Tier-3 glass pills anchored cleanly at bottom-right (centered on mobile), supporting action buttons such as `Undo` on Vault entry deletion.

### View 1: Workspace (`#workspace`, default)
- **Desktop Layout**: Two-column interior (`260px` session rail + fluid main conversation stage) plus bottom floating Tier-2 glass composer.
- **Mobile Layout (`< 1024px`)**: Session rail collapses into a compact top session-selector bar + toggleable session drawer so the conversation stream and composer use 100% width with zero crowding.
- **Core Capabilities**:
  - Session switcher (`New Session`, search filter, per-session message counts).
  - Conversation stream with `< 75ch` prose measure, safe token-parsed Markdown rendering (headings, lists, inline code, fenced code blocks—zero raw `dangerouslySetInnerHTML`), and inline expandable **Tool-Call Trace Cards** with `Approve` / `Deny` approval gates wired to the shared `RunRecord` store.
  - Floating glass prompt composer: active model selector pill (synced with loaded models in `Models & Privacy`), capability toggles (`Local Memory`, `File Sandbox`, `Web Grounding`—automatically gated when `Air-Gapped Mode` is enabled), attachment chips, empty-prompt inline validation, `Send` / `Stop` stream control (with strict stream concurrency guard and session-scoped cancellation), and inline simulated error-recovery banner with `Retry`.

### View 2: Runs & Telemetry (`#runs`)
- **Desktop Layout**: Summary KPI glass strip (`Active Runs`, `Median Latency`, `Avg Throughput`, `Approval Queue`), filter toolbar (status chips: `All`, `Running`, `Awaiting Approval`, `Completed`, `Failed` + search input), structured ledger list, and a slide-in Tier-2 glass **Run Inspector** (`420px` side panel on desktop).
- **Mobile Layout (`< 1024px`)**: Ledger transforms into stacked vertical glass cards (zero wide horizontal table overflow); `.inspector-drawer` opens as a full-width overlay sheet (`role="dialog"`) with backdrop click, `Escape` dismissal, and focus restoration to the triggering row/card.
- **Core Capabilities**:
  - Live synchronization with Workspace tool approvals/runs.
  - Run Inspector displaying step-by-step trace timeline, latency/token metrics (`tabular-nums`), PII-redacted payload preview when `PII Redaction` is enabled, interactive `Approve` / `Pause` / `Retry` controls, and `Export Trace JSON` (`Blob` download with immediate `URL.revokeObjectURL` cleanup).

### View 3: Knowledge Vault (`#vault`)
- **Desktop Layout**: Master-detail split (`320px` searchable/filterable entry list + fluid Markdown reader/editor surface).
- **Mobile Layout (`< 1024px`)**: Single-column list/detail toggle—selecting an entry opens the reader/editor panel with a prominent `Back to Vault` button; deleting or closing returns smoothly to the list.
- **Core Capabilities**:
  - Tag filter chips (`All`, `Architecture`, `Prompts`, `Research`, `Policies`), instant text search, `+ New Entry` modal (`role="dialog"`), `Pin` / `Unpin` priority sorting, inline Markdown preview and edit mode, `Delete` with `Undo` toast recovery, and an actionable empty state with `Clear filters` when no entries match.

### View 4: Models & Privacy (`#models`)
- **Layout**: Responsive 2-column grid on desktop (`1440×900`) collapsing cleanly to 1 column on mobile (`390×844`).
- **Core Capabilities**:
  - **VRAM Budget Bar**: Visualizes allocated vs. `16.0 GB` unified/VRAM capacity across loaded models.
  - **Local Model Registry Cards**: Displays quantization, context window, throughput (`tok/s`), status badge (`Loaded`, `Standby`, `Available`), and interactive `Load` / `Unload` controls (gracefully updating the active model in `WorkspaceView`).
  - **Privacy & Interface Controls**:
    - `Air-Gapped Mode` (restricts `Web Grounding` in Workspace with a clear inline status notice).
    - `PII Redaction` (masks emails, API tokens, and secret patterns in rendered traces and `Export Trace JSON`).
    - `Audit Retention` (`Session Only` / `7 Days` / `30 Days`).
    - `Theme` switcher (`Obsidian Glass` dark default / `Frosted Ice` light) mutating `data-theme`.
    - `Glass Depth` selector (`Subtle` / `Balanced` / `Deep`) mutating `data-glass-depth` (`--glass-blur-scale`: `0.75` / `1` / `1.25`).
    - `Reset Workspace Data` action restoring verified seed state cleanly.

---

## 4. Glassmorphism Surface System & Atmospheric Canvas

### Atmospheric Canvas (Background Layer)
- **Obsidian Glass (Dark Default, `[data-theme="dark"]`)**:
  - Base `#070B12` layered with multi-stop `radial-gradient` ambient fields: deep cobalt (`rgba(37, 99, 235, 0.22)`), teal (`rgba(20, 184, 166, 0.16)`), and indigo (`rgba(79, 70, 229, 0.14)`), paired with a subtle `48px` architectural hairline grid (`rgba(148, 163, 184, 0.045)`).
  - Because the background carries subtle color gradients and crisp hairlines rather than flat black, every translucent glass panel visibly refracts luminance and color behind it.
- **Frosted Ice (Light Mode, `[data-theme="light"]`)**:
  - Base `#EEF3F9` layered with soft sky (`rgba(56, 189, 248, 0.22)`), mint (`rgba(16, 185, 129, 0.14)`), and cool slate-indigo (`rgba(99, 102, 241, 0.10)`) radial washes plus a faint `48px` hairline grid (`rgba(15, 23, 42, 0.04)`).

### 3-Tier Glass Surface Hierarchy
Every glass surface combines:
1. Translucent `rgba(...)` fill (`0 < alpha < 1`).
2. Hardware-accelerated `backdrop-filter: blur(calc(var(--blur-base) * var(--glass-blur-scale))) saturate(...)` (with `-webkit-backdrop-filter` parity). Even at `Subtle` (`0.75×`), blur remains `>= 12px`.
3. `1px solid` specular border plus a subtle top inset highlight (`--glass-highlight`) so panel edges remain crisp without muddy drop shadows.

| Tier | Token | Dark (`Obsidian Glass`) | Light (`Frosted Ice`) | Base Blur | Usage |
|---|---|---|---|---|---|
| **Tier 1** | `--glass-bg-1` | `rgba(15, 23, 42, 0.56)` | `rgba(255, 255, 255, 0.62)` | `16px` (`sat 145%`) | Navigation rail, session sidebar, toolbar strips |
| **Tier 2** | `--glass-bg-2` | `rgba(22, 33, 54, 0.64)` | `rgba(255, 255, 255, 0.72)` | `20px` (`sat 155%`) | Cards, composer, run rows, inspector drawer |
| **Tier 3** | `--glass-bg-3` | `rgba(30, 44, 70, 0.76)` | `rgba(255, 255, 255, 0.84)` | `24px` (`sat 165%`) | Modals, Command Palette, toast pills, elevated overlays |

### Color & Semantic Ink Tokens
- **Primary Accent:** `#38BDF8` (dark) / `#0284C7` (light)
- **Secondary Accent:** `#2DD4BF` (dark) / `#0D9488` (light)
- **Ink Hierarchy:**
  - `--ink-primary`: `#F8FAFC` (dark) / `#0F172A` (light) — `>= 12:1` against composited glass
  - `--ink-secondary`: `#CBD5E1` (dark) / `#334155` (light) — `>= 7:1`
  - `--ink-muted`: `#94A3B8` (dark) / `#475569` (light) — `>= 4.5:1`
- **Semantic Status:** Success `#34D399` (light `#059669`), Warning `#FBBF24` (light `#D97706`), Danger `#FB7185` (light `#E11D48`).

---

## 5. Typography & Layout Rhythm

- **Locally Bundled Typefaces (Zero External Requests)**:
  - **UI & Display Sans (`--font-sans`)**: `Plus Jakarta Sans` (`400`, `500`, `600`, `700`) via `@fontsource/plus-jakarta-sans`. Sentence-case headings, clean geometric apertures, tracking floored at `-0.025em` for display headings.
  - **Technical Mono (`--font-mono`)**: `JetBrains Mono` (`400`, `500`) via `@fontsource/jetbrains-mono` with `font-variant-numeric: tabular-nums`. Used strictly for run IDs, model quantizations, token rates, code blocks, and JSON traces.
- **Fixed Operate-Mode Scale (1.15–1.2 ratio)**:
  - `--text-xs`: `0.75rem` (12px) — metadata, status pills, keyboard hints
  - `--text-sm`: `0.875rem` (14px) — secondary UI copy, nav items, form controls
  - `--text-base`: `0.9375rem` (15px) — conversation prose & vault reader (`max-width: 72ch`)
  - `--text-lg`: `1.125rem` (18px) — card & drawer headings (`<h2>`)
  - `--text-xl`: `1.375rem` (22px) — view titles (`<h1>`)
  - `--text-2xl`: `1.75rem` (28px) — hero KPI readouts
- **Responsive Breakpoints & Touch Targets**:
  - Desktop workstation: `>= 1024px` (verified at `1440×900`)
  - Tablet / Mobile: `< 1024px` and `< 640px` (verified at `390×844`), enforcing `min-height: 44px` on interactive mobile buttons/inputs and `0px` horizontal overflow.

---

## 6. Transition Choreography & Reduced-Motion Contract

- **Compositor-Only Explicit Transitions**:
  - `.nav-item`, `.btn-primary`, `.btn-ghost`, `.glass-card`:
    `transition-property: transform, background-color, border-color, box-shadow, opacity;`
    `transition-duration: 220ms;`
    `transition-timing-function: var(--ease-out-power3);`
  - `.view-stage` & `.inspector-drawer`:
    `transition-property: transform, opacity;`
    `transition-duration: var(--dur-view);` (`320ms`)
    `transition-timing-function: var(--ease-out-power4);`
  - Segmented pills & toggles:
    `transition-duration: 200ms;`
    `transition-timing-function: var(--ease-inout-power2);`
- **Reduced Motion (`@media (prefers-reduced-motion: reduce)`)**:
  - Collapses `transition-duration` and `animation-duration` to `0.01ms` (`1e-05s`), disables transform hover lifts, and preserves `opacity: 1` across all views and drawers.

---

## 7. State Invariants, Privacy & Error Resilience

1. **Cross-View Synchronization**: Approving or denying a tool call in `Workspace` immediately updates the corresponding `RunRecord` in `Runs & Telemetry`; loading/unloading a model in `Models & Privacy` updates the active model choices in `Workspace` (gracefully falling back to the next loaded model or prompting to load one if zero remain).
2. **Active Privacy Enforcement**: `Air-Gapped Mode` locks out `Web Grounding` in `Workspace` with a clear inline explanation; `PII Redaction` masks email addresses, bearer/API keys, and secret tokens in both rendered run traces and exported JSON files.
3. **Adversarial `localStorage` Resilience**: Reads/writes under `private-agent-studio:v1` execute inside `try/catch` with runtime shape validation. Corrupt JSON, invalid field types, blocked storage, or `QuotaExceededError` fall back silently to verified seed data with zero uncaught errors or `console.error` noise.
4. **Stream & Download Safety**: Prompt submission is guarded against concurrent double-sends, supports immediate `Stop` cancellation, scopes active streams cleanly across session switches, renders Markdown via safe React tokenization (no `dangerouslySetInnerHTML`), and revokes `Blob` object URLs immediately after triggering `Export Trace JSON`.

---

## 8. ASCII Wireframes (Desktop `1440×900` vs. Mobile `390×844`)

```text
DESKTOP (1440x900)
+------------------+-------------------------------------------------------+
| Glass Nav Rail   | Header / View Title + Quick Actions (Ctrl+K, Theme)   |
| (268px, Tier 1)  +-------------------+-----------------------------------+
| - Workspace      | Secondary Pane    | Main Work Surface (Tier 1/2)      |
| - Runs           | (Sessions /       | - Stream / Ledger / Editor /      |
| - Vault          |  Vault List)      |   Model Registry                  |
| - Models         |                   | - Floating Composer / Inspector   |
| [Air-Gap Badge]  |                   |   Drawer (420px slide-in)         |
+------------------+-------------------+-----------------------------------+

MOBILE (390x844)
+-----------------------------------------+
| [Menu >=44px] Private Agent Studio [K]  |
+-----------------------------------------+
| View Header + Compact Filter/Session Bar|
+-----------------------------------------+
| Full-Width Glass Cards / Stream /       |
| Single-Column Master-or-Detail Panel    |
| (Inspector opens as full-screen sheet)  |
+-----------------------------------------+
| Sticky Bottom Glass Composer (>=44px)   |
+-----------------------------------------+
```

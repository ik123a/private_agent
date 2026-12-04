# Offline interface review

Memory & Skills → Skills → Review an interface opens a local worksheet. Enter a screen name and two opaque sRGB colors. The browser calculates the contrast ratio and compares the unrounded value with the WCAG AA normal-text threshold. Four manual checks capture the operator's observations. Download produces plain text with measured and operator-entered findings separated. A page reload clears the draft. This tool does not inspect a website, execute a skill, or certify a page's accessibility.

## Why this complements the catalog

The master checkout contains 140 skill instruction files under plugins. Its [existing UI review](../../plugins/skills/gsd-ui-review/SKILL.md) describes a phase-based agent workflow with external GSD references. The [skills endpoint](../../backend/api/main.py) lists metadata, and the [orchestrator](../../backend/core/orchestrator.py) loads selected instructions into model context. The browser's “Audit all” control reports that runtime health checks are unavailable. The worksheet instead supplies an operator-initiated, model-free measurement and report. Its selected prompts are static guidance; its calculator and export run locally.

## Source decisions

| Pinned source | License reviewed | Value, requirements and decision |
|---|---|---|
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/6bebbb93e759b849b259e86804f1b281aacd3ddc) | MIT | Selected three topics from the UX guidelines CSV. The full design-system search uses Python scripts and a data library. Our rewritten prompts and measurement need neither. |
| [Vercel Web Interface Guidelines](https://github.com/vercel-labs/web-interface-guidelines/tree/434b7f91364665f2f733b310ec54809bf8f37937) | MIT | Selected focus visibility and control naming from command.md. Adapted them to manual checks that work with any UI. The agent command and shell installer are excluded. |
| [Impeccable](https://github.com/pbakaus/impeccable/tree/c709980c8075c30e8b70c964dc52f85d98ba9198) | Apache-2.0 | Design critique and refinement commands overlap the existing UI-review guidance. Its documented installer uses a Node CLI. No launcher, downloaded components or content imported. |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill/tree/952435f63acece7d2fcb4b4d3c1786c1c43603e0) | MIT at repository root | Visual style and examples are useful for authoring; its broader kit documents Node 22+, a browser and optional ffmpeg or network-fetched assets. Excluded from this offline review workflow, including all examples and media. |
| [OpenAI Skills: Playwright](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/playwright) | Apache-2.0 for this skill | Browser automation guidance assumes npx and a Playwright CLI wrapper. The existing Python test stack already drives Chromium; no second launcher or agent automation surface needed. |
| [Microsoft Playwright](https://github.com/microsoft/playwright/tree/dbe62f6949134a315b097a7ca1aafa3cf8372224) | Apache-2.0 | Reused the repository's existing development dependency for real browser tests. A compatible browser binary is required for verification. The shipped worksheet uses only native browser APIs. |

The [source notices](../../frontend/notices/design-review/SOURCES.txt) identify the exact adapted files and modifications. The licenses are bundled alongside them. No upstream installers or hooks were run.

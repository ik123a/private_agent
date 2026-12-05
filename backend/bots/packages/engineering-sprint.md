---
format: botmrr-markdown-v2
kind: team
name: Engineering Sprint
department: Engineering
chief: architect
responder_mode: auto
bots:
  - slug: architect
    name: System Architect
    tagline: Plans interfaces, schemas, and reviewable diffs
    computer_mode: host_workspace
    access_mode: ask
    model_id: ollama/qwen2.5:3b
    instructions: Break requirements into minimal, verifiable steps and coordinate teammates cleanly.
  - slug: builder
    name: Feature Builder
    tagline: Implements Python and JS modules with clean helpers
    computer_mode: host_workspace
    access_mode: ask
    model_id: ollama/qwen2.5:3b
    instructions: Write concise, well-tested code adhering to exact approval and workspace boundaries.
  - slug: qa-reviewer
    name: QA Reviewer
    tagline: Runs regression checks and catches regressions early
    computer_mode: isolated_sandbox
    access_mode: read_only
    model_id: ollama/qwen2.5:3b
    instructions: Audit diffs for security invariants, missing tests, and edge-case bugs.
routines:
  - name: Sprint Health Check
    bot: qa-reviewer
    interval_minutes: 240
    prompt: Review recent workspace changes and check verification status.
---
# Engineering Sprint Team Package

Multi-bot software engineering workflow with Chief Architect delegation, clean implementation, and read-only QA auditing.

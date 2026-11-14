---
layout: ../../layouts/Doc.astro
title: Usage
description: Daily-driving guide for Private Agent — chat, durable runs, approvals, artifacts, schedules and data.
---

# Usage

## Chat and agent mode

The **Chat & Agent** panel stores conversations locally with model selection,
prompt modes and templates, attachments, and per-conversation search, export
and continuation. The mode toggle switches between:

- **Chat** — ordinary conversation, with legacy progress streaming and a
  buffered final answer.
- **Agent** — the bounded agent path that can plan and call typed tools.

## Durable runs in Agent Workspace

Give a run a **goal**, a **model**, a **provider policy** and a **model-call
budget**, then start it. The RunEngine:

1. Stores a plan and chooses sequential typed actions.
2. Pauses at every consequential action for an **exact approval** — you see
   the full JSON payload and its fingerprint.
3. Verifies outputs (file writes are SHA-256 verified bytes).
4. Records checkpoints, model attempts and receipts you can replay after a
   restart.

Approvals expire after **15 minutes**; expired or rejected actions pause the
run instead of proceeding. Uncertain side effects **block rather than retry**
— that is deliberate.

**What COMPLETED means:** the model's claim plus output checks — not
independent proof that your goal was met. Inspect receipts for anything that
matters.

## Typed tools today

| Tool | Boundary |
|---|---|
| `read_file` | Workspace-contained, chunked, 5 MB max / 3,000 chars per page |
| `list_files` | Bounded, non-recursive, 200-entry cap |
| `write_file` | Exclusive-create, SHA-256 verified, exact approval required |
| `git_status` | Read-only |
| `artifact_*` | Create / read / update with version checks and flags |
| `mcp_*` | Loopback servers you registered and approved |

There is no typed workspace text search or existing-file patch tool yet —
and no Git mutation tool. This is stated in the interface, not hidden.

## Artifacts

With artifact flags enabled, ask for *"an interactive bar chart of these
values"* or *"a flowchart of this process"*. Creation and model updates
require **exact source approval**. Artifacts are immutable: edits append
versions, conflicts keep your draft, restore requires confirmation. Charts
support bar/line/scatter; dashboards execute in a restricted QuickJS VM with
no network access.

## Schedules

Create schedules from the schedule form or API — *"run this local task every
interval"*. Occurrences use the same durable engine: one occurrence identity,
exact approval, no same-job overlap, retained history, explicit recovery
after restart. Missed intervals coalesce; this is not calendar cron.

## MCP tools

Register loopback HTTP MCP servers in Settings, discover their tools, and
call exactly what you approve. The client supports a JSON HTTP protocol
subset; registration persists, but connections stay **disconnected after a
restart** until you reconnect them.

## Where your data lives

Everything the workspace stores — conversations, runs, approvals, artifacts,
documents, notes, tasks, schedules, memory — is local. Provider credentials
sit in the DPAPI-protected vault. When you select a cloud model, prompt
content goes to that provider under the policy you configured; local-only
routing is the default.

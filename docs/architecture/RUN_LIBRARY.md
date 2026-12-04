# Run discovery and review

## Audit and sequence

The capability matrix records durable runs and activity. The November handoff and remaining-development ledger verify M0–M2 within their stated scope and identify bounded project search as the next engineering milestone. Run persistence, activity, per-run approvals and opening tasks in chat already exist. The opportunities below address how an operator finds work across runs.

| Rank | Capability | Evidence and user value | Relative effort | Sequence |
|---|---|---|---|---|
| 1 | Search all saved run goals | On the base revision, RunStore.list defaults to 100 and workspace.js renders the result without search or paging. An older task disappears from the workspace list. | Small | Shipped here |
| 2 | Review queue with deadlines | Activity shows the pending action inside a selected run. Finding current requests across runs previously required inspecting entries individually. Reuse the server deadline and existing decision controls. | Small | Shipped here, on the same discovery endpoint |
| 3 | Remember a short list of runs for later | workspace.js retains the selected run in memory. Activity restores one chat task, but the workspace has no persistent shortlist. A bookmark would help operators follow work across sessions. | Small | Next workspace improvement |
| 4 | Bounded file and text search within a project | The handoff calls out M3. ToolRegistry exposes directory listing and single-file reads. A scoped search would reduce the need to inspect files individually. | Medium | Separate backend milestone with path and output limits |

Sources: [capability matrix](COMPLETE_CAPABILITY_MATRIX.md), [development ledger](REMAINING_DEVELOPMENT_LEDGER.md), [handoff](../SESSION_HANDOFF.md), [run store](../../backend/core/runs.py), [workspace](../../frontend/workspace.js), [activity panel](../../frontend/activity.js) and [tool registry](../../backend/core/tool_registry.py).

## Review the release

Open **Agent Workspace**. Search by any part of a goal, including goals older than the newest 100. Use **Next** and **Previous** to browse 12 results at a time. **Needs review** restricts the list to runs awaiting a current approval and shows each deadline in local time. Open a row to inspect the original action. Only the existing activity controls can submit a decision.

The local endpoint reads discovery fields from SQLite and matches the redacted goal. It returns neither action arguments nor provider transcripts. Pages follow creation order. Search scans history without a separate index, so latency on very large histories remains to be measured.

The screenshots show synthetic runs in the production browser workspace. [Desktop](../screenshots/run-library-desktop.png) · [Mobile](../screenshots/run-library-mobile.png)

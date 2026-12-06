# Harness Engineering Decisions

Reviewed 2026-10-31. References inform architecture; no framework source was
copied into the application. The new runtime uses Python's existing standard
library and Pydantic. External license compatibility for frameworks has not
been audited because none was adopted as a dependency.

## Adopted techniques
1. Durable checkpoints solve loss of workflow state. Existing code only kept
   transient command/worker state. [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
   distinguishes run checkpoints from long-term stores. Adopt that separation
   with SQLite alongside Chroma, avoiding a framework dependency. Cost: one
   local transaction per event. Small models can resume from observations.
   Measure restart recovery and duplicate-action avoidance with fault tests.
2. Validated narrow action contracts solve ambiguous text tools. Existing XML
   regex parsing lacked input schemas. [MCP architecture](https://modelcontextprotocol.io/docs/learn/architecture)
   separates tools/protocol responsibilities. Use a four-tool Pydantic registry,
   backend permissions and explicit observations. Cost: validation and contract
   tokens, no additional service. Measure tool correctness and invalid actions.
3. Explicit boundaries and cancellation solve uncontrolled continuation. The
   [harness engineering resource collection](https://github.com/walkinglabs/awesome-harness-engineering)
   organizes context, runtime control and evaluation work. Implement finite
   logical-decision/tool/time budgets and repeated-action detection. Measure
   budget termination, cancellation propagation and false completion rates.
4. Evidence-based execution separates model narration from tool results.
   Existing GitHub code fabricated success. [Claude Code overview](https://code.claude.com/docs/en/overview)
   describes actual repository and development-tool workflows. Replace fake
   results with explicit unavailability; verify file creation by content hash.
   Cost: extra deterministic checks; reduces reasoning burden on small models.

## Investigated, not adopted
- [Codex harness](https://developers.openai.com/blog/codex-as-a-platform) and
  [guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals):
  explicit execution events, approvals and persistent state are relevant to this
  workspace. Its local model/provider independence rules out replacing execution
  with a mandatory cloud service. No Codex API integration is claimed here.
- [OpenCode](https://github.com/anomalyco/opencode), [OpenHands](https://github.com/OpenHands/OpenHands)
  and [Cline](https://github.com/cline/cline): reference implementations of coding
  agents; replacing this app with them would conflict with the incremental brief.
- [AutoGen](https://github.com/microsoft/autogen) and [CrewAI](https://github.com/crewAIInc/crewAI):
  multi-agent abstractions; defer until single-worker evidence and permissions
  are reliable. Their existence is not proof that more agents improve tasks.
- [Letta](https://github.com/letta-ai/letta): stateful-agent reference; retain
  existing Chroma and independently persist run state before adding memory logic.
- Aider lint/test page retrieval failed in this session; no implementation
  decision is attributed to that unavailable page.

## Design research
[Awwwards MCP](https://github.com/INSANE0777/Awwwards-mcp) was inspected, including
its MIT license and MCP setup/tools. The installed search tool returned Bluejack
Group Dashboard and Viture Dashboard references. Use restrained hierarchy and
operational density in the new panel; no protected assets/layouts copied.
Full visual redesign, reference motion study and model ablation evaluations
remain future work. No performance or model-quality improvement is measured yet.

## Plan and task workspace

The existing runner already shares persisted state, approvals, tools, and event
replay across the browser and terminal. Add a mode to that runner so planning,
execution, and saved task history use the same lifecycle.

| Reference | Pattern and implementation |
| --- | --- |
| [Claude Code](https://code.claude.com/docs/en/how-claude-code-works) and [OpenCode agents](https://opencode.ai/docs/agents) | Make planning an explicit mode with a separate tool policy. Private Agent limits planning to workspace file inspection. It enforces the tool list at dispatch because some general-purpose tools labelled as reads can still change state. |
| [Codex App Server](https://openai.com/index/unlocking-the-codex-harness/) | Let each client render the same durable task and event state. The workspace uses the existing activity feed for selected task status, and the terminal can follow a saved run by ID. |
| [Radix segmented controls](https://www.radix-ui.com/themes/docs/components/segmented-control) | Keep two mutually exclusive modes on a continuous track. Use native radios so pointer and arrow-key selection need no interaction dependency. |
| [Apple material guidance](https://developer.apple.com/design/human-interface-guidelines/materials) | Let the sticky workspace header show a little of the content beneath it. Keep workspace text and review evidence on a solid surface. Honor reduced transparency and reduced motion. |
| [Awwwards MCP skills](https://github.com/INSANE0777/awwwards-skills) and [VITURE's Awwwards entry](https://www.awwwards.com/sites/viture) | Use separate desktop and mobile references and captures to evaluate fit. The workspace keeps Obsidian Atelier's palette and focuses the design on reading a task, then taking the next action. |

The audit found two instances of duplicated work in the workspace. The selected
task displayed an independent status immediately above the activity status, and
each history refresh fetched its details again while the activity feed already
owned that snapshot. The workspace now uses the activity status and reuses a
summary response. The run list reads each stored snapshot once, and history
keeps its existing elements during refresh.

## Branching and context

Claude Code gives resumed sessions the original ID and forks a separate session.
OpenCode also exposes a fork from a selected message. Private Agent creates a
fresh run linked to its source. Branching reuses the goal as an editable draft.
The completed Plan handoff adds the visible plan to that draft. The new run
starts with fresh approvals, observations, receipts, and provider history.
[Claude Code sessions](https://code.claude.com/docs/en/how-claude-code-works) · [OpenCode keybinds](https://opencode.ai/docs/cli/keybinds/)

OpenCode can compact older context into a summary while retaining recent
messages. Private Agent now bounds what it sends without changing the stored
record. Inference sees up to four recent observations, each projected to 4 KiB,
plus up to 64 KiB of recent native history. A native tool-call exchange stays
whole or is omitted. This budget limits serialized evidence and message history.
It does not estimate model tokens or compact the user's goal.
[OpenCode compaction](https://opencode.ai/docs/compaction/)

## Workspace search

Workspace search combines commands and recent tasks in one dialog. Task
results reuse the existing run summaries and open the same detail view as
Agent Workspace. Former duplicate command labels are search aliases for their
canonical destinations. The dialog separates the two result groups, ranks an
exact command first, and supports keyboard navigation between groups.
[Linear search](https://linear.app/docs/search) · [Raycast Root Search](https://www.raycast.com/blog/the-new-raycast)

### Local planning check

The installed Ollama `qwen2.5:3b` model initially copied the generic tool-name
placeholder verbatim. The Plan prompt now uses valid action examples and
explicitly asks for the required evidence before a final response. On a
temporary workspace fixture, the model issued one `read_file` call, then
included both inventory counts from the file in its plan. The workspace
contained only the input file at the end of the check.

## Task setup and approvals

Task routing used to save the app-wide default as soon as a user changed the
draft dropdown. The form now applies routing to the draft and offers an
explicit save for the default. Each task starts with fresh workspace disclosure
consent. [Linear view defaults](https://linear.app/docs/display-options)

The activity timeline bounds its previews. The approval panel and terminal
instead fetch the full arguments for the exact pending action. The backend
refuses review and approval if the content becomes protected. File content
retains its line breaks in the browser. The artifact source review continues
to use its stored source and digest. Task history now filters the same run
summaries for pending approvals, active work, and blockers.
[OpenAI approval guidance](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)

## Explicit workspace context

Cursor and Claude Code both let the operator add a file before a model turn.
Private Agent exposes its existing workspace listing and read rules through a
picker. A task can capture up to four 1,000-character excerpts. The runner
reuses the captured text on resume and publishes only the file metadata in
the task snapshot. A cloud route requires task-level workspace consent before
the server reads the selected files.
[Cursor file context](https://prod.cursor.com/docs/release-notes) · [Claude Code file references](https://code.claude.com/docs/en/troubleshooting)

The local Ollama model initially requested a redundant read and sometimes
returned prose outside the action format. The Ollama compatibility transport
now requests structured responses for plans with selected files. The runner
still validates every action against the Plan tool policy.
[Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)

## Evidence review

Evidence review brings the excerpt alongside the task result in the shared
activity panel. Fetching the evidence confirms the recorded digest and applies
the current redaction policy. The terminal uses the same endpoint. The artifact
approval dialog and workspace evidence share one bounded text viewer with an
accessible file selector. [GitHub file review](https://docs.github.com/en/enterprise-cloud%40latest/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request) · [MDN dialog accessibility](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/dialog#accessibility)

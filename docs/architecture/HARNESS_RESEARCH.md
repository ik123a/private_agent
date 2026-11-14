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

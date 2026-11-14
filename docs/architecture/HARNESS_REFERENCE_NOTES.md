# Selective harness comparison — 2026-11-04

Actual Hermes implementation read, not just a feature list:

- [MCP transport](https://github.com/NousResearch/hermes-agent/blob/main/tools/mcp_tool_transport.py)
  separates transport bring-up, negotiation and discovery. Private Agent previously
  had browser records only; its new backend handles actual protocol requests.
  Stdio package spawning, remote authentication and broader authority were not adopted.
- [MCP lifecycle](https://github.com/NousResearch/hermes-agent/blob/main/tools/mcp_tool_server_run.py)
  separates server lifecycle, RPC waits and shutdown/reconnect. Private Agent tracks
  active RPCs, cancels and awaits them on disconnect, and invalidates session approvals
  on explicit reconnect. Each HTTP context enters/exits within its own tracked task.
- [Skill tools](https://github.com/NousResearch/hermes-agent/blob/main/tools/skills_tool.py)
  separate metadata listing from document/reference viewing and discovery freshness.
  Private Agent now supplies registered names and resolves catalogue paths; progressive
  references, readiness/provenance and unified UI/runner discovery remain useful gaps.

These are architectural observations, not a benchmark or exhaustive Hermes audit.
No Hermes implementation/branding was copied and no Hermes tool/server executed.

[REA](https://github.com/morluto/rea) provides application/binary/runtime analysis
workflows. Available source and local fixtures suffice for this round; no demonstrated
need for binary analysis. README reviewed only; REA not installed/executed, and no
user binaries/accounts inspected.

[Awesome Harness Engineering](https://github.com/walkinglabs/awesome-harness-engineering)
is a useful index for context, execution boundaries and verification. It is not
evidence that Private Agent implements a feature. This matrix uses actual Private
Agent source and attributed tests.

Next useful adoption: restart-safe scheduled occurrences referencing durable run IDs,
then durable child runs and unified skill metadata/view contracts. Preserve existing
local-only policy, exact approvals and immutable artifacts.

Protocol cross-check: the [MCP2025-03-26 transport specification](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports)
requires general Streamable HTTP clients to handle both JSON and SSE responses.
This approved first slice handles JSON replies and rejects SSE clearly; it does
not claim full Streamable HTTP conformance or general server compatibility.
Transport disconnect also does not guarantee server-side cancellation. The client
blocks uncertain writes and sends no automatic retries. Tool negotiation/pagination/
schemas follow the [tools specification](https://modelcontextprotocol.io/specification/2025-03-26/server/tools).

# First real MCP connection: proposed authority boundary

2026-11-04. Owner approved this boundary in chat: "Approve guarded loopback HTTP slice".
Implemented and verified against disposable loopback fixtures; no user MCP server
has been connected or launched. First slice accepts JSON HTTP responses only;
SSE/stdio remain unavailable. Limits/evidence are recorded in CAPABILITY_MATRIX.md
and HARNESS_ROUND1_EVIDENCE.json.

The current MCP panel stores command/argument records in browser localStorage.
They are not approved executable configurations and must not be auto-migrated.

Proposed first slice:

- An operator explicitly registers a literal loopback HTTP endpoint and connects it.
  No remote URLs, DNS names, redirects, environment proxies, URL credentials,
  inherited authentication headers, automatic startup or package execution.
- A backend-owned MCP session performs initialize, initialized, paginated tools/list
  and tools/call, with bounded response bytes, request deadlines and tool counts.
  Keep session transport entry/exit in one owner task; disconnect cancels active work.
- Treat all discovered descriptions/results as untrusted. Validate arguments against
  the discovered schema. Names are bound to server identity and schema digest.
- Every invocation requires existing durable-run exact-action approval, even if the
  server claims a tool is read-only. Approval binds endpoint, session/catalogue
  generation, tool, schema and arguments; no replay after uncertain completion.
- No sampling, roots, elicitation, resource subscriptions or server-initiated host
  actions. No browser direct connections. No forwarding conversation files/secrets.
- Verify with a disposable local fixture: real HTTP handshake/discovery/invocation,
  invalid schemas, pagination, cancellation, stalled/oversized replies, disconnect,
  changed catalogue, approval rejection/replay and restart behavior. No cloud calls.

An MCP server is an independently trusted program: a tools/call can cause whatever
host or network effects that server already has authority to perform. Loopback and
per-call approval constrain this client; they do not sandbox the server. Stdio
would additionally grant process-launch authority and needs a later separate
decision about OS containment. This slice does not grant it.

Design reference: Hermes separates transport negotiation/discovery from a long-lived
server task and cancellation/reconnect lifecycle. Adopt that separation, not its
broader process/network privileges. See actual source:
[transport](https://github.com/NousResearch/hermes-agent/blob/main/tools/mcp_tool_transport.py),
[lifecycle](https://github.com/NousResearch/hermes-agent/blob/main/tools/mcp_tool_server_run.py).

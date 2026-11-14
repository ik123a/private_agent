# Slice 2 / A1 Implementation Plan

Scope: A1 only. Stop at checkpoint; A2/live inference requires user continue.
Preserve the dirty checkout, user data, default local_only policy and legacy
provider methods. No commits, publication, dependency additions or model probes.

1. Add provider-neutral request/turn/tool-call contracts and a SQLite capability
   registry keyed by provider AND exact model ID. Unknown stays unknown. Only
   evidence-backed configured/documented/probed tool support enables native tools.
2. Add NVIDIA non-streaming adapter. Environment key precedes existing protected
   configuration. Default documented endpoint is configurable. Do not transmit
   credentials to arbitrary endpoints or follow redirects. Separate reasoning
   from tool arguments, validate complete calls, preserve original IDs.
3. Normalize native and JSON decisions into existing RunEngine/ToolRegistry.
   Persist native assistant/tool messages across approval/resume, not reasoning.
   JSON/schema failure gets one repair attempt, charged to the existing budget.
4. Add deterministic provider policies, default unchanged. Deny unauthorized
   cross-provider fallback and local workspace disclosure before a cloud action.
   Keep UI change limited to explicit policy/consent settings, no redesign.
5. Prove mocked native/JSON requests, schema failures, ID continuity, approvals,
   cancellation, budgets, provider boundaries and secret-safe errors. Run old
   regressions and update handoff. No live requests in A1.

Reference: https://docs.api.nvidia.com/nim/reference/meta-muse-glimmer-30b-infer
documents https://integrate.api.nvidia.com/v1/chat/completions, tools and separate
reasoning_content. This is model-specific evidence, NOT a blanket capability
claim for NVIDIA or any named family. No production model is pre-verified here.

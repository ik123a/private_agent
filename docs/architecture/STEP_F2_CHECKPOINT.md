# Step F2 checkpoint

2026-11-02. Checkpoint reconciliation in the existing dirty checkout. The current
mission supersedes historical routine phase approval pauses. No commits, pushes,
publishing, real-provider inference or user-data migration are authorized.

## Delivered boundary

Production HTML/CSS/JavaScript previews use a cookie-free loopback asset origin
on 127.0.0.2, an opaque sandboxed frame, an integrity-checked trusted renderer,
and QuickJS/WASM in a disposable worker. Guest source runs only in QuickJS.
The finite DOM/event/form/canvas broker validates operations in both the runtime
and renderer. There is no browser-JavaScript fallback or guest module loader.

The parent explicitly requests an immutable version/digest and transfers bounded
source over a nonce/generation/sequence-bound MessageChannel. Code is the default
view; Preview is explicit. Refresh restarts that version. Code, Close, page exit,
errors and resource limits dispose workers/channels/listeners/state. Lazy asset
listeners stop with application shutdown. The main origin retains authenticated
inert source APIs; the asset listener serves only three trusted asset names.

F2 fixes cover saved textarea/select/boolean defaults, form-owned radio state,
button/Enter handling, event propagation and canvas save/restore. Worker asset
startup has a 5-second deadline; the parent API/startup has a 10-second deadline.
Parent heartbeat lease expiry and worker watchdog prevent disconnected active
previews from retaining running content. Flags remain opt-in:
PRIVATE_AGENT_ARTIFACTS_ENABLED and PRIVATE_AGENT_PREVIEWS_ENABLED.

## Evidence reconciliation

The resumed session reported 203 Python passes, one skip, five existing warnings,
57 Node passes and an integrated production browser matrix. Those counts were
not recorded in the latest handoff. The repository had no discoverable durable
full-suite result log/source snapshot proving that exact historical association.
The collected current suite has 204 tests; cache and screenshots postdate the
last F2 source modifications. These timestamps support, but do not prove, the
historical claim.

Fresh verification confirms all production manifest input, asset and lock hashes
match current bytes. A 138-file pre-run SHA256 snapshot is retained in
build/f2-source-snapshot.json; scripts/check_source_snapshot.py verifies it.
Fresh Node run: **57 passed, zero failed**. Log: build/f2-checkpoint-node.log.
The command includes activity/artifact state, protocol/source/form rules and
production VM/policy/probe suites.

Sandboxed Python attempts were interrupted after stalls; a diagnostic isolated
activity test failed with Isolated startup timeout (23.60 seconds). A focused
non-server test passed. These are not successful regression results. The full
checkpoint completed with authorized local loopback access: **203 passed,
1 skipped, 5 existing warnings in 147.21 seconds**. XML: build/f2-checkpoint.xml.
Skip: unavailable Windows symlink creation. Warnings: FastAPI lifecycle and
third-party entry-point deprecations. This includes the production browser
matrix, API/worker startup stalls, disconnect cleanup, visibility signals and
resource-exhaustion checks in test_preview_runtime.py. All 138 source hashes
still matched after completion. Durable counts/hashes:
F2_CHECKPOINT_EVIDENCE.json. git diff --check passed; humanizer retains its
pre-existing 1 insertion/1 deletion. F2 checkpoint is complete within the
documented tested scope; broader security and native visibility claims remain
explicitly excluded. F3 is next, with no routine phase approval pause.

## Visibility and remaining security limits

Headless Edge keeps the fixture tabs visible. The browser test overrides
document.hidden/visibilityState and dispatches visibilitychange to exercise the
actual parent/renderer handlers: callback pause/resume, hidden startup and worker
release. It does **not** verify OS background-tab throttling, suspended machines,
discarded tabs or every browser's scheduling behavior. No manual preview has
been verified in this resumed session; the previously declined startup command
was not retried. Disposable automated fixtures are not a manual-preview claim.

Loopback HTTP/UDP positive-control canaries, absent guest networking globals,
parent/storage isolation, malformed channel messages, heap/stack/CPU/DOM/timer
limits and responsive parent behavior are bounded empirical evidence. They do
not prove universal no-egress or a security certification. External DNS, IPv6,
every network protocol/spoof/flood variant, dependency/VM/browser zero-days,
OS isolation, cross-browser behavior, frozen packaging, multi-process hosting,
unknown/encoded secret detection and real-provider behavior remain unverified.
HTTP CSP alone was insufficient in the earlier native iframe UDP experiment;
the restricted VM remains mandatory. Host shell isolation is not added by F2.

F3 must keep this boundary and the existing source quotas. Renderer-owned chart
and diagram adapters receive closed structured data; guest callbacks remain VM
handles. Source editing belongs to immutable F4 commands, not preview mutation.

# F2 Runtime Investigation And Foundation

2026-11-01. Latest mission authorizes continuous reversible development, including
F2 and justified dependencies. This supersedes routine historical approval stops;
it does NOT authorize weaker isolation, cloud inference or destructive operations.
F2 is IN PROGRESS, not completed. No production preview runtime is enabled.

## Actual Comparison

Reproducible probe: scripts/probe_preview_runtime.py, scripts/preview_probe.
Raw local measurements: F2_PROBE_RESULTS.json. Edge156.0.4314.58, Windows
NT10.0.26300.0, Python3.10.20, Node24.18.0. Temporary loopback servers only; no
application imports, real credentials, provider requests or external canaries.

Both candidates used the same synthetic calculator, expense filter/totals and
sorting Start/Step/Reset/canvas fixtures. Actual browser inputs, clicks, changed
results and nonblank canvas pixels asserted. Both denied parent DOM and storage.
The frame ran sandbox=allow-scripts on127.0.0.2, with parent on127.0.0.1. Asset
requests carried no synthetic parent-host cookie. HTTP instrumentation received
its positive control, then no guest fetch/XHR/beacon traffic for either candidate.

Critical distinction: the conventional iframe sent FOUR STUN UDP packets to the
local UDP canary despite its HTTP connect-src policy. The same VM fixture sent
ZERO UDP packets. This experimentally rejects conventional browser JS plus that
CSP as sufficient for the approved no-egress requirement. It does not prove
every conceivable browser-iframe architecture impossible, or that all VM/broker
network paths are verified. No weakening/fallback is proposed.

Probe VM worker:1,081,969 bytes, SHA256 recorded in build.json/raw results.
Three fresh VM frame starts in one browser with shared caches:293.84-325.52ms.
Native starts:80.01-151.33ms. Calculator input/click-to-DOM p95:VM3.3ms,
native0.2ms over30 programmatic events each. Actual user input/click assertions
also passed. Playwright transport/click timing is separately recorded and is NOT
used to compare engine latency. This tiny fixture sample is not workload-wide
performance, an OS-cold startup benchmark, or future production asset size.

VM capability tests check absent browser/network/filesystem/process globals,
constructor attempts remaining in the guest, rejected module loading, bounded
Promise jobs,32MiB heap allocation refusal, recursion and infinite-loop limits.
Browser tests assert interrupt failure and an intentionally overlong computation
being killed by the3s worker watchdog while the parent stays responsive.

## Decision And Costs

Proceed with the already approved restricted VM direction, NOT a conventional
browser-execution fallback. The interaction/performance evidence justifies the
next finite-broker slice; it does not justify a general browser polyfill or a
production security-sandbox claim.

Conventional iframe: excellent native DOM/forms/libraries/canvas compatibility,
fewer runtime dependencies and broker crossings, but demonstrated UDP egress and
no demonstrated per-guest memory ceiling. Native browser compatibility alone does
not meet this project's policy. Additional OS/network isolation would materially
change architecture and needs separate review if ever proposed.

QuickJS: finite guest authority, explicit heap/stack/interrupt controls and worker
termination fit this policy, at the cost of callback lifetime management, a finite
DOM/timer/canvas facade, parser/broker verification and reduced browser/library
compatibility. No imports, npm/React guest environment, network APIs or host DOM
objects are promised. Windows opaque-origin blob-worker/WASM bootstrap has now
worked in the probe; frozen packaging/cross-browser compatibility remains untested.

Discovered constraints:512KiB stack setting can hit host stack overflow during
recursion in this build.64KiB remains within the approved maximum and produces a
guest failure cleanly. Generic VM result dumping also mishandled Promise values;
the probe returns primitives only and separately bounds VM jobs. Production must
destroy the worker on limit/error, never depend on recycling a poisoned VM.
The bundled browser module needed explicit in-memory WASM and an inert locateFile
fallback (about:blank); no network permission was added to work around bootstrap.

## Dependencies And Reproduction

Probe-only pinned packages: quickjs-emscripten0.32.0, parse58.0.1, css-tree3.2.1,
esbuild0.28.2. package-lock.json includes full transitive versions/integrity hashes.
Install with npm ci --ignore-scripts --no-audit --no-fund in scripts/preview_probe;
run node --test probe.test.mjs policy.test.mjs, then node build.mjs. From repository
root run Python scripts/probe_preview_runtime.py with the existing dev environment.
The scripts start/stop disposable HTTP/UDP servers and browser workers themselves.

Reviewed declared licenses: main packages/QuickJS variants/core/esbuild MIT;
entities8.1.0 BSD-2-Clause; source-map-js1.2.2 BSD-3-Clause; mdn-data2.27.1 CC0-1.0.
No copyleft dependency found in this locked probe. Preserve corresponding license
texts/notices before any production vendoring. No lifecycle scripts were run.
npm audit --omit=dev reported0 vulnerabilities; this is advisory evidence, NOT a
security certification or proof of upstream VM/parser correctness.
Only release-sync code enters the measured worker; debug/async variants installed
by the convenience package are not production dependencies or shipped assets.

Primary sources reviewed: [QuickJS wrapper](https://github.com/justjake/quickjs-emscripten),
[HTML sandbox](https://html.spec.whatwg.org/multipage/iframe-embed-object.html#attr-iframe-sandbox),
[parse5](https://github.com/inikulin/parse5), [CSSTree](https://github.com/csstree/csstree).
Their interfaces informed the probe, not its measured security conclusions.

## Implemented Passive Foundation

- backend/api/preview_assets.py: exact127.0.0.2 authority, loopback peer checks,
  immutable integrity-checked asset allowlist, no source/private/session route,
  no cookies/authentication accepted, exact trusted-script/worker CSP and no-store.
  Factory is NOT registered with main app or started by application lifecycle.
- frontend/preview/protocol.js: nonce/generation/source checks, monotonic sequence,
  bounded source chunks/wire/assembly, digest-before-start, close/verification race
  protection, autonomous idle expiry, fail-closed unknown messages. No application
  API or renderer. Arrays/exotic/accessor values rejected before serialization;
  cumulative wire budget enforced while traversing plain data only.
- frontend/preview/content-policy.js: reviewed-parser injection, inert HTML AST,
  separated scripts/handler descriptors, closed tags/attributes/CSS and resource
  bounds. It creates no DOM and evaluates no scripts. Main UI does not load it.

Fresh independent review found and reproduced sparse-array budget bypass,
per-style-block CSS rule budget reset, and automatic slash redirects. All three
received failing tests then fixes: cumulative pre-serialization budget, one
aggregate stylesheet validation and redirect_slashes=false. Parent additionally
reproduced/fixed silent idle-buffer expiry. These are partial-foundation fixes,
not evidence that the complete future runtime is reviewed or safe.

## Remaining F2 Acceptance

The probe facade is deliberately incomplete. Production VM/DOM/event/canvas/timer
broker, manifest-to-source assembly binding, actual MessageChannel bridge/lifecycle,
resource heartbeat/hidden-tab handling, content-policy worker integration, preview
origin startup/shutdown, trusted assets/licenses and inspector toolbar still need
implementation and adversarial integration tests. Existing capabilities accurately
remain runtime_installed=false and preview_types=[].

Not verified: external/DNS/IPv6/WebTransport canaries, every message-spoof/flood
variant, production widget compatibility, all timer/mutation limits, missing asset
and disconnect integration, live provider behavior, packaging and OS/browser
zero-days. No real-provider smoke authorization inferred. This is not the complete
F2 checkpoint, and no claim is made that the remaining roadmap is complete.

## Session Verification And Changed Files

Fresh baseline:191 passed,1 skipped,5 existing warnings in161.68s.
Final post-review Python suite: **198 passed,1 skipped,5 warnings in126.90s**.
Skip: unavailable Windows symlink creation. Warnings: existing FastAPI lifecycle
and third-party entry-point deprecations. No detected regression in this scope.
Standalone existing activity/artifact plus protocol Node suites: **23 passed**.
Probe/policy Node suites: **18 passed**. Local browser probe:10 explicit interaction/
boundary/liveness cases passed plus HTTP/UDP/cookie assertions. Last rerun uses
the raw results linked above. Syntax, compileall and git diff --check passed;
diff emitted existing CRLF notices. Humanizer retains original1 insertion/1 deletion.
Probe screenshot visually checked; this is not a premium app redesign screenshot.
No real NVIDIA/Ollama/provider capability claim; model request count0.

Production foundations created: backend/api/preview_assets.py;
frontend/preview/protocol.js; frontend/preview/content-policy.js.
Tests created: tests/test_preview_assets.py, tests/test_preview_frontend.py,
tests/preview-protocol.test.cjs.
Probe files created: scripts/probe_preview_runtime.py;
scripts/preview_probe/{package.json,package-lock.json,.gitignore,fixtures.mjs,
candidate.mjs,probe.test.mjs,policy.test.mjs,browser-worker.mjs,frame.js,build.mjs}.
Generated dist/node_modules are local ignored probe outputs, not application
assets. Evidence: F2_PROBE_RESULTS.json and screenshots/f2-probe-native.png,
screenshots/f2-probe-vm.png. Progress/handoff/running/roadmap, spec/plan authorization
headers and REMAINING_DEVELOPMENT_LEDGER.md updated. No existing production module
behavior or user-data/configuration changed in this slice.

Approval blockers: none for the next approved finite-broker implementation slice.
Do not infer approval for a wider capability model, provider inference, different
data retention or deployment. Next executable action: write production broker/
runtime integration tests against the closed spec2A operations, then implement
worker, validated DOM construction and lifecycle before application preview enable.
F3-F5 and advanced harness/feature audit/UI/security roadmap remain outstanding.

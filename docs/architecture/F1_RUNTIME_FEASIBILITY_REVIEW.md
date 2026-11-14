# F1 Runtime Feasibility Review (Non-Executing)

Date: 2026-11-01. Scope: the latest user-approved F1 request permits a comparison
using available source/documentation evidence. No iframe/QuickJS probe, package
download/installation, WASM execution or F2 implementation occurred. The F2
experimental decision gate in the approved specification remains mandatory.

## Evidence Available

- Current security.py: main app Host/Origin/fetch-site checks, singleton session
  cookie and deny-framing headers; the cookie is not separated by application port.
- Current runs/typed tools: bounded execution and approvals govern backend actions;
  no frontend guest is entitled to invoke them. F1 artifact routes serve inert
  JSON/ZIP only and provide no renderer/preview session endpoint.
- Existing shell/activity UI supports real context-panel resizing and bounded
  status projection, not untrusted script isolation. F1's source review uses
  textContent and a native dialog, not innerHTML, iframe, eval or module import.
- Primary reference material reviewed for the specification: WHATWG iframe sandbox;
  W3C CSP3 and WebRTC; quickjs-emscripten memory/stack/interrupt APIs; parse5 and
  css-tree parsing contracts. No new network retrieval was needed for this review.

References (library/platform facts, not proof of our future implementation):
- https://html.spec.whatwg.org/multipage/iframe-embed-object.html#attr-iframe-sandbox
- https://www.w3.org/TR/CSP3/
- https://w3c.github.io/webrtc-pc/
- https://github.com/justjake/quickjs-emscripten
- https://github.com/inikulin/parse5
- https://github.com/csstree/csstree

## Conventional Separate-Origin Browser Iframe

Security isolation: browser same-origin policy/sandbox can separate application
DOM/storage and block specific capabilities. It still needs a genuinely separate
cookie host, correct response CSP, explicit message/source checks and careful
resource/navigation policy. CORS does not prevent outbound requests. Ambient
browser APIs and support-dependent restrictions mean strict no-egress, including
sensitive localhost and non-HTTP channels, is NOT established by configuration
inspection. Browser API monkeypatches are not a substitute for enforced isolation.

Compatibility/interaction: strongest option for native HTML/CSS/DOM/events, forms,
canvas/SVG and existing browser libraries. That compatibility advantage also
enlarges the available API/attack surface. Does not justify dropping restrictions.

Performance: native rendering avoids a guest-to-DOM broker, so it has fewer
application-controlled crossings. No measured startup, latency, memory or denial-
of-service comparison exists here. Do not present an estimated speedup as data.

Maintenance/dependencies: low incremental runtime dependency count; still requires
the isolated-origin server, policies, lifecycle, compatibility/security tests and
browser update qualification. CPU/memory termination of arbitrary guest code is
not the same as terminating one isolated worker. No implementation is built.

Windows: the existing UI/browser tests use Windows Edge. They do NOT establish
separate-loopback-host cookie scope, isolated iframe egress, process assignment,
resource ceilings or packaging behavior. These require the F2 comparison/tests.

## Separate-Origin Confined QuickJS/WASM Worker

Security isolation: guest code can receive a finite capability surface instead
of the browser window. A reviewed broker can mediate DOM operations and guest
runtime APIs can enforce CPU/heap/stack budgets; a worker can be terminated.
However VM/native-WASM/parser/broker/serialization bugs are residual risks; a
library's advertised controls do not prove our wrapper correctly applies them.
The separate origin, CSP and iframe sandbox are additional defenses, not a
complete or experimentally verified sandbox. No direct host objects, network,
filesystem, backend calls, application credentials or privileged messaging may be
exposed. Read-only metadata/source APIs do not supply such guest privileges.

Compatibility/interaction: the approved finite DOM/event/style/canvas contract
could support calculators, filtering dashboards, forms and sorting demonstrations.
This is plausible from the interface, NOT an executed demonstration. It cannot
run arbitrary websites, React/npm applications, ES module imports, network feeds
or unspecified browser APIs. Native chart/diagram libraries stay trusted adapter
implementations in F3, not arbitrary guest imports. No broad DOM polyfill allowed.

Performance: broker serialization and worker scheduling add work; actual asset
size, cold startup, event latency, guest memory behavior and interrupt enforcement
are UNMEASURED. Planned budgets are acceptance criteria, not measurements. F1's
test durations and source-review rendering times are not runtime performance data.

Maintenance/dependencies: greater burden than an ordinary iframe: VM/WASM build
and licenses, parser updates, node/callback lifetime, message serialization,
bounded timer/jobs, broker coverage, policy versioning and Windows packaging.
Only a measured security benefit plus useful fixtures can justify these costs.
F1 installs none of these dependencies. No exact runtime version is guessed here.

Windows: WebAssembly/worker use is a proposed Chromium strategy. Exact Edge
version behavior in an opaque sandbox, trusted blob-worker bootstrap, WASM CSP,
loopback binding and frozen build resources remains untested. Require actual
Windows fixture results before selecting the production runtime/dependency set.

## Conclusion And Mandatory Next Decision

No material blocker to F1's inert, authenticated persistence foundation was found.
That conclusion does not authorize runtime work. QuickJS remains PROVISIONALLY
preferred because the project's stated policy excludes ambient network/host APIs
and needs finite resource control, not because it is simpler or already proven.
A conventional iframe remains the compatibility/maintenance reference design.

Before installing/integrating runtime packages, F2 must be explicitly authorized
after F1 checkpoint approval, run the same interactive fixtures and adversarial
canaries for both options, measure assets/startup/latency, document limits and stop
for the runtime decision. If the finite facade is insufficient, or enforcement/
cost evidence is unfavorable, STOP for a revised compatibility design. Never
weaken isolation or substitute a static preview to claim F2 completion.

F1 properties tested separately in STEP_F1_CHECKPOINT.md do not establish preview
escape resistance, guest network isolation or future VM performance.

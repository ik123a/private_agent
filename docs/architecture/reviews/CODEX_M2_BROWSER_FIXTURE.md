# M2 browser fixture isolation verification

2026-11-15. Bounded verification of `tests/test_m2_real_integration.py` in `D:/Projects/private_agent`. No product code was changed in this follow-up.

## Finding and fixture behavior

`backend.api.main` imports the run store and engine by value from `run_routes`. Patching only `run_routes.store` and `run_routes.engine` therefore leaves the app startup and shutdown handlers using the original aliases. This is a runtime wiring defect in the test fixture: it does not establish that lifespan and request handlers exercise the same per-test database and engine. The existing `tests/conftest.py` already redirects application data and memory to a temporary directory before imports, so this finding does not establish use of the user's real data directory.

The inspected `browser_runtime` fixture supplies the same temporary store and synthetic engine to both modules. Its `CronScheduler` uses that engine and a temporary legacy schedule path; the real startup handler still calls scheduler binding and interrupted-run recovery. Scheduler background startup, plugin initialization, model discovery, and provider dispatch are stubbed. Plugin downloads are disabled. The fixture asserts store/engine identity across startup and routes before the server starts.

Python socket connect, connect-ex, and address-resolution calls accept only loopback destinations during this fixture. Playwright blocks service workers and intercepts browser requests, allowing only the exact ephemeral HTTP origin. The test fails if a browser request targets another origin. These guards apply during the fixture, not as a general claim about every import or every test in the repository.

The real uvicorn lifespan runs. Browser and server cleanup use `finally`; shutdown signals uvicorn, joins its thread, and asserts it stopped. Integration teardown shuts down the synthetic engine and closes the HTTP client. Pytest monkeypatch restores patched globals and sockets after dependent fixtures tear down. The focused browser scenario creates one durable queued child and verifies the fixture model-call list remains empty.

## Verification

Fresh focused command, using the existing Windows Python environment and approved execution outside the restricted sandbox for Windows asyncio:

`python -m pytest tests/test_m2_real_integration.py::test_browser_flow_real_loopback -q`

Result: **1 passed, 6 warnings in 31.43s**, exit 0. Warnings concern existing FastAPI event and websockets deprecations. The browser test executed; it was not skipped. No installation, cloud-provider execution, or product modification was needed.

The module contains all **15** existing async test functions, including the additional exhausted-parent idempotency scenario and the real browser scenario. The current file matches `HEAD` exactly; this follow-up made no test-source edits and weakened no assertions or skip conditions. `git diff --check -- tests/test_m2_real_integration.py` exited 0. Source SHA-256 before and after verification: `9E9DD993FFEE922C2FCE82D5BFE7E7B1346E244D61CA933503E35E27CCAF2D0E`.

The coordinator owns fresh full-module and broader regression results. The earlier combined suite result is not substituted for that verification. This focused result does not certify live model providers, actual plugin downloads, scheduler dispatch, or the complete milestone acceptance gate.

## Evidence limits

The graph was consulted at Verify tier. The available `private_agent` graph identifies the Desktop path and generation `2026-10-31T15:47:32Z`; its startup symbol is older than the current source. Coverage reports the integration test, conftest, and run routes as `not_tracked`, and main/scheduler as `metadata_changed`. Exact current source was therefore read for the material fixture, lifespan, route-global, scheduler, and shutdown claims. The graph was not treated as current completeness evidence.

Owned follow-up files were this note and the integration test for inspection only. Other agents' changes, the dirty tree, and humanizer were preserved. No commits or remote actions were performed.

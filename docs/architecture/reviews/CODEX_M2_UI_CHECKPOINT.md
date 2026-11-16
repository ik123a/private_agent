# M2 child creation UI regression checkpoint

2026-11-15. Bounded correction in `D:/Projects/private_agent`.

The repaired twelve-control audit had retained the legacy `showSpawnSubagentModal` handler after the native delegation button switched to `submitSubagentChild()`. It therefore counted eleven controls, although the replacement control was present. The audit now recognizes the current handler and retains its expected total of twelve; disabled controls still require an explanation and no click handler.

The native button previously said `Start child worker`, but its default handler posts child creation to `/api/runs/{parent_id}/children`. The current handler explicitly reports that creation starts no inference. The label is now `Create child`. The button attributes, styles, handler, and runtime behavior are unchanged. A separate regression check verifies the creation button's binding and visible creation-only label.

## Verification

- Baseline: `node --test tests/repair-round1.test.cjs` reproduced eight passing cases and the control-audit failure (`11 !== 12`).
- RED after updating the audit and adding the label check: nine passed, one failed, exit 1. The failure identified actual `Start child worker` versus expected `Create child`.
- GREEN after the label-only correction: all nine `tests/*.test.cjs` modules passed, **65 cases, zero failures**, exit 0. This includes the child-history/delegation behavior checks.
- `git diff --check -- frontend/index.html tests/repair-round1.test.cjs` returned exit 0; Git reported only its existing LF-to-CRLF normalization notices.
- Initial restricted `C:/Users/SKV/.conda/envs/py310/python.exe -m pytest tests/test_repair_frontend.py -q -p no:cacheprovider`: one passed, one failed in 36.35 seconds, exit 1. The Node wrapper passed; `test_isolated_repair_browser` failed before browser interaction with `Disposable backend startup timeout`.
- The same focused Python command with approved local-process permissions: **two passed in 44.61 seconds**, exit 0. This exercised the disposable local backend and headless browser with synthetic inference; external requests were blocked by the smoke fixture. The startup timeout was environmental, rather than a Node contract failure.
- Process inspection distinguished this retry's parent/child process chain from the coordinator's concurrent integration fixture. A guarded cleanup stopped nothing because the completed retry had already exited; no unrelated process was terminated.

## Evidence and limits

The coordinator supplied Verify-tier graph evidence for `private_agent`, generation `2026-10-31T15:47:32Z`, with stale/partial coverage for `frontend/index.html` and no tracked evidence for this test file. Exact bounded current source was read for the button, audit, and `submitSubagentChild` implementation rather than treating the older graph as complete. This checkpoint does not certify all M2 behavior or live providers.

Owned changes are `tests/repair-round1.test.cjs`, the label of `subagentDelegateBtn` in `frontend/index.html`, and this report. Other agents' work and the existing dirty tree were preserved. No commits, installs, publishing, cloud calls, or runtime edits were made.

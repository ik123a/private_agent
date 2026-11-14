# DEEPSEEK — M2 subagent-history UI (deepseek flash scope)

Date: 2026-11-11. Scope owner: `frontend/app.js` `loadSubagentsList` only, `tests/subagent-history-ui.test.cjs`, this report. Nothing else was edited.

## Relocation gate

`C:\Users\SKV\Desktop\private_agent` was proven **not** a junction on three independent checks: `fsutil reparsepoint query` returned `Error 4390` (not a reparse point), `Get-Item -Force` reported `Attributes: Directory` with empty `LinkType`/`Target`, and `fsutil file queryfileid` returned different file IDs for the same file through both paths (`…007c00000009b764` vs `…00030000001f5672`). `dir /al C:\Users\SKV\Desktop` lists sibling junctions (`BioShield-Agent`, `Code_And_Notebooks`, `odysseus_source`, `Projects`, `taste-skill-source`) but not `private_agent`.

A full comparison showed the two trees were byte-identical at that moment (13,792 files each, zero path asymmetry, `diff -rq --exclude=.git` differing only in `.freebuff/project-id`), so no work was at risk. The user then explicitly directed: leave the desktop folder untouched, treat `D:\Projects\private_agent` as authoritative. This report records that the gate did **not** pass as specified; work proceeded under that explicit directive.

Subsequent coordinator verification (`docs/architecture/reviews/COORDINATOR_M2_HISTORY_REVIEW.md`) records that relocation is now complete: the desktop path is a junction to `D:\Projects\private_agent` and both aliases identify the same directory. The edge-case pass below ran entirely under `D:\Projects\private_agent`.

## Exact change (single function)

`frontend/app.js` `window.loadSubagentsList` (line 4885) — old body 28 lines, replaced in one hunk. No other function, style, markup, dependency or backend file changed.

Behaviour now:

- **Normalisation**: non-object/array entries are skipped individually; every rendered value is typed-checked (`role`, `prompt`, `status`, `original_status`, `logs`).
- **Historical records**: `history_only === true` renders a muted card (`data-history-only="1"`, `opacity:0.75`) plus an escaped note `Historical (was running) - not executing`; the note includes `(was <original_status>)` only when the projected status differs.
- **Historical running → paused**: `history_only && status === 'running'` projects to `paused`, amber badge; it is never counted as active.
- **Active workers**: `active = !historyOnly && status === 'running'`, blue badge, counted in `#activeSubagentsCount`.
- **Unknown statuses**: anything outside `running|completed|failed|paused|killed` (or non-string/empty) becomes `unknown` with a neutral slate badge; the raw value is discarded rather than rendered.
- **Untrusted text**: `role`, projected `status`, `prompt` and last log line all pass through the existing `escapeHtml`. Status is no longer interpolated raw into text or inline style.
- **Malformed fields**: missing prompt → `No prompt recorded.`; non-array/empty `logs` → `Initialized` (`No saved log entries.` when historical); missing role → `Unnamed worker`. A bad record cannot blank the list.
- **Load states**: non-OK response, rejected fetch, non-JSON and non-array `subagents` all produce `Subagent history could not be loaded. Check the backend and try again.` and set the count to `—`; empty successful list keeps `No subagents currently spawned.`; a list whose records are all unreadable says `No readable subagent records available.`
- **No actions**: no resume/follow-up/spawn controls are rendered per entry, because no durable backend bridge exists yet.

Styling preserved: same `.subagent-card` / `.badge` classes, same inline 12px/11px/10px + opacity scale and the existing GitHub-palette colours; `style.css` untouched.

## Tests

`tests/subagent-history-ui.test.cjs` (14 tests: 8 from the first pass, 6 added in the edge-case pass). Follows the repo convention from `tests/repair-round1.test.cjs`: `vm` extracts the real `escapeHtml` and `loadSubagentsList` from `frontend/app.js` and runs them against stubbed `document`/`fetch`, so the shipped source is what is exercised.

Commands (run from `D:\Projects\private_agent`):

| Stage | Command | Result |
|---|---|---|
| RED | `node --test tests/subagent-history-ui.test.cjs` | exit 1, **6 failed / 2 passed** (`build/subagent-history-ui-red.log`) |
| GREEN | `node --test tests/subagent-history-ui.test.cjs` | exit 0, **8 passed / 0 failed** (`build/subagent-history-ui-green.log`, `ℹ tests 8`, `ℹ pass 8`, `ℹ fail 0`) |
| Edge pass, unchanged code | `node --test --test-reporter=spec tests/subagent-history-ui.test.cjs` | exit 0, **14 passed / 0 failed** (`build/subagent-history-ui-edge.log`, `ℹ tests 14`, `ℹ pass 14`, `ℹ fail 0`) |
| Syntax, edge pass | `node --check frontend/app.js` | `SYNTAX_OK` |
| Syntax | `node --check frontend/app.js` | `SYNTAX_OK` |

RED failures were: historical running counted/rendered as active; unknown status rendered raw and blue; malformed `prompt`/`logs` throwing and hiding valid entries; failed/malformed load producing an empty silent list; all-historical list claiming "No subagents currently spawned"; count typed as number instead of string.

**Disclosed test correction:** one assertion in the unknown-status test originally expected the raw status to be re-rendered escaped (`&lt;img`). The shipped behaviour discards unknown status text entirely, which is the safer fallback, so that assertion was wrong; I removed only that line. Escaping is still asserted for role, prompt and log in its own test, and was re-confirmed by the render sample below. No other assertion was relaxed.

## Requirement evidence

| # | Requirement | Evidence |
|---|---|---|
| 1 | history_only visibly historical | muted card + `Historical (was running) - not executing`; test 1, 6 |
| 2 | historical running shown paused, never executing | status projection to `paused`, excluded from active count; test 1 |
| 3 | active workers distinguishable | blue `running` badge + count; test 1 (`count=1` with one live one historical) |
| 4 | unknown status safe fallback | neutral `unknown`, raw value dropped; test 2 |
| 5 | role/status/prompt/log untrusted | test 4 + render sample showing `&lt;b&gt;`, `&lt;script&gt;`, `&lt;img` and no raw tags |
| 6 | malformed records don't hide valid ones | test 3 (null, string, missing prompt, non-array logs) |
| 7 | no historical resume/follow-up affordance | test 7 asserts no `<button>` and no resume/follow-up text |
| 8 | accurate empty/failed states | test 5 (reject / non-array / `ok:false`) and test 6 (empty vs all-historical) |

Render sample (in-process, not a browser): 4 records → `count=1`; historical `paused` amber with note; live `running` blue; `exploded` → `unknown` slate; hostile role/prompt/log fully escaped, `raw <script> present: false`.

## Edge-case coverage (second pass, 2026-11-11)

Each listed edge case was probed with a new test **before** any code change. All six new tests passed against the unmodified function, so **no defect was reproduced and `loadSubagentsList` was not modified in this pass**. No controls or features were added.

| Edge case | Test | Outcome |
|---|---|---|
| 1. All records malformed | `a list whose records are all unreadable reports that state` | `No readable subagent records available.`, no cards, count `0` |
| 2. Missing/malformed role, prompt, logs, original_status | `malformed role, prompt, logs and original_status keep valid neighbours intact` | `Unnamed worker` / `No prompt recorded.` / `Initialized`; the valid `running` neighbour still renders and is counted (`1`) |
| 3. Unknown historical status | `unknown historical statuses stay neutral and are never counted active` | badge `unknown` (slate, not active blue), `Historical (was quarantined) - not executing`, count `0` |
| 4. original_status markup | `original_status cannot inject markup into the historical note` | raw `<img` absent; note renders as `Historical (was &lt;img …` |
| 5. Missing count/container | `a missing count element still renders the list without throwing`; `missing count and container elements are tolerated together` | list renders when only the count is absent; no uncaught error when both are absent |

Earlier guards already covered part of cases 2 and 5 (mixed-list malformed prompt/logs, and missing container). The additions close the remaining gaps: all-unreadable list, non-string `role`/`original_status`, unknown **historical** status, markup in `original_status`, and a missing count element.

Deliberate strictness, recorded for review: `history_only` is compared with `=== true`, so a non-boolean truthy value is treated as a current record. The coordinator contract specifies boolean `True` from the projection, and no test demonstrates a real defect, so this was left unchanged rather than widened.

## Backend-contract integration test (2026-11-11)

`tests/test_subagent_history_contract.py` (7 tests) closes the gap between the backend projection and this renderer. It builds synthetic cold history in a temporary store, points `SubagentManager.STORE_PATH` at it, obtains the payload from the **real** `SubagentManager.list_all()`, and feeds exactly that payload — no hand-written substitute — to the real `loadSubagentsList` extracted from `frontend/app.js`.

| Test | Covers |
|---|---|
| `test_real_projection_marks_cold_records_historical` | cold `running` → `status: paused`, `history_only: true`, `original_status: running`; in-memory worker stays `history_only: false` / `running` |
| `test_bad_and_hostile_cold_records_survive_projection` | hostile and malformed cold records retained by the projection; missing status → `unknown` |
| `test_renderer_projects_history_and_counts_only_active_workers` | count `1`; historical card `paused` + `Historical`; active card `running` with no historical note |
| `test_renderer_treats_backend_unknown_status_as_neutral` | `quarantined` and a missing status both render `unknown`, never active blue |
| `test_renderer_escapes_hostile_backend_text` | backend-supplied `<script>`/`<b>`/`<img>` appear only as `&lt;…` entities |
| `test_renderer_keeps_valid_neighbours_when_fields_are_malformed` | non-string role/prompt/logs degrade to placeholders while every valid neighbour still renders; no `<button>` |
| `test_browser_drawer_smoke_uses_backend_payload` | real `index.html` + `app.js` + CSS in headless Chromium, `/api/**` routed to the backend-produced payload |

Provider execution stayed disabled throughout: the active worker is constructed as a `SubagentInstance` and inserted into `_agents`; `spawn()` (which would create a model task) is never called.

Commands and results:

| Command | Result |
|---|---|
| `python -m pytest tests/test_subagent_history_contract.py -q` | exit 0, **7 passed** in 5.94s |
| `node --test tests/subagent-history-ui.test.cjs` | exit 0, **14 passed / 0 failed** |
| `node --check frontend/app.js` | `SYNTAX_OK` |

No frontend defect was reproduced, so `loadSubagentsList` was **not** modified (`frontend/app.js` md5 `a5002305c1eab3a7988c65d18344d787`, unchanged since the first pass). One test-expectation error was corrected during the run: the malformed cold record's non-string role renders under the `Unnamed worker` placeholder, so the test must search that label rather than the stored role; the renderer was correct.

### Browser evidence (bounded, offline)

The smoke test actually ran headless Chromium (bundled build, else `msedge`) against `http://127.0.0.1:<ephemeral>/index.html` served from `frontend/`, with `page.route('**/api/**')` fulfilling `/api/subagents/list` with the backend-produced payload. It asserted count `1`, `Historical` and `paused` present, no raw `<script`, and that the historical badge's **computed** `backgroundColor` differs from the live badge's — the distinction survives real CSS, not just string comparison. This is automated browser evidence, not a manual visual review: no screenshot, no desktop session, no layout/contrast inspection.

## Remaining limitations

- **Browser evidence is automated and bounded.** The headless smoke checks count, labels, escaping and computed badge colour from real CSS; it does not cover layout, overflow, contrast, focus states or theme switching, and is not a manual visual review.
- **Backend persistence blockers remain open (backend scope).** `list_all()` now projects `history_only`/`original_status` and maps cold `running` → `paused`, so the historical branch is reachable. The coordinator's review records separate P1 defects in `backend/core/subagents.py` (`_load_history` dropping malformed/duplicate cold entries before `_persist`, and overwriting after a failed corrupt-store backup). This contract test verifies the projection → renderer path only; it does not certify durable preservation.
- **No durable resume/follow-up** exists; the UI deliberately offers nothing. `send_message` still resumes only in-memory agents.
- Malformed records are skipped without an inline "unreadable record" placeholder; only the all-unreadable case is summarised.
- Count shows `—` on load failure — a UI convention, not a backend signal.
- Prompt preview still truncates at 80 characters (unchanged behaviour).
- `frontend/app.js` already carried substantial uncommitted changes before this task (73 diff hunks against `HEAD` from earlier rounds). They are preserved; this edit is the single hunk containing `loadSubagentsList`, verified by `git diff -U0` (removed lines are exactly the old function body).

## Backend / coordinator dependency

`SubagentManager` now emits `history_only` and `original_status` and projects cold `running` records to `paused` via `_project_cold_record`, so the drawer's historical branch is reachable in the product and is verified contract-to-renderer above. Remaining backend work is the coordinator's documented P1 history-preservation set (retaining malformed/duplicate cold records, fail-closed corrupt-store backup). Nothing further is required from this frontend function for the projection to display correctly.

## Compliance

Only `frontend/app.js`, `tests/subagent-history-ui.test.cjs` and this report were touched. No other frontend function, stylesheet, dependency, backend file, shared ledger, `SESSION_HANDOFF.md` or `IMPLEMENTATION_PROGRESS.md` modification. Humanizer and existing streaming/artifacts/MCP/scheduling behaviour untouched. No cloud calls, installs, secrets or user-data changes, no permission changes, no commits, pushes or publishing. Two log files were written under the gitignored `build/` directory as RED/GREEN evidence.

Graph/index tooling was unavailable this round; all work used direct exact-source reads plus ripgrep fallback.

## Exact next action

Coordinator: land the `history_only`/`original_status` projection in `backend/core/subagents.py` (Gemini scope), then exercise this drawer against a real cold `subagents.json` to confirm historical cards appear. Do not add resume/follow-up buttons until a durable child bridge exists.

---

## Durable delegation UI (M2 integration round, 2026-11-12)

Frontend side of the shared contract. Files touched: `frontend/app.js` (subagent drawer/spawn/list/control functions only), `frontend/index.html` (subagent drawer markup only), `tests/subagent-history-ui.test.cjs`, `tests/test_subagent_durable_ui_contract.py`, this report. Backend and stylesheets were read only.

### Delivered flow

- **Parent selection** — `loadSubagentParents()` reads `GET /api/runs` and keeps only eligible roots: `state === 'PAUSED'`, no `parent_id`, no `worker`, at least 2 model calls, at least 1s of unused time. The select lists goals; `subagentParentChanged()` shows the inherited model and routing plus available/reversed calls and remaining seconds.
- **Prerequisite** — with no eligible parent the select is disabled with `No eligible paused parent run`, the info line explains `Pause a root run from the Runs panel first…`, the delegate button is disabled, and nothing is fetched, started or invented.
- **Delegation** — `submitSubagentChild()` POSTs `/api/runs/{parent_id}/children` with exactly `key, role, goal, max_model_calls, max_seconds`; `showSpawnSubagentModal()` uses the compatibility route `/api/subagents/spawn` with exactly `parent_id, key, role, prompt, max_model_calls, max_seconds`. No model, routing, fallback or authority field is ever sent.
- **Bounded budget** — calls default 2 (clamped 1–100) and seconds default 60 (clamped 1–3600). `owned_paths`/`required_fields` are not exposed in the drawer, so backend defaults apply.
- **Idempotent retries** — one key per request signature `endpoint|parent|role|goal`, generated once and reused on retry; success (201/200) clears it; editing parent, role, task or endpoint rotates it.
- **Responses** — 201 `{child, created:true}` → `Created child <id>. It is queued for the existing run controls; creation alone starts no inference.`; 200 / `created:false` → `Reused existing child <id> — this request key was already delegated.`; non-2xx → `Delegation failed: <detail> Retrying reuses the same request key.` No success text on failure.
- **List** — `loadSubagentsList()` consumes `GET /api/subagents/list` and splits on `durable === true`. Durable entries render real run status (uppercased), role, task, run id, last log and result; legacy entries render the preserved history contract (historical running → paused, `Historical - not executing`, no controls). The swarm badge counts only active durable states.
- **Cancellation** — `cancelSubagentChild()` sends `DELETE /api/subagents/{id}` and is rendered only for non-terminal durable workers. A refusal (e.g. 409 for history) surfaces `Cancel refused: <detail>` and never claims success.
- **No unsupported actions** — no resume or follow-up affordance is rendered anywhere.

### Defects reproduced and fixed this round

1. **Unknown durable status rendered as its raw text** (escaped but mislabelled, e.g. `&lt;IMG SRC=X&gt;`). Regression test asserted a neutral fallback; fix maps any status outside the known run states to `UNKNOWN` with the slate badge.
2. **Parent info empty when the DOM had not auto-selected a value.** Fix defaults `select.value` to the first eligible parent when the previous selection is gone.

Both were caught by tests written first; no assertion was relaxed.

### Test-side corrections (disclosed)

- Retry test refills role/task after a successful submit, because success clears the form by design.
- Contract test asserts the rendered `cancelSubagentChild('w1')` handler instead of a URL the card never prints.
- Browser test blocks service workers (`new_context(service_workers='block')`), because the registered `sw.js` bypassed Playwright routing and produced 404s.

### Exact results

| Command | Result |
|---|---|
| `node --test tests/subagent-history-ui.test.cjs` | exit 0, **19 passed / 0 failed** |
| `python -m pytest tests/test_subagent_durable_ui_contract.py -q` | **2 passed, 1 skipped** (8.19s) |
| `node --check frontend/app.js` | `SYNTAX_OK` |

### Evidence separation

- **DOM-stub (mocked contract):** all 19 Node tests extract the real functions from `frontend/app.js` and run them in `vm` with stubbed `document`/`fetch`.
- **Browser (mocked contract):** headless Chromium against the real `index.html`, `app.js` and CSS, with `page.route('**/api/**')` serving contract payloads: parent option present, inherited-model line rendered, delegate POST containing only the allowed keys, zero buttons on the legacy card, and the cancel click issuing `DELETE /api/subagents/w1`.
- **Actual integration: NOT RUN.** `POST /api/runs/{parent_id}/children` does not exist in `backend/api/run_routes.py` yet, so the presence probe skips with an explicit reason instead of passing. `GET /api/subagents/list` still returns only legacy records (no `durable` entries), and durable semantics of the existing `DELETE /api/subagents/{id}` are unverified.

### Limitations

- The live flow is unverified end to end until the coordinator lands the child route and the durable list projection; this report makes no integration claim.
- Durable state labels assume the contract's run-state vocabulary; an unexpected status now shows `UNKNOWN` rather than guessing.
- `owned_paths`/`required_fields` and approval flows are not exposed in the drawer; creation does not start inference, so starting a child still requires the existing run controls.
- No full regression suite was run (coordinator runs the combined checkpoint). Humanizer and other workers' files untouched.

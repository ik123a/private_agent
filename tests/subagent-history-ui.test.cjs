const test = require('node:test'), assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const source = fs.readFileSync('frontend/app.js', 'utf8');

function fragment(re, label) {
  const m = source.match(re);
  assert.ok(m, 'missing source fragment: ' + label);
  return m[0];
}
const ESCAPE = fragment(/function escapeHtml\(value\) \{[^]*?\n\}/, 'escapeHtml');
const START = source.indexOf('const SUBAGENT_TERMINAL_STATES');
assert.ok(START > 0, 'subagent delegation block missing');
const LIST_AT = source.indexOf('window.loadSubagentsList = async function', START);
assert.ok(LIST_AT > START, 'loadSubagentsList missing');
const BLOCK = source.slice(START, source.indexOf('\n};', LIST_AT) + 3);

function harness() {
  const state = { fetchImpl: null, calls: [], toasts: [] };
  const els = {};
  const make = id => (els[id] = els[id] || { id, value: '', innerText: '', innerHTML: '', disabled: false, focus() {} });
  const scope = {
    window: {}, console,
    document: { getElementById: id => els[id] || null },
    fetch: (...args) => state.fetchImpl(...args),
    apiFetch: async (url, options) => {
      const response = await state.fetchImpl(url, options);
      let data = {};
      try { data = await response.json(); } catch (e) { data = {}; }
      if (!response.ok) throw new Error((data && (data.detail || data.error)) || ('HTTP ' + response.status));
      return data;
    },
    showToast: message => state.toasts.push(message)
  };
  vm.createContext(scope);
  vm.runInContext(ESCAPE, scope);
  vm.runInContext(BLOCK, scope);
  return { scope, state, els, make };
}

function respond(status, payload) {
  return async () => ({ ok: status >= 200 && status < 300, status, json: async () => payload });
}
function routes(map, fallbackStatus = 404) {
  return async (url, options) => {
    const method = (options && options.method) || 'GET';
    const key = method + ' ' + String(url).split('?')[0];
    if (map[key]) {
      if (typeof map[key] === 'function') {
        const res = await map[key](url, options);
        if (res && typeof res.json === 'function') return res;
        const status = (res && res.status) || 200;
        return { ok: status >= 200 && status < 300, status, json: async () => (res && res.body) };
      }
      return { ok: map[key].status < 300, status: map[key].status, json: async () => map[key].body };
    }
    return { ok: false, status: fallbackStatus, json: async () => ({ detail: 'not found' }) };
  };
}
const parent = { id: 'parent-1', goal: 'Parent goal', state: 'PAUSED', model: 'ollama/fixture',
  routing_policy: 'local_only', max_model_calls: 6, max_seconds: 120, elapsed_seconds: 10,
  delegated_model_calls_reserved: 0 };
const durable = { id: 'w1', run_id: 'run-abcdef12', parent_id: 'parent-1', role: 'Reporter',
  prompt: 'inspect the build', status: 'RUNNING', durable: true, history_only: false,
  logs: ['started'], result: null };
const legacy = { id: 'legacy1', role: 'Old worker', prompt: 'saved task', status: 'running',
  history_only: true, logs: ['saved'] };

async function renderList(t, list, runList = [parent]) {
  const h = harness();
  h.state.fetchImpl = routes({
    'GET /api/subagents/list': { status: 200, body: { subagents: list } },
    'GET /api/runs': { status: 200, body: { runs: runList } }
  });
  h.make('activeSubagentsCount'); h.make('subagentsListContainer');
  await h.scope.window.loadSubagentsList();
  return h;
}
const card = (html, needle) => {
  const found = html.split('<div class="subagent-card"').find(part => part.includes(needle));
  assert.ok(found, 'no card containing ' + needle);
  return found;
};

test('durable workers render their actual uppercase run status and cancel affordance', async () => {
  const h = await renderList(null, [durable, legacy]);
  const html = h.els.subagentsListContainer.innerHTML;
  const durableCard = card(html, 'Reporter');
  assert.match(durableCard, /data-durable-worker="1"/);
  assert.match(durableCard, />RUNNING</);
  assert.match(durableCard, /cancelSubagentChild\('w1'\)/);
  assert.match(durableCard, /Durable · run run-abcd/);
  assert.equal(h.els.activeSubagentsCount.innerText, '1');
});

test('terminal durable workers expose no cancel control', async () => {
  for (const status of ['COMPLETED', 'CANCELLED', 'FAILED']) {
    const h = await renderList(null, [Object.assign({}, durable, { status })]);
    const html = h.els.subagentsListContainer.innerHTML;
    assert.doesNotMatch(html, /cancelSubagentChild/, status);
    assert.equal(h.els.activeSubagentsCount.innerText, '0', status);
  }
});

test('legacy history stays separate, is never counted and offers no controls', async () => {
  const h = await renderList(null, [durable, legacy]);
  const html = h.els.subagentsListContainer.innerHTML;
  assert.match(html, /Durable children \(1\)/);
  assert.match(html, /Legacy history — not durable/);
  const legacyCard = card(html, 'Old worker');
  assert.match(legacyCard, /data-history-only="1"/);
  assert.match(legacyCard, /Historical - not executing/);
  assert.doesNotMatch(legacyCard, /<button/);
  assert.match(legacyCard, />paused</);
  assert.equal(h.els.activeSubagentsCount.innerText, '1');
});

test('unknown and malformed durable statuses fall back to a neutral label', async () => {
  const h = await renderList(null, [
    Object.assign({}, durable, { id: 'w2', role: 'Odd', status: '<img src=x>' }),
    Object.assign({}, durable, { id: 'w3', role: 'Blank', status: null })
  ]);
  const html = h.els.subagentsListContainer.innerHTML;
  assert.doesNotMatch(html, /<img src=x/);
  assert.match(card(html, 'Odd'), />UNKNOWN</);
  assert.match(card(html, 'Blank'), />UNKNOWN</);
});

test('role, prompt, log and result values are escaped for durable and legacy cards', async () => {
  const h = await renderList(null, [
    Object.assign({}, durable, { role: '<b>evil</b>', prompt: '<script>bad()</script>',
      logs: ['<img src=x>'], result: '<svg onload=1>' }),
    Object.assign({}, legacy, { role: '<i>old</i>', prompt: '<script>old()</script>', logs: ['<img src=y>'] })
  ]);
  const html = h.els.subagentsListContainer.innerHTML;
  assert.ok(!html.includes('<script'));
  assert.ok(!html.includes('<b>evil'));
  assert.ok(!html.includes('<img src='));
  assert.ok(!html.includes('<svg'));
  assert.match(html, /&lt;b&gt;evil&lt;\/b&gt;/);
  assert.match(html, /&lt;i&gt;old&lt;\/i&gt;/);
});

test('malformed entries never hide valid neighbours', async () => {
  const h = await renderList(null, [null, 'x', { id: 'w4', durable: true, status: 'QUEUED' },
    Object.assign({}, legacy, { role: 42, prompt: null, logs: 'not-an-array' })]);
  const html = h.els.subagentsListContainer.innerHTML;
  assert.match(html, /Unnamed worker/);
  assert.match(html, /No task recorded/);
  assert.match(html, /No prompt recorded/);
  assert.match(card(html, 'data-durable-worker'), />QUEUED</);
});

test('failed load reports unavailability and an unknown count', async () => {
  const h = harness();
  h.state.fetchImpl = async () => { throw new Error('offline'); };
  h.make('activeSubagentsCount'); h.make('subagentsListContainer');
  await h.scope.window.loadSubagentsList();
  assert.match(h.els.subagentsListContainer.innerHTML, /Workers unavailable: offline/);
  assert.equal(h.els.activeSubagentsCount.innerText, '—');
});

test('empty list states both sections accurately', async () => {
  const h = await renderList(null, []);
  const html = h.els.subagentsListContainer.innerHTML;
  assert.match(html, /No durable child workers yet\./);
  assert.match(html, /No legacy worker history\./);
  assert.equal(h.els.activeSubagentsCount.innerText, '0');
});

test('only paused root runs with budget and time left are eligible parents', async () => {
  const h = harness();
  h.state.fetchImpl = routes({ 'GET /api/runs': { status: 200, body: { runs: [
    parent,
    Object.assign({}, parent, { id: 'running', state: 'RUNNING' }),
    Object.assign({}, parent, { id: 'child', parent_id: 'parent-1' }),
    Object.assign({}, parent, { id: 'worker', worker: { role: 'x' } }),
    Object.assign({}, parent, { id: 'plan', mode: 'plan' }),
    Object.assign({}, parent, { id: 'broke', max_model_calls: 1 }),
    Object.assign({}, parent, { id: 'spent', max_seconds: 10, elapsed_seconds: 10 })
  ] } } });
  h.make('subagentParentSelect'); h.make('subagentParentInfo'); h.make('subagentDelegateBtn');
  await h.scope.window.loadSubagentParents();
  assert.deepEqual(h.scope.window.subagentDelegation.parents.map(run => run.id), ['parent-1']);
  assert.match(h.els.subagentParentInfo.innerText, /Inherits ollama\/fixture · local_only/);
  assert.match(h.els.subagentParentInfo.innerText, /6 model calls available/);
  assert.match(h.els.subagentParentInfo.innerText, /110s remaining/);
});

test('no eligible parent explains the prerequisite and disables delegation', async () => {
  const h = harness();
  h.state.fetchImpl = routes({ 'GET /api/runs': { status: 200, body: { runs: [] } } });
  h.make('subagentParentSelect'); h.make('subagentParentInfo'); h.make('subagentDelegateBtn');
  await h.scope.window.loadSubagentParents();
  assert.match(h.els.subagentParentInfo.innerText, /Pause an execution task in Agent Workspace/);
  assert.match(h.els.subagentParentSelect.innerHTML, /No eligible paused parent run/);
  assert.equal(h.els.subagentParentSelect.disabled, true);
  assert.equal(h.els.subagentDelegateBtn.disabled, true);
  assert.deepEqual(h.scope.window.subagentDelegation.parents, []);
});

function form(h, values = {}) {
  const select = h.make('subagentParentSelect');
  const role = h.make('subagentRoleInput');
  const goal = h.make('subagentGoalInput');
  const calls = h.make('subagentCallsInput');
  const seconds = h.make('subagentSecondsInput');
  h.make('subagentDelegateStatus'); h.make('subagentDelegateBtn');
  select.value = values.parent || 'parent-1';
  role.value = values.role || 'Reporter';
  goal.value = values.goal || 'inspect the build';
  calls.value = values.calls === undefined ? '2' : String(values.calls);
  seconds.value = values.seconds === undefined ? '60' : String(values.seconds);
  return { select, role, goal, calls, seconds };
}

test('delegation body carries only the allowed fields and the primary route', async () => {
  const h = harness(); form(h);
  const seen = [];
  h.state.fetchImpl = async (url, options) => {
    seen.push({ url, body: JSON.parse(options.body) });
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    return respond(201, { child: { id: 'child-1' }, created: true })();
  };
  await h.scope.window.submitSubagentChild();
  const delegation = seen.find(entry => entry.url.includes('/children'));
  assert.ok(delegation, 'primary child route not called');
  assert.equal(delegation.url, '/api/runs/parent-1/children');
  assert.deepEqual(Object.keys(delegation.body).sort(),
    ['goal', 'key', 'max_model_calls', 'max_seconds', 'role']);
  assert.match(h.els.subagentDelegateStatus.innerText, /Created child child-1/);
  assert.match(h.els.subagentDelegateStatus.innerText, /creation alone starts no inference/);
});

test('compatibility spawn body uses parent_id and prompt with the same allowlist', async () => {
  const h = harness(); form(h);
  const seen = [];
  h.state.fetchImpl = async (url, options) => {
    seen.push({ url, body: JSON.parse(options.body) });
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    return respond(201, { child: { id: 'child-2' }, created: true })();
  };
  await h.scope.window.showSpawnSubagentModal();
  const spawn = seen.find(entry => entry.url === '/api/subagents/spawn');
  assert.ok(spawn, 'compatibility spawn route not called');
  assert.deepEqual(Object.keys(spawn.body).sort(),
    ['key', 'max_model_calls', 'max_seconds', 'parent_id', 'prompt', 'role']);
  assert.equal(spawn.body.parent_id, 'parent-1');
  assert.equal(spawn.body.prompt, 'inspect the build');
});

test('retries reuse the request key and success rotates it', async () => {
  const h = harness(); const fields = form(h);
  const keys = [];
  let fail = true;
  h.state.fetchImpl = async (url, options) => {
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [parent] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    keys.push(JSON.parse(options.body).key);
    if (fail) { fail = false; throw new Error('synthetic network failure'); }
    return respond(201, { child: { id: 'child-9' }, created: true })();
  };
  await h.scope.window.submitSubagentChild();
  assert.match(h.els.subagentDelegateStatus.innerText, /Retrying reuses the same request key/);
  await h.scope.window.submitSubagentChild();
  fields.role.value = 'Reporter';
  fields.goal.value = 'inspect the build';
  await h.scope.window.submitSubagentChild();
  assert.equal(keys.length, 3);
  assert.equal(keys[0], keys[1], 'retry did not reuse the request key');
  assert.notEqual(keys[2], keys[1], 'successful delegation did not rotate the key');
});

test('changing the request invalidates the pending key', async () => {
  const h = harness(); const fields = form(h);
  const keys = [];
  h.state.fetchImpl = async (url, options) => {
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    keys.push(JSON.parse(options.body).key);
    throw new Error('offline');
  };
  await h.scope.window.submitSubagentChild();
  fields.role.value = 'Analyst';
  await h.scope.window.submitSubagentChild();
  assert.notEqual(keys[0], keys[1]);
});

test('identical retry reports reuse instead of a new child', async () => {
  const h = harness(); form(h);
  h.state.fetchImpl = async url => {
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    return respond(200, { child: { id: 'child-3' }, created: false })();
  };
  await h.scope.window.submitSubagentChild();
  assert.match(h.els.subagentDelegateStatus.innerText, /Reused existing child child-3/);
});

test('rejections surface the backend detail and never claim creation', async () => {
  const h = harness(); form(h);
  h.state.fetchImpl = async url => {
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    return respond(400, { detail: 'Parent must be in PAUSED state.' })();
  };
  await h.scope.window.submitSubagentChild();
  const text = h.els.subagentDelegateStatus.innerText;
  assert.match(text, /Delegation failed: Parent must be in PAUSED state\./);
  assert.doesNotMatch(text, /Created child/);
});

test('budgets are clamped to the documented bounds', async () => {
  const h = harness(); form(h, { calls: 0, seconds: 9999 });
  const seen = [];
  h.state.fetchImpl = async (url, options) => {
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    seen.push(JSON.parse(options.body));
    return respond(201, { child: { id: 'c' }, created: true })();
  };
  await h.scope.window.submitSubagentChild();
  assert.equal(seen[0].max_model_calls, 1);
  assert.equal(seen[0].max_seconds, 3600);
});

test('cancel uses the delete route and reports refusals honestly', async () => {
  const h = harness();
  h.state.fetchImpl = async (url, options) => {
    assert.equal(options.method, 'DELETE');
    assert.equal(String(url), '/api/subagents/w1');
    return respond(200, { status: 'cancelled' })();
  };
  const ok = await h.scope.window.cancelSubagentChild('w1');
  assert.equal(ok, true);
  assert.match(h.scope.window.subagentDelegation.status, /Cancel requested for w1/);

  const refused = harness();
  refused.state.fetchImpl = async () => respond(409, { detail: 'Historical records cannot be cancelled.' })();
  const result = await refused.scope.window.cancelSubagentChild('legacy1');
  assert.equal(result, false);
  assert.match(refused.scope.window.subagentDelegation.status, /Cancel refused: Historical records cannot be cancelled\./);
  assert.doesNotMatch(refused.scope.window.subagentDelegation.status, /Cancel requested/);
  assert.ok(refused.state.toasts.some(message => /Cancel refused/.test(message)));
});

test('no resume or follow-up affordance is offered anywhere', async () => {
  const h = await renderList(null, [durable, legacy]);
  const html = h.els.subagentsListContainer.innerHTML;
  assert.doesNotMatch(html, /resume/i);
  assert.doesNotMatch(html, /follow[- ]?up/i);
});

// --- M2 Solo: regression tests for defects A, B, C (added 2026-11-13) ---

test('defect A: drawer refresh preserves the pending key when the parent is unchanged', async () => {
  // Reproduce: a delegation POST commits but the response is lost (network error).
  // The drawer then refreshes (loadSubagentParents -> subagentParentChanged).
  // The pending key must survive the refresh so a retry reuses the same key
  // and cannot create a second child.
  const h = harness();
  const fields = form(h);
  const keys = [];
  let callCount = 0;
  h.state.fetchImpl = async (url, options) => {
    if (String(url) === '/api/runs') {
      return { ok: true, status: 200, json: async () => ({ runs: [parent] }) };
    }
    if (String(url) === '/api/subagents/list') {
      return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    }
    callCount++;
    if (options && options.body) keys.push(JSON.parse(options.body).key);
    if (callCount === 1) throw new Error('simulated network loss after commit');
    return { ok: true, status: 201, json: async () => ({ child: { id: 'child-A' }, created: true }) };
  };
  // First attempt: POST fires, network response lost (throws)
  await h.scope.window.submitSubagentChild();
  const keyAfterFailure = h.scope.window.subagentDelegation.pendingKey;
  assert.ok(keyAfterFailure, 'pending key must exist after network failure');

  // Simulate drawer refresh: same parent selected (parent-1 is still eligible)
  h.make('subagentParentInfo'); h.make('subagentDelegateBtn');
  await h.scope.window.loadSubagentParents();

  const keyAfterRefresh = h.scope.window.subagentDelegation.pendingKey;
  assert.equal(keyAfterRefresh, keyAfterFailure,
    'drawer refresh must NOT clear the pending key when the same parent remains selected');
  // Second attempt: must reuse the same key
  await h.scope.window.submitSubagentChild();
  assert.equal(keys.length, 2);
  assert.equal(keys[0], keys[1], 'retry after drawer refresh must reuse the pending key');
});

test('defect B: changing max_model_calls rotates the pending key', async () => {
  // Reproduce: after a failed request, changing max_model_calls reuses the old key
  // despite a different request specification.
  const h = harness();
  const fields = form(h, { calls: 2 });
  const keys = [];
  let fail = true;
  h.state.fetchImpl = async (url, options) => {
    if (String(url) === '/api/runs') return { ok: true, status: 200, json: async () => ({ runs: [parent] }) };
    if (String(url) === '/api/subagents/list') return { ok: true, status: 200, json: async () => ({ subagents: [] }) };
    if (options && options.body) keys.push(JSON.parse(options.body).key);
    if (fail) { fail = false; return { ok: false, status: 409, json: async () => ({ detail: 'parent busy' }) }; }
    return { ok: true, status: 201, json: async () => ({ child: { id: 'child-B' }, created: true }) };
  };
  // First attempt: rejected (409)
  await h.scope.window.submitSubagentChild();
  assert.ok(keys[0], 'first key must exist');
  // Change budget — this changes the request specification
  fields.calls.value = '3';
  // Second attempt: must rotate the key because the spec changed
  await h.scope.window.submitSubagentChild();
  assert.ok(keys[1], 'second key must exist');
  assert.notEqual(keys[0], keys[1],
    'changing max_model_calls after a failed request must rotate the pending key');
});

test('defect C: an exhausted parent (all calls used) is not eligible', async () => {
  // Reproduce: a parent with max_model_calls=4 and model_calls=3 (3 used)
  // and delegated_model_calls_reserved=0 has only 1 remaining call — not enough.
  // The eligibility check must exclude it.
  const exhausted = Object.assign({}, parent, {
    id: 'exhausted-parent',
    max_model_calls: 4,
    model_calls: 3,  // 3 used, 1 remaining — less than the minimum 2 required
    delegated_model_calls_reserved: 0,
    in_flight: null
  });
  const h = harness();
  h.state.fetchImpl = routes({ 'GET /api/runs': { status: 200, body: { runs: [exhausted] } } });
  h.make('subagentParentSelect'); h.make('subagentParentInfo'); h.make('subagentDelegateBtn');
  await h.scope.window.loadSubagentParents();
  assert.deepEqual(h.scope.window.subagentDelegation.parents.map(run => run.id), [],
    'a parent with only 1 unused call must not be eligible (need at least 2 for child + 1 for parent)');
  assert.equal(h.els.subagentParentSelect.disabled, true);
});

test('defect C: an in-flight parent run is not eligible', async () => {
  // Reproduce: a parent with an active_attempt (in_flight) is uncertain and must not be offered.
  const uncertain = Object.assign({}, parent, {
    id: 'uncertain-parent',
    in_flight: { id: 'act-1', tool: 'write_file' }
  });
  const h = harness();
  h.state.fetchImpl = routes({ 'GET /api/runs': { status: 200, body: { runs: [uncertain] } } });
  h.make('subagentParentSelect'); h.make('subagentParentInfo'); h.make('subagentDelegateBtn');
  await h.scope.window.loadSubagentParents();
  assert.deepEqual(h.scope.window.subagentDelegation.parents.map(run => run.id), [],
    'a parent with an uncertain in-flight action must not be eligible');
});

test('defect double deduction: real backend-produced snapshot with reserved calls is eligible and shows correct available calls', async () => {
  // Real backend snapshot from RunStore.create(max_model_calls=6) -> update(model_calls=1) -> create_child(max_model_calls=2):
  // Persisted snapshot has max_model_calls=4, model_calls=1, delegated_model_calls_reserved=2.
  // Actual remaining calls on parent = 4 - 1 = 3 >= 2.
  // Double deduction (4 - 1 - 2 = 1) incorrectly made it ineligible.
  const backendSnapshot = {
    id: 'parent-real-1',
    goal: 'Parent task',
    model: 'ollama/fixture',
    state: 'PAUSED',
    parent_id: null,
    child_ids: ['child-1'],
    worker: null,
    model_call_budget_ceiling: 6,
    delegated_model_calls_reserved: 2,
    model_calls: 1,
    max_model_calls: 4,
    max_seconds: 300,
    elapsed_seconds: 10,
    in_flight: null,
    routing_policy: 'local_only'
  };
  const h = harness();
  h.state.fetchImpl = routes({ 'GET /api/runs': { status: 200, body: { runs: [backendSnapshot] } } });
  h.make('subagentParentSelect'); h.make('subagentParentInfo'); h.make('subagentDelegateBtn');
  await h.scope.window.loadSubagentParents();
  assert.equal(h.scope.window.subagentParentEligible(backendSnapshot), true,
    'backend snapshot with 3 unused parent calls must be eligible');
  assert.deepEqual(h.scope.window.subagentDelegation.parents.map(run => run.id), ['parent-real-1'],
    'parent-real-1 must be in eligible parents list');
  assert.match(h.els.subagentParentInfo.innerText, /3 model calls available \(2 already reserved\)/,
    'must display 3 available calls, not double-deduct to 1');
});

test('defect lost-response retry: drawer refresh preserves pending key even when first reservation drops parent calls below 2', async () => {
  // Scenario: Parent originally had 3 calls (eligible). Child requested 2 calls.
  // Backend committed the child: parent max_model_calls is now 1 (3 - 2 = 1).
  // But response was lost! Drawer refreshes: GET /api/runs returns parent with max_model_calls=1.
  // For a NEW delegation, remaining=1 < 2 is ineligible, BUT for retrying the pending request,
  // the parent must remain retained and pendingKey must survive so identical retry doesn't duplicate.
  const initialParent = {
    id: 'parent-retry-1', goal: 'Retry goal', state: 'PAUSED', model: 'ollama/fixture',
    routing_policy: 'local_only', max_model_calls: 3, model_calls: 0,
    delegated_model_calls_reserved: 0, max_seconds: 120, elapsed_seconds: 0
  };
  const h = harness();
  const fields = form(h, { parent: 'parent-retry-1', role: 'Worker1', goal: 'Task1' });
  fields.calls.value = '2';
  h.state.fetchImpl = routes({
    'GET /api/runs': { status: 200, body: { runs: [initialParent] } },
    'POST /api/runs/parent-retry-1/children': async () => { throw new Error('network drop'); }
  });
  await h.scope.window.loadSubagentParents();
  assert.equal(h.scope.window.subagentDelegation.parents.length, 1);

  // Submit request — network drops, error reported, but pendingKey is retained
  await h.scope.window.submitSubagentChild();
  const originalKey = h.scope.window.subagentDelegation.pendingKey;
  assert.ok(originalKey, 'must have pendingKey after first attempt');

  // Now simulate drawer refresh. Backend run state reflects that the first reservation committed:
  // max_model_calls=1, delegated_model_calls_reserved=2.
  const committedParent = Object.assign({}, initialParent, {
    max_model_calls: 1, delegated_model_calls_reserved: 2
  });
  let retryCalls = 0;
  h.state.fetchImpl = routes({
    'GET /api/runs': { status: 200, body: { runs: [committedParent] } },
    'POST /api/runs/parent-retry-1/children': async (url, opts) => {
      retryCalls++;
      const body = JSON.parse(opts.body);
      assert.equal(body.key, originalKey, 'retry must reuse original pending key');
      return { status: 200, body: { child: { id: 'child-committed' }, created: false } };
    }
  });

  // Refresh drawer!
  await h.scope.window.loadSubagentParents();
  assert.equal(h.scope.window.subagentDelegation.pendingKey, originalKey,
    'pending key must survive drawer refresh even when parent remaining calls dropped below 2');
  assert.equal(h.els.subagentParentSelect.value, 'parent-retry-1',
    'pending parent must stay selected for retry');

  // User clicks Delegate to retry
  await h.scope.window.submitSubagentChild();
  assert.equal(retryCalls, 1, 'retry request must be submitted');
  assert.match(h.els.subagentDelegateStatus.innerText, /Reused existing child child-committed/,
    'must report existing child reuse');
});

test('structured serialization: delimiter characters in role or task text cannot cause signature collisions', async () => {
  const h = harness();
  const fields = form(h, { parent: 'parent-1', role: 'worker|admin', goal: 'do|something' });
  let recordedSig1 = null;
  let recordedSig2 = null;
  h.state.fetchImpl = routes({
    'GET /api/runs': { status: 200, body: { runs: [parent] } },
    'POST /api/runs/parent-1/children': async () => {
      if (!recordedSig1) {
        recordedSig1 = h.scope.window.subagentDelegation.pendingSignature;
      } else {
        recordedSig2 = h.scope.window.subagentDelegation.pendingSignature;
      }
      return { status: 201, body: { child: { id: 'c1' }, created: true } };
    }
  });
  await h.scope.window.submitSubagentChild();
  assert.ok(recordedSig1, 'first signature must be recorded during submission');

  // Change fields such that delimiter-separated naive concatenation ('worker|' + 'admin|do|something')
  // would produce the same string 'runs|parent-1|worker|admin|do|something|2|60'
  fields.role.value = 'worker';
  fields.goal.value = 'admin|do|something';
  await h.scope.window.submitSubagentChild();
  assert.ok(recordedSig2, 'second signature must be recorded during submission');

  // Naive pipe concatenation collision:
  const naiveSig1 = 'runs|parent-1|' + 'worker|admin' + '|' + 'do|something' + '|2|60';
  const naiveSig2 = 'runs|parent-1|' + 'worker' + '|' + 'admin|do|something' + '|2|60';
  assert.equal(naiveSig1, naiveSig2, 'naive concatenation would have collided');

  // Structured JSON serialization avoids delimiter collisions:
  assert.notEqual(recordedSig1, recordedSig2, 'structured serialization must prevent delimiter collisions');
  assert.deepEqual(JSON.parse(recordedSig1), ['runs', 'parent-1', 'worker|admin', 'do|something', 2, 60]);
  assert.deepEqual(JSON.parse(recordedSig2), ['runs', 'parent-1', 'worker', 'admin|do|something', 2, 60]);
});


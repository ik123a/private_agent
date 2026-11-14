"""Frontend/backend contract checks for the durable subagent UI (DeepSeek scope).

Three layers, reported separately:
1. Contract-payload rendering through the real ``loadSubagentsList`` (mocked HTTP).
2. Route-presence probe for the shared contract endpoints (skips with an explicit
   reason while backend agents have not landed them - no fake success).
3. A bounded offline browser flow in headless Chromium with routed contract
   responses (real index.html, app.js and CSS).

No production service, no provider, no installs.
"""
import functools
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'frontend' / 'app.js'
INDEX = ROOT / 'frontend' / 'index.html'

NODE_HARNESS = r"""
const fs=require('fs'),vm=require('vm');
const src=fs.readFileSync('frontend/app.js','utf8');
const pick=re=>{const m=src.match(re);if(!m)throw new Error('missing '+re);return m[0];};
const escape=pick(/function escapeHtml\(value\) \{[^]*?\n\}/);
const start=src.indexOf('const SUBAGENT_TERMINAL_STATES');
const listAt=src.indexOf('window.loadSubagentsList = async function',start);
if(start<0||listAt<0)throw new Error('subagent block missing');
const block=src.slice(start,src.indexOf('\n};',listAt)+3);
const payload=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const els={activeSubagentsCount:{innerText:''},subagentsListContainer:{innerHTML:''},
  subagentParentSelect:{value:'',innerHTML:'',disabled:false},subagentParentInfo:{innerText:''},
  subagentDelegateBtn:{disabled:false}};
const routes={'GET /api/subagents/list':{status:200,body:payload.list},
              'GET /api/runs':{status:200,body:payload.runs}};
const state={calls:[]};
const scope={window:{},console,
  document:{getElementById:id=>els[id]||null},
  fetch:async(url,options)=>{const method=(options&&options.method)||'GET';
    const key=method+' '+String(url);
    state.calls.push(key);
    const hit=routes[key];
    if(hit)return {ok:hit.status<300,status:hit.status,json:async()=>hit.body};
    return {ok:false,status:404,json:async()=>({detail:'not found'})};},
  apiFetch:async(url,options)=>{const r=await scope.fetch(url,options);let d={};
    try{d=await r.json();}catch(e){d={};}
    if(!r.ok)throw new Error((d&&(d.detail||d.error))||('HTTP '+r.status));return d;},
  showToast:()=>{}};
vm.createContext(scope);
vm.runInContext(escape,scope);
vm.runInContext(block,scope);
scope.window.loadSubagentsList().then(()=>{
  process.stdout.write(JSON.stringify({html:els.subagentsListContainer.innerHTML,
    count:String(els.activeSubagentsCount.innerText),calls:state.calls}));
}).catch(e=>{console.error(e);process.exit(1);});
"""

DURABLE = {"id": "w1", "run_id": "run-abcdef12", "parent_id": "parent-1", "role": "Reporter",
           "prompt": "inspect the build", "status": "RUNNING", "durable": True,
           "history_only": False, "logs": ["started"], "result": None}
LEGACY = {"id": "legacy1", "role": "Old worker", "prompt": "saved task", "status": "running",
          "history_only": True, "logs": ["saved"]}
PARENT = {"id": "parent-1", "goal": "Parent goal", "state": "PAUSED", "model": "ollama/fixture",
          "routing_policy": "local_only", "max_model_calls": 6, "max_seconds": 120,
          "elapsed_seconds": 10, "delegated_model_calls_reserved": 0}


def node_binary():
    return shutil.which('node')


class ContractPayloadTests(unittest.TestCase):
    def test_real_renderer_consumes_contract_shapes(self):
        node = node_binary()
        self.assertIsNotNone(node, 'node required')
        with tempfile.TemporaryDirectory() as tmp:
            payload = Path(tmp) / 'payload.json'
            payload.write_text(json.dumps({'list': {'subagents': [DURABLE, LEGACY]},
                                           'runs': {'runs': [PARENT]}}), encoding='utf-8')
            harness = Path(tmp) / 'harness.cjs'
            harness.write_text(NODE_HARNESS, encoding='utf-8')
            result = subprocess.run([node, str(harness), str(payload)], cwd=str(ROOT),
                                    capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        html, count = data['html'], data['count']
        self.assertEqual(count, '1')
        self.assertIn('data-durable-worker="1"', html)
        self.assertIn('>RUNNING<', html)
        self.assertIn("cancelSubagentChild('w1')", html)
        self.assertIn('Legacy history', html)
        self.assertIn('Historical - not executing', html)
        self.assertNotIn('<button', html.split('Legacy history')[1])

    def test_contract_endpoints_present(self):
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from backend.api.run_routes import run_router
        from backend.api.main import app

        run_paths = {(route.path, method) for route in run_router.routes
                     for method in getattr(route, 'methods', set())}
        # Accept either {parent_id} or {run_id} parameter naming
        has_child_route = any(
            method == 'POST' and (
                route_path == '/api/runs/{parent_id}/children' or
                route_path == '/api/runs/{run_id}/children'
            )
            for (route_path, method) in run_paths
        )
        spawn_route = ('/api/subagents/spawn', 'POST')
        main_paths = {(route.path, method) for route in app.routes
                      for method in getattr(route, 'methods', set())}
        if not has_child_route:
            self.skipTest('shared contract endpoint POST /api/runs/{parent_id}/children is not implemented yet; '
                          'the UI is verified against the frozen contract only, not against the live route')
        self.assertIn(spawn_route, main_paths)

    def test_browser_drawer_flow_against_contract(self):
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:  # pragma: no cover - environment dependent
            self.skipTest('playwright unavailable: %s' % exc)
        if not INDEX.exists():
            self.skipTest('frontend/index.html missing')

        posts = {'children': [], 'deletes': []}

        def fulfil(route):
            url = route.request.url
            method = route.request.method
            if url.endswith('/api/runs'):
                body = {'runs': [PARENT]}
            elif url.endswith('/api/subagents/list'):
                body = {'subagents': [DURABLE, LEGACY]}
            elif '/children' in url and method == 'POST':
                posts['children'].append(json.loads(route.request.post_data or '{}'))
                body = {'child': {'id': 'child-new'}, 'created': True}
                route.fulfill(status=201, content_type='application/json', body=json.dumps(body))
                return
            elif url.endswith('/api/subagents/w1') and method == 'DELETE':
                posts['deletes'].append(url)
                body = {'status': 'cancelled'}
            else:
                body = {}
            route.fulfill(status=200, content_type='application/json', body=json.dumps(body))

        handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                    directory=str(ROOT / 'frontend'))
        httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        httpd.RequestHandlerClass.log_message = lambda *a, **k: None
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                try:
                    browser = p.chromium.launch(headless=True)
                except Exception:
                    browser = p.chromium.launch(channel='msedge', headless=True)
                try:
                    context = browser.new_context(service_workers='block')
                    page = context.new_page()
                    page.route('**/api/**', fulfil)
                    page.goto('http://127.0.0.1:%d/index.html' % port,
                              wait_until='domcontentloaded', timeout=30000)
                    page.wait_for_function('()=>typeof window.loadSubagentsList==="function"', timeout=15000)
                    page.evaluate('()=>toggleSubagentDrawer()')
                    page.evaluate('async()=>{await window.loadSubagentsList();}')
                    page.wait_for_function(
                        '()=>document.querySelector("[data-durable-worker=\\"1\\"]")!==null', timeout=15000)

                    options = page.evaluate(
                        '()=>[...document.querySelectorAll("#subagentParentSelect option")].map(o=>o.textContent)')
                    self.assertTrue(any('Parent goal' in option for option in options), options)
                    self.assertIn('Inherits ollama/fixture', page.inner_text('#subagentParentInfo'))

                    page.fill('#subagentRoleInput', 'Reporter')
                    page.fill('#subagentGoalInput', 'inspect the build')
                    page.click('#subagentDelegateBtn')
                    page.wait_for_function(
                        '()=>document.getElementById("subagentDelegateStatus").innerText.includes("Created child")',
                        timeout=15000)
                    self.assertEqual(len(posts['children']), 1)
                    self.assertEqual(sorted(posts['children'][0]),
                                     ['goal', 'key', 'max_model_calls', 'max_seconds', 'role'])

                    legacy_buttons = page.evaluate(
                        '()=>document.querySelectorAll("[data-history-only=\\"1\\"] button").length')
                    self.assertEqual(legacy_buttons, 0)
                    page.click('[data-durable-worker="1"] button')
                    page.wait_for_function('()=>true', timeout=5000)
                    self.assertEqual(len(posts['deletes']), 1)
                    self.assertTrue(posts['deletes'][0].endswith('/api/subagents/w1'))
                finally:
                    browser.close()
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == '__main__':
    unittest.main()

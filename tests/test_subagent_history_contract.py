"""Contract test: real SubagentManager.history projection -> real loadSubagentsList renderer.

Builds a synthetic saved history in temporary storage, obtains the payload from the
actual SubagentManager.list_all(), and feeds exactly that payload to the actual
renderer extracted from frontend/app.js. No provider/model execution: active
records are constructed directly, never spawned. An optional bounded browser
smoke test runs the same backend-produced payload against the real drawer markup.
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

NODE_RENDER_HELPER = r"""
const fs=require('fs'),vm=require('vm');
const payload=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const src=fs.readFileSync('frontend/app.js','utf8');
const pick=re=>{const m=src.match(re);if(!m)throw new Error('missing fragment '+re);return m[0];};
const els={activeSubagentsCount:{innerText:''},subagentsListContainer:{innerHTML:''}};
const scope={window:{},document:{getElementById:id=>els[id]||null},console,
  fetch:async()=>({ok:true,json:async()=>payload})};
vm.createContext(scope);
vm.runInContext(pick(/function escapeHtml\(value\) \{[^]*?\n\}/),scope);
const start = src.indexOf('const SUBAGENT_TERMINAL_STATES');
const listAt = src.indexOf('window.loadSubagentsList = async function', start);
const block = src.slice(start, src.indexOf('\n};', listAt) + 3);
vm.runInContext(block, scope);
scope.window.loadSubagentsList().then(()=>{
  process.stdout.write(JSON.stringify({
    count:String(els.activeSubagentsCount.innerText),
    html: els.subagentsListContainer.innerHTML
  }));
}).catch(e=>{console.error(e);process.exit(1);});
"""


def node_binary():
    return shutil.which('node')


def card(html, needle):
    for part in html.split('<div class="subagent-card"'):
        if needle in part:
            return part
    raise AssertionError('no rendered card containing %r' % needle)


class SubagentHistoryContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        cls.mod = __import__('backend.core.subagents', fromlist=['SubagentManager'])
        cls.instance_cls = cls.mod.SubagentInstance
        cls.manager = cls.mod.SubagentManager

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = self.root / 'subagents.json'
        self.manager.STORE_PATH = str(self.store)
        self.manager._agents.clear()
        self.manager._tasks.clear()
        self.store.write_text(json.dumps(self.saved_history()), encoding='utf-8')
        # An in-memory worker present "now" (no spawn, so no provider execution).
        active = self.instance_cls(role='Active worker', prompt='live task',
                                   model_id='synthetic/offline')
        active.id = 'active1'
        active.status = 'running'
        active.logs = ['live log line']
        self.manager._agents[active.id] = active

    def tearDown(self):
        self.manager._agents.clear()
        self.manager._tasks.clear()
        self.manager.STORE_PATH = None
        self.tmp.cleanup()

    @staticmethod
    def saved_history():
        """Cold records as they exist on disk: mixed statuses, hostile text, bad fields."""
        return [
            {'id': 'coldrun', 'role': 'Legacy runner', 'prompt': 'saved task',
             'status': 'running', 'logs': ['saved log'], 'result': None},
            {'id': 'colddone', 'role': 'Legacy done', 'prompt': 'finished task',
             'status': 'completed', 'logs': ['done'], 'result': 'saved result'},
            {'id': 'coldodd', 'role': 'Cold odd', 'prompt': 'odd task',
             'status': 'quarantined', 'logs': ['odd log']},
            {'id': 'coldhostile', 'role': '<b>evil</b>',
             'prompt': '<script>bad()</script>', 'status': '<img src=x onerror=alert(1)>',
             'logs': ['<img src=x>']},
            {'id': 'coldmalformed', 'role': 123, 'logs': 'not-an-array', 'status': None},
        ]

    def backend_payload(self):
        payload = self.manager.list_all()
        self.assertIsInstance(payload, list)
        self.assertTrue(payload, 'real list_all() returned no records')
        return payload

    def render(self, payload):
        node = node_binary()
        self.assertIsNotNone(node, 'node is required for the renderer contract test')
        helper = self.root / 'render.cjs'
        helper.write_text(NODE_RENDER_HELPER, encoding='utf-8')
        data = self.root / 'payload.json'
        data.write_text(json.dumps({'subagents': payload}), encoding='utf-8')
        result = subprocess.run([node, str(helper), str(data)], cwd=str(ROOT),
                                capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    # ------------------------------------------------------------------ real projection

    def test_real_projection_marks_cold_records_historical(self):
        payload = {r['id']: r for r in self.backend_payload()}

        legacy = payload['coldrun']
        self.assertIs(legacy['history_only'], True)
        self.assertEqual(legacy['status'], 'paused')
        self.assertEqual(legacy['original_status'], 'running')

        self.assertIs(payload['colddone']['history_only'], True)
        self.assertEqual(payload['colddone']['status'], 'completed')

        current = payload['active1']
        self.assertIs(current['history_only'], False)
        self.assertEqual(current['status'], 'running')

    def test_bad_and_hostile_cold_records_survive_projection(self):
        payload = {r['id']: r for r in self.backend_payload()}
        self.assertIn('coldhostile', payload, 'hostile cold record dropped by projection')
        self.assertIs(payload['coldhostile']['history_only'], True)
        self.assertIn('coldmalformed', payload, 'malformed cold record dropped by projection')
        self.assertEqual(payload['coldmalformed']['status'], 'unknown')

    # ------------------------------------------------- back end payload -> real renderer

    def test_renderer_projects_history_and_counts_only_active_workers(self):
        rendered = self.render(self.backend_payload())
        html, count = rendered['html'], rendered['count']

        self.assertEqual(count, '1', 'only the in-memory running worker is active')
        self.assertIn('paused', card(html, 'Legacy runner'))
        self.assertIn('Historical', card(html, 'Legacy runner'))
        self.assertNotIn('>running<', card(html, 'Legacy runner'))
        self.assertIn('>running<', card(html, 'Active worker'))
        self.assertNotIn('Historical', card(html, 'Active worker'))

    def test_renderer_treats_backend_unknown_status_as_neutral(self):
        html = self.render(self.backend_payload())['html']
        # The backend keeps the malformed record (it has a string id), but its role is a
        # non-string, so the renderer must present it under the placeholder label.
        for role in ('Cold odd', 'Unnamed worker'):
            rendered = card(html, role)
            self.assertIn('>unknown<', rendered)
            self.assertNotIn('rgba(59,130,246', rendered, 'unknown status looked active')
        self.assertIn('>completed<', card(html, 'Legacy done'))

    def test_renderer_escapes_hostile_backend_text(self):
        html = self.render(self.backend_payload())['html']
        self.assertNotIn('<script', html, 'script markup reached the DOM')
        self.assertNotIn('<b>evil', html, 'role markup reached the DOM')
        self.assertNotIn('<img src=x', html, 'status/log markup reached the DOM')
        self.assertIn('&lt;script&gt;bad()&lt;/script&gt;', html)
        self.assertIn('&lt;b&gt;evil&lt;/b&gt;', html)

    def test_renderer_keeps_valid_neighbours_when_fields_are_malformed(self):
        html = self.render(self.backend_payload())['html']
        malformed = card(html, 'Unnamed worker')
        self.assertIn('No prompt recorded.', malformed)
        self.assertIn('No saved log entries.', malformed)
        for role in ('Legacy runner', 'Legacy done', 'Cold odd', 'Active worker'):
            self.assertIn(role, html, 'valid neighbour %r disappeared' % role)
        self.assertNotIn('<button', html, 'unexpected control rendered')

    # ------------------------------------------------------------- optional browser smoke

    def test_browser_drawer_smoke_uses_backend_payload(self):
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:  # pragma: no cover - environment dependent
            self.skipTest('playwright unavailable: %s' % exc)
        if not INDEX.exists():
            self.skipTest('frontend/index.html missing')
        payload = self.backend_payload()

        handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                    directory=str(ROOT / 'frontend'))
        httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        httpd.RequestHandlerClass.log_message = lambda *a, **k: None
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

        def fulfil(route):
            body = {'subagents': payload} if '/api/subagents/list' in route.request.url else {}
            route.fulfill(status=200, content_type='application/json', body=json.dumps(body))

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
                    page.wait_for_function('()=>typeof window.loadSubagentsList==="function"',
                                           timeout=15000)
                    observed = page.evaluate(
                        'async()=>{await window.loadSubagentsList();'
                        'const host=document.getElementById("subagentsListContainer");'
                        'const hist=document.querySelector("[data-history-only=\\"1\\"] .badge");'
                        'const live=document.querySelector("[data-history-only=\\"0\\"] .badge");'
                        'return {html:host.innerHTML,'
                        ' count:document.getElementById("activeSubagentsCount").innerText,'
                        ' histColor:hist?getComputedStyle(hist).backgroundColor:null,'
                        ' liveColor:live?getComputedStyle(live).backgroundColor:null};}')
                finally:
                    browser.close()
        finally:
            httpd.shutdown()
            httpd.server_close()

        self.assertEqual(observed['count'], '1')
        self.assertIn('Historical', observed['html'])
        self.assertIn('paused', observed['html'])
        self.assertNotIn('<script', observed['html'])
        self.assertNotEqual(observed['histColor'], observed['liveColor'],
                            'historical badge indistinguishable from an active one in real CSS')


if __name__ == '__main__':
    unittest.main()

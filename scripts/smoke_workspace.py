"""Offline browser smoke: real app/tools, explicitly simulated local provider."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests
from browser_test_support import launch_browser
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.reply({'models': [{'name': 'smoke-fixture'}]})

    def reply(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        context = json.loads(payload['messages'][-1]['content'])
        observations = context.get('observations', [])
        if not observations:
            action = {'tool': 'read_file', 'arguments': {'path': 'input.txt'},
                      'plan': ['Read source', 'Create report', 'Verify report']}
        elif len(observations) == 1:
            action = {'tool': 'write_file', 'arguments': {
                'path': 'report.txt', 'content': observations[0]['output']['content']}}
        else:
            action = {'final': 'Report created from the observed source. File bytes verified.'}
        self.reply({'choices': [{'message': {'content': json.dumps(action)}}]})


def main():
    with tempfile.TemporaryDirectory(prefix='private-agent-browser-', ignore_cleanup_errors=True) as tmp:
        state = Path(tmp)
        workspace = state / 'workspace'
        workspace.mkdir()
        (workspace / 'input.txt').write_text('Offline source evidence.', encoding='utf-8')
        data = state / 'data'
        data.mkdir()
        provider = ThreadingHTTPServer(('127.0.0.1', 0), Provider)
        threading.Thread(target=provider.serve_forever, daemon=True).start()
        settings = {'settingBaseOllama': 'http://127.0.0.1:' + str(provider.server_port)}
        (data / 'settings.json').write_text(json.dumps(settings), encoding='utf-8')
        env = {**os.environ, 'PRIVATE_AGENT_DATA_DIR':str(data),
               'PRIVATE_AGENT_MEMORY_DIR':str(state / 'chroma'),
               'PRIVATE_AGENT_WORKSPACE':str(workspace), 'PRIVATE_AGENT_API_TOKEN':'',
               'PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS':'false', 'ANONYMIZED_TELEMETRY':'False'}
        port = 18032
        log = (state / 'server.log').open('w', encoding='utf-8')
        process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.api.main:app',
            '--host', '127.0.0.1', '--port', str(port)], cwd=ROOT, env=env,
            stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        url = 'http://127.0.0.1:' + str(port)
        try:
            for attempt in range(60):
                if process.poll() is not None:
                    raise RuntimeError('Server exited: ' + (state / 'server.log').read_text()[-4000:])
                try:
                    if requests.get(url + '/health', timeout=1).ok:
                        break
                except requests.RequestException:
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError('Server startup timed out.')
            screenshots = ROOT / 'docs' / 'screenshots'
            screenshots.mkdir(exist_ok=True)
            with sync_playwright() as playwright:
                browser = launch_browser(playwright)
                page = browser.new_page(viewport={'width':1440, 'height':1000})
                errors, external = [], []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('request', lambda request: external.append(request.url)
                        if not request.url.startswith((url, 'data:', 'blob:')) else None)
                page.goto(url, wait_until='domcontentloaded')
                page.wait_for_timeout(1500)
                print('Initial browser errors:', errors, flush=True)
                print('Browser readiness:', page.evaluate('({workspace:typeof openAgentWorkspace, markdown:typeof marked, chat:document.getElementById("chatView")?.getBoundingClientRect().toJSON(), scripts:[...document.scripts].map(s=>s.src).filter(Boolean)})'), flush=True)
                page.screenshot(path=str(screenshots / 'workspace-initial-desktop.png'))
                page.get_by_role('button', name='Agent Workspace', exact=True).click()
                print('Workspace opened.', flush=True)
                page.locator('#runGoal').fill('Read input.txt and create report.txt')
                page.locator('#runModel').fill('ollama/smoke-fixture')
                page.get_by_role('button', name='Start run', exact=True).click()
                print('Run submitted.', flush=True)
                page.get_by_role('button', name='Approve action', exact=True).wait_for(timeout=20000)
                assert not (workspace / 'report.txt').exists()
                page.screenshot(path=str(screenshots / 'workspace-approval-desktop.png'), full_page=True)
                page.get_by_role('button', name='Approve action', exact=True).click()
                page.locator('.run-state').filter(has_text='COMPLETED').wait_for(timeout=20000)
                assert (workspace / 'report.txt').read_text() == 'Offline source evidence.'
                page.reload(wait_until='domcontentloaded')
                page.get_by_role('button', name='Agent Workspace', exact=True).click()
                page.locator('.run-state').filter(has_text='COMPLETED').wait_for(timeout=10000)
                page.screenshot(path=str(screenshots / 'workspace-completed-desktop.png'), full_page=True)
                page.set_viewport_size({'width':390, 'height':844})
                page.screenshot(path=str(screenshots / 'workspace-mobile.png'), full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
                assert not external, external
                assert not errors, errors
                browser.close()
            print('PASS: real app -> simulated local provider -> read -> durable approval -> verified write -> reload recovery.')
            print('PASS: desktop/mobile screenshots, no external browser requests, no JavaScript errors.')
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            provider.shutdown()
            provider.server_close()
            log.close()


if __name__ == '__main__':
    main()

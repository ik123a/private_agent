"""Real settings/API/durable approval/MCP HTTP smoke with disposable local servers."""
from browser_test_support import launch_browser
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
from playwright.sync_api import sync_playwright
from smoke_activity import free_port

ROOT = Path(__file__).resolve().parents[1]


class Fixture(BaseHTTPRequestHandler):
    calls = 0
    arguments = None

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.reply({'models': [{'name': 'mcp-fixture'}]})

    def reply(self, value, status=200):
        data = (json.dumps(value)+'\n').encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        value = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path == '/api/chat':
            prior = any(m['role'] == 'tool' for m in value['messages'])
            if prior:
                message = {'content': 'Real MCP fixture result collected.'}
            else:
                message = {'tool_calls': [{'function': {'name': 'mcp_call', 'arguments': self.arguments}}]}
            self.reply({'message': message, 'done': True})
            return
        method = value['method']
        if method == 'notifications/initialized':
            self.reply({}, 202)
            return
        if method == 'initialize':
            result = {'protocolVersion': '2025-03-26', 'capabilities': {'tools': {}},
                      'serverInfo': {'name': 'local-fixture', 'version': '1'}}
        elif method == 'tools/list':
            result = {'tools': [{'name': 'echo', 'description': 'Echo fixture text', 'inputSchema': {
                'type': 'object', 'properties': {'text': {'type': 'string'}},
                'required': ['text'], 'additionalProperties': False}}]}
        elif method == 'tools/call':
            Fixture.calls += 1
            result = {'content': [{'type': 'text', 'text': value['params']['arguments']['text']}]}
        else:
            raise AssertionError('Unexpected MCP method')
        self.reply({'jsonrpc': '2.0', 'id': value['id'], 'result': result})


def main():
    with tempfile.TemporaryDirectory(prefix='private-agent-mcp-', ignore_cleanup_errors=True) as tmp:
        state = Path(tmp)
        data = state / 'data'
        data.mkdir()
        workspace = state / 'workspace'
        workspace.mkdir()
        fixture = ThreadingHTTPServer(('127.0.0.1', 0), Fixture)
        threading.Thread(target=fixture.serve_forever, daemon=True).start()
        fixture_url = f'http://127.0.0.1:{fixture.server_port}'
        (data / 'settings.json').write_text(json.dumps({'settingBaseOllama': fixture_url,
                                                       'settingRoutingPolicy': 'local_only'}))
        env = {**os.environ, 'PRIVATE_AGENT_DATA_DIR': str(data), 'PRIVATE_AGENT_MEMORY_DIR': str(state/'memory'),
               'PRIVATE_AGENT_WORKSPACE': str(workspace), 'PRIVATE_AGENT_API_TOKEN': '',
               'PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS': 'false', 'ANONYMIZED_TELEMETRY': 'False'}
        url = f'http://127.0.0.1:{free_port()}'
        log = (state/'server.log').open('w')
        process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.api.main:app', '--host',
            '127.0.0.1', '--port', url.rsplit(':', 1)[1]], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError('Disposable app startup failed')
                try:
                    if requests.get(url+'/health', timeout=1).ok:
                        break
                except requests.RequestException:
                    pass
                time.sleep(.2)
            else:
                raise RuntimeError('Disposable app startup timed out')
            with sync_playwright() as p:
                browser = launch_browser(p)
                page = browser.new_page(service_workers='block')
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(url, wait_until='domcontentloaded')
                page.wait_for_function('() => typeof renderMcpServers === "function"')
                page.evaluate('''async () => {await privateAgentReady;
                    localStorage.setItem('mcpServers',JSON.stringify([{name:'Legacy',command:'NEVER_RUN',args:''}]));
                    toggleSettings(); switchSettingsTab('mcp'); await renderMcpServers();}''')
                assert page.locator('#mcpServersList').inner_text() == 'No MCP servers registered.'
                page.locator('#mcpServerName').fill('Real local fixture')
                page.locator('#mcpServerEndpoint').fill(fixture_url+'/mcp')
                page.locator('#settings-mcp button[onclick="addMcpServer()"]').click()
                page.get_by_role('button', name='Connect', exact=True).wait_for()
                assert Fixture.calls == 0
                page.get_by_role('button', name='Connect', exact=True).click()
                page.get_by_role('button', name='Show tools', exact=True).click()
                page.wait_for_function("() => document.getElementById('mcpServersList').textContent.includes('Echo fixture text')")
                servers = page.evaluate("() => apiFetch('/api/mcp/servers')")['servers']
                server_id = servers[0]['id']
                info = page.evaluate('(id) => apiFetch(`/api/mcp/servers/${id}/tools`)', server_id)
                Fixture.arguments = {'server_id': server_id, 'generation': info['generation'], 'tool': 'echo',
                                     'endpoint': info['endpoint'],
                                     'schema_hash': info['tools'][0]['schema_hash'],
                                     'arguments': {'text': 'Production browser MCP evidence'}}
                page.evaluate('''() => apiFetch('/api/runs/capabilities', {method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({
                    provider:'ollama',model_id:'mcp-fixture',native_tool_calling:'supported',streaming:'supported',
                    evidence_source:'Disposable synthetic fixture',verification_status:'configured'})})''')
                run = page.evaluate('''() => apiFetch('/api/runs', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
                    goal:'Call the local MCP echo fixture once',model:'ollama/mcp-fixture'})})''')
                run_id = run['id']

                def wait_state(expected):
                    for _ in range(100):
                        current = page.evaluate('(id) => apiFetch(`/api/runs/${id}`)', run_id)
                        if current['state'] == expected:
                            return current
                        if current['state'] in {'BLOCKED', 'FAILED'}:
                            raise AssertionError(current.get('blocker'))
                        page.wait_for_timeout(100)
                    raise AssertionError('Run state timeout: '+expected)

                pending = wait_state('WAITING_FOR_APPROVAL')
                assert Fixture.calls == 0
                page.evaluate('''({id,action}) => apiFetch(`/api/runs/${id}/approval`, {
                    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({approved:true,action_id:action})})''',
                    {'id': run_id, 'action': pending['pending_action']['id']})
                completed = wait_state('COMPLETED')
                assert Fixture.calls == 1
                assert completed['observations'][0]['output']['result']['content'][0]['text'] == 'Production browser MCP evidence'
                page.get_by_role('button', name='Disconnect', exact=True).click()
                page.get_by_role('button', name='Connect', exact=True).wait_for()
                assert not errors, errors
                assert page.evaluate("() => localStorage.getItem('mcpServers')").find('NEVER_RUN') >= 0
                browser.close()
                print('MCP production settings/API/approval/protocol/result/disconnect verified; legacy config inert.')
        except Exception:
            log.flush()
            print((state/'server.log').read_text()[-2000:])
            raise
        finally:
            process.terminate()
            process.wait(timeout=10)
            log.close()
            fixture.shutdown()
            fixture.server_close()


if __name__ == '__main__':
    main()

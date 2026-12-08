"""Post-audit UI regressions: real local app, disposable data, synthetic provider."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import requests
from playwright.sync_api import sync_playwright, expect
from smoke_activity import free_port

ROOT=Path(__file__).resolve().parents[1]


class Provider(BaseHTTPRequestHandler):
    calls=0
    def log_message(self,*args):pass
    def send_json(self,value):
        body=json.dumps(value).encode()
        self.send_response(200);self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):self.send_json({'models':[{'name':'repair-fixture'}]})
    def do_POST(self):
        self.rfile.read(int(self.headers['Content-Length']))
        type(self).calls+=1
        self.send_json({'choices':[{'message':{'content':'Synthetic worker result'}}]})


def main():
    observations={'errors':[],'external_requests':[],'verified':[]}
    with tempfile.TemporaryDirectory(prefix='pa-repair-ui-',ignore_cleanup_errors=True) as temp:
        state=Path(temp);data=state/'data';data.mkdir();workspace=state/'workspace';workspace.mkdir()
        provider=ThreadingHTTPServer(('127.0.0.1',0),Provider)
        threading.Thread(target=provider.serve_forever,daemon=True).start()
        (data/'settings.json').write_text(json.dumps({'settingBaseOllama':f'http://127.0.0.1:{provider.server_port}',
            'settingRoutingPolicy':'local_only'}),encoding='utf-8')
        env={**os.environ,'PRIVATE_AGENT_DATA_DIR':str(data),'PRIVATE_AGENT_MEMORY_DIR':str(state/'memory'),
            'PRIVATE_AGENT_WORKSPACE':str(workspace),'PRIVATE_AGENT_API_TOKEN':'',
            'PRIVATE_AGENT_ALLOW_HOST_COMMANDS':'false','PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS':'false',
            'ANONYMIZED_TELEMETRY':'False'}
        port=free_port();url=f'http://127.0.0.1:{port}'
        log=(state/'server.log').open('w')
        def start():
            process=subprocess.Popen([sys.executable,'-m','uvicorn','backend.api.main:app','--host','127.0.0.1','--port',str(port)],
                cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            for _ in range(150):
                if process.poll() is not None:raise RuntimeError('Disposable backend failed: '+(state/'server.log').read_text())
                try:
                    if requests.get(url+'/health',timeout=1).ok:return process
                except requests.RequestException:pass
                time.sleep(.2)
            raise RuntimeError('Disposable backend startup timeout')
        process=start()
        try:
            with sync_playwright() as playwright:
                browser=playwright.chromium.launch(channel='msedge',headless=True)
                context=browser.new_context(service_workers='block',accept_downloads=True,viewport={'width':1440,'height':1000})
                def route(request):
                    if not request.request.url.startswith(url+'/'):
                        observations['external_requests'].append(request.request.url);request.abort()
                    else:request.continue_()
                context.route('**/*',route)
                page=context.new_page();page.on('pageerror',lambda error:observations['errors'].append(str(error)))
                def dialog(d):
                    if d.type=='prompt':
                        d.accept('Repair Profile' if 'browser label' in d.message else 'Repair worker' if 'role' in d.message else 'Synthetic worker task')
                    else:d.accept()
                page.on('dialog',dialog)
                page.goto(url,wait_until='domcontentloaded');page.evaluate('()=>privateAgentReady')
                page.wait_for_function('typeof loadBrowserProfiles === "function"')
                # Actual document CRUD endpoints, not request stubs.
                page.evaluate('switchTab("documents")')
                page.locator('#docTitle').fill('Original');page.locator('#docEditor').fill('original text')
                with page.expect_response(lambda r:r.url.endswith('/api/documents') and r.request.method=='POST') as saved:
                    page.locator('button[onclick="saveDocument()"]').click()
                assert saved.value.ok
                page.locator('button[onclick="duplicateDocument()"]').click()
                expect(page.locator('#docTitle')).to_have_value('Original copy')
                expect(page.locator('#docEditor')).to_have_value('original text')
                with page.expect_response(lambda r:r.url.endswith('/api/documents') and r.request.method=='POST') as saved:
                    page.locator('button[onclick="saveDocument()"]').click()
                assert saved.value.ok
                assert (data/'documents/Original.md').read_text(encoding='utf-8')=='original text'
                assert (data/'documents/Original copy.md').read_text(encoding='utf-8')=='original text'
                observations['verified'].append('Document duplicate draft + explicit Save: two actual files, original unchanged')
                unavailable=page.locator('[data-audit-unavailable]')
                assert unavailable.count()==7
                assert unavailable.evaluate_all('(nodes)=>nodes.every(n=>n.disabled && n.title && !n.hasAttribute("onclick"))')
                # Controlled research response contract; not a real research/citation test.
                report='# Synthetic report\n\nActual saved-text export fixture.'
                research_requests=[]
                def research_start(route):
                    research_requests.append(route.request.post_data_json)
                    route.fulfill(json={'task_id':'fixture','status':'running'})
                context.route('**/api/research/start',research_start)
                context.route('**/api/research/status/fixture',lambda r:r.fulfill(json={'id':'fixture','query':'Synthetic research','status':'completed','report':report,'progress':['Fixture completed']}))
                page.locator('#shellMoreNav > summary').click()
                page.locator('#shellResearchButton').click()
                page.locator('button[onclick="startNewResearch()"]').click()
                expect(page.locator('#researchStartPanel')).to_be_visible()
                page.evaluate('window.selectedModelId="ollama/repair-fixture"')
                page.locator('#researchQueryInput').fill('Synthetic research')
                page.locator('button[onclick="startResearch()"]').click()
                expect(page.locator('#researchReportPanel')).to_be_visible(timeout=15000)
                assert research_requests[0]['model']=='ollama/repair-fixture'
                page.locator('button[onclick="showReportSection(\'summary\')"]').click()
                with page.expect_download() as download:
                    page.locator('button[onclick="exportReport(\'md\')"]').click()
                destination=state/'export.md';download.value.save_as(destination)
                assert destination.read_text(encoding='utf-8')==report
                observations['verified'].append('Research new/start/status/full-report/Markdown download through controlled response contract')
                # Provenance UI contract: text-only untrusted source records, never source-page requests.
                page.evaluate("""()=>showResearchReport({query:'Evidence fixture',report:'A synthesis [S1]. [source](https://example.org/source) [unsafe](javascript:alert(1)) ![pixel](https://unretrieved.example/pixel)',source_evidence:[{
                    id:'S1',title:'<img src=x onerror=alert(1)>',url:'https://example.org/source',
                    snippet:'Retained snippet <script>window.probeInjected=true</script>',snippet_sha256:'a'.repeat(64),
                    response_sha256:'b'.repeat(64),retrieved_at:'2026-11-06T00:00:00+00:00',
                    retrieved_from:'https://en.wikipedia.org/w/api.php?q=fixture',retrieval_kind:'search_snippet',source_page_fetched:false
                }],verification:{status:'references_valid',semantic_claims_verified:false}})""")
                assert page.locator('#reportContent a[href^="javascript:"], #reportContent img').count()==0
                assert page.locator('#reportContent a[href="https://example.org/source"]').count()==1
                source_tab=page.locator('#researchSourcesTab')
                expect(source_tab).to_be_enabled();source_tab.click()
                expect(page.locator('#reportContent')).to_contain_text('Retained snippet')
                expect(page.locator('#reportContent')).to_contain_text('source pages were not fetched')
                assert page.locator('#reportContent img, #reportContent script').count()==0
                assert not page.evaluate('Boolean(window.probeInjected)')
                page.locator('button[onclick="showReportSection(\'summary\')"]').click()
                expect(page.locator('#reportContent')).to_contain_text('claims are not verified')
                observations['verified'].append('Research evidence source view/notice uses text-only untrusted metadata; source page never fetched')
                # Actual subagent endpoint and actual local router with synthetic HTTP provider.
                page.evaluate('showSpawnSubagentModal()')
                page.wait_for_function('async()=>{const r=await fetch("/api/subagents/list");const d=await r.json();return d.subagents.some(a=>a.role==="Repair worker"&&a.status==="completed"&&a.result==="Synthetic worker result")}')
                observations['verified'].append('Subagent launch: selected local model, actual API/router, synthetic HTTP result collected')
                page.evaluate('toggleSettings();switchSettingsTab("memory")')
                page.locator('button[onclick="createNewProfile()"]').click()
                expect(page.locator('#settingActiveProfile')).to_have_value('repair-profile')
                page.reload(wait_until='domcontentloaded');page.evaluate('()=>privateAgentReady')
                page.evaluate('toggleSettings();switchSettingsTab("memory")')
                expect(page.locator('#settingActiveProfile')).to_have_value('repair-profile')
                page.keyboard.press('Escape');page.evaluate('switchTab("chat");openPromptTemplates();selectPromptTemplate("code")')
                value=page.locator('#userInput').input_value();assert '\n' in value and '\\n' not in value
                assert page.locator('#memoriesEnabledToggle').is_disabled()
                before=Provider.calls
                diagnostic=page.evaluate('async()=>{const r=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:"FRONTEND_ERROR: fixture",model:"ollama/repair-fixture"})});return {status:r.status,body:await r.json()}}')
                assert diagnostic['status']==400 and 'not stored' in diagnostic['body']['detail']
                assert Provider.calls==before
                page.evaluate('auditAllSkills()')
                assert 'optimal health' not in page.locator('body').inner_text()
                observations['verified'].append('Templates use real line breaks; Brain controls labelled unavailable; diagnostic rejected without model call')
                # Restart on same origin and retain browser profile records.
                process.terminate();process.wait(timeout=20);process=start()
                page.reload(wait_until='domcontentloaded');page.evaluate('()=>privateAgentReady')
                page.evaluate('toggleSettings();switchSettingsTab("memory")')
                expect(page.locator('#settingActiveProfile')).to_have_value('repair-profile')
                assert page.locator('#settingActiveProfile option[value="repair-profile"]').count()==1
                observations['verified'].append('Profile label retained across reload and actual backend process restart; shared backend semantics explicit')
                page.keyboard.press('Escape');page.set_viewport_size({'width':390,'height':844})
                page.evaluate('switchTab("chat")');expect(page.locator('#userInput')).to_be_visible()
                assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
                assert not observations['errors'],observations['errors']
                assert not observations['external_requests'],observations['external_requests']
                browser.close()
        finally:
            process.terminate();process.wait(timeout=20);provider.shutdown();provider.server_close();log.close()
    report_path = ROOT / 'build' / 'research-evidence-browser.json'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(observations, indent=2), encoding='utf-8')
    print(json.dumps(observations,indent=2))


if __name__=='__main__':main()

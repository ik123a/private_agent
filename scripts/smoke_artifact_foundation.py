"""Actual F1 app/RunStore/browser with local synthetic tool calls. No execution."""
from browser_test_support import launch_browser
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from http.server import ThreadingHTTPServer
import requests
from playwright.sync_api import sync_playwright
from smoke_activity import Provider,free_port

ROOT=Path(__file__).resolve().parents[1]
SOURCE='<!doctype html>\r\n<script>window.__artifactExecuted=true</script><button>Untrusted source</button>'


class ArtifactProvider(Provider):
    def do_POST(self):
        value=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if any(m['role']=='tool' for m in value.get('messages',[])):
            payload={'message':{'content':'Artifact saved as inert source.'},'done':True}
        else:
            args={'type':'html_app','title':'Synthetic artifact','entrypoint':'index.html',
                  'files':[{'path':'index.html','media_type':'text/html','content':SOURCE}]}
            payload={'message':{'tool_calls':[{'function':{'name':'artifact_create','arguments':args}}]},'done':True}
        self.send_response(200);self.send_header('Content-Type','application/x-ndjson');self.end_headers()
        self.wfile.write((json.dumps(payload)+'\n').encode());self.wfile.flush()


def main():
    with tempfile.TemporaryDirectory(prefix='private-agent-f1-',ignore_cleanup_errors=True) as tmp:
        root=Path(tmp);data=root/'data';data.mkdir();workspace=root/'workspace';workspace.mkdir()
        provider=ThreadingHTTPServer(('127.0.0.1',0),ArtifactProvider)
        threading.Thread(target=provider.serve_forever,daemon=True).start()
        (data/'settings.json').write_text(json.dumps({'settingRoutingPolicy':'local_only',
            'settingBaseOllama':f'http://127.0.0.1:{provider.server_port}'}))
        (data/'conversations.json').write_text(json.dumps([{'id':'chat_artifact','title':'Synthetic fixture','html':''}]))
        env={**os.environ,'PRIVATE_AGENT_DATA_DIR':str(data),'PRIVATE_AGENT_MEMORY_DIR':str(root/'memory'),
             'PRIVATE_AGENT_WORKSPACE':str(workspace),'PRIVATE_AGENT_API_TOKEN':'','PRIVATE_AGENT_ARTIFACTS_ENABLED':'true',
             'PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS':'false','ANONYMIZED_TELEMETRY':'False'}
        url=f'http://127.0.0.1:{free_port()}'
        log=(root/'server.log').open('w')
        process=subprocess.Popen([sys.executable,'-m','uvicorn','backend.api.main:app','--host','127.0.0.1',
            '--port',url.rsplit(':',1)[1]],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for _ in range(120):
                try:
                    if requests.get(url+'/health',timeout=1).ok:break
                except requests.RequestException:pass
                if process.poll() is not None:raise RuntimeError('Temporary F1 app startup failed')
                time.sleep(.2)
            else:raise RuntimeError('Temporary F1 startup timeout')
            screenshots = Path(os.getenv('PRIVATE_AGENT_TEST_SCREENSHOTS', ROOT / 'docs/screenshots'))
            screenshots.mkdir(parents=True, exist_ok=True)
            with sync_playwright() as p:
                browser=launch_browser(p)
                context=browser.new_context(viewport={'width':1440,'height':1000},service_workers='block',accept_downloads=True)
                page=context.new_page();errors=[];external=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.on('request',lambda req:external.append(req.url) if not req.url.startswith((url,'data:','blob:')) else None)
                page.goto(url,wait_until='domcontentloaded');page.wait_for_function('typeof openTaskInChat==="function"')
                page.evaluate('window.privateAgentReady')
                cap={'provider':'ollama','model_id':'activity-fixture','streaming':'supported','native_tool_calling':'supported',
                     'evidence_source':'Synthetic F1 fixture only','verification_status':'configured'}
                assert page.request.put(url+'/api/runs/capabilities',data=cap).ok
                assert page.request.get(url+'/api/artifacts/capabilities').json()['preview_types']==[]
                def create():
                    response=page.request.post(url+'/api/runs',data={'goal':'Synthetic artifact foundation',
                        'model':'ollama/activity-fixture','allow_artifacts':True,'conversation_id':'chat_artifact'})
                    assert response.ok,response.text();return response.json()['id']
                identifier=create();page.evaluate('(id)=>openTaskInChat(id)',identifier)
                review=page.locator('#chatActivityHost').get_by_role('button',name='Review source',exact=True)
                review.wait_for(timeout=15000)
                assert page.request.get(url+'/api/artifacts?conversation_id=chat_artifact').json()['artifacts']==[]
                for theme in ['dark','light']:
                    page.evaluate('(t)=>applyPresetTheme(t)',theme)
                    for width in [1440,1024,768,390]:
                        page.set_viewport_size({'width':width,'height':900 if width>390 else 844})
                        review.click();dialog=page.get_by_role('dialog',name='Artifact source review')
                        dialog.wait_for();assert page.locator('#artifactSourceText').text_content()==SOURCE
                        ratio=page.locator('#artifactSourceText').evaluate('''n=>{
                            const c=getComputedStyle(n),rgb=s=>s.match(/[\\d.]+/g).slice(0,3).map(Number);
                            const lum=s=>rgb(s).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
                            const a=lum(c.color),b=lum(c.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
                        }''')
                        assert ratio>=4.5,(theme,width,ratio)
                        assert dialog.locator('script,iframe,object').count()==0
                        assert not page.evaluate('Boolean(window.__artifactExecuted)')
                        box=dialog.bounding_box();assert box['x']>=0 and box['x']+box['width']<=width+.5,box
                        page.screenshot(path=str(screenshots/f'f1-source-{theme}-{width}.png'),full_page=True)
                        page.keyboard.press('Escape');page.locator('#artifactSourceReview').wait_for(state='detached')
                page.set_viewport_size({'width':1440,'height':1000})
                page.locator('#chatActivityHost').get_by_role('button',name='Approve action',exact=True).click()
                page.locator('#chatActivityHost .activity-final').get_by_text('Artifact saved as inert source.',exact=True).wait_for(timeout=15000)
                run=page.request.get(url+'/api/runs/'+identifier).json()
                assert run['state']=='COMPLETED' and run['tool_calls']==1,run['state']
                artifact=run['interactive_artifacts'][0]['artifact_id']
                assert page.request.get(url+f'/api/artifacts/{artifact}/versions/1').json()['files'][0]['content']==SOURCE
                assert SOURCE not in json.dumps(run)
                assert SOURCE not in page.locator('#messages').inner_html()
                assert not page.evaluate('Object.values(localStorage).some(v=>v.includes("__artifactExecuted"))')
                export=page.request.get(url+f'/api/artifacts/{artifact}/versions/1/download');assert export.ok
                assert export.body()[:2]==b'PK'
                page.reload(wait_until='domcontentloaded');page.locator('#chatActivityHost .activity-final').wait_for()
                assert page.request.get(url+f'/api/artifacts/{artifact}/versions/1').ok
                refused=create();page.evaluate('(id)=>openTaskInChat(id)',refused)
                page.locator('#chatActivityHost').get_by_role('button',name='Reject',exact=True).wait_for(timeout=15000)
                page.locator('#chatActivityHost').get_by_role('button',name='Reject',exact=True).click()
                page.locator('#chatActivityHost').get_by_text('Interrupted',exact=True).wait_for()
                assert len(page.request.get(url+'/api/artifacts?conversation_id=chat_artifact').json()['artifacts'])==1
                assert not errors,errors
                assert not external,external
                browser.close()
            print('PASS F1: native typed draft -> text-only review at 4 widths x 2 themes -> approval -> immutable retrieval/export/reload; denial no artifact; no source execution/history, JS errors or external requests.')
        finally:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
            provider.shutdown();provider.server_close();log.close()


if __name__=='__main__':main()

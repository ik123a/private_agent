"""F5 actual composer/run/approval/preview, disposable local synthetic provider."""
from browser_test_support import launch_browser
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from http.server import ThreadingHTTPServer

import requests
from playwright.sync_api import sync_playwright
from smoke_activity import Provider, free_port

ROOT=Path(__file__).resolve().parents[1]
CHART={'kind':'bar','labels':['Q1','Q2'],'series':[{'label':'Revenue','values':[3,7]}]}


def wait_value(page,read,seconds=10):
    """Poll settled HTTP values; this Playwright treats async predicates as truthy."""
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        value=read()
        if value:return value
        page.wait_for_timeout(100)
    raise AssertionError('Synthetic HTTP state did not reach its expected value')


class ArtifactChatProvider(Provider):
    calls=[]
    def do_POST(self):
        value=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        messages=value.get('messages',[]);tools=value.get('tools',[])
        self.calls.append({'tools':bool(tools),'goal':next((m.get('content','') for m in messages if m['role']=='user'),'')})
        names=[t.get('function',{}).get('name') for t in tools]
        prior=[c['function']['name'] for m in messages for c in m.get('tool_calls',[])]
        goal=self.calls[-1]['goal'];match=re.search(r'Selected artifact ([a-f0-9-]{36}), version (\d+)',goal)
        if 'artifact_create' not in names:payload={'message':{'content':'Ordinary synthetic chat response.'},'done':True}
        elif (match and 'artifact_update' in prior) or (not match and 'artifact_create' in prior):
            payload={'message':{'content':'Artifact saved. Open it when ready.'},'done':True}
        else:
            data=CHART if not match else {**CHART,'series':[{'label':'Revenue','values':[14,21]}]}
            args={'type':'chart','title':'Revenue chart','entrypoint':'data.json','files':[{'path':'data.json','media_type':'application/json','content':json.dumps(data)}]}
            name='artifact_create'
            if match:
                identifier,version=match.group(1),int(match.group(2))
                if 'artifact_read' not in prior:name='artifact_read';args={'artifact_id':identifier,'version':version,'path':'data.json'}
                else:name='artifact_update';args.update(artifact_id=identifier,expected_version=version,change_summary='Synthetic selected-version update')
            payload={'message':{'tool_calls':[{'function':{'name':name,'arguments':args}}]},'done':True}
        self.send_response(200);self.send_header('Content-Type','application/x-ndjson');self.end_headers()
        self.wfile.write((json.dumps(payload)+'\n').encode());self.wfile.flush()


def main():
    screenshots = Path(os.getenv('PRIVATE_AGENT_TEST_SCREENSHOTS', ROOT / 'docs/screenshots'))
    screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='private-agent-f5-',ignore_cleanup_errors=True) as tmp:
        state=Path(tmp);data=state/'data';data.mkdir();workspace=state/'workspace';workspace.mkdir()
        provider=ThreadingHTTPServer(('127.0.0.1',0),ArtifactChatProvider);threading.Thread(target=provider.serve_forever,daemon=True).start()
        (data/'settings.json').write_text(json.dumps({'settingRoutingPolicy':'local_only','settingBaseOllama':f'http://127.0.0.1:{provider.server_port}'}))
        (data/'conversations.json').write_text(json.dumps([{'id':'chat_f5','title':'Artifact fixture','html':''},{'id':'chat_other','title':'Other conversation','html':''}]))
        env={**os.environ,'PRIVATE_AGENT_DATA_DIR':str(data),'PRIVATE_AGENT_MEMORY_DIR':str(state/'memory'),'PRIVATE_AGENT_WORKSPACE':str(workspace),
             'PRIVATE_AGENT_API_TOKEN':'','PRIVATE_AGENT_ARTIFACTS_ENABLED':'true','PRIVATE_AGENT_PREVIEWS_ENABLED':'true','PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS':'false','ANONYMIZED_TELEMETRY':'False'}
        url=f'http://127.0.0.1:{free_port()}';log=(state/'server.log').open('w')
        process=subprocess.Popen([sys.executable,'-m','uvicorn','backend.api.main:app','--host','127.0.0.1','--port',url.rsplit(':',1)[1]],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for _ in range(150):
                try:
                    if requests.get(url+'/health',timeout=1).ok:break
                except requests.RequestException:pass
                time.sleep(.2)
            else:raise RuntimeError('F5 local fixture startup timeout')
            with sync_playwright() as p:
                browser=launch_browser(p)
                context=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce',accept_downloads=True)
                page=context.new_page();errors=[];external=[];requests_seen=[];workers=set()
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('request',lambda req:(requests_seen.append((req.method,req.url)),external.append(req.url) if not req.url.startswith((url,'http://127.0.0.2:','blob:','data:')) else None))
                page.on('worker',lambda worker:(workers.add(worker),worker.on('close',lambda:workers.discard(worker))))
                page.goto(url,wait_until='domcontentloaded');page.evaluate('window.privateAgentReady')
                page.wait_for_function('()=>window.activeConversationId==="chat_f5" && !!window.PrivateAgentArtifactChat')
                page.locator('#artifactComposer').wait_for();page.evaluate("window.selectedModelId='ollama/activity-fixture';window.setMode('chat')")
                cap={'provider':'ollama','model_id':'activity-fixture','streaming':'supported','native_tool_calling':'supported','evidence_source':'Synthetic F5 fixture only','verification_status':'configured'}
                assert page.request.put(url+'/api/runs/capabilities',data=cap).ok
                # Normal prose stays on legacy chat with no artifact task.
                print('F5 fixture: ordinary chat and explicit artifact task',flush=True)
                page.locator('#userInput').fill('Ordinary prose');page.evaluate('sendMessage()')
                assert any(method=='POST' and target==url+'/api/chat' for method,target in requests_seen)
                assert not any(method=='POST' and target==url+'/api/runs' for method,target in requests_seen)
                pending_saves=[];context.route(url+'/api/conversations',lambda route:pending_saves.append(route))
                page.evaluate('void saveConversations()')
                for _ in range(50):
                    if pending_saves:break
                    page.wait_for_timeout(100)
                try:
                    page.get_by_label('Artifact task',exact=True).check();page.wait_for_timeout(150)
                    assert len(pending_saves)==1,'Concurrent legacy persistence could overwrite artifact task metadata'
                finally:
                    for route in pending_saves:route.continue_()
                    context.unroute(url+'/api/conversations')
                page.locator('#userInput').fill('Create a revenue chart')
                page.evaluate('sendMessage()')
                review=page.locator('#chatActivityHost').get_by_role('button',name='Review source',exact=True);review.wait_for(timeout=15000)
                assert page.locator('#artifactPanel iframe').count()==0
                review.click();assert 'Revenue' in page.locator('#artifactSourceText').text_content();page.keyboard.press('Escape')
                page.locator('#chatActivityHost').get_by_role('button',name='Approve action',exact=True).click()
                page.locator('#chatActivityHost .activity-final').get_by_text('Artifact saved. Open it when ready.',exact=True).wait_for(timeout=15000)
                page.locator('#artifactCards').get_by_role('button',name='Revenue chart · v1',exact=True).wait_for()
                assert 'data.json' not in page.locator('#messages').inner_html()
                page.locator('#artifactCards').get_by_role('button').click();assert page.locator('#artifactPanel iframe').count()==0
                print('F5 fixture: preview and responsive workspace',flush=True)
                page.get_by_role('tab',name='Preview',exact=True).click();page.locator('.artifact-status').get_by_text('Preview running',exact=True).wait_for()
                page.frame_locator('#artifactPanel iframe').get_by_label('Select chart point').select_option('0:1')
                page.frame_locator('#artifactPanel iframe').get_by_role('status').get_by_text('Revenue · Q2: 7',exact=True).wait_for()
                page.locator('#userInput').fill('Unsent composer draft');page.evaluate('window.__composer=document.getElementById("userInput")')
                for theme in ['dark','light']:
                    page.evaluate('(t)=>applyPresetTheme(t)',theme)
                    for width in [1440,1024,768,390]:
                        page.set_viewport_size({'width':width,'height':900});page.wait_for_timeout(80)
                        box=page.locator('#artifactPanel').bounding_box();assert box and box['x']>=0 and box['x']+box['width']<=width+1
                        compact=page.evaluate('document.body.classList.contains("artifact-compact")')
                        if compact:
                            page.get_by_role('tab',name='Conversation',exact=True).click()
                            assert page.locator('#userInput').input_value()=='Unsent composer draft'
                            assert page.evaluate('window.__composer===document.getElementById("userInput")')
                            assert page.locator('#artifactPanel iframe').count()==0
                            page.get_by_role('tab',name='Artifact',exact=True).click()
                        else:assert page.locator('.main-content').bounding_box()['width']>=359
                        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                        page.screenshot(path=str(screenshots/f'f5-workspace-{theme}-{width}.png'),full_page=True)
                page.set_viewport_size({'width':1440,'height':1000})
                handle=page.get_by_role('separator',name='Resize artifact workspace',exact=True);handle.focus();handle.press('ArrowLeft');assert page.locator('.main-content').bounding_box()['width']>=359
                page.evaluate('PrivateAgentArtifactChat.refresh()')
                page.get_by_role('button',name='Close artifact',exact=True).click()
                assert page.locator('#userInput').evaluate('n=>n===document.activeElement'),'Close did not restore focus after metadata refreshed the opener'
                # Terminal-run user edit: focus reconciles head, then follow up selected v2.
                print('F5 fixture: terminal edit and selected-version follow-up',flush=True)
                metadata=page.request.get(url+'/api/artifacts?conversation_id=chat_f5').json()['artifacts'][0];identifier=metadata['artifact_id']
                body={'request_id':str(uuid.uuid4()),'expected_version':1,'entrypoint':'data.json','files':[{'path':'data.json','media_type':'application/json','content':json.dumps(CHART)}]}
                assert page.request.post(url+'/api/artifacts/'+identifier+'/versions',data=body).ok
                page.evaluate('window.dispatchEvent(new Event("focus"))');page.locator('#artifactCards').get_by_role('button',name='Revenue chart · v2',exact=True).wait_for()
                page.locator('#artifactCards').get_by_role('button').click();page.get_by_role('button',name='Close artifact',exact=True).click()
                old_restores=[];old_url=url+'/api/runs/'+metadata['parent_run_id']
                context.route(old_url,lambda route:old_restores.append(route))
                page.evaluate('(id)=>{void restoreArtifactTask(id)}',metadata['parent_run_id'])
                held=[];context.route(url+'/api/settings',lambda route:held.append(route))
                page.evaluate('(id)=>window.__previousArtifactRun=id',metadata['parent_run_id'])
                page.locator('#userInput').fill('Update selected chart');page.evaluate('void sendMessage()')
                for _ in range(50):
                    if held:break
                    page.wait_for_timeout(100)
                assert held,'Task did not reach settings read'
                page.evaluate("selectConversation('chat_other');window.selectedModelId='nvidia/never-called';document.getElementById('artifactSourceConsent').checked=true")
                for route in held:route.continue_()
                context.unroute(url+'/api/settings')
                latest=wait_value(page,lambda:next((r for r in page.request.get(url+'/api/runs',timeout=2000).json()['runs'] if r['goal'].startswith('Update selected chart')),None))
                assert latest['model']=='ollama/activity-fixture' and latest['conversation_id']=='chat_f5'
                assert latest['artifact_references']==[{'artifact_id':identifier,'version':2}],{'id':latest['id'],'state':latest['state'],'references':latest['artifact_references']}
                wait_value(page,lambda:any(c.get('artifact_run_id')==latest['id'] for c in page.request.get(url+'/api/conversations',timeout=2000).json() if c['id']=='chat_f5'))
                page.evaluate("window.selectedModelId='ollama/activity-fixture';selectConversation('chat_f5')")
                page.locator('#chatActivityHost').get_by_role('button',name='Review source',exact=True).wait_for(timeout=15000)
                assert old_restores,'Prior task restore was not held'
                for route in old_restores:route.continue_()
                context.unroute(old_url);page.wait_for_timeout(250)
                assert page.locator('#chatActivityHost .activity-chat-title').text_content().startswith('Update selected chart'),'A late restore replaced the current task'
                latest=page.request.get(url+'/api/runs/'+latest['id']).json();assert latest['artifact_references']==[{'artifact_id':identifier,'version':2}]
                page.locator('#chatActivityHost').get_by_role('button',name='Approve action',exact=True).click()
                page.locator('#chatActivityHost .activity-final').get_by_text('Artifact saved. Open it when ready.',exact=True).wait_for(timeout=15000)
                page.locator('#artifactCards').get_by_role('button',name='Revenue chart · v3',exact=True).wait_for()
                assert page.locator('#artifactPanel iframe').count()==0
                page.reload(wait_until='domcontentloaded');page.evaluate('window.privateAgentReady')
                page.get_by_label('Artifact task',exact=True).wait_for();assert page.get_by_label('Artifact task',exact=True).is_checked()
                page.locator('#artifactCards').get_by_role('button',name='Revenue chart · v3',exact=True).wait_for()
                assert page.locator('#artifactPanel iframe').count()==0
                late=[];late_url=url+'/api/runs/'+latest['id'];context.route(late_url,lambda route:late.append(route))
                page.evaluate('(id)=>{void openTaskInChat(id)}',latest['id'])
                for _ in range(50):
                    if late:break
                    page.wait_for_timeout(100)
                assert late
                page.evaluate("selectConversation('chat_other')");assert not page.get_by_label('Artifact task',exact=True).is_checked()
                for route in late:route.continue_()
                context.unroute(late_url);page.wait_for_timeout(250)
                assert page.evaluate('activeConversationId')=='chat_other','Late task GET navigated away from the selected conversation'
                page.wait_for_function('()=>document.getElementById("artifactCards").childElementCount===0')
                assert page.locator('#chatActivityHost').text_content()==''
                assert not errors,errors;assert not external,external
                assert not workers
                browser.close()
            print('PASS F5 ordinary chat, explicit artifact task/approvals, selected-version follow-up, terminal-head reconciliation, scoped reload, responsive keyboard/mobile views. Synthetic provider only.',flush=True)
        finally:
            process.terminate()
            try:process.wait(timeout=15)
            except subprocess.TimeoutExpired:process.kill();process.wait()
            log.close();provider.shutdown();provider.server_close()


if __name__=='__main__':main()

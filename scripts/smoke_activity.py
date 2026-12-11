"""Synthetic local provider + real app/browser; no external model requests."""
from browser_test_support import launch_browser
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright
from smoke_shell import check_shell

ROOT=Path(__file__).resolve().parents[1]
REPORT = 'synthetic report line\n' * 260 + 'end of exact approval preview'
NOTE = '<script>window.__evidenceInjected = true</script>'


class Provider(BaseHTTPRequestHandler):
    report = 'synthetic report'

    def log_message(self,*args): pass
    def do_GET(self):
        body=json.dumps({'models':[{'name':'activity-fixture'}]}).encode()
        self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_POST(self):
        payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        messages=payload.get('messages',[])
        goal=next((m.get('content','') for m in messages if m['role']=='user'),'')
        if 'provider error' in goal:
            self.send_response(500);self.end_headers();self.wfile.write(b'synthetic-provider-error');return
        self.send_response(200);self.send_header('Content-Type','application/x-ndjson');self.end_headers()
        has_result=any(m['role']=='tool' for m in messages)
        try:
            if 'draft plan fixture' in goal:
                sources = json.loads(goal).get('selected_workspace_files', [])
                approved_input = any(file['path'] == 'docs/inventory.txt' and 'Eight items' in file['content'] for file in sources)
                result = ('Use the eight items in the selected file to draft the report, then verify its contents.'
                          if approved_input else 'Selected workspace context was missing.')
                frame = {'message': {'content': result}, 'done': True}
                self.wfile.write((json.dumps(frame)+'\n').encode());self.wfile.flush();return
            if 'approval' in goal and not has_result:
                path = 'missing/report.txt' if 'unresolved' in goal else 'report.txt'
                frame={'message':{'tool_calls':[{'function':{'name':'write_file','arguments':{'path':path,'content':self.report}}}]},'done':True}
                self.wfile.write((json.dumps(frame)+'\n').encode());self.wfile.flush();return
            self.wfile.write((json.dumps({'message':{'thinking':'Synthetic provider reasoning. '*20},'done':False})+'\n').encode());self.wfile.flush()
            for chunk in ['Observed synthetic evidence. '*16,'More verified context. '*16,'Completed.']:
                frame={'message':{'content':chunk},'done':False}
                self.wfile.write((json.dumps(frame)+'\n').encode());self.wfile.flush()
                time.sleep(1 if 'slow' in goal else .12)
            self.wfile.write((json.dumps({'message':{},'done':True,'eval_count':18})+'\n').encode());self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError): pass


class ActivityProvider(Provider):
    report = REPORT


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));return sock.getsockname()[1]


def main():
    with tempfile.TemporaryDirectory(prefix='private-agent-activity-',ignore_cleanup_errors=True) as tmp:
        state=Path(tmp);data=state/'data';data.mkdir();workspace=state/'workspace';workspace.mkdir()
        (workspace/'docs').mkdir()
        (workspace/'docs'/'inventory.txt').write_text('Eight items in the synthetic sample.', encoding='utf-8')
        (workspace/'docs'/'review.txt').write_text(NOTE, encoding='utf-8')
        provider=ThreadingHTTPServer(('127.0.0.1',0),ActivityProvider)
        threading.Thread(target=provider.serve_forever,daemon=True).start()
        (data/'settings.json').write_text(json.dumps({'settingBaseOllama':f'http://127.0.0.1:{provider.server_port}',
            'settingRoutingPolicy':'local_only'}))
        env={**os.environ,'PRIVATE_AGENT_DATA_DIR':str(data),'PRIVATE_AGENT_MEMORY_DIR':str(state/'memory'),
            'PRIVATE_AGENT_WORKSPACE':str(workspace),'PRIVATE_AGENT_API_TOKEN':'','PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS':'false',
            'ANONYMIZED_TELEMETRY':'False'}
        port=free_port();url=f'http://127.0.0.1:{port}'
        log=(state/'server.log').open('w')
        process=subprocess.Popen([sys.executable,'-m','uvicorn','backend.api.main:app','--host','127.0.0.1','--port',str(port)],
            cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for _ in range(100):
                if process.poll() is not None: raise RuntimeError('Isolated app failed to start')
                try:
                    if requests.get(url+'/health',timeout=1).ok: break
                except requests.RequestException: pass
                time.sleep(.2)
            else: raise RuntimeError('Isolated startup timeout')
            screenshots=Path(os.environ.get('PRIVATE_AGENT_TEST_SCREENSHOTS', ROOT/'docs/screenshots'));screenshots.mkdir(parents=True,exist_ok=True)
            with sync_playwright() as p:
                browser=launch_browser(p)
                context=browser.new_context(viewport={'width':1440,'height':1000},service_workers='block')
                page=context.new_page();errors=[];external=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.on('request',lambda r:external.append(r.url) if not r.url.startswith((url,'data:','blob:')) else None)
                page.goto(url,wait_until='domcontentloaded')
                page.wait_for_function('typeof openAgentWorkspace === "function"')
                print('Activity app ready.',flush=True)
                try:
                    check_shell(page,screenshots)
                except Exception:
                    page.screenshot(path=str(screenshots/'step-e-failure.png'),full_page=True)
                    print('Shell diagnostic:',page.evaluate('({active:[...document.querySelectorAll(".workspace-view.active")].map(n=>n.id),focus:document.activeElement?.id,commands:document.getElementById("shellCommandDialog")?.textContent})'),errors,flush=True)
                    raise
                normalized=page.evaluate('normalizeChatResponse({draft:"UNAUTHORIZED_DRAFT",final_response:"<think>UNAUTHORIZED_THINK</think>Visible answer"})')
                assert normalized['draftText']=='', 'Legacy drafts must not be exposed as reasoning'
                assert normalized['finalText']=='Visible answer'
                page.evaluate('window.__activityCopied=""; navigator.clipboard.writeText=async text=>{window.__activityCopied=text;}')
                cap={'provider':'ollama','model_id':'activity-fixture','streaming':'supported','native_tool_calling':'supported',
                    'provider_reasoning':'supported','reasoning_display_allowed':True,'evidence_source':'Synthetic test only',
                    'verification_status':'configured'}
                response=page.request.put(url+'/api/runs/capabilities',data=cap);assert response.ok,response.text()
                # An actual paused run with a synthetic persisted backoff deadline.
                response=page.request.post(url+'/api/runs',data={'goal':'slow backoff fixture','model':'ollama/activity-fixture'})
                waiting=response.json()['id'];assert page.request.post(url+f'/api/runs/{waiting}/pause',data={}).ok
                with sqlite3.connect(data/'runs.sqlite3') as db:
                    snapshot=json.loads(db.execute('SELECT snapshot FROM runs WHERE id=?',(waiting,)).fetchone()[0])
                    snapshot.update(state='WAITING_FOR_EXTERNAL_RESOURCE',retry_not_before=time.time()+2,updated_at=time.time())
                    db.execute('UPDATE runs SET snapshot=? WHERE id=?',(json.dumps(snapshot),waiting))
                page.evaluate('(id)=>openTaskInChat(id)',waiting)
                waiting_panel=page.locator('#chatActivityHost .activity-panel')
                waiting_panel.get_by_role('button',name='Resume',exact=True).wait_for(timeout=4000)
                # External control must be discovered without changing mode or reopening.
                assert page.request.post(url+f'/api/runs/{waiting}/resume',data={}).ok
                waiting_panel.get_by_text('Receiving output',exact=True).wait_for(timeout=8000)
                waiting_panel.get_by_role('button',name='Interrupt',exact=True).click()
                print('Backoff deadline and external-tab resume observed.',flush=True)
                page.locator('#userInput').fill('draft plan fixture')
                page.keyboard.press('Control+k')
                page.locator('#shellCommandSearch').fill('Draft a plan')
                page.keyboard.press('Enter')
                page.get_by_role('button', name='Draft plan', exact=True).wait_for()
                assert page.locator('#runGoal').input_value() == 'draft plan fixture'
                options = page.get_by_text('Run settings', exact=True)
                options.click()
                routing = page.get_by_label('Routing for this task')
                save_default = page.get_by_role('button', name='Save as default', exact=True)
                routing.select_option('balanced')
                assert page.request.get(url+'/api/settings').json()['settingRoutingPolicy'] == 'local_only'
                page.get_by_label('Allow workspace content to selected providers').check()
                save_default.click()
                page.get_by_text('Default saved.', exact=True).wait_for()
                assert page.request.get(url+'/api/settings').json()['settingRoutingPolicy'] == 'balanced'
                routing.select_option('local_only')
                assert not page.get_by_label('Allow workspace content to selected providers').is_checked()
                assert page.get_by_label('Allow workspace content to selected providers').is_disabled()
                save_default.click()
                page.get_by_text('Default saved.', exact=True).wait_for()
                options.click()
                page.locator('#runModel').fill('ollama/activity-fixture');page.locator('#runModel').dispatch_event('change')
                # The chat shortcut returns to Chat after creating a task.
                # Start the fixture from the standalone workspace for the history checks.
                page.get_by_role('button',name='Close workspace',exact=True).click()
                page.get_by_role('button',name='Agent Workspace',exact=True).click()
                picker = page.locator('#runFilePicker')
                picker.locator('summary').click()
                picker.get_by_role('button', name='Open folder docs', exact=True).click()
                picker.get_by_role('button', name='Add file inventory.txt', exact=True).click()
                picker.get_by_role('button', name='Remove docs/inventory.txt', exact=True).wait_for()
                page.screenshot(path=str(screenshots/'workspace-file-picker.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.locator('#agentWorkspace').evaluate('n=>n.scrollWidth===n.clientWidth')
                assert picker.get_by_role('button', name='Open parent workspace folder').is_visible()
                page.screenshot(path=str(screenshots/'workspace-file-picker-mobile.png'),full_page=True)
                page.set_viewport_size({'width':1440,'height':1000})
                picker.get_by_role('button', name='Remove docs/inventory.txt', exact=True).click()
                path_field = picker.get_by_label('Workspace-relative path')
                path_field.fill('docs/inventory.txt')
                path_field.press('Enter')
                picker.get_by_role('button', name='Remove docs/inventory.txt', exact=True).wait_for()
                picker.get_by_role('button', name='Add file review.txt', exact=True).click()
                with page.expect_response(lambda response: response.url == url+'/api/runs'
                                          and response.request.method == 'POST') as created:
                    page.get_by_role('button', name='Draft plan').click()
                assert created.value.request.post_data_json['mode'] == 'plan'
                assert created.value.request.post_data_json['workspace_files'] == ['docs/inventory.txt','docs/review.txt']
                plan_id = created.value.json()['id']
                page.locator('#runDetail .activity-final').get_by_text('verify its contents.', exact=False).wait_for()
                (workspace/'docs'/'inventory.txt').write_text('New content written after capture.', encoding='utf-8')
                picker.locator('summary').click()
                evidence = page.locator('#runDetail .activity-evidence')
                evidence.locator('summary').click()
                text_view = evidence.get_by_label('Captured workspace text', exact=True)
                assert text_view.text_content() == 'Eight items in the synthetic sample.'
                final_view = page.locator('#runDetail .activity-final')
                assert evidence.bounding_box()['x'] > final_view.bounding_box()['x']
                evidence.get_by_label('Workspace evidence file').select_option('docs/review.txt')
                assert text_view.text_content() == NOTE
                assert text_view.locator('script').count() == 0
                assert not page.evaluate('window.__evidenceInjected === true')
                evidence.get_by_label('Workspace evidence file').select_option('docs/inventory.txt')
                page.screenshot(path=str(screenshots/'workspace-evidence-desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.locator('#agentWorkspace').evaluate('n=>n.scrollWidth===n.clientWidth')
                assert evidence.bounding_box()['y'] >= final_view.bounding_box()['y'] + final_view.bounding_box()['height']
                evidence.scroll_into_view_if_needed()
                page.screenshot(path=str(screenshots/'workspace-evidence-mobile.png'),full_page=True)
                page.set_viewport_size({'width':1440,'height':1000})
                page.get_by_role('button', name='Open in chat', exact=True).click()
                in_chat = page.locator('#chatActivityHost .activity-evidence')
                in_chat.locator('summary').click()
                assert in_chat.get_by_label('Captured workspace text').text_content() == 'Eight items in the synthetic sample.'
                page.get_by_role('button', name='Agent Workspace', exact=True).click()
                print('Workspace evidence verified in Chat and Agent Workspace.', flush=True)
                page.keyboard.press('Control+k')
                palette = page.locator('#shellCommandDialog')
                palette.locator('input').fill('search sessions')
                assert palette.get_by_role('button', name='Command Center', exact=True).count() == 1
                palette.locator('input').fill('draft fixture')
                recent_row = palette.get_by_role('button', name='draft plan fixture completed')
                recent_row.wait_for()
                page.keyboard.press('ArrowDown')
                assert recent_row.evaluate('node => node === document.activeElement')
                page.screenshot(path=str(screenshots/'workspace-command-desktop.png'))
                page.keyboard.press('Escape')
                palette.wait_for(state='hidden')
                assert page.locator('#agentWorkspace').is_visible()
                page.get_by_role('button', name='Close workspace', exact=True).click()
                page.keyboard.press('Control+k')
                palette.locator('input').fill(plan_id)
                recent_row.wait_for()
                page.keyboard.press('Enter')
                page.locator('#agentWorkspace #runDetail h2').get_by_text('draft plan fixture').wait_for()
                row = page.locator('#runList [aria-current="true"]')
                row.focus()
                page.evaluate('window.__focusedHistory = document.activeElement')
                page.wait_for_timeout(2150)
                assert page.evaluate('document.activeElement === window.__focusedHistory')
                page.screenshot(path=str(screenshots/'workspace-plan-desktop.png'), full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.locator('#agentWorkspace').evaluate('n=>n.scrollWidth===n.clientWidth')
                page.screenshot(path=str(screenshots/'workspace-plan-mobile.png'), full_page=True)
                page.keyboard.press('Control+k')
                palette.locator('input').fill('draft fixture')
                recent_row.wait_for()
                assert palette.evaluate('dialog => dialog.scrollWidth === dialog.clientWidth')
                page.screenshot(path=str(screenshots/'workspace-command-mobile.png'))
                page.keyboard.press('Escape')
                palette.wait_for(state='hidden')
                page.set_viewport_size({'width':1440,'height':1000})
                page.get_by_role('button', name='Use plan').click()
                page.get_by_role('button', name='Start run', exact=True).wait_for()
                assert page.locator('#runBranchDraft').is_visible()
                assert page.get_by_role('radio', name='Run', exact=True).is_checked()
                assert 'verify its contents.' in page.locator('#runGoal').input_value()
                assert row.inner_text().startswith('draft plan fixture')
                print('Plan mode, history focus, and plan reuse verified.',flush=True)
                page.locator('#runGoal').fill('slow synthetic response')
                page.get_by_text('Run settings', exact=True).click()
                page.locator('#runReasoningConsent').check()
                with page.expect_response(lambda response: response.url == url+'/api/runs'
                                          and response.request.method == 'POST') as branched:
                    page.get_by_role('button',name='Start run',exact=True).click()
                assert branched.value.json()['source_run_id'] == plan_id
                source_button = page.get_by_role('button', name='View source task', exact=True)
                source_button.wait_for()
                panel=page.locator('#runDetail .activity-panel')
                panel.get_by_text('Receiving output',exact=True).wait_for(timeout=15000)
                assert panel.evaluate('(n)=>getComputedStyle(n).getPropertyValue("--activity-accent").trim().toLowerCase()')=='#bba780'
                print('Live output observed.',flush=True)
                assert panel.locator('.activity-answer').inner_text()
                assert not panel.locator('.activity-reasoning').is_visible()
                panel.get_by_role('checkbox',name='Provider reasoning').check()
                panel.locator('.activity-reasoning').get_by_text('Synthetic provider reasoning.',exact=False).wait_for()
                panel.get_by_role('button',name='Pause',exact=True).click()
                panel.get_by_text('Paused',exact=True).wait_for()
                panel.get_by_role('button',name='Resume',exact=True).click()
                panel.get_by_role('button',name='Interrupt',exact=True).click()
                panel.get_by_text('Interrupted',exact=True).wait_for()
                print('Pause/resume/interrupt verified.',flush=True)
                panel.get_by_role('button',name='Copy diagnostics',exact=True).click()
                assert 'Synthetic provider reasoning' not in page.evaluate('window.__activityCopied')
                panel.get_by_label('Display mode').select_option('verbose')
                page.screenshot(path=str(screenshots/'activity-desktop-dark.png'),full_page=True)
                source_button.click()
                page.locator('#runDetail h2').get_by_text('draft plan fixture', exact=True).wait_for()
                page.get_by_role('button', name='Branch task', exact=True).click()
                page.locator('#runBranchDraft').wait_for()
                assert page.locator('#runGoal').input_value() == 'draft plan fixture'
                page.get_by_role('button', name='Unlink source', exact=True).click()
                page.get_by_role('radio', name='Run', exact=True).check()
                # Critical approval remains visible even with activity display off.
                held = []
                context.route('**/pending-action/*', lambda route: held.append(route))
                page.locator('#runGoal').fill('approval synthetic write');page.get_by_role('button',name='Start run',exact=True).click()
                approve = panel.get_by_role('button',name='Approve action',exact=True)
                approve.wait_for(timeout=15000)
                history_filter = page.get_by_label('Filter task history', exact=True)
                history_filter.select_option('approval')
                pending_entry = page.locator('#runList .run-row').filter(has_text='approval synthetic write')
                pending_entry.wait_for()
                assert page.locator('#runList .run-row').count() == 1
                panel.get_by_label('Display mode').select_option('off')
                assert approve.is_visible() and approve.is_disabled()
                for _ in range(20):
                    if held: break
                    page.wait_for_timeout(100)
                assert held
                for route in held: route.continue_()
                context.unroute('**/pending-action/*')
                exact = panel.get_by_label('Action arguments', exact=True)
                exact.get_by_text('end of exact approval preview', exact=False).wait_for()
                assert exact.locator('pre').all_text_contents() == ['report.txt', REPORT]
                page.screenshot(path=str(screenshots/'workspace-exact-approval.png'),full_page=True)
                assert not (workspace/'report.txt').exists()
                approve.click()
                panel.locator('.activity-final').filter(has_text='Completed.').wait_for(timeout=15000)
                assert (workspace/'report.txt').read_text()==REPORT
                page.locator('#runList').get_by_text('No tasks awaiting approval.').wait_for()
                history_filter.select_option('all')
                print('Approval and verified write passed.',flush=True)
                panel.get_by_label('Display mode').select_option('standard')
                panel.locator('.activity-tool').get_by_text('write_file',exact=True).wait_for()
                filter_box=panel.get_by_role('searchbox',name='Filter tool activity')
                filter_box.fill('no fixture tool')
                panel.get_by_text('No matching tools',exact=True).wait_for()
                filter_box.fill('write_file')
                panel.locator('.activity-tool').get_by_text('write_file',exact=True).wait_for()
                filter_box.clear()
                page.screenshot(path=str(screenshots/'activity-workspace-verified.png'),full_page=True)
                page.get_by_role('button',name='Open in chat',exact=True).click()
                chat=page.locator('#chatActivityHost .activity-panel')
                chat.locator('.activity-final').get_by_text('Completed.',exact=False).wait_for()
                assert page.locator('#userInput').is_editable()
                chat.get_by_label('Display mode').select_option('standard')
                page.reload(wait_until='domcontentloaded')
                page.locator('#chatActivityHost .activity-final').get_by_text('Completed.',exact=False).wait_for(timeout=10000)
                assert page.locator('#chatActivityHost .activity-panel').get_attribute('data-mode')=='standard'
                assert page.locator('#messages .activity-panel').count()==0
                assert chat.get_attribute('data-state')=='COMPLETED'
                assert chat.locator('.activity-status').evaluate('(n)=>getComputedStyle(n).color')=='rgb(130, 188, 155)'
                def check_contrast():
                    ratios=page.locator('#chatActivityHost .activity-panel').evaluate('''n=>{
                        const rgb=s=>s.match(/[\\d.]+/g).slice(0,3).map(Number);
                        const lum=a=>a.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
                        const bg=lum(rgb(getComputedStyle(n).backgroundColor));
                        return [n,n.querySelector('.activity-meta'),n.querySelector('.activity-status')].map(e=>{
                            const fg=lum(rgb(getComputedStyle(e).color));return (Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05);
                        });
                    }''')
                    assert min(ratios)>=4.5,ratios
                    print('Panel primary/secondary/status contrast: '+str([round(r,2) for r in ratios]),flush=True)
                check_contrast()
                page.screenshot(path=str(screenshots/'activity-chat-desktop.png'),full_page=True)
                page.set_viewport_size({'width':1024,'height':900})
                tablet=page.locator('#chatActivityHost').bounding_box()
                assert tablet['x']>=0 and tablet['x']+tablet['width']<=1024.5,tablet
                page.screenshot(path=str(screenshots/'activity-tablet-dark.png'),full_page=True)
                page.set_viewport_size({'width':1440,'height':1000})
                # Component rendering treats malicious content as text and bounds long tool output.
                security=page.evaluate('''() => {
                    const host=document.createElement('div');document.body.append(host);
                    const id=localStorage.getItem('privateAgent.activity.chatRun');
                    const panel=PrivateAgentActivity.mount(host,id), state=panel.feed.state;
                    const original=state.run.final_response;
                    state.run.final_response='<img src=x onerror="window.__activityXss=1">';panel.render();
                    const noImage=panel.root.querySelectorAll('img,script').length===0;
                    const sequence=state.cursor+1;
                    PrivateAgentActivityState.applyEvent(state,{id:sequence,run_id:id,type:'tool_started',created_at:Date.now()/1000,
                        payload:{in_flight:{id:'xss-test',tool:'<img src=x>',arguments:{password:'NEVER_COPY_PASSWORD'}}}});
                    PrivateAgentActivityState.applyEvent(state,{id:sequence+1,run_id:id,type:'tool_completed',created_at:Date.now()/1000,
                        payload:{observations:[{action_id:'xss-test',tool:'<img src=x>',output:{verified:true,content:'z'.repeat(1000000)}}]}});
                    panel.render();
                    const bounded=panel.root.textContent.length<20000;
                    const safeCopy=!JSON.stringify(PrivateAgentActivityState.diagnostics(state)).includes('NEVER_COPY_PASSWORD');
                    state.run.final_response=original;panel.dispose();host.remove();
                    return {noImage,bounded,safeCopy,noExecution:!window.__activityXss};
                }''')
                assert all(security.values()),security
                # Theme and narrow screen must not clip controls or composer.
                page.evaluate('applyPresetTheme("light")')
                page.set_viewport_size({'width':390,'height':844})
                page.screenshot(path=str(screenshots/'activity-mobile-light.png'),full_page=True)
                bounds=page.locator('#chatActivityHost').bounding_box()
                assert bounds['x']>=0 and bounds['x']+bounds['width']<=390.5,bounds
                assert page.locator('#userInput').is_visible()
                assert page.locator('#chatActivityHost').evaluate('n=>{n.scrollTop=n.scrollHeight;const moved=n.scrollTop>0;n.scrollTop=0;return moved;}')
                check_contrast()
                page.emulate_media(reduced_motion='reduce')
                assert page.locator('#chatActivityHost .activity-status').evaluate('(n)=>getComputedStyle(n,"::before").animationName')=='none'
                assert not page.locator('[data-reasoning-effort]').count()
                toggle=page.locator('#chatActivityHost .activity-toggle')
                page.keyboard.press('Tab');toggle.focus()
                assert toggle.evaluate('(n)=>getComputedStyle(n).outlineStyle')=='solid'
                assert toggle.evaluate('(n)=>getComputedStyle(n).outlineWidth')=='2px'
                page.keyboard.press('Enter')
                assert toggle.get_attribute('aria-expanded')=='false'
                page.locator('#chatActivityHost').get_by_role('button',name='Expand activity',exact=True).click()
                # Existing chat still uses its original endpoint, not run creation.
                page.route('**/api/chat',lambda route:route.fulfill(status=200,content_type='text/event-stream',
                    body='data: {"done":true,"response":"Legacy chat intact"}\n\n'))
                page.locator('#userInput').fill('legacy regression');page.locator('#sendBtn').click()
                page.locator('#messages').get_by_text('Legacy chat intact',exact=False).wait_for(timeout=10000)
                page.evaluate('openAgentWorkspace()')
                page.locator('#runModel').fill('ollama/activity-fixture')
                page.locator('#runGoal').fill('unresolved approval fixture')
                page.get_by_role('button', name='Start run', exact=True).click()
                panel = page.locator('#runDetail .activity-panel')
                panel.get_by_role('button', name='Approve action', exact=True).click()
                panel.get_by_label('Display mode').select_option('off')
                inspection = panel.get_by_text('Inspect unresolved tool action', exact=True)
                inspection.click()
                panel.locator('.activity-unresolved pre').get_by_text('missing/report.txt', exact=False).wait_for()
                assert not panel.get_by_role('button', name='Resume', exact=True).is_visible()
                assert not (workspace/'missing'/'report.txt').exists()
                print('Unresolved tool inspection verified with activity display off.', flush=True)
                assert not errors,errors
                assert not external,external
                browser.close()
            print('PASS: live tokens, gated reasoning, pause/resume/interrupt, mandatory approval in Off, diagnostics, chat restoration, keyboard/mobile/light, XSS/long-output bounds and legacy chat. No JS errors or external requests.')
        finally:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
            provider.shutdown();provider.server_close();log.close()


if __name__=='__main__': main()

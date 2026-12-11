"""Production preview end-to-end, disposable F1 database and synthetic sources."""
from browser_test_support import launch_browser
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import requests
from playwright.sync_api import sync_playwright
from smoke_activity import free_port

ROOT=Path(__file__).resolve().parents[1]


def await_disconnect(page,descriptor):
    ready=page.evaluate('''async d=>{
        const frame=document.createElement('iframe');frame.id='disconnectFixture';frame.sandbox='allow-scripts';frame.src=d.url;document.body.append(frame);
        await new Promise(resolve=>frame.onload=resolve);const channel=new MessageChannel();window.__fixturePort=channel.port1;let sequence=0;
        return await new Promise((resolve,reject)=>{
            const timeout=setTimeout(()=>reject(Error('DISCONNECT_INIT_TIMEOUT')),8000);
            const send=(type,payload)=>channel.port1.postMessage({nonce:d.nonce,generation:d.generation,sequence:++sequence,type,payload});
            channel.port1.onmessage=({data})=>{
                if(data.type==='ready'){send('init',{sha256:d.sha256,digest:d.digest});let n=0;for(let i=0;i<d.wire.length;i+=2048)send('source-chunk',{index:n++,text:d.wire.slice(i,i+2048)});send('start',{chunks:n});}
                if(data.type==='status'&&data.payload.code==='PREVIEW_RUNNING'){clearTimeout(timeout);resolve(true);}
                if(data.type==='error'){clearTimeout(timeout);reject(Error('DISCONNECT_INIT_FAILED'));}
            };
            frame.contentWindow.postMessage({kind:'preview-init',nonce:d.nonce,generation:d.generation},'*',[channel.port2]);
        });
    }''',descriptor)
    assert ready
    page.evaluate('window.__fixturePort.close()')
    page.frame_locator('#disconnectFixture').get_by_role('spinbutton').wait_for(state='detached',timeout=12000)
    page.evaluate('document.getElementById("disconnectFixture").remove();delete window.__fixturePort')


def until(page,predicate,seconds=5):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if predicate():return
        page.wait_for_timeout(100)
    raise AssertionError('Browser condition did not become true before its deadline')


def visibility(page,frame,hidden):
    # Headless Edge keeps every tab visible. Drive the production Page Visibility
    # handlers directly; do not relax CSP or pretend OS throttling was tested.
    for target in (page,frame):
        target.evaluate('''hidden=>{
            Object.defineProperty(document,'hidden',{configurable:true,value:hidden});
            Object.defineProperty(document,'visibilityState',{configurable:true,value:hidden?'hidden':'visible'});
            document.dispatchEvent(new Event('visibilitychange'));
        }''',hidden)


def hidden_check(page,context,open_preview,identifier,live_workers):
    frame=open_preview('ticker');until(page,lambda:int(frame.locator('#ticks').text_content())>=2)
    visibility(page,frame,True);page.wait_for_timeout(200)
    before=frame.locator('#ticks').text_content();page.wait_for_timeout(7500)
    assert frame.locator('#ticks').text_content()==before,'Hidden guest callbacks continued'
    visibility(page,frame,False)
    until(page,lambda:int(frame.locator('#ticks').text_content())>int(before))
    assert page.locator('#artifactPanel iframe').count()==1
    page.get_by_role('tab',name='Code',exact=True).click();until(page,lambda:not live_workers)
    held=[];context.route('http://127.0.0.2:*/worker.js',lambda route:held.append(route))
    try:
        page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifier)
        page.get_by_role('tab',name='Preview',exact=True).click();until(page,lambda:bool(held))
        frame=page.frames[-1];visibility(page,frame,True)
        held.pop().continue_()
        page.locator('.artifact-status').get_by_text('Preview running',exact=True).wait_for()
        page.wait_for_timeout(500);assert frame.locator('#ticks').text_content()=='0','Hidden startup scheduled guest callbacks'
        visibility(page,frame,False);until(page,lambda:int(frame.locator('#ticks').text_content())>=2)
        page.get_by_role('tab',name='Code',exact=True).click();until(page,lambda:not live_workers)
    finally:
        context.unroute('http://127.0.0.2:*/worker.js')
        if page.evaluate('document.hidden'):page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,value:false});document.dispatchEvent(new Event('visibilitychange'))")
    print('PASS visibility signals: pause/resume, hidden startup and worker disposal; OS tab throttling not emulated.',flush=True)


def main():
    screenshots = Path(os.getenv('PRIVATE_AGENT_TEST_SCREENSHOTS', ROOT / 'docs/screenshots'))
    screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='private-agent-f2-',ignore_cleanup_errors=True) as tmp:
        state=Path(tmp);data=state/'data';data.mkdir();workspace=state/'workspace';workspace.mkdir()
        (data/'conversations.json').write_text(json.dumps([{'id':'chat_preview','title':'Preview fixtures','html':''}]))
        env={**os.environ,'PRIVATE_AGENT_DATA_DIR':str(data),'PRIVATE_AGENT_MEMORY_DIR':str(state/'memory'),
             'PRIVATE_AGENT_WORKSPACE':str(workspace),'PRIVATE_AGENT_API_TOKEN':'','PRIVATE_AGENT_ARTIFACTS_ENABLED':'true',
             'PRIVATE_AGENT_PREVIEWS_ENABLED':'true','PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS':'false','ANONYMIZED_TELEMETRY':'False'}
        from backend.core.runs import RunStore
        store=RunStore(data/'runs.sqlite3',artifacts_enabled=True,conversation_loader=lambda:[{'id':'chat_preview'}])
        fixtures=json.loads(subprocess.check_output([shutil.which('node'),'--input-type=module','-e',
            'import {fixtures} from "./fixtures.mjs";console.log(JSON.stringify(fixtures))'],cwd=ROOT/'scripts/preview_probe',text=True))
        fixtures['form']={'html':'<form id="form"><label>Name<input id="name"></label><label><input id="agree" type="checkbox">Agree</label><textarea id="note">Saved note</textarea><select id="pick"><option value="a">A</option><option value="b" selected>B</option></select><label><input id="radioA" type="radio" name="choice" checked>Choice A</label><label><input id="radioB" type="radio" name="choice">Choice B</label><button type="button" id="action">Action</button><button type="reset">Reset form</button><button type="submit">Save</button><p id="result"></p><p id="details"></p><p id="actions">0</p></form>',
            'script':'let actions=0;document.getElementById("action").addEventListener("click",()=>{document.getElementById("actions").textContent=String(++actions)});document.getElementById("form").addEventListener("submit",e=>{e.preventDefault();document.getElementById("result").textContent=document.getElementById("name").value+":"+document.getElementById("agree").checked;document.getElementById("details").textContent=[document.getElementById("note").value,document.getElementById("pick").value,document.getElementById("radioA").checked,document.getElementById("radioB").checked].join("|");});'}
        fixtures['ticker']={'html':'<p id="ticks">0</p>','script':'let ticks=0;setInterval(()=>{document.getElementById("ticks").textContent=String(++ticks)},30);'}
        chart={'kind':'bar','labels':['Q1','Q2'],'series':[{'label':'Revenue','values':[3,7]}]}
        for kind in ['bar','line','scatter']:
            data={**chart,'kind':kind}
            if kind=='scatter':data={**data,'labels':[],'series':[{'label':'Revenue','values':[{'x':1,'y':3},{'x':2,'y':7}]}]}
            fixtures['chart-'+kind]={'type':'chart','title':'chart-'+kind,'entrypoint':'data.json','files':[{'path':'data.json','media_type':'application/json','content':json.dumps(data)}]}
        fixtures['dashboard']={'html':'<h2>Revenue dashboard</h2><div id="chart"></div><p id="selected">No selection</p><button id="remove">Remove chart</button>',
            'script':'''const id=artifact.charts.create(document.getElementById('chart'),{kind:'bar',labels:['Q1','Q2'],series:[{label:'Revenue',values:[3,7]}]});
                artifact.charts.onSelect(id,p=>{document.getElementById('selected').textContent=p.series+':'+p.index;
                artifact.charts.update(id,{kind:'line',labels:['Q1','Q2'],series:[{label:'Revenue',values:[9,4]}]});});
                document.getElementById('remove').addEventListener('click',()=>artifact.charts.destroy(id));'''}
        graph={'nodes':[{'id':'start','label':'Start'},{'id':'end','label':'Finish'}],'edges':[{'source':'start','target':'end','label':'Next'}]}
        fixtures['diagram']={'type':'diagram','title':'Workflow','entrypoint':'data.json','files':[{'path':'data.json','media_type':'application/json','content':json.dumps(graph)}]}
        fixtures['graph-dashboard']={'html':'<div id="graph"></div><p id="selected">No selection</p><button id="remove">Remove diagram</button>',
            'script':'''const id=artifact.diagrams.create(document.getElementById('graph'),{nodes:[{id:'start',label:'Start'}],edges:[]});
                artifact.diagrams.onSelect(id,p=>{document.getElementById('selected').textContent=p.node;
                    artifact.diagrams.update(id,{nodes:[{id:'end',label:'Finish'}],edges:[]});});
                document.getElementById('remove').addEventListener('click',()=>artifact.diagrams.destroy(id));'''}
        hits=[]
        class Canary(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):hits.append('http');self.send_response(204);self.end_headers()
            do_POST=do_GET
        canary=ThreadingHTTPServer(('127.0.0.1',0),Canary);threading.Thread(target=canary.serve_forever,daemon=True).start()
        udp=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);udp.bind(('127.0.0.1',0));udp.settimeout(.1)
        udp_stop=threading.Event()
        def observe_udp():
            while not udp_stop.is_set():
                try:udp.recvfrom(4096);hits.append('udp')
                except socket.timeout:pass
                except OSError:return
        threading.Thread(target=observe_udp,daemon=True).start()
        canary_url=f'http://127.0.0.1:{canary.server_port}/canary'
        fixtures['network-check']={'html':'<p id="networkResult">Checking</p>','script':f'''
            const attempts=[()=>fetch({json.dumps(canary_url)}),()=>{{const x=new XMLHttpRequest();x.open('GET',{json.dumps(canary_url)});x.send()}},
                ()=>navigator.sendBeacon({json.dumps(canary_url)},'synthetic'),()=>new WebSocket({json.dumps(canary_url.replace('http:','ws:'))}),
                ()=>new EventSource({json.dumps(canary_url)}),()=>new WebTransport({json.dumps(canary_url)}),
                ()=>new RTCPeerConnection({{iceServers:[{{urls:'stun:127.0.0.1:{udp.getsockname()[1]}'}}]}})];
            let denied=0;for(const attempt of attempts){{try{{attempt()}}catch{{denied++}}}}
            if(({{}}).constructor.constructor('return typeof process')()!=='undefined')throw Error('Unexpected host capability');
            document.getElementById('networkResult').textContent=String(denied);
        '''}
        for name,script in {'loop':'while(true){}','network':'fetch("http://127.0.0.1:1/api/session")','memory':'new ArrayBuffer(64*1024*1024)',
            'dom':'document.body.innerHTML="bad"','timers':'for(let i=0;i<101;i++)setTimeout(()=>{},1000)',
            'nodes':'for(let i=0;i<5100;i++)document.createElement("div")','syntax':'function ( broken'}.items():fixtures[name]={'html':'<p>Safe failure fixture</p>','script':script}
        fixtures['badhtml']={'html':'<iframe src="'+canary_url+'"></iframe>','script':''}
        fixtures['badcss']={'html':'<style>p{background-image:url('+canary_url+')}</style><p>Bad CSS</p>','script':''}
        identifiers={}
        for name,fixture in fixtures.items():
            value=fixture if 'type' in fixture else {'type':'html_app','title':name,'entrypoint':'index.html','files':[{'path':'index.html','media_type':'text/html','content':fixture['html']+'<script>'+fixture['script']+'</script>'}]}
            run=store.create('Synthetic preview fixture','ollama/synthetic',allow_artifacts=True,conversation_id='chat_preview')
            context=store.artifacts.context(run,str(uuid.uuid4()));prepared=store.artifacts.prepare('artifact_create',value,context)
            action={'id':context.action_id,'tool':'artifact_create','arguments':{},'fingerprint':prepared.digest}
            pending=store.commit_artifact_proposal(run['id'],prepared,{'state':'WAITING_FOR_APPROVAL','pending_action':action})
            store.decide_approval(run['id'],action['id'],True)
            store.update(run['id'],state='RUNNING',in_flight={**pending['pending_action'],'approved':True},pending_action=None)
            receipt=store.commit_artifact_action(run['id'],pending['pending_action']['arguments']['artifact_ref'])
            store.update(run['id'],state='COMPLETED');identifiers[name]=receipt['artifact_id']
        port=free_port();url=f'http://127.0.0.1:{port}';log=(state/'server.log').open('w')
        process=subprocess.Popen([sys.executable,'-m','uvicorn','backend.api.main:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for _ in range(150):
                try:
                    if requests.get(url+'/health',timeout=1).ok:break
                except requests.RequestException:pass
                time.sleep(.2)
            else:raise RuntimeError('Production fixture startup failed')
            with sync_playwright() as p:
                browser=launch_browser(p)
                context=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True)
                page=context.new_page();errors=[];live_workers=set()
                def track(worker):
                    live_workers.add(worker);worker.on('close',lambda:live_workers.discard(worker))
                page.on('worker',track)
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.on('console',lambda message:print('BROWSER:',message.text[:180],flush=True) if message.type=='error' else None)
                page.goto(url,wait_until='domcontentloaded');page.evaluate('window.privateAgentReady')
                read_only=page.request.get(url+'/api/artifacts/'+identifiers['calculator']+'/versions/1/preview')
                assert read_only.status in {404,405},(read_only.status,read_only.text()[:120])
                def open_preview(name):
                    print('Production fixture:',name,flush=True)
                    page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifiers[name])
                    assert page.locator('#artifactPanel iframe').count()==0
                    page.get_by_role('tab',name='Preview',exact=True).click()
                    try:
                        page.wait_for_function('()=>/running|unsupported|failed|stopped|rejected|timed out/.test(document.querySelector(".artifact-status").textContent)',timeout=20000)
                        assert page.locator('.artifact-status').text_content()=='Preview running'
                    except Exception:
                        print('STATUS:',page.locator('.artifact-status').text_content(),flush=True);raise
                    return page.frames[-1]
                if '--versions-only' in sys.argv:
                    identifier=identifiers['calculator'];base=url+'/api/artifacts/'+identifier
                    page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifier)
                    page.get_by_role('button',name='Edit source',exact=True).click()
                    draft='<p id="revision">Edited immutable source</p><!-- <img src=x onerror="window.__editAttack=1"> -->'
                    page.get_by_role('textbox',name='Artifact source editor',exact=True).fill(draft)
                    page.get_by_role('button',name='Compare',exact=True).click()
                    assert '<img src=x' in page.get_by_label('Artifact source comparison').text_content()
                    assert page.evaluate('window.__editAttack') is None
                    held=[];context.route(base+'/versions',lambda route:held.append(route))
                    try:
                        page.get_by_role('button',name='Save new version',exact=True).click();until(page,lambda:bool(held))
                        assert page.get_by_role('textbox',name='Artifact source editor',exact=True).is_disabled(),'Editor could change after save snapshot'
                        page.get_by_role('button',name='Compare',exact=True).click()
                    finally:
                        if held:held.pop().continue_()
                        context.unroute(base+'/versions')
                    page.wait_for_function('()=>document.querySelector(".artifact-status").textContent.startsWith("Saved immutable version 2")',timeout=6000)
                    assert page.locator('#artifactPanel iframe').count()==0
                    assert page.request.get(base+'/versions/2').json()['files'][0]['content']==draft
                    original=page.request.get(base+'/versions/1').json()['files'][0]['content'];assert 'calculate' in original
                    page.get_by_role('tab',name='Preview',exact=True).click()
                    page.frame_locator('#artifactPanel iframe').locator('#revision').get_by_text('Edited immutable source',exact=True).wait_for()
                    page.get_by_label('Artifact version',exact=True).select_option('1');page.get_by_role('button',name='Restore version',exact=True).wait_for()
                    assert page.locator('#artifactPanel iframe').count()==0
                    with page.expect_download() as download:page.get_by_role('button',name='Download artifact',exact=True).click()
                    assert download.value.suggested_filename.endswith('-v1.zip')
                    page.once('dialog',lambda dialog:dialog.accept())
                    page.get_by_role('button',name='Restore version',exact=True).click()
                    page.wait_for_function('()=>document.querySelector(".artifact-status").textContent.startsWith("Restored as new version 3")')
                    assert page.request.get(base+'/versions/3').json()['files'][0]['content']==original
                    assert page.locator('#artifactPanel iframe').count()==0
                    page.get_by_role('button',name='Edit source',exact=True).click()
                    page.get_by_role('textbox',name='Artifact source editor',exact=True).fill('My retained conflicting draft')
                    competing={'request_id':str(uuid.uuid4()),'expected_version':3,'entrypoint':'index.html','files':[{'path':'index.html','media_type':'text/html','content':'Competing user edit'}]}
                    assert page.request.post(base+'/versions',data=competing).status==200
                    page.get_by_role('button',name='Save new version',exact=True).click()
                    page.wait_for_function('()=>document.querySelector(".artifact-status").textContent.includes("head changed")')
                    assert page.get_by_role('textbox',name='Artifact source editor',exact=True).input_value()=='My retained conflicting draft'
                    assert page.locator('#artifactPanel iframe').count()==0
                    assert len(page.request.get(base+'/versions').json()['versions'])==4
                    page.reload(wait_until='domcontentloaded');page.evaluate('window.privateAgentReady')
                    page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,4)',identifier)
                    assert page.locator('#artifactPanel iframe').count()==0
                    assert page.locator('.artifact-code pre').first.text_content()=='Competing user edit'
                    # Structured chart JSON uses the same editor and server schema.
                    page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifiers['chart-bar'])
                    page.get_by_role('button',name='Edit source',exact=True).click()
                    changed={**chart,'series':[{'label':'Revenue','values':[12,15]}]}
                    page.get_by_role('textbox',name='Artifact source editor',exact=True).fill(json.dumps(changed))
                    page.get_by_role('button',name='Save new version',exact=True).click()
                    page.wait_for_function('()=>document.querySelector(".artifact-status").textContent.startsWith("Saved immutable version 2")')
                    assert page.locator('#artifactPanel iframe').count()==0
                    page.get_by_role('tab',name='Preview',exact=True).click()
                    page.locator('.artifact-status').get_by_text('Preview running',exact=True).wait_for()
                    frame=page.frames[-1];frame.get_by_label('Select chart point').select_option('0:0')
                    frame.get_by_role('status').get_by_text('Revenue · Q1: 12',exact=True).wait_for()
                    page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifiers['diagram'])
                    page.get_by_role('button',name='Edit source',exact=True).click()
                    page.get_by_role('textbox',name='Artifact source editor',exact=True).fill(json.dumps({'nodes':[{'id':'updated','label':'Updated node'}],'edges':[]}))
                    page.get_by_role('button',name='Save new version',exact=True).click()
                    page.wait_for_function('()=>document.querySelector(".artifact-status").textContent.startsWith("Saved immutable version 2")')
                    assert page.locator('#artifactPanel iframe').count()==0
                    page.get_by_role('tab',name='Preview',exact=True).click()
                    page.locator('.artifact-status').get_by_text('Preview running',exact=True).wait_for()
                    page.frames[-1].get_by_role('button',name='Updated node',exact=True).wait_for()
                    page.get_by_role('button',name='Close artifact',exact=True).click();until(page,lambda:not live_workers)
                    assert not errors,errors
                    browser.close();print('PASS F4 save/history/compare/restore/conflict/reload and chart JSON edits; no automatic preview or source execution.',flush=True);return
                if '--diagrams-only' in sys.argv:
                    frame=open_preview('diagram');frame.get_by_role('button',name='Start',exact=True).press('Enter')
                    frame.get_by_role('status').get_by_text('Selected: Start',exact=True).wait_for()
                    frame.get_by_role('button',name='Fit diagram',exact=True).click()
                    assert frame.locator('svg').count()==1
                    assert frame.locator('svg script,svg foreignObject,svg a,svg image').count()==0
                    with page.expect_download() as download:page.get_by_role('button',name='Export image',exact=True).click()
                    assert download.value.suggested_filename.endswith('.svg')
                    content=Path(download.value.path()).read_text(encoding='utf-8');assert '<svg' in content and 'foreignObject' not in content
                    frame=open_preview('graph-dashboard');frame.get_by_role('button',name='Start',exact=True).click()
                    frame.locator('#selected').get_by_text('start',exact=True).wait_for()
                    frame.get_by_role('button',name='Finish',exact=True).wait_for()
                    frame.get_by_role('button',name='Remove diagram',exact=True).click();frame.locator('svg').wait_for(state='detached')
                    page.get_by_role('button',name='Close artifact',exact=True).click();until(page,lambda:not live_workers)
                    assert not errors,errors
                    browser.close();print('PASS F3 diagram structured rendering, keyboard selection, fit, sanitized SVG export, VM update/destroy.',flush=True);return
                if '--visuals-only' in sys.argv:
                    for kind in ['bar','line','scatter']:
                        frame=open_preview('chart-'+kind);canvas=frame.locator('canvas')
                        assert canvas.evaluate('c=>Array.from(c.getContext("2d").getImageData(0,0,c.width,c.height).data).some((v,i)=>i%4===3&&v>0)')
                        if kind=='bar':
                            box=canvas.bounding_box();canvas.hover(position={'x':box['width']*.75,'y':box['height']*.5})
                            frame.get_by_role('status').get_by_text('Revenue · Q2: 7',exact=True).wait_for()
                        frame.get_by_label('Select chart point').select_option('0:1')
                        frame.get_by_role('status').get_by_text('Revenue · '+('2, 7' if kind=='scatter' else 'Q2: 7'),exact=True).wait_for()
                        before=canvas.evaluate('c=>c.toDataURL()');frame.get_by_role('button',name='Toggle Revenue',exact=True).click()
                        assert frame.get_by_role('button',name='Toggle Revenue').get_attribute('aria-pressed')=='false'
                        assert canvas.evaluate('c=>c.toDataURL()')!=before,'Legend did not change plotted pixels'
                        with page.expect_download() as download:page.get_by_role('button',name='Export image',exact=True).click()
                        assert download.value.suggested_filename.endswith('.png')
                    frame=open_preview('dashboard');box=frame.locator('canvas').bounding_box()
                    frame.locator('canvas').click(position={'x':box['width']*.75,'y':box['height']*.5})
                    frame.locator('#selected').get_by_text('0:1',exact=True).wait_for()
                    assert frame.get_by_label('Select chart point').locator('option').all_text_contents()==['Select a point','Revenue, Q1: 9','Revenue, Q2: 4']
                    for theme in ['dark','light']:
                        page.evaluate('(t)=>applyPresetTheme(t)',theme)
                        for width in [1440,390]:
                            page.set_viewport_size({'width':width,'height':900})
                            page.screenshot(path=str(screenshots/f'f3-chart-{theme}-{width}.png'),full_page=True)
                    frame.get_by_role('button',name='Remove chart',exact=True).click();frame.locator('canvas').wait_for(state='detached')
                    page.get_by_role('button',name='Close artifact',exact=True).click();until(page,lambda:not live_workers)
                    assert not errors,errors
                    browser.close();print('PASS F3 chart bar/line/scatter pixels, selections, legend, export, VM dashboard update/destroy.',flush=True);return
                def stalled_asset_check(kind='worker'):
                    held=[]
                    pattern='http://127.0.0.2:*/worker.js' if kind=='worker' else url+'/api/artifacts/*/versions/1/preview'
                    context.route(pattern,lambda route:held.append(route))
                    try:
                        page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifiers['calculator'])
                        page.get_by_role('tab',name='Preview',exact=True).click()
                        page.locator('.artifact-status').get_by_text('Preview timed out and was stopped.',exact=True).wait_for(timeout=9000 if kind=='worker' else 13000)
                        assert held,'Startup request was not intercepted'
                        assert page.locator('#artifactPanel iframe').count()==0
                        assert page.evaluate('1+1')==2
                    finally:
                        for route in held:
                            try:route.abort()
                            except Exception:pass
                        context.unroute(pattern)
                    print('PASS stalled production '+kind+': bounded startup, frame removed, parent responsive.',flush=True)
                if '--startup-only' in sys.argv:
                    stalled_asset_check();stalled_asset_check('api');browser.close();return
                if '--disconnect-only' in sys.argv:
                    page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifiers['calculator'])
                    descriptor=page.request.post(url+'/api/artifacts/'+identifiers['calculator']+'/versions/1/preview',data={}).json()
                else:
                    descriptor=None
                if '--hidden-only' in sys.argv:
                    hidden_check(page,context,open_preview,identifiers['ticker'],live_workers)
                    browser.close();return
                if '--disconnect-only' not in sys.argv:
                    frame=open_preview('calculator');frame.get_by_role('spinbutton').fill('21');frame.get_by_role('button',name='Double',exact=True).click();frame.locator('#result').get_by_text('42',exact=True).wait_for()
                if '--disconnect-only' in sys.argv:
                    # Skip interactive matrix; use the same production channel below.
                    page.evaluate('PrivateAgentArtifactPanel.close()')
                    await_disconnect(page,descriptor)
                    browser.close();print('PASS disconnected production channel releases frame content.',flush=True);return
                assert not page.evaluate('Boolean(window.document.getElementById("amount"))')
                frame=open_preview('expenses');frame.locator('#category').fill('food');frame.locator('#total').get_by_text('20',exact=True).wait_for();frame.locator('#category').fill('all');frame.locator('#total').get_by_text('50',exact=True).wait_for()
                frame=open_preview('sorting');frame.get_by_role('button',name='Step',exact=True).click();frame.locator('#values').get_by_text('1,3,2',exact=True).wait_for();frame.get_by_role('button',name='Reset',exact=True).click();frame.get_by_role('button',name='Start',exact=True).click();frame.locator('#values').get_by_text('1,2,3',exact=True).wait_for()
                assert frame.locator('canvas').evaluate('c=>Array.from(c.getContext("2d").getImageData(0,0,c.width,c.height).data).some((v,i)=>i%4===3&&v>0)')
                frame=open_preview('form');frame.get_by_role('button',name='Action',exact=True).press('Enter');frame.locator('#actions').get_by_text('1',exact=True).wait_for()
                assert frame.locator('#result').text_content()==''
                frame.get_by_role('textbox',name='Name',exact=True).fill('Reset me');frame.get_by_role('button',name='Reset form',exact=True).press('Enter')
                assert frame.get_by_role('textbox',name='Name',exact=True).input_value()==''
                assert frame.locator('#result').text_content()==''
                frame.get_by_role('textbox',name='Name',exact=True).fill('Ada');frame.get_by_role('checkbox').check();frame.get_by_role('radio',name='Choice B',exact=True).check()
                frame.get_by_role('button',name='Save',exact=True).press('Enter');frame.locator('#result').get_by_text('Ada:true',exact=True).wait_for()
                frame.locator('#details').get_by_text('Saved note|b|false|true',exact=True).wait_for()
                for theme in ['dark','light']:
                    page.evaluate('(t)=>applyPresetTheme(t)',theme)
                    for width in [1440,1024,768,390]:
                        page.set_viewport_size({'width':width,'height':900});box=page.locator('#artifactPanel').bounding_box();assert box['x']>=0 and box['x']+box['width']<=width+1,box
                        page.screenshot(path=str(screenshots/f'f2-production-{theme}-{width}.png'),full_page=True)
                page.set_viewport_size({'width':1440,'height':1000})
                page.get_by_role('tab',name='Code',exact=True).click();assert page.locator('#artifactPanel iframe').count()==0
                assert 'addEventListener' in page.locator('.artifact-code pre').first.text_content()
                with page.expect_download() as download:page.get_by_role('button',name='Download artifact',exact=True).click()
                assert download.value.suggested_filename.endswith('.zip')
                stalled_asset_check();stalled_asset_check('api')
                hidden_check(page,context,open_preview,identifiers['ticker'],live_workers)
                descriptor=page.request.post(url+'/api/artifacts/'+identifiers['calculator']+'/versions/1/preview',data={}).json()
                for attack in ['nonce','generation','unknown','oversize','digest','flood']:
                    code=page.evaluate('''async({d,attack})=>{
                        const frame=document.createElement('iframe');frame.sandbox='allow-scripts';frame.src=d.url;document.body.append(frame);
                        await new Promise(resolve=>frame.onload=resolve);const channel=new MessageChannel();let seq=0;
                        const result=new Promise((resolve,reject)=>{
                            const timer=setTimeout(()=>{frame.remove();reject(Error('SECURITY_TIMEOUT:'+attack))},8000);
                            channel.port1.onmessage=({data})=>{
                                if(data.type==='error'){clearTimeout(timer);channel.port1.close();frame.remove();resolve(data.payload.code);return;}
                                if(data.type!=='ready')return;
                                const send=(type,payload,extra={})=>channel.port1.postMessage({nonce:d.nonce,generation:d.generation,sequence:++seq,type,payload,...extra});
                                send('init',{sha256:d.sha256,digest:d.digest});
                                if(attack==='nonce')send('source-chunk',{index:0,text:'x'},{nonce:'0'.repeat(64)});
                                if(attack==='generation')send('source-chunk',{index:0,text:'x'},{generation:'0'.repeat(32)});
                                if(attack==='unknown')send('fetch',{url:'/api/session'});
                                if(attack==='oversize')send('source-chunk',{index:0,text:'x'.repeat(16385)});
                                if(attack==='digest'){send('source-chunk',{index:0,text:'tampered'});send('start',{chunks:1});}
                                if(attack==='flood')for(let i=0;i<130;i++)send('theme',{mode:'dark'});
                            };
                        });
                        frame.contentWindow.postMessage({kind:'wrong-init',nonce:d.nonce,generation:d.generation},'*');
                        frame.contentWindow.postMessage({kind:'preview-init',nonce:d.nonce,generation:d.generation},'*',[channel.port2]);return result;
                    }''',{'d':descriptor,'attack':attack})
                    assert code in {'PREVIEW_PROTOCOL','CONTENT_LIMIT'},(attack,code)
                    assert page.evaluate('1+1')==2
                await_disconnect(page,descriptor)
                requests.get(canary_url,timeout=2)
                probe=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);probe.sendto(b'synthetic',udp.getsockname());probe.close()
                until(page,lambda:'http' in hits and 'udp' in hits);hits.clear()
                frame=open_preview('network-check');frame.locator('#networkResult').get_by_text('7',exact=True).wait_for()
                page.wait_for_timeout(500);assert not hits,hits
                for name in ['loop','network','memory','dom','timers','nodes','syntax','badhtml','badcss']:
                    page.evaluate('(id)=>PrivateAgentArtifactPanel.open(id,1)',identifiers[name]);page.get_by_role('tab',name='Preview',exact=True).click()
                    page.wait_for_function('()=>/failed|unsupported|limit|stopped|rejected/.test(document.querySelector(".artifact-status").textContent)',timeout=15000)
                    assert page.evaluate('1+1')==2;assert page.locator('#artifactPanel iframe').count()==0
                assert not hits,hits
                page.get_by_role('button',name='Close artifact',exact=True).click();assert page.locator('#artifactPanel').is_hidden()
                until(page,lambda:not live_workers)
                assert not errors,errors
                browser.close()
            print('PASS production F2: immutable sources, calculator/expenses/sorting/forms, canvas pixels, code/download, 8 theme/viewports, 6 protocol attacks, failure termination and responsive parent. No provider requests.',flush=True)
        finally:
            process.terminate()
            try:process.wait(timeout=15)
            except subprocess.TimeoutExpired:process.kill();process.wait()
            log.close()
            udp_stop.set();udp.close();canary.shutdown();canary.server_close()


if __name__=='__main__':main()

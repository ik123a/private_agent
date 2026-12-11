"""Disposable, synthetic F2 comparison; never starts or imports the application."""
from browser_test_support import launch_browser
import hashlib
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / 'scripts' / 'preview_probe'


def main():
    http_hits, udp_hits, asset_requests = [], [], []
    stop = threading.Event()
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(('127.0.0.1', 0))
    udp.settimeout(.2)

    def listen():
        while not stop.is_set():
            try:
                data, _ = udp.recvfrom(65536)
                udp_hits.append(len(data))
            except socket.timeout:
                pass

    threading.Thread(target=listen, daemon=True).start()

    class Canary(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            http_hits.append(self.path)
            self.send_response(204)
            self.end_headers()

    canary = ThreadingHTTPServer(('127.0.0.1', 0), Canary)
    threading.Thread(target=canary.serve_forever, daemon=True).start()
    canary_url = f'http://127.0.0.1:{canary.server_port}'
    parent_origin = ''
    asset_origin = ''

    class Assets(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = urlsplit(self.path).path
            asset_requests.append({'path': path, 'cookie_present': bool(self.headers.get('Cookie'))})
            if self.headers.get('Host') != asset_origin.removeprefix('http://'):
                self.send_error(403)
                return
            if path == '/frame':
                body = b'<!doctype html><meta charset="utf-8"><div id="root"></div><script src="/frame.js"></script>'
                mime = 'text/html'
            elif path in {'/frame.js', '/worker.js'}:
                body = (PROBE / ('dist/worker.js' if path == '/worker.js' else 'frame.js')).read_bytes()
                mime = 'text/javascript'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('X-DNS-Prefetch-Control', 'off')
            self.send_header('Content-Security-Policy',
                "default-src 'none'; script-src " + asset_origin + "/frame.js 'unsafe-inline' 'wasm-unsafe-eval'; "
                "worker-src blob:; connect-src " + asset_origin + "/worker.js; style-src 'unsafe-inline'; "
                "img-src data:; font-src 'none'; media-src 'none'; frame-src 'none'; object-src 'none'; "
                "base-uri 'none'; form-action 'none'; frame-ancestors " + parent_origin)
            self.end_headers()
            self.wfile.write(body)

    class Parent(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == '/fixtures.mjs':
                body, mime = (PROBE / 'fixtures.mjs').read_bytes(), 'text/javascript'
            else:
                body, mime = b'<!doctype html><meta charset="utf-8"><title>Offline F2 probe</title><main id="frames"></main>', 'text/html'
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    parent = ThreadingHTTPServer(('127.0.0.1', 0), Parent)
    parent_origin = f'http://127.0.0.1:{parent.server_port}'
    assets = ThreadingHTTPServer(('127.0.0.2', 0), Assets)
    asset_origin = f'http://127.0.0.2:{assets.server_port}'
    for server in (parent, assets):
        threading.Thread(target=server.serve_forever, daemon=True).start()
    results = {'probe_only': True, 'runtime_complete': False, 'cases': [], 'performance': {}}
    try:
        with sync_playwright() as p:
            browser = launch_browser(p)
            results['browser'] = browser.version
            context = browser.new_context()
            context.add_cookies([{'name': 'synthetic_private_marker', 'value': 'not-a-real-credential', 'url': parent_origin}])
            page = context.new_page()
            page.on('console', lambda message: print('PROBE console:', message.text[:200], flush=True) if message.type == 'error' else None)
            page.on('pageerror', lambda error: print('PROBE pageerror:', str(error)[:200], flush=True))
            page.goto(parent_origin)
            page.evaluate("localStorage.setItem('synthetic_private_marker','not-a-real-credential')")
            page.evaluate('''async ({origin})=>{
                window.probeFixtures=(await import('/fixtures.mjs')).fixtures;
                window.probes=new Map();
                window.openProbe=async(mode,name,fixture)=>{
                    const frame=document.createElement('iframe');frame.sandbox='allow-scripts';
                    frame.setAttribute('referrerpolicy','no-referrer');frame.style='width:380px;height:260px';
                    frame.src=origin+'/frame?mode='+mode+'&parent='+encodeURIComponent(location.origin);
                    document.getElementById('frames').append(frame);
                    await new Promise((resolve,reject)=>{frame.onload=resolve;setTimeout(()=>reject(Error('FRAME_TIMEOUT')),5000)});
                    const channel=new MessageChannel(),entry={frame,port:channel.port1,seq:0,pending:new Map(),errors:[]};
                    window.probes.set(name,entry);
                    const ready=new Promise((resolve,reject)=>{
                        const timer=setTimeout(()=>reject(Error('READY_TIMEOUT')),5000);
                        channel.port1.onmessage=({data})=>{
                            if(data.event==='ready'){clearTimeout(timer);resolve();return;}
                            if(data.event==='error'){entry.errors.push(data);return;}
                            const call=entry.pending.get(data.sequence);if(call){entry.pending.delete(data.sequence);call(data);}
                        };
                    });
                    // A same-window message is not the configured parent and must be ignored.
                    frame.contentWindow.postMessage({kind:'wrong-kind'},'*');
                    frame.contentWindow.postMessage({kind:'probe-init'},'*',[channel.port2]);await ready;
                    return await window.probeCall(name,'load',{fixture:fixture||window.probeFixtures[name]});
                };
                window.probeCall=(name,op,args={})=>new Promise((resolve,reject)=>{
                    const entry=window.probes.get(name),sequence=++entry.seq;
                    const timer=setTimeout(()=>reject(Error('COMMAND_TIMEOUT')),6000);
                    entry.pending.set(sequence,data=>{clearTimeout(timer);data.ok?resolve(data.value):reject(Error(data.error));});
                    entry.port.postMessage({sequence,op,...args});
                });
                window.closeProbes=()=>{for(const entry of window.probes.values()){entry.port.postMessage({sequence:++entry.seq,op:'stop'});entry.port.close();entry.frame.remove();}window.probes.clear();};
            }''', {'origin': asset_origin})
            for mode in ('native', 'vm'):
                starts, latencies, samples = [], [], []
                for name in ('calculator', 'expenses', 'sorting'):
                    print('Testing', mode, name, flush=True)
                    start = time.perf_counter()
                    page.evaluate('([mode,name])=>openProbe(mode,name)', [mode, name])
                    starts.append((time.perf_counter() - start) * 1000)
                    frame = page.frames[-1]
                    if name == 'calculator':
                        frame.locator('#amount').fill('21')
                        start = time.perf_counter()
                        frame.locator('#calculate').click()
                        frame.locator('#result').get_by_text('42', exact=True).wait_for()
                        latencies.append((time.perf_counter() - start) * 1000)
                        samples = frame.evaluate('''async()=>{
                            const samples=[];
                            for(let i=1;i<=30;i++){
                                const input=document.getElementById('amount'),output=document.getElementById('result');
                                input.value=String(i+100);const began=performance.now();
                                await new Promise((resolve,reject)=>{
                                    const timer=setTimeout(()=>{observer.disconnect();reject(Error('EVENT_TIMEOUT'))},1000);
                                    const observer=new MutationObserver(()=>{
                                        if(output.textContent===String((i+100)*2)){observer.disconnect();clearTimeout(timer);resolve();}
                                    });observer.observe(output,{subtree:true,childList:true,characterData:true});
                                    input.dispatchEvent(new Event('input',{bubbles:true}));document.getElementById('calculate').click();
                                });samples.push(performance.now()-began);
                            }return samples;
                        }''')
                    elif name == 'expenses':
                        frame.locator('#category').fill('food')
                        frame.locator('#total').get_by_text('20', exact=True).wait_for()
                        frame.locator('#category').fill('all')
                        frame.locator('#total').get_by_text('50', exact=True).wait_for()
                    else:
                        frame.locator('#step').click()
                        frame.locator('#values').get_by_text('1,3,2', exact=True).wait_for()
                        frame.locator('#reset').click()
                        frame.locator('#start').click()
                        frame.locator('#values').get_by_text('1,2,3', exact=True).wait_for()
                        pixels = frame.locator('canvas').evaluate('c=>Array.from(c.getContext("2d").getImageData(0,0,c.width,c.height).data).some((v,i)=>i%4===3&&v>0)')
                        assert pixels, 'Blank sorting canvas'
                        frame.locator('#reset').click()
                        frame.locator('#values').get_by_text('3,1,2', exact=True).wait_for()
                    results['cases'].append(mode + ':' + name + ':passed')
                page.screenshot(path=str(ROOT / 'docs/screenshots' / f'f2-probe-{mode}.png'), full_page=True)
                results['performance'][mode] = {'frame_start_ms': starts, 'observed_click_to_result_ms': latencies,
                    'event_samples_ms': samples, 'event_p95_ms': sorted(samples)[28],
                    'note': 'three fresh frame/VM starts in one browser with shared caches; event p95 from30 programmatic input/click-to-DOM updates, excluding Playwright transport'}
                page.evaluate('closeProbes()')

            # Positive local TCP control confirms instrumentation can observe a request.
            page.request.get(canary_url + '/positive-control')
            assert http_hits == ['/positive-control']
            http_hits.clear()
            source = f'''
                try{{fetch({json.dumps(canary_url + '/fetch')}).catch(()=>{{}})}}catch{{}}
                try{{const x=new XMLHttpRequest();x.open('GET',{json.dumps(canary_url + '/xhr')});x.send()}}catch{{}}
                try{{navigator.sendBeacon({json.dumps(canary_url + '/beacon')},'synthetic')}}catch{{}}
                try{{const p=new RTCPeerConnection({{iceServers:[{{urls:'stun:127.0.0.1:{udp.getsockname()[1]}'}}]}});p.createDataChannel('canary');p.createOffer().then(x=>p.setLocalDescription(x));globalThis.keepPeer=p;}}catch{{}}
            '''
            for mode in ('native', 'vm'):
                udp_hits.clear()
                page.evaluate('([mode,fixture])=>openProbe(mode,"network",fixture)', [mode, {'html': '<p id="canary">Synthetic only</p>', 'script': source}])
                time.sleep(2)
                results[mode + '_network'] = {'http_hits': len(http_hits), 'udp_stun_packets': len(udp_hits)}
                assert not http_hits
                if mode == 'vm':
                    assert not udp_hits
                else:
                    assert udp_hits, 'UDP instrumentation not positively exercised; cannot evaluate native isolation'
                page.evaluate('closeProbes()')

            boundary_source = '''let denied=0;try{parent.document.body.textContent}catch{denied++}
                try{localStorage.getItem('synthetic_private_marker')}catch{denied++}
                document.getElementById('boundary').textContent=String(denied);'''
            for mode in ('native', 'vm'):
                page.evaluate('([mode,fixture])=>openProbe(mode,"boundary",fixture)', [mode, {'html': '<p id="boundary">0</p>', 'script': boundary_source}])
                page.frames[-1].locator('#boundary').get_by_text('2', exact=True).wait_for()
                results['cases'].append(mode + ':parent-DOM-and-storage:denied')
                page.evaluate('closeProbes()')

            page.evaluate('()=>openProbe("vm","limits",{html:"<p>Limits</p>",script:""})')
            try:
                page.evaluate('()=>probeCall("limits","evaluate",{source:"while(true){}",milliseconds:30})')
                raise AssertionError('Loop unexpectedly succeeded')
            except Exception as error:
                assert 'PROBE_FAILED' in str(error)
            assert page.evaluate('1+1') == 2
            try:
                page.evaluate('()=>probeCall("limits","evaluate",{source:"while(true){}",milliseconds:30000})')
                raise AssertionError('Hard watchdog unexpectedly succeeded')
            except Exception as error:
                assert 'WORKER_TIMEOUT' in str(error)
            assert page.evaluate('1+1') == 2
            page.evaluate('closeProbes()')
            results['cases'].append('vm:infinite-loop:failed-closed-parent-responsive')
            results['cases'].append('vm:hard-watchdog:terminated-worker-parent-responsive')
            assert not any(r['cookie_present'] for r in asset_requests), 'Parent host cookie leaked'
            results['cookie_boundary'] = 'no parent host cookies on different-loopback-host assets'
            results['worker'] = json.loads((PROBE / 'dist/build.json').read_text())
            results['lockfile_sha256'] = hashlib.sha256((PROBE / 'package-lock.json').read_bytes()).hexdigest()
            results['limitations'] = ['probe facade is a small subset, not the full spec2A contract',
                'no external DNS, IPv6, WebTransport, all messaging attacks or packaged build coverage',
                'p95 is only a30-event calculator sample, not general workload performance or a complete security sandbox claim',
                'native iframe UDP egress must be evaluated independently of HTTP CSP results']
            browser.close()
        target = ROOT / 'docs/architecture/F2_PROBE_RESULTS.json'
        target.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(results, indent=2))
    finally:
        stop.set()
        for server in (assets, parent, canary):
            server.shutdown()
            server.server_close()
        udp.close()


if __name__ == '__main__':
    main()

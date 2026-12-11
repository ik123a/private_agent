"""Production schedule UI, process restart and exact approvals; local fixture only."""
from browser_test_support import launch_browser
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright
from smoke_activity import Provider, free_port

ROOT = Path(__file__).resolve().parents[1]


class ScheduleProvider(Provider):
    calls = 0

    def do_POST(self):
        ScheduleProvider.calls += 1
        super().do_POST()


def main():
    with tempfile.TemporaryDirectory(prefix='private-agent-scheduling-', ignore_cleanup_errors=True) as tmp:
        state = Path(tmp)
        data = state/'data'; data.mkdir()
        workspace = state/'workspace'; workspace.mkdir()
        provider = ThreadingHTTPServer(('127.0.0.1',0),ScheduleProvider)
        threading.Thread(target=provider.serve_forever,daemon=True).start()
        (data/'settings.json').write_text(json.dumps({'settingBaseOllama':f'http://127.0.0.1:{provider.server_port}',
                                                     'settingRoutingPolicy':'local_only'}))
        env = {**os.environ,'PRIVATE_AGENT_DATA_DIR':str(data),'PRIVATE_AGENT_MEMORY_DIR':str(state/'memory'),
            'PRIVATE_AGENT_WORKSPACE':str(workspace),'PRIVATE_AGENT_API_TOKEN':'',
            'PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS':'false','ANONYMIZED_TELEMETRY':'False'}
        port = free_port(); url = f'http://127.0.0.1:{port}'
        log = (state/'server.log').open('w')
        process = None

        def start():
            nonlocal process
            process = subprocess.Popen([sys.executable,'-m','uvicorn','backend.api.main:app','--host','127.0.0.1',
                '--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            for _ in range(150):
                if process.poll() is not None:
                    raise RuntimeError('Disposable schedule server failed startup')
                try:
                    if requests.get(url+'/health',timeout=1).ok:
                        return
                except requests.RequestException:
                    pass
                time.sleep(.2)
            raise RuntimeError('Disposable schedule startup timed out')

        try:
            start()
            with sync_playwright() as p:
                browser = launch_browser(p)
                page = browser.new_page(service_workers='block')
                page.set_default_timeout(15000)
                errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))

                def open_schedules():
                    page.goto(url,wait_until='domcontentloaded')
                    page.wait_for_function('()=>typeof renderCronJobs === "function"')
                    page.evaluate('''async()=>{await privateAgentReady;toggleSettings();
                        switchSettingsTab('schedules');await renderCronJobs();}''')

                open_schedules()
                page.evaluate('''()=>apiFetch('/api/runs/capabilities',{method:'PUT',headers:{'Content-Type':'application/json'},
                    body:JSON.stringify({provider:'ollama',model_id:'schedule-fixture',native_tool_calling:'supported',
                    streaming:'supported',verification_status:'configured',evidence_source:'Disposable local fixture'})})''')
                page.evaluate("window.selectedModelId='ollama/schedule-fixture'")
                page.locator('#cronJobName').fill('Browser schedule')
                page.locator('#cronJobCommand').fill('scheduled approval report')
                page.locator('#settings-schedules button[onclick="addCronJob()"]').click()
                page.get_by_role('button',name='Disable schedule',exact=True).wait_for()
                jobs=page.evaluate("()=>apiFetch('/api/schedules')")['schedules']
                job_id=jobs[0]['id']
                # Deterministic due time only in this disposable DB, retaining the
                # production scheduler/interval selection and real background loop.
                with sqlite3.connect(data/'runs.sqlite3') as db:
                    row=json.loads(db.execute('SELECT snapshot FROM schedule_jobs WHERE id=?',(job_id,)).fetchone()[0])
                    row['next_run']=1
                    db.execute('UPDATE schedule_jobs SET snapshot=? WHERE id=?',(json.dumps(row),job_id))
                page.wait_for_function("()=>document.getElementById('cronJobsList').textContent.includes('WAITING_FOR_APPROVAL')",timeout=25000)
                jobs=page.evaluate("()=>apiFetch('/api/schedules')")['schedules']
                original=jobs[0]['occurrences'][0]
                assert not (workspace/'report.txt').exists()
                calls=ScheduleProvider.calls
                process.terminate();process.wait(timeout=15)
                start()
                open_schedules()
                page.wait_for_function("()=>document.getElementById('cronJobsList').textContent.includes('WAITING_FOR_APPROVAL')")
                recovered=page.evaluate("()=>apiFetch('/api/schedules')")['schedules'][0]['occurrences']
                assert len(recovered)==1 and recovered[0]['id']==original['id']
                assert recovered[0]['run_id']==original['run_id']
                assert ScheduleProvider.calls==calls, 'Restart must not redispatch the model request'
                page.get_by_role('button',name='Review run',exact=True).click()
                page.get_by_role('button',name='Approve action',exact=True).click()
                for _ in range(150):
                    run=page.evaluate('(id)=>apiFetch(`/api/runs/${id}`)',original['run_id'])
                    if run['state']=='COMPLETED':
                        break
                    assert run['state'] not in {'BLOCKED','FAILED'},run.get('blocker')
                    page.wait_for_timeout(100)
                else:
                    raise AssertionError('Approved scheduled run did not complete')
                assert (workspace/'report.txt').read_text()=='synthetic report'
                page.evaluate("()=>{closeAgentWorkspace();toggleSettings();switchSettingsTab('schedules');return renderCronJobs();}")
                page.wait_for_function("()=>document.getElementById('cronJobsList').textContent.includes('COMPLETED')")
                page.get_by_role('button',name='Archive schedule',exact=True).click()
                page.wait_for_function("()=>document.getElementById('cronJobsList').textContent.includes('Archived')")
                retained=page.evaluate("()=>apiFetch('/api/schedules')")['schedules'][0]
                assert retained['archived'] and retained['occurrences'][0]['id']==original['id']
                assert not errors,errors
                browser.close()
                print('Schedule UI/background dispatch/process restart/stable occurrence/exact approval/result/archive verified.')
        except Exception:
            log.flush(); print((state/'server.log').read_text()[-1800:])
            raise
        finally:
            if process and process.poll() is None:
                process.terminate();process.wait(timeout=15)
            log.close();provider.shutdown();provider.server_close()


if __name__=='__main__':
    main()

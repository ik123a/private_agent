/* One read-only SSE projection shared by Chat and Workspace. Actions use /api/runs. */
(() => {
    'use strict';
    const A=window.PrivateAgentActivityState;
    const hubs=new Map();
    const preference='privateAgent.activity.mode';
    const readPref=(key,fallback)=>{try{return localStorage.getItem(key)||fallback;}catch{return fallback;}};
    const savePref=(key,value)=>{try{localStorage.setItem(key,value);}catch{/* Private browsing may deny storage. */}};
    const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
    const setText=(n,text)=>{text=String(text??'');if(n.textContent!==text)n.textContent=text;};
    const reviewText = value => {
        const text = typeof value === 'string' ? value : JSON.stringify(value, null, 2);
        return text.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g,
            char => '\\u' + char.charCodeAt(0).toString(16).padStart(4, '0'));
    };
    function approvalArguments(preview, args) {
        for (const [key,value] of Object.entries(args)) {
            const item = node('div', undefined, 'activity-approval-argument');
            const label = node('dt', reviewText(key));
            const detail = node('dd');
            const text = node('pre', reviewText(value));
            detail.append(text);
            item.append(label, detail);
            preview.append(item);
        }
        if (!preview.childElementCount) preview.append(node('div', 'No arguments.'));
    }
    const timeLabel=value=>Number.isFinite(value)?new Date(value*1000).toLocaleTimeString():'';
    const icons={copy:'copy',pause:'pause',resume:'play',interrupt:'stop',expand:'chevron-down'};
    function actionButton(label,icon,action) {
        const b=node('button',undefined,'activity-button');b.type='button';b.title=label;b.setAttribute('aria-label',label);
        const i=node('i');i.className='fa-solid fa-'+icon;i.setAttribute('aria-hidden','true');b.append(i);
        b.addEventListener('click',action);return b;
    }
    async function api(path,body,signal) {
        const response=await fetch('/api/runs'+path,{...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}),signal});
        const data=await response.json();
        if(!response.ok) throw new Error(typeof data.detail==='string'?A.safeText(data.detail):'Task request failed.');
        return data;
    }
    class Feed {
        constructor(id) {
            this.id=id;this.state=A.createState({id});this.listeners=new Set();this.source=null;this.pending=null;
            this.error='';this.started=false;this.abort=new AbortController();this.closed=false;
        }
        notify() {
            for(const callback of this.listeners)callback(this);
            if(this.lastState!==this.state.run.state) {
                this.lastState=this.state.run.state;
                window.dispatchEvent(new CustomEvent('private-agent-run-projection',{detail:{id:this.id,state:this.lastState}}));
            }
        }
        async refresh() {
            if(this.pending)return this.pending;
            this.pending=api('/'+encodeURIComponent(this.id),undefined,this.abort.signal).then(run=>{
                if(run.conversation_id&&window.PrivateAgentArtifactState){
                    this.artifacts ||= window.PrivateAgentArtifactState.createState(run.conversation_id);
                    window.PrivateAgentArtifactState.applySnapshot(this.artifacts,run);
                }
                A.applySnapshot(this.state,run);this.notify();this.scheduleWatch();return this.state.run;
            }).finally(()=>{this.pending=null;});
            return this.pending;
        }
        scheduleWatch() {
            clearTimeout(this.watch);
            if(this.closed||A.activeStates.has(this.state.run.state)||A.terminalStates.has(this.state.run.state))return;
            const deadline=(this.state.run.retry_not_before||0)*1000-Date.now();
            const delay=Math.max(50,Math.min(1500,deadline>0?deadline+20:1500));
            this.watch=setTimeout(async()=>{
                try {
                    const run=await this.refresh();
                    if(A.activeStates.has(run.state)&&!this.source)this.connect();
                } catch {this.error='Activity connection unavailable.';this.notify();this.scheduleWatch();}
            },delay);
        }
        async start() {
            if(this.started)return;
            this.started=true;this.closed=false;
            try {
                await window.privateAgentReady;
                const caps=await api('/capabilities',undefined,this.abort.signal);
                this.state.caps=Array.isArray(caps.models)?caps.models:[];
                await this.refresh();this.connect();
            } catch(error) {if(error.name!=='AbortError'){this.error=A.safeText(error.message);this.state.connection='Unavailable';this.notify();}}
        }
        connect() {
            if(this.closed)return;
            this.source?.close();
            this.state.connection='Connecting';
            const source=new EventSource('/api/runs/'+encodeURIComponent(this.id)+'/stream?after='+this.state.cursor);
            this.source=source;
            source.onopen=()=>{if(this.source===source){this.error='';this.state.connection='Connected';this.notify();}};
            source.onmessage=message=>{
                if(this.source!==source)return;
                try {
                    const event=JSON.parse(message.data);
                    if(this.artifacts)window.PrivateAgentArtifactState.applyEvent(this.artifacts,event);
                    if(A.applyEvent(this.state,event)) {
                        this.notify();
                        if(['approval_required','run_completed','run_failed','run_status','tool_completed','tool_failed','model_completed'].includes(event.type))
                            this.refresh().catch(error=>{this.error=A.safeText(error.message);this.notify();});
                    }
                } catch {this.error='Activity event could not be read.';this.notify();}
            };
            source.onerror=()=>{
                if(this.source!==source)return;
                this.state.connection='Reconnecting';this.notify();
                this.refresh().then(run=>{
                    if(!A.activeStates.has(run.state)&&this.source===source){source.close();this.source=null;this.state.connection='Up to date';this.notify();}
                }).catch(()=>{this.error='Activity connection unavailable.';this.notify();});
            };
        }
        async control(operation,body) {
            this.error='';
            const result=await api('/'+encodeURIComponent(this.id)+'/'+operation,body);
            A.applySnapshot(this.state,result);this.notify();this.connect();
            window.dispatchEvent(new CustomEvent('private-agent-run-change',{detail:{id:this.id}}));
        }
        close() {this.closed=true;clearTimeout(this.watch);this.abort.abort();this.source?.close();this.source=null;}
    }
    function feedFor(id) {
        if(!/^[a-zA-Z0-9_-]{1,128}$/.test(id))throw new Error('Invalid task ID.');
        if(!hubs.has(id))hubs.set(id,new Feed(id));
        return hubs.get(id);
    }
    class Panel {
        constructor(host,id) {
            this.host=host;this.feed=feedFor(id);this.disposed=false;this.raf=null;this.busy=false;
            this.expanded=readPref('privateAgent.activity.expanded','true')==='true';
            this.mode=A.displayMode(readPref(preference,'standard'));this.toolNodes=new Map();this.showReasoning=false;
            this.root=node('section',undefined,'activity-panel');this.root.setAttribute('aria-label','Task activity');
            this.header=node('div',undefined,'activity-header');
            this.toggle=actionButton('Collapse activity',icons.expand,()=>{this.expanded=!this.expanded;savePref('privateAgent.activity.expanded',String(this.expanded));this.render();});
            this.toggle.classList.add('activity-toggle');
            this.heading=node('span','Execution summary','activity-title');this.status=node('span','','activity-status');this.status.setAttribute('role','status');
            this.header.append(this.toggle,this.heading,this.status);
            const selectLabel=node('label',undefined,'activity-display');selectLabel.append(node('span','Display','activity-secondary'));
            this.select=node('select');this.select.setAttribute('aria-label','Display mode');
            for(const mode of ['off','compact','standard','verbose']) {const option=node('option',mode[0].toUpperCase()+mode.slice(1));option.value=mode;this.select.append(option);}
            this.select.value=this.mode;this.select.addEventListener('change',()=>{
                this.mode=A.displayMode(this.select.value);savePref(preference,this.mode);
                window.dispatchEvent(new CustomEvent('private-agent-activity-preference',{detail:this.mode}));this.render();
            });selectLabel.append(this.select);this.header.append(selectLabel);
            this.controls=node('div',undefined,'activity-controls');this.buttons={};
            for(const [name,label] of [['pause','Pause'],['resume','Resume'],['interrupt','Interrupt']]) {
                const b=actionButton(label,icons[name],()=>this.command(name==='interrupt'?'cancel':name));
                this.buttons[name]=b;this.controls.append(b);
            }
            this.copy=actionButton('Copy diagnostics',icons.copy,async()=>{
                try{await navigator.clipboard.writeText(JSON.stringify(A.diagnostics(this.feed.state),null,2));this.localError='';}
                catch{this.localError='Clipboard unavailable.';}this.render();
            });this.controls.append(this.copy);this.header.append(this.controls);
            this.error=node('p','','activity-error');this.error.setAttribute('role','alert');
            this.unresolved=node('details',undefined,'activity-unresolved');
            this.unresolvedPreview=node('pre');
            this.unresolved.append(node('summary','Inspect unresolved tool action'),this.unresolvedPreview);
            this.approval=node('div',undefined,'activity-approval');this.approval.setAttribute('aria-label','Permission request');
            this.body=node('div',undefined,'activity-body');this.body.id='activity-'+id+'-'+Math.random().toString(36).slice(2,8);
            this.toggle.setAttribute('aria-controls',this.body.id);
            this.meta=node('div',undefined,'activity-meta');this.model=node('span');this.route=node('span');this.usage=node('span');this.connection=node('span');
            this.meta.append(this.model,this.route,this.usage,this.connection);
            this.answer=node('pre','','activity-answer');this.answer.setAttribute('aria-label','Streamed response');
            this.reasonLabel=node('label',undefined,'activity-reason-toggle');this.reasonCheck=node('input');this.reasonCheck.type='checkbox';
            this.reasonLabel.append(this.reasonCheck,node('span','Provider reasoning'));
            this.reasonCheck.addEventListener('change',()=>{this.showReasoning=this.reasonCheck.checked;this.render();});
            this.reason=node('details',undefined,'activity-reasoning');this.reason.open=true;
            this.reasonPre=node('pre');this.reason.append(node('summary','Provider reasoning'),this.reasonPre);
            this.toolFilterBar=node('div',undefined,'activity-filter-bar');
            this.toolFilterLabel=node('label','Tool activity');
            this.toolFilter=node('input');this.toolFilter.type='search';
            this.toolFilter.placeholder='Filter by tool or status…';
            this.toolFilter.setAttribute('aria-label','Filter tool activity');
            this.toolFilterCount=node('span','','activity-secondary');
            this.toolFilterCount.setAttribute('role','status');
            this.toolFilterLabel.append(this.toolFilter);
            this.toolFilterBar.append(this.toolFilterLabel,this.toolFilterCount);
            this.toolFilter.addEventListener('input',()=>this.render());
            this.timeline=node('ol',undefined,'activity-timeline');this.timeline.setAttribute('aria-label','Tool timeline');
            this.transitions=node('details',undefined,'activity-transitions');this.transitionList=node('ol');
            this.transitions.append(node('summary','Activity timeline'),this.transitionList);
            this.checkpoint=node('p','','activity-secondary activity-checkpoint');
            this.attemptList=node('details',undefined,'activity-attempts');this.attemptBody=node('div');
            this.attemptList.append(node('summary','Model attempts'),this.attemptBody);
            this.events=node('details',undefined,'activity-events');this.eventPre=node('pre');this.events.append(node('summary','Diagnostic events'),this.eventPre);
            this.verify=node('p','','activity-verification');this.note=node('p','','activity-secondary');
            this.body.append(this.meta,this.answer,this.reasonLabel,this.reason,this.toolFilterBar,this.timeline,this.transitions,this.checkpoint,this.attemptList,this.events,this.verify,this.note);
            this.final=node('pre','','activity-final');this.final.setAttribute('aria-label','Final response');
            this.evidence = node('details', undefined, 'activity-evidence');
            this.evidenceSummary = node('summary', 'Workspace evidence');
            this.evidenceBody = node('div');
            this.evidence.append(this.evidenceSummary, this.evidenceBody);
            this.evidence.addEventListener('toggle', () => this.loadWorkspaceEvidence());
            const results = node('div', undefined, 'activity-results');
            const resultsGrid = node('div', undefined, 'activity-results-grid');
            resultsGrid.append(this.final, this.evidence);
            results.append(resultsGrid);
            this.artifactLinks=node('div');this.artifactLinks.className='activity-artifact-links';
            this.root.append(this.header,this.error,this.unresolved,this.approval,this.body,results,this.artifactLinks);host.replaceChildren(this.root);
            if(host.closest('#chatActivityHost')) enableChatLayout();
            this.listen=()=>{if(!this.raf)this.raf=requestAnimationFrame(()=>{this.raf=null;if(!this.disposed)this.render();});};
            this.preferenceListener=event=>{this.mode=A.displayMode(event.detail);this.select.value=this.mode;this.render();};
            window.addEventListener('private-agent-activity-preference',this.preferenceListener);
            this.feed.listeners.add(this.listen);this.feed.start();this.render();
        }
        async command(operation,body={}) {
            if(this.busy)return;this.busy=true;this.localError='';this.render();
            try{await this.feed.control(operation,body);}catch(error){this.localError=A.safeText(error.message);}
            finally{this.busy=false;if(!this.disposed)this.render();}
        }
        async loadWorkspaceEvidence() {
            this.evidenceRequest?.abort();
            this.evidenceBody.replaceChildren();
            if (!this.evidence.open || this.disposed) return;
            const request = new AbortController();
            this.evidenceRequest = request;
            const status = node('p', 'Loading saved excerpts…', 'activity-secondary');
            status.setAttribute('role', 'status');
            this.evidenceBody.append(status);
            try {
                const runId = this.feed.id;
                const sourceReview = window.PrivateAgentSourceReview;
                const data = await sourceReview.read('/api/runs/' + encodeURIComponent(runId) + '/workspace-evidence', {
                    limit: 49152, signal: request.signal, unavailable: 'The saved workspace evidence is unavailable.',
                });
                if (this.disposed || request.signal.aborted || !this.evidence.open) return;
                if (data.run_id !== runId) throw new Error('The evidence does not match this task.');
                this.evidenceBody.replaceChildren(sourceReview.render(data.files, {
                    limit: 4, fileLabel: 'Workspace evidence file', textLabel: 'Captured workspace text',
                    metadata: file => (file.truncated
                        ? `First ${file.next_offset} of ${file.total_characters} characters`
                        : `${file.total_characters} characters`) + '\nSHA-256 ' + file.sha256,
                }));
            } catch (error) {
                if (!this.disposed && !request.signal.aborted) status.textContent = A.safeText(error.message);
            }
        }
        async loadApprovalDetails(action, preview, status, retry) {
            retry.hidden = true;
            status.textContent = 'Loading action details…';
            const current = () => !this.disposed && this.feed.state.run.state === 'WAITING_FOR_APPROVAL'
                && this.feed.state.run.pending_action?.id === action.id;
            try {
                const path = '/' + encodeURIComponent(this.feed.id) + '/pending-action/' + encodeURIComponent(action.id);
                const details = await api(path);
                if (!current()) return;
                if (details.id !== action.id || details.tool !== action.tool || !details.arguments) {
                    throw new Error('The action details do not match this request.');
                }
                approvalArguments(preview, details.arguments);
                preview.hidden = false;
                status.textContent = '';
                this.reviewedAction = action.id;
            } catch (error) {
                if (!current()) return;
                status.textContent = A.safeText(error.message);
                retry.hidden = false;
            }
            this.render();
        }
        toolRow(t) {
            let row=this.toolNodes.get(t.id);
            if(!row) {
                const li=node('li',undefined,'activity-tool');const details=node('details');const summary=node('summary');
                const name=node('strong');const status=node('span',undefined,'activity-tool-status');const time=node('time');
                summary.append(name,status,time);const args=node('pre');const output=node('pre');
                details.append(summary,node('h4','Arguments'),args,node('h4','Result'),output);li.append(details);
                row={li,details,name,status,time,args,output};this.toolNodes.set(t.id,row);
            }
            setText(row.name,t.name);setText(row.status,t.status+(t.duration===undefined?'':' / '+t.duration.toFixed(2)+'s'));
            setText(row.time,timeLabel(t.startedAt??t.endedAt));
            setText(row.args,JSON.stringify(t.arguments||{},null,2));setText(row.output,t.output?JSON.stringify(t.output,null,2):'Pending');
            row.li.dataset.status=t.status;return row.li;
        }
        render() {
            const s=this.feed.state,run=s.run;this.root.dataset.mode=this.mode;
            this.root.dataset.active=String(A.activeStates.has(run.state));
            this.root.dataset.state=run.state||'';
            this.toggle.setAttribute('aria-expanded',String(this.expanded));
            this.toggle.setAttribute('aria-label',this.expanded?'Collapse activity':'Expand activity');
            setText(this.status,run.state==='COMPLETED' && run.mode==='plan' ? 'Plan ready'
                : run.state==='COMPLETED' && run.completion_basis==='response_only'
                ? 'Completed · response only; goal not independently verified'
                : run.state==='COMPLETED' && run.completion_basis==='verified_outputs' ? 'Completed · output checks passed' : s.phase);
            this.body.hidden=!this.expanded||this.mode==='off';
            setText(this.model,run.active_model||run.model||'');
            const fallback=run.active_model&&run.active_model!==run.model?'Fallback model':'Selected model';
            const a=s.attempts.get(s.currentAttempt);
            setText(this.route,(run.routing_policy||'').replaceAll('_',' ')+' / '+fallback+(a?' / '+(a.streaming?'streaming':'non-streaming'):''));
            const usage=run.last_usage;setText(this.usage,usage?Object.entries(usage).map(([k,v])=>k.replaceAll('_',' ')+': '+v).join(' / '):'');
            setText(this.connection,s.connection);
            const available=A.controls(run);
            for(const [name,b] of Object.entries(this.buttons)){b.hidden=!available[name];b.disabled=this.busy;}
            this.copy.disabled=this.busy;
            this.error.hidden=!(this.localError||this.feed.error||run.blocker);
            setText(this.error,this.localError||this.feed.error||run.blocker||'');
            const unresolved = run.state === 'BLOCKED' ? run.in_flight : null;
            this.unresolved.hidden = !unresolved;
            setText(this.unresolvedPreview, unresolved ? JSON.stringify({
                tool: unresolved.tool, action_id: unresolved.id, arguments: unresolved.arguments,
            }, null, 2) : '');
            const action=run.state==='WAITING_FOR_APPROVAL'?run.pending_action:null;
            if(action && this.approval.dataset.action!==action.id) {
                this.approval.dataset.action=action.id;
                const artifact = ['artifact_create','artifact_update'].includes(action.tool);
                this.reviewedAction = artifact ? action.id : null;
                const header = node('div', undefined, 'activity-approval-heading');
                header.append(node('strong','Approval requested'), node('code',action.tool));
                const preview = node(artifact ? 'pre' : 'dl',
                    artifact ? JSON.stringify(A.safeObject(action.arguments),null,2) : '',
                    'activity-approval-preview');
                preview.tabIndex = 0;
                preview.setAttribute('aria-label', 'Action arguments');
                preview.hidden = !artifact;
                const status = node('p', '', 'activity-approval-status');
                status.setAttribute('role', 'status');
                const buttons=node('div',undefined,'activity-approval-actions');
                const approve = node('button','Approve action','activity-button activity-command');
                approve.type='button';
                approve.dataset.approve='';
                approve.addEventListener('click',()=>{
                    if (this.reviewedAction === action.id) this.command('approval',{approved:true,action_id:action.id});
                });
                const reject = node('button','Reject','activity-button activity-command');
                reject.type='button';
                reject.addEventListener('click',()=>this.command('approval',{approved:false,action_id:action.id}));
                buttons.append(reject,approve);
                this.approval.replaceChildren(header,preview,status,buttons);
                if(artifact&&window.PrivateAgentArtifacts){
                    const review=node('button','Review source','activity-button activity-command');review.type='button';
                    review.addEventListener('click',()=>window.PrivateAgentArtifacts.review(this.feed.id,action.id).catch(error=>{this.localError=error.message;this.render();}));
                    buttons.prepend(review);
                }
                if (!artifact) {
                    const retry = node('button', 'Reload details', 'activity-button activity-command');
                    retry.type='button';
                    retry.addEventListener('click',()=>this.loadApprovalDetails(action,preview,status,retry));
                    buttons.prepend(retry);
                    this.loadApprovalDetails(action,preview,status,retry);
                }
            }
            if (!action) this.approval.dataset.action = '';
            this.approval.hidden=!action;
            for(const b of this.approval.querySelectorAll('button')) {
                b.disabled = this.busy || (b.hasAttribute('data-approve') && this.reviewedAction !== action?.id);
            }
            const text=A.answerText(s);
            setText(this.answer,run.final_response?'':text);this.answer.hidden=!text||Boolean(run.final_response);
            setText(this.final,run.final_response||'');this.final.hidden=!run.final_response;
            const evidenceCount = run.workspace_files?.length || 0;
            this.evidence.hidden = evidenceCount === 0;
            setText(this.evidenceSummary, `Workspace evidence · ${evidenceCount}`);
            const refs=run.interactive_artifacts||[];const artifactSignature=JSON.stringify(refs);
            if(artifactSignature!==this.artifactSignature){this.artifactSignature=artifactSignature;this.artifactLinks.replaceChildren();
                for(const ref of refs.slice(-100)){const button=node('button','Open artifact · v'+ref.version,'activity-button');button.type='button';
                    button.addEventListener('click',()=>window.PrivateAgentArtifactPanel?.open(ref.artifact_id,ref.version).catch(()=>{this.localError='Artifact unavailable.';this.render();}));this.artifactLinks.append(button);}
            }
            const permitted=A.reasoningAllowed(run,s.caps,a?.model||run.active_model||run.model);
            this.reasonLabel.hidden=!permitted;
            if(!permitted){this.showReasoning=false;this.reasonCheck.checked=false;}
            const reasoning=permitted&&this.showReasoning?a?.reasoning||'':'';
            this.reason.hidden=!reasoning;setText(this.reasonPre,reasoning);
            const tools=[...s.tools.values()].slice(this.mode==='compact'?-1:-100);const ids=new Set(tools.map(t=>t.id));
            for(const [id,row] of this.toolNodes)if(!ids.has(id)){row.li.remove();this.toolNodes.delete(id);}
            const query=this.mode==='compact'?'':this.toolFilter.value.trim().toLowerCase();
            let shown=0;
            for(const tool of tools){
                const row=this.toolRow(tool);
                row.hidden=Boolean(query)&&!`${tool.name} ${tool.status}`.toLowerCase().includes(query);
                if(!row.hidden)shown+=1;
                if(!row.parentNode)this.timeline.append(row);
            }
            this.toolFilterBar.hidden=!tools.length||this.mode==='compact';
            this.timeline.hidden=shown===0;
            setText(this.toolFilterCount,shown===0?'No matching tools':`${shown} of ${tools.length} shown`);
            const labels={planning_started:'Planning started',model_started:'Calling model',model_completed:'Response received',
                model_failed:'Model request failed',model_interrupted:'Model request interrupted',model_retry:'Retrying request',
                approval_required:'Approval requested',run_interrupted:'Interrupted run recovered',run_paused:'Run paused',
                run_completed:'Run completed',run_failed:'Run failed',provider_rate_limited:'Provider backoff',
                tool_batch_rejected:'Tool batch rejected',permission_denied:'Permission denied'};
            const transitions=s.events.filter(e=>labels[e.type]).slice(-12);
            const signature=transitions.map(e=>e.id).join(',');
            if(signature!==this.transitionSignature){
                this.transitionSignature=signature;
                this.transitionList.replaceChildren(...transitions.map(e=>{
                    const li=node('li',labels[e.type]);
                    if(e.payload.model)li.append(node('span',' / '+e.payload.model));
                    if(e.payload.active_model)li.append(node('span',' / '+e.payload.active_model));
                    if(e.payload.reason)li.append(node('span',' / '+e.payload.reason.replaceAll('_',' ')));
                    li.append(node('time',timeLabel(e.created_at)));return li;
                }));
            }
            this.transitions.hidden=this.mode==='compact'||!transitions.length;
            this.checkpoint.hidden=this.mode==='compact'||!s.checkpoints;
            setText(this.checkpoint,s.checkpoints+' checkpoints / '+timeLabel(s.lastCheckpoint));
            this.attemptList.hidden=this.mode==='compact';
            const attemptText=[...s.attempts.values()].map(a=>`${a.model||'Model'} / ${a.outcome}${a.startedAt!==undefined?' / '+timeLabel(a.startedAt):''}`).join('\n');
            setText(this.attemptBody,attemptText);
            this.events.hidden=this.mode!=='verbose';setText(this.eventPre,JSON.stringify(s.events.slice(-100),null,2));
            const checks=run.verification_results||[];this.verify.hidden=!checks.length;
            setText(this.verify,checks.filter(c=>c.verified).length+' verified / '+checks.length+' checks');
            setText(this.note,s.truncated?'Recent activity shown; full events remain in run history.':'');this.note.hidden=!s.truncated;
        }
        dispose() {
            this.disposed=true;if(this.raf)cancelAnimationFrame(this.raf);this.feed.listeners.delete(this.listen);
            this.evidenceRequest?.abort();
            window.removeEventListener('private-agent-activity-preference',this.preferenceListener);
            if(!this.feed.listeners.size){this.feed.close();hubs.delete(this.feed.id);}
        }
    }
    let chatLayoutEnabled=false;
    function enableChatLayout() {
        if(chatLayoutEnabled)return;chatLayoutEnabled=true;
        document.body.classList.add('has-task-activity');
        const narrow=matchMedia('(max-width:700px)');
        const fit=()=>{
            if(!narrow.matches)return;
            document.querySelector('.sidebar')?.classList.add('collapsed');
            document.querySelector('.details-panel')?.classList.add('collapsed');
            document.getElementById('detailsPanelToggle')?.classList.remove('active');
        };
        fit();narrow.addEventListener('change',fit);
    }
    window.PrivateAgentActivity={mount:(host,id)=>new Panel(host,id),api,reasoningAllowed:A.reasoningAllowed,
        readPreference:readPref,savePreference:savePref};
})();

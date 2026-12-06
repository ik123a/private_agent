/* Pure projection of durable events. No DOM, network, model calls, or timers. */
(function(root,factory) {
    const api=factory();
    if(typeof module==='object' && module.exports) module.exports=api;
    else root.PrivateAgentActivityState=api;
})(typeof globalThis==='object'?globalThis:this, function() {
    'use strict';
    const activeStates=new Set(['QUEUED','PLANNING','RUNNING','VERIFYING','RECOVERING']);
    const terminalStates=new Set(['COMPLETED','FAILED','CANCELLED']);
    const modes=['off','compact','standard','verbose'];
    const sensitive=/password|secret|api[_-]?key|authorization|access[_-]?token|settingKey/i;
    function safeText(value,limit=4096) {
        return String(value??'').slice(0,limit).replace(/(?:Bearer\s+[^\s,;"']+|(?:nvapi-|sk-)[\w-]+)/gi,'[REDACTED]');
    }
    function safeObject(value,depth=0) {
        if(depth>5) return '[bounded]';
        if(typeof value==='string') return safeText(value);
        if(Array.isArray(value)) return value.slice(-20).map(v=>safeObject(v,depth+1));
        if(value && typeof value==='object') return Object.fromEntries(Object.entries(value).slice(0,30)
            .map(([k,v])=>[safeText(k,100),sensitive.test(k)?'[REDACTED]':safeObject(v,depth+1)]));
        return value;
    }
    function displayMode(value) {return modes.includes(value)?value:'standard';}
    function reasoningAllowed(run,caps,model=run.active_model||run.model) {
        model=String(model||'');
        const slash=model.indexOf('/');
        const record=(caps||[]).find(c=>c.provider===model.slice(0,slash)&&c.model_id===model.slice(slash+1));
        return Boolean(run.allow_provider_reasoning && record && record.provider_reasoning==='supported'
            && record.reasoning_display_allowed===true && record.verification_status!=='unverified' && record.evidence_source);
    }
    // There is no effort-setting wire contract in Step B.
    function effortAvailable() {return false;}
    function controls(run) {
        const active=activeStates.has(run.state);
        const budget=(run.elapsed_seconds??0)<(run.max_seconds??Infinity)
            && ((run.pending_action?.approved && (run.tool_calls??0)<(run.max_tool_calls??Infinity))
                || (run.model_calls??0)<(run.max_model_calls??Infinity));
        return {pause:active,interrupt:active||['PAUSED','BLOCKED','WAITING_FOR_APPROVAL','WAITING_FOR_EXTERNAL_RESOURCE'].includes(run.state),
            resume:['PAUSED','WAITING_FOR_EXTERNAL_RESOURCE','BLOCKED'].includes(run.state)
                && !run.in_flight && (run.retry_not_before??0)<=Date.now()/1000 && budget};
    }
    function createState(run) {
        const s={run:{id:run.id},cursor:0,attempts:new Map(),tools:new Map(),events:[],currentAttempt:null,
            phase:'',caps:[],textSize:0,truncated:false,connection:'Connecting',snapshotAt:0,liveAt:0,checkpoints:0,lastCheckpoint:null};
        applySnapshot(s,run); return s;
    }
    function attempt(s,id,model) {
        if(!s.attempts.has(id)) {
            s.attempts.set(id,{id,model:model||s.run.active_model||s.run.model,outcome:'active',
                answer:'',reasoning:'',nextIndex:0,pending:new Map(),streaming:false});
            if(s.attempts.size>30) {
                const first=s.attempts.keys().next().value;
                const old=s.attempts.get(first); s.textSize-=old.answer.length+old.reasoning.length;
                s.attempts.delete(first); s.truncated=true;
            }
        }
        return s.attempts.get(id);
    }
    function tool(s,action) {
        if(!action?.id) return null;
        if(!s.tools.has(action.id)) s.tools.set(action.id,{id:action.id,name:safeText(action.tool||'Tool',100),status:'requested'});
        if(s.tools.size>200) {s.tools.delete(s.tools.keys().next().value);s.truncated=true;}
        const t=s.tools.get(action.id);
        if(action.arguments) t.arguments=safeObject(action.arguments);
        return t;
    }
    function applySnapshot(s,run) {
        if(!run || run.id!==s.run.id || (run.updated_at??0)<s.snapshotAt) return;
        const fields=['id','goal','state','model','active_model','routing_policy','fallback_models','allow_provider_reasoning',
            'model_calls','max_model_calls','tool_calls','max_tool_calls','max_seconds','elapsed_seconds',
            'retry_not_before','pending_action','in_flight','blocker','final_response','last_usage','verification_results','updated_at','active_attempt',
            'completion_verified','completion_basis','acceptance_results','mode','workspace_files'];
        const staleLive=(run.updated_at??0)<s.liveAt;
        const liveFields=new Set(['state','active_model','active_attempt','pending_action','in_flight','blocker','final_response']);
        for(const key of fields) if(key in run && !(staleLive&&liveFields.has(key)))
            s.run[key]=key==='final_response'?safeText(run[key],100000):safeObject(run[key]);
        s.snapshotAt=run.updated_at??0;
        for(const [id,meta] of Object.entries(run.attempts||{})) {
            const a=attempt(s,id,meta.model);
            if(!staleLive || a.outcome==='active') Object.assign(a,{model:meta.model,streaming:meta.streaming,outcome:meta.outcome,
                startedAt:meta.started_at,endedAt:meta.ended_at});
        }
        if(!staleLive)s.currentAttempt=run.active_attempt||s.currentAttempt;
        for(const obs of (run.observations||[]).slice(-200)) {
            const t=tool(s,{id:obs.action_id,tool:obs.tool});
            if(t) {t.output=safeObject(obs.output); t.status=obs.output?.verified?'verified':'completed';}
        }
        if(run.pending_action) tool(s,run.pending_action);
        s.phase=statusLabel(s);
    }
    function statusLabel(s) {
        const labels={QUEUED:'Queued',PLANNING:'Planning',RUNNING:'Running',VERIFYING:'Verifying result',RECOVERING:'Recovering',
            WAITING_FOR_APPROVAL:'Waiting for approval',WAITING_FOR_EXTERNAL_RESOURCE:'Waiting for provider',PAUSED:'Paused',
            BLOCKED:'Blocked',COMPLETED:'Completed',FAILED:'Failed',CANCELLED:'Interrupted'};
        if(activeStates.has(s.run.state)) {
            if([...s.tools.values()].some(t=>t.status==='running')) return 'Executing tool';
            const a=s.attempts.get(s.currentAttempt);
            if(a?.outcome==='active') return a.answer?'Receiving output':'Calling model';
        }
        return labels[s.run.state]||'Awaiting state';
    }
    function applyEvent(s,event) {
        if(!event || event.run_id!==s.run.id || !Number.isSafeInteger(event.id) || event.id<=s.cursor) return false;
        s.cursor=event.id;
        const p=event.payload && typeof event.payload==='object' && !Array.isArray(event.payload)?event.payload:{};
        const kind=event.type, current=(event.created_at??0)>=s.snapshotAt;
        if(['model_started','model_token','model_reasoning_delta','model_completed','model_failed','model_interrupted'].includes(kind)
            && (typeof p.attempt_id!=='string'||!p.attempt_id||p.attempt_id.length>200)) return true;
        if(current && (p.state || 'pending_action' in p || 'in_flight' in p || kind==='model_started'
            || ['model_completed','model_interrupted','model_failed'].includes(kind))) s.liveAt=Math.max(s.liveAt,event.created_at??0);
        if(current && p.state) s.run.state=p.state;
        if(current && p.blocker!==undefined) s.run.blocker=safeText(p.blocker);
        if(current && 'pending_action' in p) s.run.pending_action=safeObject(p.pending_action);
        if(current && 'in_flight' in p) s.run.in_flight=safeObject(p.in_flight);
        if(current && p.final_response!==undefined) s.run.final_response=safeText(p.final_response,100000);
        if(kind==='model_started') {
            const a=attempt(s,p.attempt_id,p.model);
            a.streaming=Boolean(p.streaming); a.startedAt=event.created_at;
            if(current) {a.outcome='active'; s.currentAttempt=p.attempt_id; s.run.active_attempt=p.attempt_id; s.run.active_model=p.model||s.run.model;}
            else if(!s.run.active_attempt) s.currentAttempt=p.attempt_id;
        } else if(kind==='model_token'||kind==='model_reasoning_delta') {
            if(typeof p.attempt_id!=='string'||!Number.isSafeInteger(p.delta_index)||p.delta_index<0) return true;
            const a=attempt(s,p.attempt_id,p.model);
            // Historical completed attempts may be rebuilt on initial replay; late live deltas cannot revive them.
            if(a.outcome!=='active' && current) return true;
            if(p.delta_index<a.nextIndex || a.pending.has(p.delta_index)) return true;
            if(a.pending.size>=256) {s.truncated=true;return true;}
            a.pending.set(p.delta_index,{kind,text:safeText(p.text,2048)});
            while(a.pending.has(a.nextIndex)) {
                const d=a.pending.get(a.nextIndex); a.pending.delete(a.nextIndex++);
                const key=d.kind==='model_token'?'answer':'reasoning';
                if(key==='reasoning'&&!reasoningAllowed(s.run,s.caps,a.model)) continue;
                const room=Math.max(0,Math.min(65536-a[key].length,262144-s.textSize));
                const text=d.text.slice(0,room);a[key]+=text;s.textSize+=text.length;
                if(text.length<d.text.length) s.truncated=true;
            }
        } else if(['model_completed','model_failed','model_interrupted'].includes(kind)) {
            const a=attempt(s,p.attempt_id,p.model);a.outcome=kind.slice(6);a.endedAt=event.created_at;
            a.classification=p.classification;
            if(p.classification==='tool') {s.textSize-=a.answer.length;a.answer='';}
            if(p.usage&&current) s.run.last_usage=safeObject(p.usage);
        }
        if(kind==='tool_requested'||kind==='approval_required') tool(s,p.pending_action);
        if(kind==='tool_started') {
            const t=tool(s,p.in_flight);
            if(t) {t.status='running';t.startedAt=event.created_at;}
        }
        if(kind==='tool_completed') {
            const obs=(p.observations||[]).slice(-1)[0];
            const t=obs?tool(s,{id:obs.action_id,tool:obs.tool}):null;
            if(t) {t.output=safeObject(obs.output);t.status=obs.output?.verified?'verified':'completed';t.endedAt=event.created_at;
                if(t.startedAt!==undefined) t.duration=Math.max(0,t.endedAt-t.startedAt);}
        }
        if(kind==='tool_failed') {
            const t=[...s.tools.values()].reverse().find(t=>t.status==='running');
            if(t) {t.status='failed';t.endedAt=event.created_at;t.output={error:safeText(p.blocker||'Tool failed')};
                if(t.startedAt!==undefined)t.duration=Math.max(0,t.endedAt-t.startedAt);}
        }
        if(kind==='checkpoint_saved'){s.checkpoints++;s.lastCheckpoint=event.created_at;}
        if(!['model_token','model_reasoning_delta'].includes(kind)) {
            const payload={};
            for(const key of ['state','attempt_id','model','active_model','provider','reason','classification','blocker','payload_truncated'])
                if(key in p) payload[key]=safeObject(p[key]);
            s.events.push({id:event.id,type:safeText(kind,80),created_at:event.created_at,payload});
            if(s.events.length>200){s.events.shift();s.truncated=true;}
        }
        s.phase=statusLabel(s);return true;
    }
    function answerText(s) {
        if(s.run.final_response) return s.run.final_response;
        const a=s.attempts.get(s.currentAttempt);
        return a&&a.classification!=='tool'?a.answer:'';
    }
    function diagnostics(s) {
        return safeObject({run_id:s.run.id,state:s.run.state,model:s.run.active_model||s.run.model,
            routing_policy:s.run.routing_policy,cursor:s.cursor,connection:s.connection,
            attempts:[...s.attempts.values()].map(a=>({id:a.id,model:a.model,outcome:a.outcome,streaming:a.streaming})),
            tools:[...s.tools.values()],events:s.events,truncated:s.truncated});
    }
    return {createState,applySnapshot,applyEvent,answerText,controls,reasoningAllowed,effortAvailable,displayMode,
        diagnostics,safeText,safeObject,statusLabel,activeStates,terminalStates};
});

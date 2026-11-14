import brokerModule from './dom-broker.js';
import guestFacade from './guest-facade.js';

export async function createRuntime({engine,policy,emit,now=()=>performance.now()}){
    const rt=engine.newRuntime();rt.setMemoryLimit(32*1024*1024);rt.setMaxStackSize(64*1024);
    const vm=rt.newContext(),broker=brokerModule.createBroker(policy,{now});
    let state='new',deadline=0,controller=null,batch=[],failure=null,stage='new',windowStart=now(),elapsed=0;
    rt.setInterruptHandler(()=>now()>deadline);
    const safe=new Set(['UNSUPPORTED_API','UNSUPPORTED_CONTENT','CONTENT_LIMIT','TIMER_LIMIT','MUTATION_LIMIT']);
    function fail(error){state='failed';failure=error instanceof Error&&safe.has(error.message)?error.message:'GUEST_EXECUTION_FAILED';throw Error(failure);}
    function result(value){if(value.error){let code='GUEST_EXECUTION_FAILED';try{
        const name=vm.getProp(value.error,'name');try{const kind=vm.getString(name);if(kind==='ReferenceError')code='UNSUPPORTED_API';if(kind==='InternalError')code='CONTENT_LIMIT';}finally{name.dispose();}
        const msg=vm.getProp(value.error,'message');try{const text=vm.getString(msg);if(safe.has(text))code=text;}finally{msg.dispose();}
    }finally{value.error.dispose();}throw Error(code);}return value.value;}
    function jobs(){for(let i=0;i<100&&rt.hasPendingJob();i++){const r=rt.executePendingJobs(1);if(r.error){r.error.dispose();throw Error('GUEST_EXECUTION_FAILED');}}if(rt.hasPendingJob())throw Error('CONTENT_LIMIT');}
    function bounded(fn,initial=false){
        if(state==='failed'||state==='disposed')throw Error(failure||'PREVIEW_STOPPED');
        if(now()-windowStart>=1000){windowStart=now();elapsed=0;}const started=now();deadline=started+(initial?2000:Math.min(100,250-elapsed));
        try{if(!initial&&elapsed>=250)throw Error('CONTENT_LIMIT');const value=fn();jobs();if(now()>deadline)throw Error('CONTENT_LIMIT');if(batch.length){emit(batch);batch=[];}return value;}
        catch(error){batch=[];fail(error);}finally{if(!initial)elapsed+=now()-started;}
    }
    const send=vm.newFunction('broker',handle=>{
        try{const text=vm.getString(handle);if(text.length>32768)throw Error('CONTENT_LIMIT');const op=JSON.parse(text);broker.apply(op);batch.push(op);if(batch.length>=128){emit(batch);batch=[];}return vm.undefined;}
        catch(error){throw Error(safe.has(error.message)?error.message:'UNSUPPORTED_API');}
    });
    function call(name,arg){const handle=typeof arg==='number'?vm.newNumber(arg):vm.newString(JSON.stringify(arg));try{result(vm.callMethod(controller,name,[handle])).dispose();}finally{handle.dispose();}}
    return {
        get state(){return state;},get stage(){return stage;},broker,
        load(html,scripts=[]){if(state!=='new')throw Error('PREVIEW_ALREADY_STARTED');return bounded(()=>{
            stage='content';const compiled=policy.compile(html);const initial=broker.initialize(compiled.tree);emit(initial);
            stage='facade';
            const fn=result(vm.evalCode('('+guestFacade.toString()+')','trusted-facade.js',{type:'global'}));
            const tree=vm.newString(JSON.stringify(compiled.tree));
            try{controller=result(vm.callFunction(fn,vm.undefined,[send,tree]));}finally{fn.dispose();tree.dispose();}
            stage='handlers';for(const handler of compiled.handlers)call('handler',handler);
            stage='script';
            for(const source of [...compiled.scripts,...scripts]){if(typeof source!=='string'||source.length>32768)throw Error('CONTENT_LIMIT');result(vm.evalCode(source,'artifact.js',{type:'global'})).dispose();}
            state='running';stage='running';return compiled;
        },true);},
        event(event){return bounded(()=>{
            if(!event||!broker.events.has(event.type)||typeof event.target!=='number')throw Error('UNSUPPORTED_API');broker.node(event.target);
            if(event.value!==undefined&&(typeof event.value!=='string'||event.value.length>4096))throw Error('CONTENT_LIMIT');
            if(event.checked!==undefined&&typeof event.checked!=='boolean')throw Error('UNSUPPORTED_API');
            for(const name of Object.keys(event))if(!['type','target','value','checked','key','button','x','y'].includes(name))throw Error('UNSUPPORTED_API');
            if(event.key!==undefined&&(typeof event.key!=='string'||event.key.length>64))throw Error('UNSUPPORTED_API');
            for(const key of ['button','x','y'])if(event[key]!==undefined&&(!Number.isFinite(event[key])||Math.abs(event[key])>4096))throw Error('UNSUPPORTED_API');
            call('event',event);
        });},
        tick(time){return bounded(()=>{if(!Number.isFinite(time)||time<0)throw Error('UNSUPPORTED_API');call('tick',time);});},
        selection(kind,id,selection,revision){return bounded(()=>{if(broker.selection(kind,id,selection,revision))call('selection',{kind,id,selection});});},
        id:name=>broker.id(name),text:name=>broker.text(name),
        dispose(){if(state==='disposed')return;state='disposed';send.dispose();controller?.dispose();vm.dispose();rt.dispose();}
    };
}

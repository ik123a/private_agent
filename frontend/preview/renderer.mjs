import protocol from './protocol.js';
import brokerModule from './dom-broker.js';
import policyModule from './content-policy.js';
import {parseFragment} from 'parse5';
import * as css from 'css-tree';
import sourceIntegrity from './source-integrity.js';
import formEvents from './form-events.js';
import {createChart} from './charts.mjs';
import {createDiagram} from './diagrams.mjs';
const policy=policyModule.createPolicy({parseFragment,css}),broker=brokerModule.createBroker(policy);
const parentOrigin=__PARENT_ORIGIN__,workerHash=__WORKER_SHA256__;
const host=document.getElementById('artifact-root'),shadow=host.attachShadow({mode:'open'}),root=document.createElement('div'),style=document.createElement('style');
shadow.append(style,root);const dom=new Map([[0,root]]),ids=new WeakMap([[root,0]]);
let port=null,worker=null,receiver=null,nonce='',generation='',out=0,closed=false,heartbeat=0,running=false,pending=0,queue=Promise.resolve(),windowStart=performance.now(),received=0,startupTimer=null,assemblyTimer=null,watchdog=null,assetAbort=null,parentSeen=performance.now();
const lifetime=new AbortController();
const widgets=new Map();
function reply(type,payload={}){if(!closed)port?.postMessage({nonce,generation,sequence:++out,type,payload});}
function stop(code='PREVIEW_STOPPED'){
    if(closed)return;reply(code==='PREVIEW_STOPPED'?'status':'error',{code});closed=true;
    clearTimeout(startupTimer);clearTimeout(assemblyTimer);clearInterval(watchdog);assetAbort?.abort();lifetime.abort();receiver?.close();
    for(const widget of widgets.values())widget.destroy();widgets.clear();
    if(worker){worker.onmessage=null;worker.onerror=null;worker.terminate();worker=null;}
    if(port){port.onmessage=null;port.onmessageerror=null;port.close();port=null;}
    root.replaceChildren();style.textContent='';dom.clear();broker.dispose();
}
function apply(op){
    broker.apply(op);
    if(op.op==='visual'){
        if(op.action==='create'){
            const widget=(op.kind==='chart'?createChart:createDiagram)(dom.get(op.container),op.data,selection=>{if(!closed)worker?.postMessage({type:'visual-selection',kind:op.kind,id:op.id,selection,revision:broker.visualRevision(op.id)});});
            widgets.set(op.id,widget);widget.ready?.catch(()=>stop('UNSUPPORTED_CONTENT'));
        }
        else if(op.action==='update'){const pending=widgets.get(op.id).update(op.data);pending?.catch(()=>stop('UNSUPPORTED_CONTENT'));}
        else {widgets.get(op.id).destroy();widgets.delete(op.id);}return;
    }
    if(op.op==='create'){const n=op.tag==='#text'?document.createTextNode(''):document.createElement(op.tag);dom.set(op.id,n);ids.set(n,op.id);return;}
    const n=dom.get(op.id);if(!n)throw Error('UNSUPPORTED_API');
    if(op.op==='append')n.appendChild(dom.get(op.child));
    else if(op.op==='remove')n.remove();
    else if(op.op==='text')n.textContent=op.value;
    else if(op.op==='attribute'){if(op.value===null)n.removeAttribute(op.name);else n.setAttribute(op.name,op.value);}
    else if(op.op==='property')n[op.name]=op.value;
    else if(op.op==='style')n.style.setProperty(op.name,policy.style(op.name,op.value));
    else if(op.op==='canvas'){const context=n.getContext('2d');if(['fillStyle','strokeStyle','lineWidth','font','textAlign','textBaseline'].includes(op.name))context[op.name]=op.args[0];else context[op.name](...op.args);}
}
async function start(text,digest){
    startupTimer=setTimeout(()=>stop('PREVIEW_TIMEOUT'),5000);assetAbort=new AbortController();
    const source=JSON.parse(text);if(source.source_digest!==digest)throw Error('SOURCE_DIGEST_INVALID');
    await sourceIntegrity.verifyManifest(source,digest);
    if(['chart','diagram'].includes(source.type)){
        if(source.files.length!==1||source.entrypoint!=='data.json')throw Error('UNSUPPORTED_CONTENT');
        const widget=(source.type==='chart'?createChart:createDiagram)(root,JSON.parse(source.files[0].content));widgets.set(0,widget);await widget.ready;
        if(closed)return;
        running=true;clearTimeout(startupTimer);reply('status',{code:'PREVIEW_RUNNING'});return;
    }
    const response=await fetch(new URL('/worker.js',location.href),{credentials:'omit',cache:'no-store',signal:assetAbort.signal});if(!response.ok)throw Error('PREVIEW_ASSET_UNAVAILABLE');
    const bytes=await response.arrayBuffer(),actual=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
    if(actual!==workerHash||closed)throw Error('PREVIEW_ASSET_UNAVAILABLE');
    const url=URL.createObjectURL(new Blob([bytes],{type:'text/javascript'}));try{worker=new Worker(url);}finally{URL.revokeObjectURL(url);}
    heartbeat=performance.now();let count=0,epoch=heartbeat;
    worker.onmessage=({data})=>{try{
        if(closed)return;const now=performance.now();if(now-epoch>=1000){epoch=now;count=0;}if(++count>200||!data||typeof data.type!=='string')throw Error('CONTENT_LIMIT');
        if(data.type==='ops'){if(!Array.isArray(data.ops)||data.ops.length>128||JSON.stringify(data).length>32768)throw Error('CONTENT_LIMIT');for(const op of data.ops)apply(op);}
        else if(data.type==='css'){if(typeof data.css!=='string')throw Error('UNSUPPORTED_CONTENT');style.textContent=policy.stylesheet(data.css);}
        else if(data.type==='ready'){running=true;heartbeat=now;clearTimeout(startupTimer);reply('status',{code:'PREVIEW_RUNNING'});}
        else if(data.type==='heartbeat')heartbeat=now;
        else if(data.type==='error'){console.error('Preview stopped:',data.code,['content','facade','handlers','script','running','bootstrap','manifest','engine'].includes(data.stage)?data.stage:'unknown');stop(['UNSUPPORTED_API','UNSUPPORTED_CONTENT','CONTENT_LIMIT','TIMER_LIMIT','MUTATION_LIMIT','SOURCE_DIGEST_INVALID'].includes(data.code)?data.code:'GUEST_EXECUTION_FAILED');}
        else throw Error('UNSUPPORTED_API');
    }catch{stop('CONTENT_LIMIT');}};
    worker.onerror=event=>{event.preventDefault();stop('GUEST_EXECUTION_FAILED');};
    worker.postMessage({type:'load',source,digest,reducedMotion:matchMedia('(prefers-reduced-motion: reduce)').matches,visible:!document.hidden});
}
for(const type of broker.events)shadow.addEventListener(type,event=>{
    if(type==='submit')event.preventDefault();if(!running||closed||document.hidden||!worker)return;
    let n=event.target;while(n&&!ids.has(n))n=n.parentNode;const target=ids.get(n);if(target===undefined)return;
    const data={type,target};if(typeof event.target.value==='string')data.value=event.target.value.slice(0,4096);if(typeof event.target.checked==='boolean')data.checked=event.target.checked;
    if(typeof event.key==='string')data.key=event.key.slice(0,64);if(typeof event.button==='number')data.button=event.button;
    if(type.startsWith('pointer')){data.x=Math.max(0,Math.min(4096,event.offsetX||0));data.y=Math.max(0,Math.min(4096,event.offsetY||0));}
    worker.postMessage({type:'event',event:data});
    // allow-forms stays absent: translate local submission before the browser's
    // sandbox navigation algorithm can suppress the native submit event.
    const button=type==='click'?event.target.closest?.('button'):null;
    const enter=formEvents.implicitSubmit(type,event.key,event.target.tagName,event.target.type);
    const form=(button&&button.type==='submit'||enter)?event.target.closest?.('form'):null;
    if(form&&ids.has(form)){event.preventDefault();if(form.checkValidity())worker.postMessage({type:'event',event:{type:'submit',target:ids.get(form)}});}
    if(button?.type==='reset'){
        const form=button.closest('form');if(form){event.preventDefault();form.reset();for(const input of form.querySelectorAll('input,textarea,select'))if(ids.has(input))worker.postMessage({type:'event',event:{type:'input',target:ids.get(input),value:input.value.slice(0,4096),checked:Boolean(input.checked)}});}
    }
},{capture:true,signal:lifetime.signal});
document.addEventListener('visibilitychange',()=>{heartbeat=parentSeen=performance.now();worker?.postMessage({type:'visibility',visible:!document.hidden});},{signal:lifetime.signal});
addEventListener('pagehide',()=>stop(),{signal:lifetime.signal});
watchdog=setInterval(()=>{
    if(!closed&&!document.hidden&&running&&performance.now()-parentSeen>6000)stop('PREVIEW_DISCONNECTED');
    if(!closed&&!document.hidden&&worker&&performance.now()-heartbeat>(running?3000:5000))stop('PREVIEW_TIMEOUT');
    if(!closed)reply('status',{code:running?'PREVIEW_RUNNING':'PREVIEW_LOADING'});
},1000);
addEventListener('message',function init(event){
    if(port||event.source!==parent||event.origin!==parentOrigin||!event.data||!/^([a-f0-9]{64})$/.test(event.data.nonce)||!/^[a-f0-9]{32}$/.test(event.data.generation))return;
    if(!protocol.matchesHello(event,{source:parent,origin:parentOrigin,nonce:event.data.nonce,generation:event.data.generation}))return;
    port=event.ports[0];nonce=event.data.nonce;generation=event.data.generation;removeEventListener('message',init);let digest='';
    assemblyTimer=setTimeout(()=>{if(!receiver||receiver.state!=='ready')stop('PREVIEW_TIMEOUT');},5000);
    port.onmessage=({data})=>{
        const now=performance.now();if(now-windowStart>=1000){windowStart=now;received=0;}if(++received>120||++pending>100){stop('CONTENT_LIMIT');return;}
        queue=queue.then(async()=>{
            try{
                if(closed)return;
                if(!receiver){
                    if(data?.type!=='init'||data.sequence!==1||data.nonce!==nonce||data.generation!==generation||!data.payload||!/^[a-f0-9]{64}$/.test(data.payload.sha256)||!/^[a-f0-9]{64}$/.test(data.payload.digest))throw Error('PREVIEW_PROTOCOL');
                    digest=data.payload.digest;receiver=protocol.createReceiver({nonce,generation,sha256:data.payload.sha256,initialSequence:1});return;
                }
                const text=await receiver.accept(data);if(closed)return;parentSeen=performance.now();
                if(data.type==='stop')stop();
                else if(data.type==='start'){clearTimeout(assemblyTimer);await start(text,digest);}
                else if(data.type==='theme')host.style.colorScheme=data.payload.mode;
                else if(data.type==='export-request'){
                    const widget=[...widgets.values()].find(w=>w.exportPNG||w.exportSVG);
                    if(!widget)reply('export-result',{request_id:data.payload.request_id,code:'EXPORT_UNAVAILABLE'});
                    else reply('export-result',{request_id:data.payload.request_id,mime:widget.exportPNG?'image/png':'image/svg+xml',data:widget.exportPNG?widget.exportPNG():widget.exportSVG()});
                }
            }catch(error){if(!closed)stop(['PREVIEW_ASSET_UNAVAILABLE','SOURCE_DIGEST_INVALID','UNSUPPORTED_CONTENT','CONTENT_LIMIT'].includes(error.message)?error.message:'PREVIEW_PROTOCOL');}finally{pending--;}
        });
    };
    port.onmessageerror=()=>stop('PREVIEW_PROTOCOL');reply('ready');
},{signal:lifetime.signal});

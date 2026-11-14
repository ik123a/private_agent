import {newQuickJSWASMModuleFromVariant,newVariant} from 'quickjs-emscripten-core';
import RELEASE_SYNC from '@jitl/quickjs-wasmfile-release-sync';
import wasm from '@jitl/quickjs-wasmfile-release-sync/wasm';
import {parseFragment} from 'parse5';
import * as css from 'css-tree';
import policyModule from './content-policy.js';
import {createRuntime} from './runtime.mjs';

const policy=policyModule.createPolicy({parseFragment,css}),encoder=new TextEncoder();
let runtime=null,started=false,visible=true,motion=true,logical=0,last=performance.now(),messages=0,epoch=last,phase='bootstrap';
const safe=new Set(['UNSUPPORTED_API','UNSUPPORTED_CONTENT','CONTENT_LIMIT','TIMER_LIMIT','MUTATION_LIMIT','SOURCE_DIGEST_INVALID','GUEST_EXECUTION_FAILED']);
const report=(type,payload={})=>self.postMessage({type,...payload});
function fail(error){report('error',{code:safe.has(error.message)?error.message:'GUEST_EXECUTION_FAILED',stage:runtime?.stage||phase});self.close();}
function emit(ops){let batch=[],bytes=0;for(const op of ops){const size=encoder.encode(JSON.stringify(op)).length;if(size>30000)throw Error('CONTENT_LIMIT');if(bytes+size>30000||batch.length>=128){report('ops',{ops:batch});batch=[];bytes=0;}batch.push(op);bytes+=size;}if(batch.length)report('ops',{ops:batch});}
self.onmessage=async({data})=>{
    try{
        const now=performance.now();if(now-epoch>=1000){epoch=now;messages=0;}if(++messages>200)throw Error('CONTENT_LIMIT');
        if(!data||typeof data.type!=='string')throw Error('UNSUPPORTED_API');
        if(data.type==='load'){
            if(started)throw Error('UNSUPPORTED_API');started=true;const source=data.source;
            if(!source||!Array.isArray(source.files)||source.files.length>8||source.source_digest!==data.digest)throw Error('SOURCE_DIGEST_INVALID');
            const files=source.files.map(({path,media_type,content})=>({path,media_type,content}));
            if(files.some(f=>typeof f.content!=='string'||encoder.encode(f.content).length>16384)||files.reduce((n,f)=>n+encoder.encode(f.content).length,0)>32768)throw Error('CONTENT_LIMIT');
            // Wrapper verified canonical digest before creating this private worker.
            const entry=files.find(f=>f.path===source.entrypoint);if(!entry)throw Error('UNSUPPORTED_CONTENT');
            phase='engine';const engine=await newQuickJSWASMModuleFromVariant(newVariant(RELEASE_SYNC,{wasmBinary:wasm.buffer,locateFile:()=> 'about:blank'}));
            runtime=await createRuntime({engine,policy,emit});
            const styles=files.filter(f=>f.media_type==='text/css').map(f=>f.content).join('\n');
            const scripts=files.filter(f=>f.media_type==='text/javascript').map(f=>f.content);
            let html;
            if(source.type==='html_app')html=entry.content;
            else if(source.type==='markdown'||source.type==='code'){
                const escape=text=>text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');html='<pre>'+escape(entry.content)+'</pre>';
            }else throw Error('UNSUPPORTED_CONTENT');
            const compiled=runtime.load(html,scripts);report('css',{css:policy.stylesheet([styles,compiled.css].join('\n'))});
            motion=!data.reducedMotion;visible=data.visible===true;last=performance.now();report('ready');
        }else if(data.type==='event'){
            if(!runtime||runtime.state!=='running')throw Error('UNSUPPORTED_API');if(data.event?.type==='click')motion=true;runtime.event(data.event);
        }else if(data.type==='visual-selection'){
            if(!runtime||!Number.isSafeInteger(data.revision)||data.revision<1)throw Error('UNSUPPORTED_API');
            if(visible)runtime.selection(data.kind,data.id,data.selection,data.revision);
        }else if(data.type==='visibility'){if(typeof data.visible!=='boolean')throw Error('UNSUPPORTED_API');visible=data.visible;last=performance.now();}
        else throw Error('UNSUPPORTED_API');
    }catch(error){fail(error);}
};
setInterval(()=>{try{const now=performance.now();const delta=Math.min(100,now-last);last=now;if(runtime&&visible&&motion){logical+=delta;runtime.tick(logical);}}catch(error){fail(error);}},16);
setInterval(()=>report('heartbeat'),500);

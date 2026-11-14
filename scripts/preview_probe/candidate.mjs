// Feasibility-only finite facade. NOT an application runtime or full spec2A broker.
import {newQuickJSWASMModuleFromVariant,newVariant} from 'quickjs-emscripten-core';
import RELEASE_SYNC from '@jitl/quickjs-wasmfile-release-sync';
import {parseFragment} from 'parse5';
import * as css from 'css-tree';

const tags=new Set('label input button p canvas div span'.split(' '));
const attributes=new Set('id type value width height'.split(' '));
export function parseFixture(fixture){
    if(typeof fixture.html!=='string'||fixture.html.length>32768)throw Error('UNSUPPORTED_CONTENT');
    const nodes=Object.create(null);
    const walk=(parent,depth=0)=>{
        if(depth>32)throw Error('UNSUPPORTED_CONTENT');
        for(const child of parent.childNodes||[]){
            if(child.nodeName==='#text')continue;
            if(!tags.has(child.tagName))throw Error('UNSUPPORTED_CONTENT');
            const attrs=Object.fromEntries((child.attrs||[]).map(a=>[a.name,a.value]));
            for(const name of Object.keys(attrs))if(!attributes.has(name))throw Error('UNSUPPORTED_CONTENT');
            if(attrs.type&&!['text','number'].includes(attrs.type))throw Error('UNSUPPORTED_CONTENT');
            if(attrs.id){
                if(!/^[a-z][a-z0-9_-]{0,63}$/.test(attrs.id)||nodes[attrs.id])throw Error('UNSUPPORTED_CONTENT');
                nodes[attrs.id]={tag:child.tagName,value:attrs.value||'',textContent:(child.childNodes||[]).filter(n=>n.nodeName==='#text').map(n=>n.value).join('')};
            }
            walk(child,depth+1);
        }
    };walk(parseFragment(fixture.html));
    if(fixture.css){
        const tree=css.parse(fixture.css,{onParseError(){throw Error('UNSUPPORTED_CONTENT');}});
        css.walk(tree,n=>{
            if(['Raw','Url','Atrule'].includes(n.type)||n.type==='Function'&&n.name!=='minmax')throw Error('UNSUPPORTED_CONTENT');
            if(n.type==='Declaration'&&(!['color','display','width','height','gap'].includes(n.property)||!css.lexer.matchProperty(n.property,n.value).matched))throw Error('UNSUPPORTED_CONTENT');
        });
    }
    return {nodes};
}

const facade=`
    const __nodes=Object.create(null),__listeners=Object.create(null),__timers=[];
    let __canvas=[];
    globalThis.document=Object.freeze({getElementById(id){return __nodes[id]||null;}});
    globalThis.setTimeout=(fn,delay)=>{if(typeof fn!=='function'||__timers.length>=100)throw Error('TIMER_LIMIT');__timers.push(fn);return __timers.length;};
    function __loadNodes(data){
        for(const [id,node]of Object.entries(data)){
            const element={...node,addEventListener(type,fn){
                if(!['input','click'].includes(type)||typeof fn!=='function')throw Error('UNSUPPORTED_API');
                (__listeners[id+':'+type]??=[]).push(fn);
            }};
            if(node.tag==='canvas')element.getContext=kind=>{
                if(kind!=='2d')throw Error('UNSUPPORTED_API');
                return Object.freeze(Object.fromEntries(['clearRect','fillRect'].map(name=>[name,(...args)=>{
                    if(__canvas.length>=1000||args.length!==4||!args.every(n=>Number.isFinite(n)&&Math.abs(n)<=2048))throw Error('CANVAS_LIMIT');
                    __canvas.push([id,name,...args]);
                }])));
            };
            __nodes[id]=element;
        }
    }
    function __event(id,type,value){
        __canvas=[];
        if(!__nodes[id]||!['input','click'].includes(type)||typeof value!=='string'||value.length>4096)throw Error('EVENT_INVALID');
        if(type==='input')__nodes[id].value=value;
        for(const fn of __listeners[id+':'+type]||[])fn({type,target:__nodes[id]});
    }
    function __snapshot(){return JSON.stringify({nodes:__nodes,canvas:__canvas});}
    function __tick(){const fn=__timers.shift();if(fn)fn();}
`;

export async function createCandidate(wasmBinary){
    const module=await newQuickJSWASMModuleFromVariant(wasmBinary?newVariant(RELEASE_SYNC,{wasmBinary,locateFile:()=> 'about:blank'}):RELEASE_SYNC);
    const runtime=module.newRuntime();runtime.setMemoryLimit(32*1024*1024);runtime.setMaxStackSize(64*1024);
    let deadline=0;runtime.setInterruptHandler(()=>performance.now()>deadline);
    const vm=runtime.newContext();
    const evaluate=(source,milliseconds=100)=>{
        deadline=performance.now()+milliseconds;
        const result=vm.evalCode(source,'synthetic-probe.js',{type:'global'});
        if(result.error){result.error.dispose();throw Error('GUEST_EXECUTION_FAILED');}
        try{
            const type=vm.typeof(result.value);
            return ['undefined','boolean','number','string'].includes(type)?vm.dump(result.value):undefined;
        }finally{result.value.dispose();}
    };
    evaluate(facade,2000);
    const snapshot=()=>{
        const serialized=evaluate('__snapshot()');
        if(serialized.length>32768)throw Error('GUEST_OUTPUT_LIMIT');
        return JSON.parse(serialized);
    };
    return {
        evaluate,snapshot,
        load(fixture){const data=parseFixture(fixture);evaluate('__loadNodes('+JSON.stringify(data.nodes)+')');evaluate(fixture.script,2000);return snapshot();},
        event(id,type,value=''){evaluate('__event('+[id,type,value].map(JSON.stringify).join(',')+')');return snapshot();},
        tick(){evaluate('__tick()');return snapshot();},
        jobs(){
            deadline=performance.now()+100;
            for(let i=0;i<100;i++){
                if(!runtime.hasPendingJob())return;
                const result=runtime.executePendingJobs(1);
                if(result.error){result.error.dispose();throw Error('GUEST_EXECUTION_FAILED');}
            }
            if(runtime.hasPendingJob())throw Error('GUEST_JOB_LIMIT');
        },
        dispose(){vm.dispose();runtime.dispose();}
    };
}

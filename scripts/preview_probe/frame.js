// Trusted synthetic probe harness, not shipped or mounted by Private Agent.
(() => {
    const parentOrigin=new URLSearchParams(location.search).get('parent');
    const mode=new URLSearchParams(location.search).get('mode');
    let port=null,worker=null,counter=0,sequence=0;const pending=new Map();
    const root=document.getElementById('root');
    function request(op,args={}){
        return new Promise((resolve,reject)=>{
            const id=++counter;
            const timer=setTimeout(()=>{pending.delete(id);worker?.terminate();reject(Error('WORKER_TIMEOUT'));},3000);
            pending.set(id,{resolve,reject,timer});worker.postMessage({id,op,...args});
        });
    }
    function apply(state){
        if(!state||!state.nodes||JSON.stringify(state).length>32768)throw Error('STATE_INVALID');
        for(const[id,node]of Object.entries(state.nodes)){
            const element=root.querySelector('#'+CSS.escape(id));if(!element)throw Error('NODE_INVALID');
            if(typeof node.textContent!=='string'||node.textContent.length>8192)throw Error('STATE_INVALID');
            if(!['input','canvas'].includes(element.tagName.toLowerCase()))element.textContent=node.textContent;
        }
        for(const[id,op,...args]of state.canvas||[]){
            const canvas=root.querySelector('#'+CSS.escape(id));
            if(canvas?.tagName!=='CANVAS'||!['fillRect','clearRect'].includes(op)||args.length!==4||!args.every(x=>Number.isFinite(x)&&Math.abs(x)<=2048))throw Error('CANVAS_INVALID');
            canvas.getContext('2d')[op](...args);
        }
    }
    async function load(fixture){
        // Fixture strings are constants from fixtures.mjs, not user/model content.
        root.innerHTML=fixture.html;
        if(mode==='native'){
            const script=document.createElement('script');script.textContent=fixture.script;root.append(script);
            return;
        }
        const response=await fetch(new URL('/worker.js',location.href),{credentials:'omit'});
        if(!response.ok)throw Error('ASSET_UNAVAILABLE');
        const blob=new Blob([await response.arrayBuffer()],{type:'text/javascript'}),url=URL.createObjectURL(blob);
        worker=new Worker(url);URL.revokeObjectURL(url);
        worker.onmessage=({data})=>{const wait=pending.get(data.id);if(!wait)return;clearTimeout(wait.timer);pending.delete(data.id);data.ok?wait.resolve(data):wait.reject(Error(data.error));};
        apply((await request('load',{fixture})).state);
        for(const type of ['click','input'])root.addEventListener(type,async event=>{
            try{apply((await request('event',{node:event.target.id,type,value:event.target.value||''})).state);
                if(event.target.id==='start')setTimeout(async()=>{try{apply((await request('tick')).state);}catch{port.postMessage({event:'error'});}},20);
            }catch{port.postMessage({event:'error'});}
        });
    }
    async function command(message){
        if(!message||message.sequence!==sequence+1)throw Error('SEQUENCE_INVALID');sequence=message.sequence;
        if(message.op==='load')await load(message.fixture);
        else if(message.op==='evaluate')return mode==='vm'?(await request('evaluate',{source:message.source,milliseconds:message.milliseconds})).value:undefined;
        else if(message.op==='stop'){worker?.terminate();worker=null;}
        else throw Error('MESSAGE_INVALID');
    }
    addEventListener('message',function init(event){
        if(port||event.source!==parent||event.origin!==parentOrigin||event.data?.kind!=='probe-init'||event.ports.length!==1)return;
        port=event.ports[0];removeEventListener('message',init);
        port.onmessage=async({data})=>{try{port.postMessage({sequence:data.sequence,ok:true,value:await command(data)});}catch(error){console.error('Synthetic probe failure:',String(error.message).slice(0,160));port.postMessage({sequence:data?.sequence,ok:false,error:error.message==='WORKER_TIMEOUT'?'WORKER_TIMEOUT':'PROBE_FAILED'});}};
        port.postMessage({event:'ready'});
    });
})();

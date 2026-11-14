/* Data-only protocol primitive. No renderer, runtime, network or application API. */
(function(root,factory){
    if(typeof module==='object'&&module.exports)module.exports=factory();
    else root.PrivateAgentPreviewProtocol=factory();
})(typeof globalThis!=='undefined'?globalThis:this,function(){
    'use strict';
    const encoder=new TextEncoder();
    function fail(){throw Error('PREVIEW_PROTOCOL');}
    function object(value,keys){
        if(value===null||typeof value!=='object'||Array.isArray(value))return false;
        let count=0;for(const key in value)if(Object.hasOwn(value,key)&&++count>keys.length)return false;
        return count===keys.length&&keys.every(key=>Object.hasOwn(value,key));
    }
    function bounded(value){
        let count=0,bytes=0;
        function spend(size){bytes+=size;if(bytes>32768)fail();}
        function visit(item,depth){
            if(depth>12||++count>8192)fail();
            if(typeof item==='string'){if(item.length>32768)fail();spend(encoder.encode(JSON.stringify(item)).byteLength);return;}
            if(item===null||typeof item==='boolean'){spend(item===null||item===true?4:5);return;}
            if(typeof item==='number'){if(!Number.isFinite(item))fail();spend(String(item).length);return;}
            if(typeof item!=='object'||Array.isArray(item))fail();
            const prototype=Object.getPrototypeOf(item);
            if(prototype!==null&&prototype!==Object.prototype)fail();
            spend(2);let entries=0;
            for(const key in item){
                if(!Object.hasOwn(item,key))continue;
                if(key.length>128||++entries>8192)fail();
                if(entries>1)spend(1);
                spend(encoder.encode(JSON.stringify(key)).byteLength+1);
                const descriptor=Object.getOwnPropertyDescriptor(item,key);
                if(!descriptor||!Object.hasOwn(descriptor,'value'))fail();
                visit(descriptor.value,depth+1);
            }
        }
        visit(value,0);
    }
    async function sha256(text){
        const digest=await globalThis.crypto.subtle.digest('SHA-256',encoder.encode(text));
        return Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,'0')).join('');
    }
    function matchesHello(event,expected){
        try{
            return event.source===expected.source&&event.origin===expected.origin&&
                event.ports?.length===1&&object(event.data,['kind','nonce','generation'])&&
                event.data.kind==='preview-init'&&event.data.nonce===expected.nonce&&
                event.data.generation===expected.generation;
        }catch{return false;}
    }
    function createReceiver({nonce,generation,sha256:expected,now=()=>performance.now(),hash=sha256,
        setAlarm=(fn,delay)=>setTimeout(fn,delay),clearAlarm=id=>clearTimeout(id),initialSequence=0}){
        if(!/^[a-f0-9]{64}$/.test(nonce)||!/^[a-f0-9]{32}$/.test(generation)||!/^[a-f0-9]{64}$/.test(expected))fail();
        if(initialSequence!==0&&initialSequence!==1)fail();
        let state='assembling',sequence=initialSequence,total=0,alarm;const began=now(),chunks=[];
        function close(){state='closed';chunks.length=0;total=0;clearAlarm(alarm);}
        alarm=setAlarm(close,5000);alarm?.unref?.();
        function live(){if(state==='closed'||now()-began>=5000&&state!=='ready')fail();}
        async function accept(message){
            try{
                live();bounded(message);
                if(!object(message,['nonce','generation','sequence','type','payload'])||
                    message.nonce!==nonce||message.generation!==generation||
                    !Number.isSafeInteger(message.sequence)||message.sequence!==sequence+1)fail();
                sequence=message.sequence;
                const payload=message.payload;
                if(message.type==='stop'){
                    if(!object(payload,[]))fail();close();return null;
                }
                if(message.type==='source-chunk'){
                    if(state!=='assembling'||!object(payload,['index','text'])||payload.index!==chunks.length||
                        typeof payload.text!=='string'||!payload.text.length||payload.text.length>16384)fail();
                    const bytes=encoder.encode(payload.text).byteLength;
                    if(bytes>16384||total+bytes>98304||chunks.length>=96)fail();
                    total+=bytes;chunks.push(payload.text);return null;
                }
                if(message.type==='start'){
                    if(state!=='assembling'||!object(payload,['chunks'])||payload.chunks!==chunks.length||!chunks.length)fail();
                    state='verifying';const text=chunks.join('');chunks.length=0;
                    const actual=await hash(text);live();
                    if(actual!==expected||state!=='verifying')fail();
                    state='ready';clearAlarm(alarm);return text;
                }
                if(state!=='ready')fail();
                if(message.type==='resize'){
                    if(!object(payload,['width','height'])||![payload.width,payload.height].every(n=>Number.isInteger(n)&&n>=32&&n<=4096))fail();
                }else if(message.type==='theme'){
                    if(!object(payload,['mode'])||!['dark','light'].includes(payload.mode))fail();
                }else if(message.type==='export-request'){
                    if(!object(payload,['request_id'])||typeof payload.request_id!=='string'||!/^[a-f0-9-]{36}$/.test(payload.request_id))fail();
                }else fail();
                return {type:message.type,payload};
            }catch{close();fail();}
        }
        return Object.freeze({accept,close,get state(){return state;}});
    }
    return Object.freeze({createReceiver,matchesHello});
});

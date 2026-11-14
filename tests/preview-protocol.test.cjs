const test=require('node:test'),assert=require('node:assert/strict');
const {createReceiver,matchesHello}=require('../frontend/preview/protocol.js');
const nonce='a'.repeat(64),generation='b'.repeat(32);
const digest=async text=>Buffer.from(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text))).toString('hex');
const message=(sequence,type,payload)=>({nonce,generation,sequence,type,payload});

test('source assembles in order, verifies exact digest and starts once',async()=>{
    const source='{"text":"synthetic \\n source"}';
    const receiver=createReceiver({nonce,generation,sha256:await digest(source)});
    await receiver.accept(message(1,'source-chunk',{index:0,text:source.slice(0,10)}));
    await receiver.accept(message(2,'source-chunk',{index:1,text:source.slice(10)}));
    assert.equal(await receiver.accept(message(3,'start',{chunks:2})),source);
    await assert.rejects(receiver.accept(message(4,'start',{chunks:2})),/PREVIEW_PROTOCOL/);
});
test('old generation, nonce, duplicate sequence or unknown commands close receiver',async()=>{
    for(const change of [{generation:'c'.repeat(32)},{nonce:'c'.repeat(64)},{sequence:2},{type:'fetch'},{extra:'bad'}]){
        const receiver=createReceiver({nonce,generation,sha256:await digest('x')});
        await assert.rejects(receiver.accept({...message(1,'source-chunk',{index:0,text:'x'}),...change}),/PREVIEW_PROTOCOL/);
        assert.equal(receiver.state,'closed');
    }
});
test('chunk, assembly, wire, depth and ordering limits fail closed',async()=>{
    for(const payload of [{index:1,text:'x'},{index:0,text:'x'.repeat(16385)}, {index:0,text:'\u20ac'.repeat(6000)},
                          {index:0,text:'\x00'.repeat(8000)}, {index:0,text:'x',unknown:{nested:'x'}}]){
        const receiver=createReceiver({nonce,generation,sha256:await digest('x')});
        await assert.rejects(receiver.accept(message(1,'source-chunk',payload)),/PREVIEW_PROTOCOL/);
    }
    const receiver=createReceiver({nonce,generation,sha256:await digest('x')});
    for(let i=0;i<6;i++)await receiver.accept(message(i+1,'source-chunk',{index:i,text:'x'.repeat(16384)}));
    await assert.rejects(receiver.accept(message(7,'source-chunk',{index:6,text:'x'})),/PREVIEW_PROTOCOL/);
});
test('assembly timeout and digest mismatch never return source',async()=>{
    let now=0;
    const receiver=createReceiver({nonce,generation,sha256:await digest('x'),now:()=>now});
    await receiver.accept(message(1,'source-chunk',{index:0,text:'x'}));now=5000;
    await assert.rejects(receiver.accept(message(2,'start',{chunks:1})),/PREVIEW_PROTOCOL/);
    const mismatch=createReceiver({nonce,generation,sha256:await digest('other')});
    await mismatch.accept(message(1,'source-chunk',{index:0,text:'x'}));
    await assert.rejects(mismatch.accept(message(2,'start',{chunks:1})),/PREVIEW_PROTOCOL/);
});
test('close during asynchronous verification cannot resurrect execution',async()=>{
    let release;
    const receiver=createReceiver({nonce,generation,sha256:'f'.repeat(64),hash:()=>new Promise(resolve=>release=resolve)});
    await receiver.accept(message(1,'source-chunk',{index:0,text:'x'}));
    const attempt=receiver.accept(message(2,'start',{chunks:1}));receiver.close();release('f'.repeat(64));
    await assert.rejects(attempt,/PREVIEW_PROTOCOL/);assert.equal(receiver.state,'closed');
});
test('hello requires exact source/origin/nonce/generation and one transferred port',()=>{
    const source={},port={},data={kind:'preview-init',nonce,generation};
    const expected={source,origin:'http://127.0.0.1:8005',nonce,generation};
    const event={source,origin:expected.origin,data,ports:[port]};
    assert.equal(matchesHello(event,expected),true);
    for(const change of [{source:{}},{origin:'null'},{ports:[]},{ports:[port,{}]},{data:{...data,extra:true}}])
        assert.equal(matchesHello({...event,...change},expected),false);
});

test('idle source expires without requiring a subsequent message',async()=>{
    let alarm;
    const receiver=createReceiver({nonce,generation,sha256:await digest('x'),
        setAlarm:(callback,delay)=>{assert.equal(delay,5000);alarm=callback;return 1;},clearAlarm:()=>{}});
    await receiver.accept(message(1,'source-chunk',{index:0,text:'x'}));
    assert.equal(typeof alarm,'function');alarm();assert.equal(receiver.state,'closed');
    await assert.rejects(receiver.accept(message(2,'start',{chunks:1})),/PREVIEW_PROTOCOL/);
});

test('sparse arrays and non-data objects are refused before serialization',async()=>{
    const original=JSON.stringify;let serializedArray=false;
    JSON.stringify=function(value,...args){if(Array.isArray(value)||Array.isArray(value?.payload))serializedArray=true;return original(value,...args);};
    try{
        const receiver=createReceiver({nonce,generation,sha256:'f'.repeat(64)});
        await assert.rejects(receiver.accept(message(1,'source-chunk',new Array(2000000))),/PREVIEW_PROTOCOL/);
        assert.equal(serializedArray,false);
        const exotic=createReceiver({nonce,generation,sha256:'f'.repeat(64)});
        await assert.rejects(exotic.accept(message(1,'source-chunk',new Date())),/PREVIEW_PROTOCOL/);
    }finally{JSON.stringify=original;}
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {createCandidate, parseFixture} from './candidate.mjs';
import {fixtures} from './fixtures.mjs';

test('same calculator fixture processes an input and click',async()=>{
    const vm=await createCandidate();try{
        vm.load(fixtures.calculator);vm.event('amount','input','21');
        assert.equal(vm.event('calculate','click').nodes.result.textContent,'42');
    }finally{vm.dispose();}
});
test('same expense fixture filters and totals real data',async()=>{
    const vm=await createCandidate();try{
        vm.load(fixtures.expenses);
        assert.equal(vm.event('category','input','food').nodes.total.textContent,'20');
        assert.equal(vm.event('category','input','all').nodes.total.textContent,'50');
    }finally{vm.dispose();}
});
test('sorting start, timer tick, step and reset mutate state and canvas',async()=>{
    const vm=await createCandidate();try{
        vm.load(fixtures.sorting);
        assert.equal(vm.event('step','click').nodes.values.textContent,'1,3,2');
        vm.event('reset','click');vm.event('start','click');
        assert.equal(vm.tick().nodes.values.textContent,'1,2,3');
        assert.ok(vm.snapshot().canvas.some(op=>op[1]==='fillRect'));
        assert.equal(vm.event('reset','click').nodes.values.textContent,'3,1,2');
    }finally{vm.dispose();}
});
test('guest has no browser, network, filesystem, host or constructor escape',async()=>{
    const vm=await createCandidate();try{
        const names=['window','parent','fetch','XMLHttpRequest','WebSocket','RTCPeerConnection','WebTransport','Worker','postMessage','process','require','localStorage','location'];
        for(const name of names)assert.equal(vm.evaluate('typeof '+name),'undefined',name);
        assert.equal(vm.evaluate('Function("return typeof process")()'),'undefined');
        assert.equal(vm.evaluate('({}).constructor.constructor("return typeof fetch")()'),'undefined');
    }finally{vm.dispose();}
});
test('CPU loop and stack recursion are interrupted without host hang',async()=>{
    const vm=await createCandidate();try{
        assert.throws(()=>vm.evaluate('while(true){}',30),/GUEST_EXECUTION_FAILED/);
        assert.throws(()=>vm.evaluate('(function recurse(){return recurse()})()'),/GUEST_EXECUTION_FAILED/);
    }finally{vm.dispose();}
});
test('heap abuse fails inside memory ceiling',async()=>{
    const vm=await createCandidate();try{
        assert.match(vm.evaluate('(()=>{try{new ArrayBuffer(64*1024*1024);return "allocated"}catch(e){return e.message}})()'),/out of memory/i);
    }finally{vm.dispose();}
});
test('module loading is absent and Promise jobs are bounded',async()=>{
    const vm=await createCandidate();try{
        assert.throws(()=>vm.evaluate('import x from "host"'),/GUEST_EXECUTION_FAILED/);
        vm.evaluate('Promise.resolve().then(()=>{globalThis.jobResult=42})');vm.jobs();
        assert.equal(vm.evaluate('globalThis.jobResult'),42);
        vm.evaluate('function again(){Promise.resolve().then(again)};again()');
        assert.throws(()=>vm.jobs(),/GUEST_JOB_LIMIT/);
    }finally{vm.dispose();}
});
test('inert AST rejects active tags, URL attributes and hostile CSS',()=>{
    assert.ok(parseFixture(fixtures.calculator).nodes.amount);
    for(const html of ['<iframe></iframe>','<img src="http://127.0.0.1/">','<button onclick="fetch(1)">x</button>'])
        assert.throws(()=>parseFixture({html,script:''}),/UNSUPPORTED_CONTENT/);
    for(const css of ['@import "http://127.0.0.1/";','p{background:url(http://127.0.0.1/)}','p{color:var(--x)}','p{color:}'])
        assert.throws(()=>parseFixture({html:'<p>x</p>',script:'',css}),/UNSUPPORTED_CONTENT/);
});

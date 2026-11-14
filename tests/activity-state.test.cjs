const test = require('node:test');
const assert = require('node:assert/strict');
const A = require('../frontend/activity-state.js');
const run = (extra={}) => ({id:'run',state:'RUNNING',model:'nvidia/fixture',routing_policy:'nvidia_only',
    updated_at:0,attempts:{},observations:[],verification_results:[],...extra});
const event = (id,type,payload={},created_at=id) => ({id,run_id:'run',type,payload,created_at});

test('ordered deltas deduplicate by cursor and attempt index',()=>{
    const s=A.createState(run());
    A.applyEvent(s,event(1,'model_started',{attempt_id:'a',model:'nvidia/fixture',streaming:true}));
    A.applyEvent(s,event(2,'model_token',{attempt_id:'a',delta_index:1,text:'world'}));
    A.applyEvent(s,event(3,'model_token',{attempt_id:'a',delta_index:0,text:'hello '}));
    A.applyEvent(s,event(3,'model_token',{attempt_id:'a',delta_index:0,text:'duplicate'}));
    A.applyEvent(s,event(4,'model_token',{attempt_id:'a',delta_index:1,text:'duplicate'}));
    assert.equal(s.attempts.get('a').answer,'hello world');
    assert.equal(s.cursor,4);
});

test('tool attempt does not become final text and interrupted attempts stay incomplete',()=>{
    const s=A.createState(run());
    A.applyEvent(s,event(1,'model_started',{attempt_id:'a'}));
    A.applyEvent(s,event(2,'model_token',{attempt_id:'a',delta_index:0,text:'not final'}));
    A.applyEvent(s,event(3,'model_completed',{attempt_id:'a',classification:'tool'}));
    assert.equal(A.answerText(s),'');
    A.applyEvent(s,event(4,'model_started',{attempt_id:'b'}));
    A.applyEvent(s,event(5,'model_interrupted',{attempt_id:'b'}));
    A.applyEvent(s,event(6,'model_token',{attempt_id:'b',delta_index:0,text:'late'}));
    assert.equal(s.attempts.get('b').answer,'');
    assert.equal(s.attempts.get('b').outcome,'interrupted');
});

test('reasoning requires metadata, display permission and run opt-in',()=>{
    const caps=[{provider:'nvidia',model_id:'fixture',provider_reasoning:'supported',reasoning_display_allowed:true,
        verification_status:'configured',evidence_source:'test'}];
    assert.equal(A.reasoningAllowed(run(),caps),false);
    assert.equal(A.reasoningAllowed(run({allow_provider_reasoning:true}),caps),true);
    assert.equal(A.reasoningAllowed(run({allow_provider_reasoning:true}),[]),false);
    assert.equal(A.effortAvailable(caps[0]),false);
});

test('tools have actual event duration and verification',()=>{
    const s=A.createState(run());
    A.applyEvent(s,event(1,'tool_started',{in_flight:{id:'tool-a',tool:'read_file',arguments:{path:'input.txt'}}},10));
    A.applyEvent(s,event(2,'tool_completed',{observations:[{action_id:'tool-a',tool:'read_file',output:{verified:true,content:'ok'}}]},12));
    assert.equal(s.tools.get('tool-a').duration,2);
    assert.equal(s.tools.get('tool-a').status,'verified');
});

test('historical replay cannot roll a completed snapshot backwards',()=>{
    const s=A.createState(run({state:'COMPLETED',updated_at:100,final_response:'committed'}));
    A.applyEvent(s,event(1,'run_status',{state:'PLANNING'},1));
    assert.equal(s.run.state,'COMPLETED');
    assert.equal(A.answerText(s),'committed');
});

test('diagnostics exclude reasoning, private history and credential patterns',()=>{
    const s=A.createState(run({provider_messages:[{content:'private'}]}));
    A.applyEvent(s,event(1,'model_reasoning_delta',{attempt_id:'a',delta_index:0,text:'sensitive reasoning'}));
    A.applyEvent(s,event(2,'tool_started',{in_flight:{id:'t',tool:'read_file',arguments:{password:'secret',path:'x'}}}));
    const diag=JSON.stringify(A.diagnostics(s));
    assert.ok(!diag.includes('sensitive reasoning'));
    assert.ok(!diag.includes('provider_messages'));
    assert.ok(!diag.includes('"secret"'));
    assert.ok(!A.safeText('Bearer credential').includes('credential'));
});

test('control support follows backend states, backoff and budget',()=>{
    assert.equal(A.controls(run()).pause,true);
    assert.equal(A.controls(run({state:'COMPLETED'})).interrupt,false);
    assert.equal(A.controls(run({state:'BLOCKED',in_flight:{id:'t'}})).resume,false);
    assert.equal(A.controls(run({state:'PAUSED'})).resume,true);
    assert.equal(A.controls(run({state:'PAUSED',model_calls:12,max_model_calls:12})).resume,false);
    assert.equal(A.controls(run({state:'WAITING_FOR_EXTERNAL_RESOURCE',retry_not_before:Date.now()/1000+600})).resume,false);
});

test('preferences are bounded and event retention is finite',()=>{
    assert.equal(A.displayMode('anything'),'standard');
    assert.equal(A.displayMode('off'),'off');
    const s=A.createState(run());
    for(let i=1;i<600;i++) A.applyEvent(s,event(i,'checkpoint_saved',{}));
    assert.ok(s.events.length<=200);
    assert.equal(s.cursor,599);
    assert.equal(s.checkpoints,599);
});

test('missing or malformed payloads cannot enable operations or throw',()=>{
    const s=A.createState({id:'run'});
    assert.equal(A.controls(s.run).interrupt,false);
    assert.equal(A.reasoningAllowed(s.run,[]),false);
    assert.doesNotThrow(()=>A.applyEvent(s,event(1,'checkpoint_saved','malformed')));
    assert.doesNotThrow(()=>A.applyEvent(s,event(2,'model_started',{})));
    assert.equal(s.attempts.size,0);
});

test('older snapshot cannot clear live output and active attempt changes isolate buffers',()=>{
    const s=A.createState(run({updated_at:10}));
    A.applyEvent(s,event(11,'model_started',{attempt_id:'a',model:'nvidia/fixture'}));
    A.applyEvent(s,event(12,'model_token',{attempt_id:'a',delta_index:0,text:'first'}));
    A.applySnapshot(s,run({updated_at:1,state:'QUEUED'}));
    assert.equal(A.answerText(s),'first');
    A.applyEvent(s,event(13,'model_interrupted',{attempt_id:'a'}));
    A.applyEvent(s,event(14,'model_started',{attempt_id:'b',model:'nvidia/second'}));
    A.applyEvent(s,event(15,'model_token',{attempt_id:'b',delta_index:0,text:'second'}));
    assert.equal(A.answerText(s),'second');
});

test('a delayed snapshot cannot reverse a newer pause event',()=>{
    const s=A.createState(run({updated_at:10}));
    A.applyEvent(s,event(20,'run_status',{state:'PAUSED'},20));
    A.applySnapshot(s,run({updated_at:15,state:'RUNNING'}));
    assert.equal(s.run.state,'PAUSED');
    assert.equal(A.controls(s.run).pause,false);
});

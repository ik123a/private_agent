const test=require('node:test');const assert=require('node:assert/strict');
const A=require('../frontend/artifact-state.js');
const id='11111111-1111-4111-8111-111111111111';
function event(n,changes={}){return {id:n,run_id:'run',type:'artifact_created',payload:{conversation_id:'chat_1',artifact_id:id,version:1,digest:'a'.repeat(64),...changes}};}
test('creation deduplicates by event id and does not start a preview',()=>{
    const s=A.createState('chat_1');A.applyEvent(s,event(1));A.applyEvent(s,event(1));
    assert.equal(s.items.size,1);assert.equal(s.events.length,1);assert.equal(s.previewRunning,false);
});
test('invalid identity, foreign scope and old heads ignored',()=>{
    const s=A.createState('chat_1');A.applyEvent(s,event(1,{conversation_id:'other'}));
    A.applyEvent(s,event(2,{artifact_id:'<script>'}));assert.equal(s.items.size,0);
    A.applyEvent(s,event(3,{version:2}));A.applyEvent(s,event(4,{version:1}));assert.equal(s.items.get(id).version,2);
});
test('pending is not committed and selection is inert',()=>{
    const s=A.createState('chat_1');A.applyEvent(s,{id:1,type:'artifact_pending',payload:{conversation_id:'chat_1',draft_id:id}});
    assert.equal(s.items.size,0);assert.equal(s.pending.size,1);
    A.selectVersion(s,id,1);assert.equal(s.selection,null);
    A.applyEvent(s,event(2));A.selectVersion(s,id,1);assert.deepEqual(s.selection,{artifact_id:id,version:1});assert.equal(s.previewRunning,false);
});
test('retention is finite and source is never projected',()=>{
    const s=A.createState('chat_1');for(let i=1;i<=250;i++)A.applyEvent(s,event(i,{artifact_id:`11111111-1111-4111-8111-${String(i).padStart(12,'0')}`,source:'NEVER_RETAIN_SOURCE'}));
    assert.equal(s.items.size,100);assert.equal(s.events.length,200);assert.ok(!JSON.stringify([...s.items.values()]).includes('NEVER_RETAIN'));
});

const test=require('node:test'),assert=require('node:assert/strict');
const {createBuffer,compare}=require('../frontend/artifact-editor.js');
const source={artifact_id:'a',version:2,entrypoint:'index.html',files:[{path:'index.html',media_type:'text/html',content:'original'}]};
test('draft keeps exact bytes and stable request identity across retry and conflicts',()=>{
    let n=0;const buffer=createBuffer(source,()=>String(++n));buffer.set('index.html','<script>draft</script>');
    const first=buffer.request();assert.equal(first.expected_version,2);assert.equal(first.files[0].content,'<script>draft</script>');
    assert.deepEqual(buffer.request(),first);assert.equal(buffer.dirty,true);
    buffer.set('index.html','new');assert.notEqual(buffer.request().request_id,first.request_id);
    assert.equal(source.files[0].content,'original');
});
test('oversized draft remains available but cannot become a save request',()=>{
    const buffer=createBuffer(source,()=> 'id');buffer.set('index.html','€'.repeat(6000));
    assert.throws(()=>buffer.request());assert.equal(buffer.get('index.html'),'€'.repeat(6000));
    assert.match(compare('<img onerror=x>','changed'),/^-<img onerror=x>/m);
});

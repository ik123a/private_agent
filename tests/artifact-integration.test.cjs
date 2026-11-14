const test=require('node:test'),assert=require('node:assert/strict');
const {buildTask}=require('../frontend/artifact-integration.js');
const id='11111111-1111-4111-8111-111111111111';
const input={enabled:true,conversation_id:'chat_a',goal:'Change the chart',model:'ollama/test',routing_policy:'local_only',disclosure:false};
test('ordinary prose has no artifact task; explicit task carries only selected metadata',()=>{
    assert.equal(buildTask({...input,enabled:false}),null);
    const request=buildTask({...input,selection:{artifact_id:id,version:2,conversation_id:'chat_a'}});
    assert.equal(request.allow_artifacts,true);assert.deepEqual(request.artifact_ids,[id]);
    assert.deepEqual(request.artifact_references,[{artifact_id:id,version:2}]);
    assert.match(request.goal,/version 2/);assert.equal(request.allow_workspace_content,false);
    assert.throws(()=>buildTask({...input,selection:{artifact_id:id,version:2,conversation_id:'chat_b'}}));
});
test('cloud artifact tasks require separate explicit source disclosure',()=>{
    assert.throws(()=>buildTask({...input,model:'nvidia/test',routing_policy:'selected_model'}));
    assert.equal(buildTask({...input,model:'nvidia/test',routing_policy:'selected_model',disclosure:true}).allow_artifact_source_disclosure,true);
});

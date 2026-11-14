/* Metadata-only task construction. Ordinary chat never opts into artifacts. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.PrivateAgentArtifactIntegration=api;})(globalThis,function(){
    'use strict';
    const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
    function buildTask({enabled,conversation_id,goal,model,routing_policy='local_only',disclosure=false,selection=null}){
        if(!enabled)return null;
        if(!/^[A-Za-z0-9_-]{1,128}$/.test(conversation_id)||typeof goal!=='string'||!goal.trim()||typeof model!=='string')throw Error('Choose a conversation, task and model first.');
        if(!model.startsWith('ollama/')&&!disclosure)throw Error('Allow artifact source disclosure explicitly before using the selected cloud model.');
        const refs=[];
        if(selection){
            if(selection.conversation_id!==conversation_id||!uuid.test(selection.artifact_id)||!Number.isInteger(selection.version)||selection.version<1||selection.version>50)throw Error('The selected artifact does not belong to this conversation.');
            refs.push({artifact_id:selection.artifact_id,version:selection.version});
            goal+='\n\nSelected artifact '+selection.artifact_id+', version '+selection.version+'. Use artifact_read for this immutable version before editing. Save changes through artifact_update with the actual expected head; keep source out of the chat answer.';
            if(selection.entrypoint!==undefined){if(typeof selection.entrypoint!=='string'||!/^[A-Za-z0-9][A-Za-z0-9_.-]{0,95}$/.test(selection.entrypoint)||selection.entrypoint.includes('..'))throw Error('Invalid artifact entrypoint.');goal+=' Entrypoint file: '+selection.entrypoint+'.';}
        }
        if(goal.length>20000)throw Error('Artifact task is too long.');
        return {goal,model,routing_policy,conversation_id,allow_artifacts:true,allow_artifact_source_disclosure:disclosure===true,
            artifact_ids:refs.map(r=>r.artifact_id),artifact_references:refs,allow_workspace_content:false};
    }
    return {buildTask};
});

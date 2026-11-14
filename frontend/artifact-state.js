/* Metadata-only F1 projection. Selecting or replaying never executes source. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.PrivateAgentArtifactState=api;})(globalThis,()=>{
    'use strict';
    const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
    function createState(conversation_id){return {conversation_id,cursor:0,items:new Map(),pending:new Set(),events:[],selection:null,previewRunning:false};}
    function bound(collection,limit){while(collection.size>limit)collection.delete(collection.keys().next().value);}
    function put(s,p){
        if(!uuid.test(p.artifact_id)||!Number.isInteger(p.version)||p.version<1||p.version>50)return;
        const old=s.items.get(p.artifact_id);if(old&&old.version>p.version)return;
        s.items.set(p.artifact_id,{artifact_id:p.artifact_id,version:p.version,
            digest:/^[a-f0-9]{64}$/.test(p.digest)?p.digest:''});bound(s.items,100);
    }
    function applySnapshot(s,run){
        if(run.conversation_id!==s.conversation_id)return;
        for(const p of (run.interactive_artifacts||[]).slice(-100))put(s,p);
    }
    function applyEvent(s,event){
        const p=event?.payload;
        if(!p||p.conversation_id!==s.conversation_id||!Number.isSafeInteger(event.id)||event.id<=s.cursor)return;
        if(!['artifact_pending','artifact_created','artifact_version_created','artifact_failed'].includes(event.type))return;
        s.cursor=event.id;
        if(event.type==='artifact_pending'&&uuid.test(p.draft_id)){s.pending.add(p.draft_id);bound(s.pending,100);}
        if(event.type==='artifact_created'||event.type==='artifact_version_created')put(s,p);
        s.events.push({id:event.id,type:event.type});if(s.events.length>200)s.events.splice(0,s.events.length-200);
    }
    function selectVersion(s,id,version){
        const item=s.items.get(id);if(!item||!Number.isInteger(version)||version<1||version>item.version)return;
        s.selection={artifact_id:id,version};s.previewRunning=false;
    }
    return {createState,applySnapshot,applyEvent,selectVersion};
});

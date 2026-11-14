/* In-memory drafts only. Conflicts/retries never replace the user's buffer. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.PrivateAgentArtifactEditor=api;})(globalThis,function(){
    'use strict';
    function createBuffer(source,newId=()=>crypto.randomUUID()){
        const files=source.files.map(({path,media_type,content})=>({path,media_type,content}));let requestId=null,dirty=false;
        return {
            get dirty(){return dirty;},
            get(path){return files.find(f=>f.path===path)?.content||'';},
            set(path,content){const file=files.find(f=>f.path===path);if(!file||typeof content!=='string')throw Error('Invalid draft file.');if(file.content!==content){file.content=content;requestId=null;dirty=true;}},
            request(){
                const sizes=files.map(f=>new TextEncoder().encode(f.content).length);
                if(sizes.some(n=>n>16384)||sizes.reduce((a,b)=>a+b,0)>32768)throw Error('Draft exceeds artifact source limits. Your text is retained.');
                requestId ||=newId();return {request_id:requestId,expected_version:source.version,entrypoint:source.entrypoint,
                    files:files.map(f=>({...f})),change_summary:''};
            }
        };
    }
    function compare(before,after){return '--- Saved source\n+++ Draft or selected source\n'+before.split('\n').map(s=>'-'+s).join('\n')+'\n'+after.split('\n').map(s=>'+'+s).join('\n');}
    return {createBuffer,compare};
});

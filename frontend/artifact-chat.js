/* Explicit artifact tasks and conversation-scoped metadata, outside saved HTML. */
(() => {
    'use strict';
    const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
    const mode=document.getElementById('artifactTaskMode'),disclosure=document.getElementById('artifactSourceConsent'),row=document.getElementById('artifactComposer'),
        tray=document.getElementById('conversationArtifacts'),cards=document.getElementById('artifactCards'),message=document.getElementById('artifactTaskStatus'),chosen=document.getElementById('artifactSelected');
    let available=false,selection=null,scope='',serial=0,busy=false,contextReady=false,selectionRevision=0;
    const record=()=>window.conversations?.find(c=>c.id===window.activeConversationId);
    async function api(path,body){
        const response=await fetch(path,{cache:'no-store',...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});
        if(!response.ok)throw Error(response.status===403?'Artifact permission or source disclosure was denied.':'Artifact task data is unavailable.');return response.json();
    }
    function status(text){message.textContent=text;}
    async function persist(){
        try{localStorage.setItem('conversations',JSON.stringify(window.conversations));}catch{}
        await window.syncConversationsToBackend(true);
    }
    function selectionLabel(){chosen.textContent=selection?'Using '+selection.title+' · v'+selection.version:'New artifact';document.getElementById('artifactNew').hidden=!selection;}
    async function refresh(){
        if(!available||!window.activeConversationId)return;const id=window.activeConversationId,current=++serial;
        const value=await api('/api/artifacts?conversation_id='+encodeURIComponent(id)+'&limit=100');
        if(current!==serial||id!==window.activeConversationId)return;cards.replaceChildren();
        for(const item of value.artifacts){
            if(item.conversation_id!==id)continue;
            const button=make('button',item.title+' · v'+item.current_version);button.type='button';button.className='artifact-card';button.title=item.type+' · '+item.title;button.setAttribute('aria-label',button.textContent);
            button.addEventListener('click',()=>{if(id===window.activeConversationId)window.PrivateAgentArtifactPanel.open(item.artifact_id,item.current_version).catch(error=>status(error.message));});cards.append(button);
        }
        tray.hidden=!cards.childElementCount;document.getElementById('artifactTrayTitle').textContent='Artifacts · '+cards.childElementCount;
    }
    async function conversation(){
        const id=window.activeConversationId;if(id===scope)return;scope=id;serial++;selection=null;const revision=++selectionRevision;contextReady=false;disclosure.checked=false;status('');cards.replaceChildren();tray.hidden=true;
        const current=record();mode.checked=current?.artifact_task_mode===true;selectionLabel();row.hidden=!available;
        if(!available)return;
        try{await refresh();
        const ref=current?.artifact_selection;
        if(ref&&typeof ref.artifact_id==='string'&&Number.isInteger(ref.version)){
            try{const meta=await api('/api/artifacts/'+encodeURIComponent(ref.artifact_id)),history=await api('/api/artifacts/'+encodeURIComponent(ref.artifact_id)+'/versions');
                const version=history.versions.find(v=>v.version===ref.version);
                if(id===scope&&revision===selectionRevision&&meta.conversation_id===id&&version){selection={artifact_id:meta.artifact_id,version:ref.version,title:meta.title,conversation_id:id,entrypoint:version.entrypoint};selectionLabel();}}
            catch{/* An unavailable reference is metadata only, never auto-executed. */}
        }
        if(current?.artifact_run_id&&id===scope)window.restoreArtifactTask?.(current.artifact_run_id).catch(()=>{});
        }finally{if(id===scope)contextReady=true;}
    }
    async function submit(goal){
        if(busy)return;if(!contextReady){status('Conversation artifacts are still loading. Your text is retained.');return;}if(window.attachedFiles?.length||window.attachedImages?.length){status('Artifact tasks currently accept text. Remove attachments before starting.');return;}
        const current=record(),id=window.activeConversationId;if(!current){status('Choose a conversation first.');return;}
        const task={enabled:true,conversation_id:id,goal,model:window.selectedModelId||'ollama/llama3.2',disclosure:disclosure.checked,selection:selection?{...selection}:null};
        busy=true;mode.disabled=true;status('Starting artifact task...');
        try{
            const settings=await api('/api/settings');
            const request=window.PrivateAgentArtifactIntegration.buildTask({...task,routing_policy:settings.settingRoutingPolicy||'local_only'});
            if(current.title==='New Chat')current.title=goal.slice(0,28);current.timestamp=Date.now();current.artifact_task_mode=true;
            await persist();const run=await api('/api/runs',request);current.artifact_run_id=run.id;await persist();
            if(id===window.activeConversationId){
                const input=document.getElementById('userInput');if(input.value.trim()===goal){input.value='';input.style.height='auto';}
                window.renderChatHistoryList?.();const mounted=await window.openTaskInChat(run.id);if(mounted&&id===window.activeConversationId)status('Artifact task started. Review proposed source before saving.');
            }
        }catch(error){if(id===window.activeConversationId)status(error.message);}finally{busy=false;mode.disabled=false;}
    }
    mode.addEventListener('change',()=>{const current=record();if(!current)return;current.artifact_task_mode=mode.checked;persist().catch(error=>status(error.message));});
    document.getElementById('artifactNew').addEventListener('click',()=>{selectionRevision++;selection=null;const current=record();if(current)current.artifact_selection=null;selectionLabel();persist().catch(error=>status(error.message));});
    document.getElementById('artifactRefresh').addEventListener('click',()=>refresh().catch(error=>status(error.message)));
    addEventListener('private-agent-conversation-change',()=>{conversation().catch(error=>status(error.message));});
    addEventListener('private-agent-artifact-selection',event=>{
        const value=event.detail;if(!available||value?.conversation_id!==window.activeConversationId)return;
        selectionRevision++;
        selection={artifact_id:value.artifact_id,version:value.version,title:value.title,conversation_id:value.conversation_id,entrypoint:value.entrypoint};selectionLabel();
        const current=record();if(current){current.artifact_selection={artifact_id:value.artifact_id,version:value.version};persist().catch(error=>status(error.message));}
    });
    addEventListener('private-agent-run-projection',()=>refresh().catch(()=>{}));
    addEventListener('private-agent-run-change',()=>refresh().catch(()=>{}));
    addEventListener('focus',()=>{refresh().catch(()=>{});window.PrivateAgentArtifactPanel?.refreshMetadata().catch(()=>{});});
    window.PrivateAgentArtifactChat={enabled:()=>available&&mode.checked,submit,refresh};
    Promise.resolve(window.privateAgentReady).then(async()=>{
        available=(await api('/api/artifacts/capabilities')).enabled===true;row.hidden=!available;scope='';await conversation();
    }).catch(()=>{row.hidden=true;});
})();

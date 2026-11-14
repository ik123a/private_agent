/* Durable run controls are intentionally separate from the legacy chat module. */
(() => {
    let selected = null;
    let refreshTimer = null;
    let detailPanel = null;
    let rendered = null;
    let chatPanel = null;
    let fromChat = false;
    let refreshing = false;
    let chatRequest = 0;
    let chatConversation = window.activeConversationId || '';
    const el = (tag, text, className) => {
        const node = document.createElement(tag);
        if (text !== undefined) node.textContent = text;
        if (className) node.className = className;
        return node;
    };
    const api = async (path, body) => {
        const response = await fetch('/api/runs' + path, body === undefined ? {} : {
            method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
        const data = await response.json();
        if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed.');
        return data;
    };
    const button = (label, fn, title = label) => {
        const node = el('button', label);
        node.type = 'button'; node.title = title;
        node.addEventListener('click', () => Promise.resolve(fn()).catch(showError));
        return node;
    };
    function showError(error) { document.getElementById('runError').textContent = error.message; }
    async function refresh() {
        if (refreshing) return;
        refreshing = true;
        try {
        const host = document.getElementById('runList');
        const {runs} = await api('');
        if (!selected && runs.length) selected = runs[0].id;
        host.replaceChildren();
        if (!runs.length) host.append(el('p', 'No runs yet.', 'run-muted'));
        runs.forEach(run => {
            const row = button(run.goal, async () => {selected = run.id; await refresh();});
            row.className = 'run-row' + (run.id === selected ? ' selected' : '');
            row.append(el('small', run.state.replaceAll('_', ' ')));
            host.append(row);
        });
        const detail = document.getElementById('runDetail');
        if (!selected) return;
        const requested = selected;
        const run = await api('/' + requested);
        if (selected !== requested || document.getElementById('agentWorkspace').hidden) return;
        if (rendered !== selected) {
            detailPanel?.dispose(); detail.replaceChildren(); rendered = selected;
            const top = el('div', undefined, 'run-detail-top');
            top.append(el('h2', run.goal), button('Open in chat', () => window.openTaskInChat(run.id)));
            const state = el('span', run.state, 'run-state'); state.id = 'selectedRunState';
            const panel = el('div'); detail.append(top, state, panel);
            detailPanel = window.PrivateAgentActivity.mount(panel, run.id);
        }
        document.getElementById('selectedRunState').textContent = detailPanel?.feed.state.run.state || run.state;
        } finally { refreshing = false; }
    }
    window.openAgentWorkspace = async () => {
        fromChat = false;
        document.body.classList.add('run-workspace-open');
        document.getElementById('agentWorkspace').hidden = false;
        const settingsResponse = await fetch('/api/settings');
        const settings = await settingsResponse.json();
        document.getElementById('runPolicy').value = settings.settingRoutingPolicy || 'local_only';
        await refresh().catch(showError);
        await updateReasoningConsent();
        clearInterval(refreshTimer);
        refreshTimer = setInterval(() => refresh().catch(showError), 2000);
    };
    window.closeAgentWorkspace = () => {
        fromChat = false;
        document.body.classList.remove('run-workspace-open');
        document.getElementById('agentWorkspace').hidden = true;
        clearInterval(refreshTimer);
        detailPanel?.dispose(); detailPanel = null; rendered = null;
    };
    window.openScheduledRun = async id => {
        await window.openAgentWorkspace();
        selected = id;
        rendered = null;
        await refresh();
    };
    async function updateReasoningConsent() {
        const model = document.getElementById('runModel').value.trim();
        const checkbox = document.getElementById('runReasoningConsent');
        checkbox.disabled = true; checkbox.checked = false;
        try {
            const {models} = await api('/capabilities');
            if (model !== document.getElementById('runModel').value.trim()) return;
            checkbox.disabled = !window.PrivateAgentActivity.reasoningAllowed({model,allow_provider_reasoning:true}, models);
        } catch { checkbox.disabled = true; }
    }
    document.getElementById('runModel').addEventListener('change', updateReasoningConsent);
    window.openRunFromChat = async () => {
        await window.openAgentWorkspace(); fromChat = true;
        document.getElementById('runGoal').value = document.getElementById('userInput').value;
        document.getElementById('runModel').value = window.selectedModelId || 'ollama/llama3.2';
        await updateReasoningConsent(); document.getElementById('runGoal').focus();
    };
    window.openTaskInChat = async id => {
        const request=++chatRequest;
        const run = await api('/' + id);
        if(request!==chatRequest)return false;
        if(run.conversation_id&&run.conversation_id!==window.activeConversationId){
            if(!window.conversations?.some(c=>c.id===run.conversation_id))throw Error('Task conversation is unavailable.');
            window.selectConversation(run.conversation_id);
        }
        mountChatRun(run);
        window.closeAgentWorkspace(); window.switchTab?.('chat');
        return true;
    };
    function mountChatRun(run){
        chatRequest++;
        const id=run.id;
        if (chatPanel?.feed.id !== id) {
            chatPanel?.dispose();
            const host = document.getElementById('chatActivityHost');
            const title = el('div', run.goal, 'activity-chat-title'); const body = el('div');
            host.replaceChildren(title, body); chatPanel = window.PrivateAgentActivity.mount(body, id);
        }
        window.PrivateAgentActivity.savePreference('privateAgent.activity.chatRun', id);
    }
    window.restoreArtifactTask=async id=>{
        const request=chatRequest,scope=window.activeConversationId;
        const selected=()=>window.conversations?.find(c=>c.id===scope)?.artifact_run_id;
        if(selected()!==id)return;
        const run=await api('/'+encodeURIComponent(id));
        if(request===chatRequest&&scope===window.activeConversationId&&selected()===id&&run.conversation_id===scope)mountChatRun(run);
    };
    function restoreSavedChat(){
        const id=window.PrivateAgentActivity.readPreference('privateAgent.activity.chatRun',''),request=chatRequest,scope=window.activeConversationId;
        if(!scope||!/^[a-zA-Z0-9_-]{1,128}$/.test(id))return;
        api('/'+id).then(run=>{if(request===chatRequest&&scope===window.activeConversationId&&!chatPanel&&(!run.conversation_id||run.conversation_id===scope))mountChatRun(run);}).catch(()=>{});
    }
    addEventListener('private-agent-conversation-change',()=>{if(chatConversation===window.activeConversationId)return;chatConversation=window.activeConversationId;chatRequest++;chatPanel?.dispose();chatPanel=null;document.getElementById('chatActivityHost').replaceChildren();window.PrivateAgentArtifactPanel?.close();
        if(!window.conversations?.find(c=>c.id===window.activeConversationId)?.artifact_run_id)restoreSavedChat();});
    window.addEventListener('private-agent-run-change', () => {
        if (!document.getElementById('agentWorkspace').hidden) refresh().catch(showError);
    });
    window.addEventListener('private-agent-run-projection', event => {
        if(event.detail.id===rendered) {
            const state=document.getElementById('selectedRunState');
            if(state)state.textContent=event.detail.state||'';
        }
    });
    document.getElementById('runPolicy').addEventListener('change', async event => {
        document.getElementById('runCloudIndicator').textContent = event.target.value === 'local_only' ? 'Cloud inference disabled' : 'Task content will be sent to the selected provider';
        try {
            const response = await fetch('/api/settings', {method:'POST', headers:{'Content-Type':'application/json'},
                body:JSON.stringify({settingRoutingPolicy:event.target.value})});
            if (!response.ok) throw new Error('Privacy setting could not be saved.');
        } catch (error) {showError(error);}
    });
    document.getElementById('runForm').addEventListener('submit', async event => {
        event.preventDefault();
        document.getElementById('runError').textContent = '';
        const submit = event.submitter; submit.disabled = true;
        try {
            const run = await api('', {goal: document.getElementById('runGoal').value,
                model: document.getElementById('runModel').value,
                routing_policy: document.getElementById('runPolicy').value,
                fallback_models:document.getElementById('runFallbacks').value.split(',').map(s=>s.trim()).filter(Boolean),
                allow_workspace_content:document.getElementById('runWorkspaceConsent').checked,
                allow_provider_reasoning:document.getElementById('runReasoningConsent').checked && !document.getElementById('runReasoningConsent').disabled,
                max_model_calls: Number(document.getElementById('runBudget').value)});
            selected = run.id; await refresh();
            if (fromChat) {
                fromChat = false;
                const input = document.getElementById('userInput');
                if (input.value === run.goal) input.value = '';
                await window.openTaskInChat(run.id);
            }
        } catch (error) {showError(error);} finally {submit.disabled = false;}
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') window.closeAgentWorkspace();
    });
    restoreSavedChat();
})();

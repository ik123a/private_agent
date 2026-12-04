/* Durable run controls are intentionally separate from the legacy chat module. */
(() => {
    let selected = null;
    let refreshTimer = null;
    let detailPanel = null;
    let rendered = null;
    let chatPanel = null;
    let fromChat = false;
    let version = 0;
    let pendingLoads = 0;
    let view = 'all';
    let cursors = [null];
    let next = null;
    let previousRows = '';
    let searchTimer;
    let opener;
    const byId = id => document.getElementById(id);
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
    function showError(error) { byId('runError').textContent = error.message; }
    function drawLibrary(runs) {
        const host = byId('runList');
        const signature = JSON.stringify([runs, selected]);
        if (signature === previousRows) return;
        const focused = document.activeElement?.dataset.runId;
        previousRows = signature;
        host.replaceChildren();
        runs.forEach(run => {
            const row = button(run.goal, async () => {
                selected = run.id;
                await refresh();
                byId('detailHeading')?.focus();
            });
            row.className = 'run-row' + (run.id === selected ? ' selected' : '');
            row.dataset.runId = run.id;
            row.setAttribute('aria-current', String(run.id === selected));
            const date = new Date(run.created_at * 1000);
            const meta = run.expires_at
                ? 'Review by ' + new Date(run.expires_at * 1000).toLocaleTimeString([], {hour:'numeric', minute:'2-digit'})
                : run.state.toLowerCase().replaceAll('_', ' ') + ' · ' + date.toLocaleDateString();
            row.append(el('small', meta));
            host.append(row);
            if (focused === run.id) row.focus({preventScroll: true});
        });
    }
    async function refresh() {
        const request = ++version;
        pendingLoads++;
        try {
            await refreshLibrary(request);
        } catch (error) {
            if (request === version) {
                byId('libraryStatus').textContent = 'Could not load runs. Retrying…';
                throw error;
            }
        } finally { pendingLoads--; }
    }
    async function refreshLibrary(request) {
        const params = new URLSearchParams({q: byId('runSearch').value.trim(), view});
        if (cursors.at(-1)) params.set('before', cursors.at(-1));
        const {runs, next: cursor} = await api('/library?' + params);
        if (request !== version || byId('agentWorkspace').hidden) return;
        next = cursor;
        byId('libraryNext').hidden = !next;
        byId('libraryPrevious').hidden = cursors.length === 1;
        byId('libraryStatus').textContent = runs.length ? '' : params.get('q') ? 'No matching runs.' :
            view === 'review' ? 'No current approvals to review.' : 'No runs yet. Start one below.';
        if (!selected && runs.length) selected = runs[0].id;
        drawLibrary(runs);
        if (!selected || rendered === selected) return;
        const run = await api('/' + encodeURIComponent(selected));
        if (request !== version || byId('agentWorkspace').hidden) return;
        const detail = byId('runDetail');
        detailPanel?.dispose(); detail.replaceChildren(); rendered = selected;
        const top = el('div', undefined, 'run-detail-top');
        const heading = el('h2', run.goal);
        heading.id = 'detailHeading'; heading.tabIndex = -1;
        top.append(heading, button('Open in chat', () => window.openTaskInChat(run.id)));
        const state = el('span', run.state.toLowerCase().replaceAll('_', ' '), 'run-state'); state.id = 'selectedRunState';
        const panel = el('div'); detail.append(top, state, panel);
        detailPanel = window.PrivateAgentActivity.mount(panel, run.id);
    }
    function loadPage() {
        version++;
        selected = rendered = null;
        detailPanel?.dispose(); detailPanel = null;
        byId('runDetail').replaceChildren(el('p', 'Select a run to see its activity.', 'run-muted'));
        byId('libraryStatus').textContent = 'Loading runs…';
        byId('libraryPrevious').hidden = byId('libraryNext').hidden = true;
        drawLibrary([]);
        refresh().catch(showError);
    }
    function setView(value) {
        if (view === value) {
            refresh().catch(showError);
            return;
        }
        view = value;
        byId('allRuns').setAttribute('aria-pressed', String(view === 'all'));
        byId('reviewRuns').setAttribute('aria-pressed', String(view === 'review'));
        cursors = [null];
        loadPage();
    }
    byId('allRuns').onclick = () => setView('all');
    byId('reviewRuns').onclick = () => setView('review');
    byId('libraryNext').onclick = () => { if (next) { cursors.push(next); loadPage(); } };
    byId('libraryPrevious').onclick = () => { if (cursors.length > 1) { cursors.pop(); loadPage(); } };
    byId('runSearch').oninput = () => {
        version++;
        cursors = [null];
        clearTimeout(searchTimer);
        searchTimer = setTimeout(loadPage, 150);
    };
    window.openAgentWorkspace = async () => {
        fromChat = false;
        if (byId('agentWorkspace').hidden) opener = document.activeElement;
        document.body.classList.add('run-workspace-open');
        document.getElementById('agentWorkspace').hidden = false;
        byId('libraryStatus').textContent = 'Loading runs…';
        byId('runSearch').focus();
        try {
            const response = await fetch('/api/settings');
            if (!response.ok) throw new Error('Routing settings could not be loaded.');
            const settings = await response.json();
            byId('runPolicy').value = settings.settingRoutingPolicy || 'local_only';
            updatePolicyIndicator();
        } catch (error) { showError(error); }
        if (byId('agentWorkspace').hidden) return;
        await refresh().catch(showError);
        await updateReasoningConsent();
        if (byId('agentWorkspace').hidden) return;
        clearInterval(refreshTimer);
        refreshTimer = setInterval(() => { if (!pendingLoads) refresh().catch(showError); }, 2000);
    };
    window.closeAgentWorkspace = () => {
        if (byId('agentWorkspace').hidden) return;
        fromChat = false;
        document.body.classList.remove('run-workspace-open');
        document.getElementById('agentWorkspace').hidden = true;
        clearInterval(refreshTimer); clearTimeout(searchTimer); version++;
        opener?.focus();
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
            if(state)state.textContent=(event.detail.state||'').toLowerCase().replaceAll('_', ' ');
        }
    });
    function updatePolicyIndicator() {
        const local = byId('runPolicy').value === 'local_only';
        const indicator = byId('runCloudIndicator');
        indicator.textContent = local ? 'Cloud inference disabled' : 'Cloud inference permitted by this policy';
        indicator.classList.toggle('run-warning', !local);
    }
    document.getElementById('runPolicy').addEventListener('change', async event => {
        updatePolicyIndicator();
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

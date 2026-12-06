/* Durable run controls are intentionally separate from the legacy chat module. */
(() => {
    let selected = null;
    let refreshTimer = null;
    let detailPanel = null;
    let rendered = null;
    let planAction = null;
    let draftSource = null;
    const nvidiaModel = 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b';
    let savedRouting = 'local_only';
    let routingEdited = false;
    let chatPanel = null;
    let fromChat = false;
    let refreshing = false;
    let refreshAgain = false;
    let runHistory = [];
    const selectedFiles = new Set();
    let returnFocus = null;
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
    function revealTaskOnMobile() {
        if (matchMedia('(max-width: 800px)').matches) {
            document.getElementById('runDetail').scrollIntoView({block: 'start'});
        }
    }
    const historyFilter = document.getElementById('runHistoryFilter');
    const historyStates = {
        approval: new Set(['WAITING_FOR_APPROVAL']),
        active: new Set([...window.PrivateAgentActivityState.activeStates,'WAITING_FOR_EXTERNAL_RESOURCE']),
        blocked: new Set(['BLOCKED']),
    };
    const emptyHistory = {
        all: 'No tasks yet.',
        approval: 'No tasks awaiting approval.',
        active: 'No tasks in progress.',
        blocked: 'No blocked tasks.',
    };
    function renderRunList() {
        const filter = historyFilter.value;
        const states = historyStates[filter];
        const runs = states ? runHistory.filter(run => states.has(run.state)) : runHistory;
        const host = document.getElementById('runList');
        const existing = new Map(Array.from(host.children, row => [row.dataset.runId, row]));
        if (!runs.length) {
            const message = emptyHistory[filter];
            if (host.querySelector('.run-muted')?.textContent !== message) {
                host.replaceChildren(el('p', message, 'run-muted'));
            }
            return;
        }
        runs.forEach((run, index) => {
            let row = existing.get(run.id);
            if (!row) {
                row = button('', async () => { selected = run.id; await refresh(); revealTaskOnMobile(); }, '');
                row.dataset.runId = run.id;
                row.append(el('span'), el('small'));
            }
            existing.delete(run.id);
            if (row.firstChild.textContent !== run.goal) row.firstChild.textContent = run.goal;
            const status = (run.mode === 'plan' ? 'Plan · ' : '') + run.state.toLowerCase().replaceAll('_', ' ');
            if (row.lastChild.textContent !== status) row.lastChild.textContent = status;
            row.className = 'run-row' + (run.id === selected ? ' selected' : '');
            if (run.id === selected) row.setAttribute('aria-current', 'true');
            else row.removeAttribute('aria-current');
            if (host.children[index] !== row) host.insertBefore(row, host.children[index] ?? null);
        });
        for (const row of existing.values()) row.remove();
    }
    async function refresh() {
        if (refreshing) { refreshAgain = true; return; }
        refreshing = true;
        try {
            const {runs} = await api('?summary=true');
            if (document.getElementById('agentWorkspace').hidden) return;
            runHistory = runs;
            if (!selected && runs.length) selected = runs[0].id;
            renderRunList();
            const detail = document.getElementById('runDetail');
            if (!selected) {
                if (!detail.firstChild) {
                    const empty = el('div', undefined, 'run-empty');
                    empty.append(el('h2', 'Ready for a task'),
                        el('p', 'Start a run or ask for a plan. Activity and approvals appear here.'));
                    detail.append(empty);
                }
                return;
            }
            const requested = selected;
            const listed = runs.find(item => item.id === requested);
            if (rendered === selected && !planAction) return;
            const run = listed || await api('/' + requested);
            if (selected !== requested || document.getElementById('agentWorkspace').hidden) return;
            if (rendered !== selected) {
                detailPanel?.dispose(); detail.replaceChildren(); rendered = selected;
                const top = el('div', undefined, 'run-detail-top');
                const actions = el('div', undefined, 'run-detail-actions');
                const draftFrom = async includePlan => {
                    const source = await api('/' + encodeURIComponent(run.id));
                    if (rendered === source.id && selected === source.id) prepareDraft(source, includePlan);
                };
                planAction = run.mode === 'plan' ? button('Use plan', () => draftFrom(true)) : null;
                if (planAction) actions.append(planAction);
                actions.append(button('Branch task', () => draftFrom(false)));
                actions.append(button('Open in chat', () => window.openTaskInChat(run.id)));
                top.append(el('h2', run.goal), actions);
                detail.append(top);
                if (run.source_run_id) {
                    const source = button('View source task', async () => {
                        selected = run.source_run_id;
                        await refresh();
                        revealTaskOnMobile();
                    });
                    source.className = 'run-source-link';
                    detail.append(source);
                }
                const panel = el('div'); detail.append(panel);
                detailPanel = window.PrivateAgentActivity.mount(panel, run.id);
            }
            if (planAction) planAction.hidden = !(run.has_plan ??
                (run.state === 'COMPLETED' && Boolean(run.final_response)));
        } finally {
            refreshing = false;
            if (refreshAgain) {
                refreshAgain = false;
                if (!document.getElementById('agentWorkspace').hidden) refresh().catch(showError);
            }
        }
    }
    historyFilter.addEventListener('change', renderRunList);
    window.openAgentWorkspace = async id => {
        fromChat = false;
        if (typeof id === 'string') selected = id;
        if (document.getElementById('agentWorkspace').hidden) returnFocus = document.activeElement;
        document.body.classList.add('run-workspace-open');
        document.getElementById('agentWorkspace').hidden = false;
        document.getElementById('runGoal').focus();
        const settingsResponse = await fetch('/api/settings');
        if (settingsResponse.ok) {
            const settings = await settingsResponse.json();
            const configured = settings.settingRoutingPolicy;
            savedRouting = Array.from(routing.options).some(option => option.value === configured)
                ? configured : 'local_only';
        }
        if (!routingEdited) {
            routing.value = savedRouting;
            const model = document.getElementById('runModel');
            if (savedRouting === 'nvidia_only' && model.value === model.defaultValue) {
                model.value = nvidiaModel;
            }
        }
        updateRouting();
        await refresh().catch(showError);
        await updateReasoningConsent();
        clearInterval(refreshTimer);
        if (!document.getElementById('agentWorkspace').hidden) {
            refreshTimer = setInterval(() => refresh().catch(showError), 2000);
        }
    };
    window.closeAgentWorkspace = () => {
        if (document.getElementById('agentWorkspace').hidden) return;
        fromChat = false;
        document.body.classList.remove('run-workspace-open');
        document.getElementById('agentWorkspace').hidden = true;
        clearInterval(refreshTimer);
        detailPanel?.dispose(); detailPanel = null; rendered = null; planAction = null;
        returnFocus?.focus(); returnFocus = null;
    };
    window.openWorkspaceTask = id => window.openAgentWorkspace(id);
    window.openScheduledRun = window.openWorkspaceTask;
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
    window.openRunFromChat = async (mode = 'execute') => {
        await window.openAgentWorkspace(); fromChat = true;
        setDraftSource(null);
        clearSelectedFiles();
        resetRoutingDraft();
        runForm.elements.runMode.value = mode === 'plan' ? 'plan' : 'execute';
        updateRunMode();
        document.getElementById('runGoal').value = document.getElementById('userInput').value;
        const selectedModel = window.selectedModelId;
        document.getElementById('runModel').value = savedRouting === 'nvidia_only' && !selectedModel?.startsWith('nvidia/')
            ? nvidiaModel : selectedModel || 'ollama/llama3.2';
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
    const runForm = document.getElementById('runForm');
    const filePicker = document.getElementById('runFilePicker');
    const filePath = document.getElementById('runFilePath');
    const fileStatus = document.getElementById('runFileStatus');
    const fileEntries = document.getElementById('runFileEntries');
    const fileParent = document.getElementById('runFileParent');
    let currentFolder = null;
    let folderRequest = 0;
    function renderSelectedFiles() {
        const list = document.getElementById('runSelectedFiles');
        list.replaceChildren();
        list.hidden = !selectedFiles.size;
        document.getElementById('runFileCount').textContent = selectedFiles.size ? `(${selectedFiles.size})` : '';
        for (const path of selectedFiles) {
            const entry = el('li');
            const remove = button('Remove', () => {
                selectedFiles.delete(path);
                renderSelectedFiles();
                filePath.focus();
            });
            remove.setAttribute('aria-label', 'Remove ' + path);
            entry.append(el('span', path), remove);
            list.append(entry);
        }
        for (const item of fileEntries.querySelectorAll('[data-file]')) {
            item.disabled = selectedFiles.has(item.dataset.file);
        }
    }
    function clearSelectedFiles() {
        selectedFiles.clear();
        filePath.value = '';
        fileStatus.textContent = '';
        renderSelectedFiles();
    }
    function addSelectedFile(value) {
        const path = value.trim().replaceAll('\\', '/').replace(/^\.\//, '');
        if (!path) {
            fileStatus.textContent = 'Enter a workspace-relative file path.';
            return false;
        }
        if (selectedFiles.has(path)) {
            fileStatus.textContent = 'File already selected.';
            return false;
        }
        if (selectedFiles.size >= 4) {
            fileStatus.textContent = 'Choose up to four files.';
            return false;
        }
        selectedFiles.add(path);
        fileStatus.textContent = 'File added.';
        renderSelectedFiles();
        return true;
    }
    async function browseFolder(path, moveFocus = false) {
        const request = ++folderRequest;
        fileStatus.textContent = 'Loading workspace files…';
        try {
            const folder = await api('/workspace-files?path=' + encodeURIComponent(path));
            if (request !== folderRequest) return;
            currentFolder = folder;
            document.getElementById('runFileFolder').textContent = folder.path === '.' ? 'Workspace' : folder.path;
            fileParent.hidden = folder.parent === null;
            const rows = folder.entries.map(entry => {
                const relative = (folder.path === '.' ? '' : folder.path + '/') + entry.name;
                const item = button(entry.name, entry.directory
                    ? () => browseFolder(relative, true) : () => { if (addSelectedFile(relative)) filePath.focus(); });
                item.setAttribute('aria-label', (entry.directory ? 'Open folder ' : 'Add file ') + entry.name);
                if (!entry.directory) item.dataset.file = relative;
                if (entry.directory) item.className = 'run-folder-entry';
                return item;
            });
            fileEntries.replaceChildren(...rows);
            renderSelectedFiles();
            if (moveFocus) (rows.find(row => !row.disabled) || (fileParent.hidden ? filePath : fileParent)).focus();
            fileStatus.textContent = rows.length ? '' : 'This folder is empty.';
        } catch (error) {
            if (request === folderRequest) fileStatus.textContent = error.message;
        }
    }
    filePicker.addEventListener('toggle', () => {
        if (filePicker.open && !currentFolder) browseFolder('.');
    });
    fileParent.addEventListener('click', () => browseFolder(currentFolder.parent, true));
    function addTypedFile() {
        if (addSelectedFile(filePath.value)) filePath.value = '';
        filePath.focus();
    }
    document.getElementById('addRunFile').addEventListener('click', addTypedFile);
    filePath.addEventListener('keydown', event => {
        if (event.key === 'Enter' && !event.isComposing) {
            event.preventDefault();
            addTypedFile();
        }
    });
    const routing = document.getElementById('runPolicy');
    const routingSave = document.getElementById('saveRunRoutingDefault');
    const routingFeedback = document.getElementById('runRoutingFeedback');
    const workspaceConsent = document.getElementById('runWorkspaceConsent');
    let savingRouting = false;
    const runMode = () => runForm.elements.runMode.value;
    function updateRunMode() {
        const isPlan = runMode() === 'plan';
        document.getElementById('runModeHint').textContent = isPlan
            ? 'Inspects workspace files and returns a plan.'
            : 'Runs the task and asks before making changes.';
        runForm.querySelector('.run-submit').textContent = isPlan ? 'Draft plan' : 'Start run';
    }
    runForm.querySelector('.run-mode').addEventListener('change', updateRunMode);
    function setDraftSource(source) {
        draftSource = source;
        document.getElementById('runBranchDraft').hidden = !source;
        document.getElementById('runBranchSource').textContent = source ? 'Based on ' + source.goal : '';
    }
    document.getElementById('clearRunBranch').addEventListener('click', () => {
        setDraftSource(null);
        document.getElementById('runGoal').focus();
    });
    function prepareDraft(source, includePlan) {
        if (includePlan && (source.state !== 'COMPLETED' || !source.final_response)) return;
        const goal = document.getElementById('runGoal');
        const draft = includePlan ? source.goal + '\n\nProposed plan for this task:\n' + source.final_response : source.goal;
        if (draft.length > goal.maxLength) throw new Error('This plan is too long to reuse in a single task.');
        setDraftSource(source);
        clearSelectedFiles();
        fromChat = false;
        runForm.elements.runMode.value = includePlan ? 'execute' : source.mode || 'execute';
        document.getElementById('runModel').value = source.model;
        routing.value = source.model.startsWith('ollama/') ? 'local_only' : source.routing_policy;
        routingEdited = routing.value !== savedRouting;
        document.getElementById('runFallbacks').value = '';
        workspaceConsent.checked = false;
        goal.value = draft;
        updateRunMode();
        updateRouting();
        updateReasoningConsent();
        goal.focus();
    }
    function updateRouting() {
        const local = routing.value === 'local_only';
        document.getElementById('runCloudIndicator').hidden = local;
        workspaceConsent.disabled = local;
        if (local) workspaceConsent.checked = false;
        routingSave.disabled = savingRouting || routing.value === savedRouting;
    }
    function resetRoutingDraft() {
        routingEdited = false;
        routing.value = savedRouting;
        workspaceConsent.checked = false;
        routingFeedback.textContent = '';
        updateRouting();
    }
    routing.addEventListener('change', () => {
        routingEdited = routing.value !== savedRouting;
        workspaceConsent.checked = false;
        routingFeedback.textContent = '';
        updateRouting();
    });
    routingSave.addEventListener('click', async () => {
        const chosen = routing.value;
        savingRouting = true;
        updateRouting();
        try {
            const response = await fetch('/api/settings', {method:'POST', headers:{'Content-Type':'application/json'},
                body:JSON.stringify({settingRoutingPolicy:chosen})});
            if (!response.ok) throw new Error('Privacy setting could not be saved.');
            savedRouting = chosen;
            routingEdited = routing.value !== savedRouting;
            routingFeedback.textContent = 'Default saved.';
        } catch (error) {
            routingFeedback.textContent = error.message;
        } finally {
            savingRouting = false;
            updateRouting();
        }
    });
    runForm.addEventListener('submit', async event => {
        event.preventDefault();
        document.getElementById('runError').textContent = '';
        const submit = runForm.querySelector('.run-submit'); submit.disabled = true;
        try {
            const run = await api('', {goal: document.getElementById('runGoal').value,
                mode: runMode(),
                workspace_files: [...selectedFiles],
                ...(draftSource && {source_run_id: draftSource.id}),
                model: document.getElementById('runModel').value,
                routing_policy: routing.value,
                fallback_models:document.getElementById('runFallbacks').value.split(',').map(s=>s.trim()).filter(Boolean),
                allow_workspace_content:workspaceConsent.checked && !workspaceConsent.disabled,
                allow_provider_reasoning:document.getElementById('runReasoningConsent').checked && !document.getElementById('runReasoningConsent').disabled,
                max_model_calls: Number(document.getElementById('runBudget').value)});
            setDraftSource(null);
            clearSelectedFiles();
            resetRoutingDraft();
            selected = run.id; await refresh();
            if (fromChat) {
                fromChat = false;
                const input = document.getElementById('userInput');
                if (input.value === run.goal) input.value = '';
                await window.openTaskInChat(run.id);
            } else revealTaskOnMobile();
        } catch (error) {showError(error);} finally {submit.disabled = false;}
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !document.querySelector('dialog[open]')) window.closeAgentWorkspace();
    });
    restoreSavedChat();
})();

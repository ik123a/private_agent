/* Hermes Desktop-inspired frontend controller for Private Agent */
(() => {
    'use strict';

    const FALLBACK_COMMANDS = [
        { name: 'help', aliases: ['commands'], category: 'Info', args_hint: '[filter]', description: 'List available Hermes slash commands and skills' },
        { name: 'status', aliases: [], category: 'Info', args_hint: '', description: 'Show active model, personality, memory, routing, and workspace status' },
        { name: 'context', aliases: ['ctx'], category: 'Context', args_hint: '', description: 'Show context window usage gauge' },
        { name: 'compress', aliases: ['compact'], category: 'Context', args_hint: '[--preview]', description: 'Compact older turns into a summary' },
        { name: 'personality', aliases: [], category: 'Configuration', args_hint: '[name]', description: 'Switch active Hermes personality' },
        { name: 'memory', aliases: [], category: 'Tools & Skills', args_hint: '[list|add <text>]', description: 'Inspect or update curated MEMORY.md / USER.md' },
        { name: 'skills', aliases: [], category: 'Tools & Skills', args_hint: '[list|view <name>]', description: 'Browse, view, approve, or pin procedural skills' },
        { name: 'kanban', aliases: [], category: 'Background & Automation', args_hint: '[list|add <title>]', description: 'Open or update the multi-agent Kanban board' },
        { name: 'cron', aliases: [], category: 'Background & Automation', args_hint: '', description: 'Manage scheduled recurring automations' },
        { name: 'usage', aliases: [], category: 'Info', args_hint: '[days]', description: 'Show token usage and per-model breakdown' },
        { name: 'insights', aliases: [], category: 'Info', args_hint: '[days]', description: 'Open analytics & insights across sessions' },
        { name: 'new', aliases: ['reset'], category: 'Session', args_hint: '[title]', description: 'Start a fresh conversation session' },
        { name: 'bots', aliases: [], category: 'MausBot Team', args_hint: '[open <slug>]', description: 'List or open a MausBot contact' },
        { name: 'channel', aliases: ['room'], category: 'MausBot Team', args_hint: '[open <slug>]', description: 'Open a MausBot department channel' },
        { name: 'triggers', aliases: [], category: 'MausBot Team', args_hint: '', description: 'Manage schedules and webhook triggers' },
        { name: 'import-team', aliases: [], category: 'MausBot Team', args_hint: '', description: 'Import bot.md or team.md Markdown playbook' },
        { name: 'voice', aliases: ['speak'], category: 'MausBot Team', args_hint: '[read|stop]', description: 'Read latest reply aloud or stop speech' },
    ];

    const state = {
        commands: FALLBACK_COMMANDS,
        slashIndex: 0,
        slashVisible: false,
        personalities: [],
        activePersonality: 'neutral',
        standingGoal: localStorage.getItem('hermes.standingGoal') || '',
        queue: JSON.parse(localStorage.getItem('hermes.promptQueue') || '[]'),
        drainingQueue: false,
        overlayTab: 'sessions',
        overlayMode: null,
        contextMetrics: null,
        overlayReturnFocus: null,
    };

    const $ = (sel) => document.querySelector(sel);
    const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

    async function api(url, opts = {}) {
        const res = await fetch(url, {
            headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
            ...opts,
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
        return data;
    }

    function appendHermesReply(title, markdown) {
        if (typeof window.appendMessage !== 'function') return;
        const body = window.marked ? window.marked.parse(markdown || '') : `<pre>${esc(markdown || '')}</pre>`;
        const safe = window.DOMPurify ? window.DOMPurify.sanitize(body) : body;
        const html = `<div class="hermes-reply-card"><div style="font-size:11px;color:var(--pa-accent);font-weight:600;margin-bottom:6px;">${esc(title)}</div><div class="final-response">${safe}</div></div>`;
        window.appendMessage(html, 'agent', true, window.selectedModelId || 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b');
    }

    function currentHistory() {
        const msgs = [];
        document.querySelectorAll('#messages .message').forEach((node) => {
            const isUser = node.classList.contains('user-message');
            const text = node.querySelector('.final-response')?.innerText || node.querySelector('.message-wrapper')?.innerText || '';
            if (text.trim()) msgs.push({ role: isUser ? 'user' : 'assistant', content: text.trim() });
        });
        return msgs;
    }

    function formatTokens(n) {
        const num = Number(n) || 0;
        if (num >= 1_000_000) return (num / 1_000_000).toFixed(num % 1_000_000 === 0 ? 0 : 1) + 'M';
        if (num >= 1_000) return (num / 1_000).toFixed(1) + 'k';
        return String(num);
    }

    function is1MModel(modelId) {
        const m = String(modelId || '').toLowerCase();
        return ['nemotron-3-ultra', 'nemotron-3.5-lightning', 'nemotron-3.5-super', 'kimi-k3.1', 'minimax-m3.1', 'mistral-large-4'].some((k) => m.includes(k));
    }

    const chatContexts = new Map();

    function renderChatContext() {
        const target = $('#chatContextContent');
        if (!target) return;
        const inBot = Boolean(window.PrivateAgentMaus?.hasActiveTarget?.());
        $('#chatAllowPrivateContext').disabled = inBot;
        $('#chatCompressButton').disabled = inBot;
        if (inBot) {
            target.textContent = 'Open a standard chat to inspect the provider request.';
            return;
        }
        const snapshot = chatContexts.get(window.activeConversationId);
        const metrics = state.contextMetrics;
        if (!snapshot && !metrics) {
            target.textContent = 'Send a message to see the context used for that request.';
            return;
        }
        const model = snapshot?.model || window.selectedModelId;
        const modelInfo = window.availableModels?.find(entry => entry.id === model);
        const capacity = modelInfo?.context_window || (metrics?.model === model ? metrics.context_window : 0);
        const used = snapshot?.estimated_tokens ?? metrics?.used_tokens ?? 0;
        const pct = capacity ? (100 * used / capacity) : 0;
        const percentage = capacity ? ` (${pct.toFixed(2)}%)` : '';
        const usage = capacity ? `${used.toLocaleString()} / ${capacity.toLocaleString()} tokens${percentage}` : `${used.toLocaleString()} tokens`;
        if (snapshot && capacity) {
            const pill = $('#hermesContextMeterText');
            if (pill) {
                pill.innerHTML = `${formatTokens(used)} / ${formatTokens(capacity)} · <strong class="ctx-pct">${pct.toFixed(2)}%</strong>`;
                pill.classList.toggle('is-warm', pct >= 50 && pct < 75);
                pill.classList.toggle('is-high', pct >= 75);
            }
        }
        const meterBar = capacity
            ? `<div class="ctx-meter-bar${pct >= 90 ? ' is-high' : pct >= 75 ? ' is-warm' : ''}" role="img" aria-label="${pct.toFixed(2)} percent of context used"><i style="--ctx-pct:${Math.min(100, pct)}%"></i></div>`
            : '';
        let sections = '';
        if (snapshot?.sections?.length) {
            sections = snapshot.sections.map(section => {
                const toks = section.tokens || 0;
                const spct = used ? (100 * toks / used) : 0;
                return `<details class="ctx-section" open><summary><span class="ctx-section-label">${esc(section.label)}</span><span class="ctx-section-tokens">${toks.toLocaleString()} tok · ${spct.toFixed(1)}%</span><button type="button" class="ctx-copy" data-ctx-label="${esc(section.label)}" aria-label="Copy section">Copy</button></summary><div class="chat-context-text">${esc(section.preview || '')}${section.truncated ? '…' : ''}</div></details>`;
            }).join('');
        } else if (metrics?.breakdown) {
            const rows = [
                ['Your messages', metrics.breakdown.user_tokens || 0],
                ['Assistant replies', metrics.breakdown.assistant_tokens || 0],
                ['Tool results', metrics.breakdown.tool_tokens || 0],
            ].filter(([, n]) => n > 0);
            sections = rows.length
                ? `<div class="ctx-breakdown">${rows.map(([label, n]) => {
                    const rpct = used ? (100 * n / used) : 0;
                    return `<div class="ctx-breakdown-row"><span>${esc(label)}</span><span class="ctx-section-tokens">${n.toLocaleString()} tok · ${rpct.toFixed(1)}%</span></div>`;
                }).join('')}</div><p>Send a message to see the exact sources included in the provider request.</p>`
                : '<p>Send a message to see which sources are included.</p>';
        } else {
            sections = '<p>Send a message to see which sources are included.</p>';
        }
        const remaining = capacity ? Math.max(0, capacity - used) : 0;
        const alertHtml = pct >= 90
            ? '<p class="ctx-alert is-high">Context limit nearly full — compress the conversation or start a new chat before sending more.</p>'
            : pct >= 75
                ? '<p class="ctx-alert is-warm">Approaching the context limit — consider compressing older turns.</p>'
                : '';
        target.innerHTML = `<p class="ctx-usage-line"><strong>${esc(usage)}</strong></p>${meterBar}<p class="ctx-usage-sub">${snapshot ? 'Estimated for the initial request' : 'Estimated from the conversation'}${capacity ? ` · ${remaining.toLocaleString()} tokens remaining` : ''}</p>${alertHtml}
            ${snapshot ? `<p>${snapshot.history_allowed ? 'Conversation history was allowed.' : 'Earlier messages and private memory were skipped for this cloud request.'}${snapshot.image_count ? ` Images attached: ${snapshot.image_count}.` : ''}</p>${sections}` : sections}`;
    }

    function recordChatContext(chatId, snapshot) {
        chatContexts.delete(chatId);
        chatContexts.set(chatId, snapshot);
        if (chatId === window.activeConversationId) state.contextSnapshot = snapshot;
        if (chatContexts.size > 20) chatContexts.delete(chatContexts.keys().next().value);
        if (chatId === window.activeConversationId) renderChatContext();
    }

    function buildContextExport() {
        const snapshot = chatContexts.get(window.activeConversationId) || state.contextSnapshot;
        const metrics = state.contextMetrics;
        const model = snapshot?.model || window.selectedModelId || 'unknown model';
        const modelInfo = window.availableModels?.find(entry => entry.id === model);
        const capacity = modelInfo?.context_window || metrics?.context_window || 0;
        const used = snapshot?.estimated_tokens ?? metrics?.used_tokens ?? 0;
        const pct = capacity ? (100 * used / capacity).toFixed(2) : '?';
        const lines = [
            '# Private Agent Context',
            '',
            `- Model: ${model}`,
            `- Estimated tokens: ${used.toLocaleString()}${capacity ? ` / ${capacity.toLocaleString()} (${pct}%)` : ''}`,
            `- Generated: ${new Date().toLocaleString()}`,
            `- History/memory included in last request: ${snapshot ? (snapshot.history_allowed ? 'yes' : 'no (skipped for cloud privacy)') : 'unknown — transcript below'}`,
        ];
        if (snapshot?.sections?.some(section => section.truncated)) {
            lines.push('- Note: sections over 20,000 characters are truncated in this export.');
        }
        lines.push('');
        if (snapshot?.sections?.length) {
            for (const section of snapshot.sections) {
                lines.push(`## ${section.label}`, '', section.preview || '(empty)', '');
            }
        }
        let history = [];
        try { history = currentHistory() || []; } catch (e) { /* transcript is best-effort */ }
        if (history.length) {
            lines.push('## Conversation transcript', '');
            for (const m of history) {
                lines.push(`### ${m.role === 'user' ? 'You' : 'Assistant'}`, '', String(m.content || '').trim(), '');
            }
        }
        return lines.join('\n');
    }

    async function copyContextText(text, okMessage) {
        try {
            await navigator.clipboard.writeText(text);
        } catch (e) {
            const ta = document.createElement('textarea');
            ta.value = text;
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand('copy'); } finally { ta.remove(); }
        }
        window.showToast?.(okMessage);
    }

    $('#ctxCopyBtn')?.addEventListener('click', () =>
        copyContextText(buildContextExport(), 'Context copied — paste it into any AI chat.'));
    $('#ctxDownloadBtn')?.addEventListener('click', () => {
        const stamp = new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-');
        const blob = new Blob([buildContextExport()], {type: 'text/markdown'});
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = `private-agent-context-${stamp}.md`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
        window.showToast?.('Context downloaded as Markdown.');
    });
    $('#chatContextContent')?.addEventListener('click', (e) => {
        const btn = e.target.closest?.('.ctx-copy');
        if (!btn) return;
        e.preventDefault();
        const label = btn.dataset.ctxLabel;
        const snapshot = chatContexts.get(window.activeConversationId) || state.contextSnapshot;
        const section = snapshot?.sections?.find(s => s.label === label);
        if (section) copyContextText(`## ${section.label}\n\n${section.preview || ''}`, `Copied section: ${label}`);
    });

    $('#chatContextPanel')?.addEventListener('beforetoggle', renderChatContext);
    window.addEventListener('private-agent-conversation-change', () => {
        $('#chatAllowPrivateContext').checked = false;
        refreshContextMeter();
    });
    $('#chatCompressButton')?.addEventListener('click', async () => {
        $('#chatContextPanel')?.hidePopover();
        await handleSlashCommand('/compress');
    });

    async function refreshContextMeter() {
        const model = window.selectedModelId || 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b';
        const ctxBadge = $('#hermesCtxBadge');
        if (ctxBadge) {
            const oneM = is1MModel(model);
            ctxBadge.textContent = oneM ? '1M CTX' : '128k';
            ctxBadge.classList.toggle('is-1m', oneM);
        }
        try {
            const m = await api('/api/hermes/context/metrics', {
                method: 'POST',
                body: JSON.stringify({ model, history: currentHistory() }),
            });
            state.contextMetrics = m;
            const pill = $('#hermesContextMeterText');
            if (pill) {
                pill.innerHTML = `${formatTokens(m.used_tokens)} / ${formatTokens(m.context_window)} · <strong class="ctx-pct">${m.percent_used}%</strong>`;
                pill.classList.toggle('is-warm', m.percent_used >= 50 && m.percent_used < 75);
                pill.classList.toggle('is-high', m.percent_used >= 75);
            }
            const pctNow = m.percent_used || 0;
            const prevPct = state._ctxAlertPct || 0;
            if (pctNow >= 95 && prevPct < 95 && !state._autoCompressing) {
                state._autoCompressing = true;
                window.showToast?.('Context almost full — compressing older turns automatically.');
                handleSlashCommand('/compress').finally(() => { state._autoCompressing = false; });
            } else if (pctNow >= 90 && prevPct < 90) {
                window.showToast?.('Context 90% full — compress soon or start a new chat.');
            } else if (pctNow >= 75 && prevPct < 75) {
                window.showToast?.('Context 75% full — consider Compress conversation.');
            }
            state._ctxAlertPct = pctNow < 70 ? pctNow : Math.max(prevPct, pctNow);
            renderChatContext();
            const gauge = $('#detailsContextGaugeFill');
            const gaugeLabel = $('#detailsContextGaugeLabel');
            if (gauge) {
                gauge.style.width = `${Math.min(100, Math.max(1, m.percent_used))}%`;
                gauge.classList.toggle('is-high', m.percent_used >= 75);
            }
            if (gaugeLabel) gaugeLabel.textContent = `${m.used_tokens.toLocaleString()} / ${m.context_window.toLocaleString()} tokens (${m.percent_used}%)`;
        } catch {
            // Silent when unauthenticated during boot
        }
    }

    function renderComposerStrips() {
        const goalEl = $('#hermesGoalBanner');
        if (goalEl) {
            goalEl.hidden = !state.standingGoal;
            const txt = $('#hermesGoalText');
            if (txt) txt.textContent = state.standingGoal;
        }
        const qEl = $('#hermesQueueStrip');
        if (qEl) {
            qEl.hidden = state.queue.length === 0;
            const qTxt = $('#hermesQueueText');
            if (qTxt) qTxt.textContent = `${state.queue.length} queued prompt(s) — next: ${state.queue[0] || ''}`;
        }
        const detailsGoal = $('#detailsStandingGoal');
        if (detailsGoal) detailsGoal.textContent = state.standingGoal || 'None set (/goal <text>)';
    }

    function setStandingGoal(goalText) {
        state.standingGoal = (goalText || '').trim();
        localStorage.setItem('hermes.standingGoal', state.standingGoal);
        renderComposerStrips();
    }

    function saveQueue() {
        localStorage.setItem('hermes.promptQueue', JSON.stringify(state.queue));
        renderComposerStrips();
    }

    async function drainNextQueuedPrompt() {
        if (state.drainingQueue || state.queue.length === 0) return;
        const input = $('#userInput');
        if (!input) return;
        state.drainingQueue = true;
        const nextPrompt = state.queue.shift();
        saveQueue();
        try {
            input.value = nextPrompt;
            await window.sendMessage?.();
        } finally {
            state.drainingQueue = false;
        }
    }

    // -----------------------------------------------------------------------
    // Slash Command Autocomplete Popover
    // -----------------------------------------------------------------------
    function hideSlashPopover() {
        const pop = $('#hermesSlashPopover');
        if (pop) pop.hidden = true;
        state.slashVisible = false;
    }

    function renderSlashPopover(filterText) {
        const pop = $('#hermesSlashPopover');
        if (!pop) return;
        const query = filterText.slice(1).split(/\s+/)[0].toLowerCase();
        if (filterText.includes(' ') && query) {
            hideSlashPopover();
            return;
        }
        const matches = state.commands.filter((c) => c.name.startsWith(query) || (c.aliases || []).some((a) => a.startsWith(query)) || c.description.toLowerCase().includes(query)).slice(0, 14);
        if (matches.length === 0) {
            hideSlashPopover();
            return;
        }
        if (state.slashIndex >= matches.length) state.slashIndex = 0;
        pop.replaceChildren();
        matches.forEach((cmd, idx) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'hermes-slash-row' + (idx === state.slashIndex ? ' selected' : '');
            btn.innerHTML = `
                <div class="hermes-slash-left">
                    <span class="hermes-slash-name">/${esc(cmd.name)}</span>
                    ${cmd.args_hint ? `<span class="hermes-slash-args">${esc(cmd.args_hint)}</span>` : ''}
                    <span class="hermes-slash-desc">${esc(cmd.description)}</span>
                </div>
                <span class="hermes-slash-cat">${esc(cmd.category)}</span>
            `;
            btn.addEventListener('click', () => {
                const input = $('#userInput');
                if (!input) return;
                input.value = '/' + cmd.name + (cmd.args_hint ? ' ' : '');
                input.focus();
                hideSlashPopover();
                if (!cmd.args_hint) window.sendMessage?.();
            });
            pop.append(btn);
        });
        pop.hidden = false;
        state.slashVisible = true;
    }

    function setupSlashInput() {
        const input = $('#userInput');
        if (!input) return;
        input.addEventListener('input', () => {
            const val = input.value;
            if (val.startsWith('/') && !val.includes('\n')) {
                state.slashIndex = 0;
                renderSlashPopover(val);
            } else {
                hideSlashPopover();
            }
        });
        input.addEventListener('keydown', (e) => {
            if (!state.slashVisible) return;
            const pop = $('#hermesSlashPopover');
            const rows = pop ? [...pop.querySelectorAll('.hermes-slash-row')] : [];
            if (!rows.length) return;
            if (e.key === 'ArrowDown') {
                e.preventDefault();
                state.slashIndex = (state.slashIndex + 1) % rows.length;
                rows.forEach((r, i) => r.classList.toggle('selected', i === state.slashIndex));
                rows[state.slashIndex]?.scrollIntoView({ block: 'nearest' });
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                state.slashIndex = (state.slashIndex - 1 + rows.length) % rows.length;
                rows.forEach((r, i) => r.classList.toggle('selected', i === state.slashIndex));
                rows[state.slashIndex]?.scrollIntoView({ block: 'nearest' });
            } else if (e.key === 'Tab') {
                e.preventDefault();
                rows[state.slashIndex]?.click();
            } else if (e.key === 'Escape') {
                hideSlashPopover();
            }
        });
    }

    async function handleClientEffect(effect, rawText) {
        if (!effect) return;
        if (effect.personality) {
            state.activePersonality = effect.personality;
            const lbl = $('#hermesPersonalityLabel');
            if (lbl) lbl.textContent = effect.personality;
        }
        if (effect.open_overlay === 'command-center') openCommandCenter('insights');
        if (effect.open_overlay === 'kanban') openKanbanOverlay('kanban');
        if (effect.open_overlay === 'cron') openKanbanOverlay('cron');
        if (effect.open_overlay === 'skills') openSkillsOverlay('skills');
        if (effect.yolo) {
            if (typeof window.toggleAutoApprove === 'function') window.toggleAutoApprove();
        }
        if (effect.maus_action) {
            const act = effect.maus_action;
            const arg = (effect.arg || '').trim().split(/\s+/).filter(Boolean);
            if (act === 'open_bot' && arg[0] === 'open' && arg[1]) window.PrivateAgentMaus?.openTarget('bot', arg[1]);
            else if (act === 'open_channel' && arg[0] === 'open' && arg[1]) window.PrivateAgentMaus?.openTarget('channel', arg[1]);
            else if (act === 'open_triggers') window.PrivateAgentMaus?.openOverlay('triggers');
            else if (act === 'open_import') window.PrivateAgentMaus?.openOverlay('playbooks');
            else if (act === 'voice') {
                if (arg[0] === 'stop') window.PrivateAgentMaus?.stopSpeech();
                else window.PrivateAgentMaus?.speakLatest();
            }
        }
        if (effect.launch_bg_run) {
            await window.openAgentWorkspace?.();
            const g = $('#runGoal');
            if (g) g.value = effect.launch_bg_run;
            window.showToast?.('Prepared background run in Agent Workspace');
        }
        if (effect.run_prompt) {
            const input = $('#userInput');
            if (input) {
                input.value = effect.run_prompt;
                await window.sendMessage?.();
            }
            return;
        }
        if (effect.replace_history && Array.isArray(effect.replace_history)) {
            const box = $('#messages');
            if (box) {
                box.replaceChildren();
                effect.replace_history.forEach((m) => {
                    window.appendMessage?.(m.content, m.role === 'user' ? 'user' : 'agent', false);
                });
            }
            refreshContextMeter();
            return;
        }
        const cc = effect.client_command;
        if (!cc) return;
        if (cc === 'new') {
            window.newChat?.();
            if (effect.args) {
                const conv = window.conversations?.find((c) => c.id === window.activeConversationId);
                if (conv) { conv.title = effect.args; window.saveConversations?.(); window.renderChatHistory?.(); }
            }
        } else if (cc === 'title') {
            const conv = window.conversations?.find((c) => c.id === window.activeConversationId);
            if (conv && effect.args) {
                conv.title = effect.args;
                window.saveConversations?.();
                window.renderChatHistory?.();
                appendHermesReply('Session Renamed', `Conversation renamed to **${effect.args}**.`);
            }
        } else if (cc === 'retry') {
            const msgs = [...document.querySelectorAll('#messages .user-message')];
            const last = msgs.at(-1);
            const lastText = last?.querySelector('.message-wrapper')?.innerText?.trim();
            if (lastText) {
                const input = $('#userInput');
                if (input) { input.value = lastText; await window.sendMessage?.(); }
            }
        } else if (cc === 'undo') {
            const count = Math.max(1, parseInt(effect.args || '1', 10) || 1);
            const all = [...document.querySelectorAll('#messages .message')];
            let removed = 0;
            for (let i = all.length - 1; i >= 0 && removed < count; i--) {
                if (all[i].classList.contains('user-message')) removed++;
                all[i].remove();
            }
            appendHermesReply('Undo', `Rewound **${removed}** user turn(s).`);
            refreshContextMeter();
        } else if (cc === 'save') {
            const fmt = (effect.args || 'md').toLowerCase();
            const hist = currentHistory();
            const content = fmt === 'json'
                ? JSON.stringify({ model: window.selectedModelId, messages: hist }, null, 2)
                : hist.map((m) => `### ${m.role.toUpperCase()}\n\n${m.content}`).join('\n\n---\n\n');
            const blob = new Blob([content], { type: fmt === 'json' ? 'application/json' : 'text/markdown' });
            const a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = `private-agent-session.${fmt === 'json' ? 'json' : 'md'}`;
            a.click();
            URL.revokeObjectURL(a.href);
            appendHermesReply('Exported Session', `Downloaded session transcript as \`${a.download}\`.`);
        } else if (cc === 'model') {
            if (effect.args) {
                window.selectedModelId = effect.args;
                localStorage.setItem('selectedModelId', effect.args);
                window.syncModelHeaderIndicator?.();
                onModelChanged();
                appendHermesReply('Model Switched', `Active model set to \`${effect.args}\`.`);
            } else {
                document.querySelector('.active-model-indicator')?.click();
            }
        } else if (cc === 'goal') {
            const arg = (effect.args || '').trim();
            if (!arg || arg === 'show') {
                appendHermesReply('Standing Goal', state.standingGoal ? `Current standing goal: **${state.standingGoal}**` : 'No standing goal set. Use `/goal <text>`.');
            } else if (arg === 'clear') {
                setStandingGoal('');
                appendHermesReply('Standing Goal Cleared', 'Standing goal removed.');
            } else {
                setStandingGoal(arg);
                appendHermesReply('Standing Goal Set', `Pinned standing goal: **${arg}**`);
            }
        } else if (cc === 'queue') {
            const arg = (effect.args || '').trim();
            if (!arg || arg === 'list') {
                const list = state.queue.length ? state.queue.map((q, i) => `${i + 1}. ${q}`).join('\n') : '_Queue is empty._';
                appendHermesReply('Prompt Queue', list);
            } else if (arg === 'clear') {
                state.queue = [];
                saveQueue();
                appendHermesReply('Queue Cleared', 'Cleared all queued prompts.');
            } else {
                const promptText = arg.startsWith('add ') ? arg.slice(4).trim() : arg;
                if (promptText) {
                    state.queue.push(promptText);
                    saveQueue();
                    appendHermesReply('Prompt Queued', `Added to queue (${state.queue.length}): ${promptText}`);
                }
            }
        } else if (cc === 'agents') {
            window.toggleSubagentDrawer?.();
        }
    }

    async function handleSlashCommand(text) {
        hideSlashPopover();
        const trimmed = text.trim();
        if (!trimmed.startsWith('/')) return false;
        const cmd = trimmed.split(/\s+/)[0].toLowerCase();
        if (cmd === '/image' || cmd === '/video') return false;

        if (cmd === '/clear') {
            const box = $('#messages');
            if (box) box.innerHTML = '';
            appendHermesReply('Cleared', 'Chat transcript cleared.');
            const input = $('#userInput');
            if (input) { input.value = ''; input.style.height = 'auto'; }
            refreshContextMeter();
            return true;
        }

        window.appendMessage?.(trimmed, 'user', false, null, null);
        const input = $('#userInput');
        if (input) { input.value = ''; input.style.height = 'auto'; }

        try {
            const res = await api('/api/hermes/slash', {
                method: 'POST',
                body: JSON.stringify({
                    command: trimmed,
                    session_id: window.activeConversationId || 'default',
                    model: window.selectedModelId || 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b',
                    history: currentHistory(),
                }),
            });
            if (res.markdown) appendHermesReply(res.title || cmd, res.markdown);
            if (res.ui_effect) await handleClientEffect(res.ui_effect, trimmed);
        } catch (err) {
            appendHermesReply('Command Error', err.message);
        }
        refreshContextMeter();
        return true;
    }

    // -----------------------------------------------------------------------
    // Personality Popover
    // -----------------------------------------------------------------------
    async function loadPersonalities() {
        try {
            const data = await api('/api/hermes/personalities');
            state.personalities = data.personalities || [];
            state.activePersonality = data.active || 'neutral';
            const lbl = $('#hermesPersonalityLabel');
            if (lbl) lbl.textContent = state.activePersonality;
        } catch {
            // Silent during unauthenticated boot
        }
    }

    function togglePersonalityMenu(e) {
        if (e) e.stopPropagation();
        const menu = $('#hermesPersonalityMenu');
        if (!menu) return;
        const opening = menu.hidden;
        if (opening) {
            menu.replaceChildren();
            state.personalities.forEach((p) => {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'hermes-slash-row' + (p.name === state.activePersonality ? ' selected' : '');
                btn.innerHTML = `<span class="hermes-slash-name">${esc(p.name)}</span><span class="hermes-slash-desc">${esc(p.prompt || 'Balanced default')}</span>`;
                btn.addEventListener('click', async () => {
                    const res = await api('/api/hermes/personality', { method: 'POST', body: JSON.stringify({ name: p.name }) });
                    state.activePersonality = res.active;
                    const lbl = $('#hermesPersonalityLabel');
                    if (lbl) lbl.textContent = res.active;
                    menu.hidden = true;
                    window.showToast?.(`Personality: ${res.active}`);
                });
                menu.append(btn);
            });
        }
        menu.hidden = !opening;
    }

    // -----------------------------------------------------------------------
    // Right Inspector: Todos, Curated Memory + Approvals, Workspace Files/Diff
    // -----------------------------------------------------------------------
    async function loadInspectorExtras() {
        try {
            const [memData, todoData, propData] = await Promise.all([
                api('/api/hermes/memory'),
                api(`/api/hermes/todos?session_id=${encodeURIComponent(window.activeConversationId || 'default')}`),
                api('/api/hermes/skills/proposals?status=pending').catch(() => ({ proposals: [] })),
            ]);
            const todoBox = $('#detailsAgentTodos');
            if (todoBox) {
                todoBox.replaceChildren();
                const items = todoData.todos || [];
                if (!items.length) {
                    todoBox.innerHTML = '<div style="font-size:11.5px;color:var(--pa-text-secondary);">No active agent todos.</div>';
                } else {
                    items.forEach((t) => {
                        const row = document.createElement('div');
                        row.style.cssText = 'display:flex;justify-content:space-between;gap:6px;padding:4px 0;font-size:12px;border-bottom:1px solid var(--pa-border);';
                        row.innerHTML = `<span>${esc(t.content)}</span><span class="hermes-badge-sm">${esc(t.status)}</span>`;
                        todoBox.append(row);
                    });
                }
            }

            const curatedBox = $('#detailsCuratedMemoryList');
            if (curatedBox) {
                curatedBox.replaceChildren();
                const memEntries = memData.memory?.entries || [];
                const usrEntries = memData.user?.entries || [];
                const pending = memData.pending || [];
                const header = document.createElement('div');
                header.style.cssText = 'font-size:11px;color:var(--pa-text-secondary);margin-bottom:6px;';
                header.textContent = `MEMORY.md: ${memData.memory?.usage?.chars_used || 0}/${memData.memory?.usage?.char_limit || 4000} · USER.md: ${memData.user?.usage?.chars_used || 0}/${memData.user?.usage?.char_limit || 2000}`;
                curatedBox.append(header);

                pending.forEach((p) => {
                    const card = document.createElement('div');
                    card.style.cssText = 'padding:8px;margin-bottom:6px;border:1px solid var(--pa-warning);border-radius:4px;font-size:11.5px;';
                    card.innerHTML = `<div style="font-weight:600;color:var(--pa-warning);">Pending ${esc(p.action)} (${esc(p.target)})</div><div style="margin:4px 0;">${esc(p.content || p.old_text)}</div>`;
                    const actions = document.createElement('div');
                    actions.style.cssText = 'display:flex;gap:6px;';
                    const appBtn = document.createElement('button');
                    appBtn.type = 'button'; appBtn.className = 'hermes-strip-btn'; appBtn.textContent = 'Approve';
                    appBtn.onclick = async () => { await api(`/api/hermes/memory/pending/${p.id}/approve`, { method: 'POST' }); loadInspectorExtras(); };
                    const rejBtn = document.createElement('button');
                    rejBtn.type = 'button'; rejBtn.className = 'hermes-strip-btn'; rejBtn.textContent = 'Reject';
                    rejBtn.onclick = async () => { await api(`/api/hermes/memory/pending/${p.id}/reject`, { method: 'POST' }); loadInspectorExtras(); };
                    actions.append(appBtn, rejBtn);
                    card.append(actions);
                    curatedBox.append(card);
                });

                (propData?.proposals || []).forEach((sp) => {
                    const card = document.createElement('div');
                    card.className = 'hermes-skill-proposal-card';
                    card.style.cssText = 'padding:8px;margin-bottom:6px;border:1px solid var(--pa-accent);border-radius:4px;font-size:11.5px;';
                    card.innerHTML = `<div style="font-weight:600;color:var(--pa-accent);">Skill ${esc(sp.kind)}: ${esc(sp.skill_name)}</div><div style="margin:4px 0;color:var(--pa-text-secondary);">${esc(sp.reason)}</div><pre style="margin:4px 0;padding:4px;max-height:72px;overflow:auto;font-size:10.5px;background:var(--pa-panel);">${esc((sp.diff_md || sp.draft_md || '').slice(0, 400))}</pre>`;
                    const actions = document.createElement('div');
                    actions.style.cssText = 'display:flex;gap:6px;';
                    const appBtn = document.createElement('button');
                    appBtn.type = 'button'; appBtn.className = 'hermes-strip-btn'; appBtn.textContent = 'Approve Skill';
                    appBtn.onclick = async () => { await api(`/api/hermes/skills/proposals/${sp.id}/approve`, { method: 'POST' }); loadInspectorExtras(); };
                    const rejBtn = document.createElement('button');
                    rejBtn.type = 'button'; rejBtn.className = 'hermes-strip-btn'; rejBtn.textContent = 'Reject';
                    rejBtn.onclick = async () => { await api(`/api/hermes/skills/proposals/${sp.id}/reject`, { method: 'POST' }); loadInspectorExtras(); };
                    actions.append(appBtn, rejBtn);
                    card.append(actions);
                    curatedBox.append(card);
                });

                [...memEntries.map((e) => ({ tgt: 'memory', text: e })), ...usrEntries.map((e) => ({ tgt: 'user', text: e }))].slice(0, 12).forEach((row) => {
                    const div = document.createElement('div');
                    div.style.cssText = 'display:flex;justify-content:space-between;gap:6px;padding:5px 0;border-bottom:1px solid var(--pa-border);font-size:11.5px;';
                    div.innerHTML = `<span><strong style="color:var(--pa-accent);">[${esc(row.tgt)}]</strong> ${esc(row.text)}</span>`;
                    const rm = document.createElement('button');
                    rm.type = 'button'; rm.className = 'hermes-strip-btn'; rm.textContent = '×';
                    rm.onclick = async () => {
                        await api('/api/hermes/memory', { method: 'POST', body: JSON.stringify({ action: 'remove', target: row.tgt, old_text: row.text, stage: false }) });
                        loadInspectorExtras();
                    };
                    div.append(rm);
                    curatedBox.append(div);
                });
            }
        } catch {
            // Silent when not authenticated yet
        }
    }

    async function loadWorkspaceFiles(path = '.') {
        const listEl = $('#detailsFilesList');
        const diffEl = $('#detailsGitDiffBox');
        if (!listEl) return;
        try {
            const [filesRes, statusRes] = await Promise.all([
                api(`/api/hermes/workspace/files?path=${encodeURIComponent(path)}`),
                api('/api/git/status'),
            ]);
            listEl.replaceChildren();
            if (path !== '.') {
                const up = document.createElement('button');
                up.type = 'button'; up.className = 'hermes-slash-row';
                up.textContent = '← .. (parent)';
                up.onclick = () => {
                    const parts = path.split('/').filter(Boolean); parts.pop();
                    loadWorkspaceFiles(parts.length ? parts.join('/') : '.');
                };
                listEl.append(up);
            }
            (filesRes.entries || []).forEach((entry) => {
                const row = document.createElement('button');
                row.type = 'button'; row.className = 'hermes-slash-row';
                const nextPath = path === '.' ? entry.name : `${path}/${entry.name}`;
                row.innerHTML = `<span><i class="fa-solid ${entry.directory ? 'fa-folder' : 'fa-file-code'}" style="margin-right:6px;color:var(--pa-accent);"></i>${esc(entry.name)}</span>`;
                row.onclick = async () => {
                    if (entry.directory) return loadWorkspaceFiles(nextPath);
                    const fileRes = await api(`/api/hermes/workspace/file?path=${encodeURIComponent(nextPath)}`);
                    const preview = $('#detailsFilePreview');
                    if (preview) preview.textContent = fileRes.content || '';
                };
                listEl.append(row);
            });
            if (diffEl) diffEl.textContent = statusRes.status?.trim() || 'Clean working tree';
        } catch (err) {
            listEl.textContent = err.message;
        }
    }

    // -----------------------------------------------------------------------
    // Hermes Overlays (Command Center, Kanban & Cron, Skills Hub & Soul)
    // -----------------------------------------------------------------------
    function ensureOverlayHost() {
        let host = $('#hermesOverlay');
        if (!host) {
            host = document.createElement('div');
            host.id = 'hermesOverlay';
            host.className = 'hermes-overlay';
            host.hidden = true;
            host.addEventListener('click', (e) => { if (e.target === host) closeOverlay(); });
            document.body.append(host);
        }
        if (host.hidden && document.activeElement && !host.contains(document.activeElement)) {
            state.overlayReturnFocus = document.activeElement;
        }
        return host;
    }

    function closeOverlay() {
        const host = $('#hermesOverlay');
        if (host) host.hidden = true;
        state.overlayMode = null;
        if (state.overlayReturnFocus?.isConnected) {
            state.overlayReturnFocus.focus();
        }
        state.overlayReturnFocus = null;
    }

    async function openCommandCenter(initialTab = 'sessions') {
        state.overlayMode = 'command-center';
        state.overlayTab = initialTab;
        const host = ensureOverlayHost();
        host.hidden = false;
        host.innerHTML = `
            <div class="hermes-overlay-dialog" role="dialog" aria-modal="true" aria-label="Hermes Command Center">
                <div class="hermes-overlay-header">
                    <div style="display:flex;align-items:center;gap:14px;">
                        <strong><i class="fa-solid fa-compass" style="color:var(--pa-accent);margin-right:6px;"></i>Command Center</strong>
                        <div class="hermes-overlay-tabs">
                            <button type="button" class="hermes-overlay-tab ${initialTab === 'sessions' ? 'active' : ''}" data-otab="sessions">Session Search (FTS5)</button>
                            <button type="button" class="hermes-overlay-tab ${initialTab === 'insights' ? 'active' : ''}" data-otab="insights">Usage & Insights</button>
                            <button type="button" class="hermes-overlay-tab ${initialTab === 'system' ? 'active' : ''}" data-otab="system">System & Context</button>
                        </div>
                    </div>
                    <button type="button" class="icon-btn" id="hermesOverlayClose" aria-label="Close"><i class="fa-solid fa-xmark"></i></button>
                </div>
                <div class="hermes-overlay-body" id="hermesOverlayBody"></div>
            </div>
        `;
        $('#hermesOverlayClose').onclick = closeOverlay;
        host.querySelectorAll('[data-otab]').forEach((btn) => {
            btn.onclick = () => openCommandCenter(btn.dataset.otab);
        });
        const body = $('#hermesOverlayBody');
        if (initialTab === 'sessions') {
            body.innerHTML = `
                <div style="display:flex;gap:8px;">
                    <input id="ccSessionQuery" type="text" placeholder="Full-text search across all past conversations..." style="flex:1;padding:8px 12px;">
                    <button id="ccSessionSearchBtn" type="button" class="btn-primary">Search</button>
                </div>
                <div id="ccSessionResults"></div>
            `;
            const runSearch = async () => {
                const q = $('#ccSessionQuery').value;
                const data = await api(`/api/hermes/sessions/search?q=${encodeURIComponent(q)}`);
                const list = $('#ccSessionResults');
                list.replaceChildren();
                if (!data.results.length) { list.textContent = 'No matching sessions.'; return; }
                data.results.forEach((r) => {
                    const row = document.createElement('div');
                    row.className = 'hermes-list-row';
                    row.innerHTML = `<div><strong>${esc(r.title || r.session_id || r.id)}</strong> <span class="hermes-badge-sm">${esc(r.model || 'chat')}</span><div style="font-size:12px;color:var(--pa-text-secondary);margin-top:4px;">${esc(r.snippet || `${r.message_count || 0} messages`)}</div></div>`;
                    const openBtn = document.createElement('button');
                    openBtn.type = 'button'; openBtn.className = 'hermes-strip-btn'; openBtn.textContent = 'Open';
                    openBtn.onclick = () => { closeOverlay(); window.switchTab?.('chat'); window.loadConversation?.(r.session_id || r.id); };
                    row.append(openBtn);
                    list.append(row);
                });
            };
            $('#ccSessionSearchBtn').onclick = runSearch;
            $('#ccSessionQuery').onkeydown = (e) => { if (e.key === 'Enter') runSearch(); };
            await runSearch();
        } else if (initialTab === 'insights') {
            const ins = await api('/api/hermes/insights?days=30');
            body.innerHTML = `
                <div class="hermes-stat-grid">
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${ins.sessions_indexed}</div><div class="hermes-stat-lbl">Indexed Sessions</div></div>
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${ins.turns}</div><div class="hermes-stat-lbl">Turns (30d)</div></div>
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${formatTokens(ins.total_tokens)}</div><div class="hermes-stat-lbl">Total Tokens</div></div>
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${ins.tool_calls}</div><div class="hermes-stat-lbl">Tool Calls</div></div>
                </div>
                <div><h3 style="margin-bottom:8px;">Model Breakdown</h3><div id="ccModelRows"></div></div>
            `;
            const mBox = $('#ccModelRows');
            (ins.by_model || []).forEach((m) => {
                const row = document.createElement('div');
                row.className = 'hermes-list-row';
                row.innerHTML = `<span><code>${esc(m.model)}</code></span><span class="hermes-badge-sm">${m.turns} turns · ${Number(m.total_tokens).toLocaleString()} tokens</span>`;
                mBox.append(row);
            });
        } else {
            const st = await api('/api/hermes/status');
            body.innerHTML = `
                <div class="hermes-stat-grid">
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${esc(st.personality)}</div><div class="hermes-stat-lbl">Active Personality</div></div>
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${esc(st.routing_policy)}</div><div class="hermes-stat-lbl">Routing Policy</div></div>
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${st.skills.published_count}</div><div class="hermes-stat-lbl">Published Skills</div></div>
                    <div class="hermes-stat-box"><div class="hermes-stat-val">${st.schedules_count}</div><div class="hermes-stat-lbl">Active Cron Jobs</div></div>
                </div>
                <div class="hermes-list-row"><span>Workspace Root</span><code>${esc(st.workspace_root)}</code></div>
                <div class="hermes-list-row"><span>Data Directory</span><code>${esc(st.data_dir)}</code></div>
                <div style="display:flex;gap:8px;">
                    <button type="button" class="btn-primary" id="ccCompressBtn">Compress Current Chat (/compress)</button>
                </div>
            `;
            $('#ccCompressBtn').onclick = async () => { closeOverlay(); await handleSlashCommand('/compress'); };
        }
    }

    async function openKanbanOverlay(initialTab = 'kanban') {
        const prevMode = state.overlayMode;
        state.overlayMode = 'kanban';
        state.overlayTab = initialTab;
        const host = ensureOverlayHost();
        host.hidden = false;
        const data = initialTab === 'kanban' ? await api('/api/hermes/kanban') : await api('/api/schedules');
        if (!host.querySelector('.hermes-overlay-dialog') || prevMode !== 'kanban') {
            host.innerHTML = `
                <div class="hermes-overlay-dialog" role="dialog" aria-modal="true" aria-label="Hermes Kanban and Cron">
                    <div class="hermes-overlay-header">
                        <div style="display:flex;align-items:center;gap:14px;">
                            <strong><i class="fa-solid fa-columns" style="color:var(--pa-accent);margin-right:6px;"></i>Automation & Kanban</strong>
                            <div class="hermes-overlay-tabs">
                                <button type="button" class="hermes-overlay-tab" data-otab="kanban">Kanban Board</button>
                                <button type="button" class="hermes-overlay-tab" data-otab="cron">Cron Schedules</button>
                            </div>
                        </div>
                        <button type="button" class="icon-btn" id="hermesOverlayClose" aria-label="Close"><i class="fa-solid fa-xmark"></i></button>
                    </div>
                    <div class="hermes-overlay-body" id="hermesOverlayBody"></div>
                </div>
            `;
            $('#hermesOverlayClose').onclick = closeOverlay;
            host.querySelectorAll('[data-otab]').forEach((btn) => { btn.onclick = () => openKanbanOverlay(btn.dataset.otab); });
        }
        host.querySelectorAll('[data-otab]').forEach((btn) => { btn.classList.toggle('active', btn.dataset.otab === initialTab); });
        const body = $('#hermesOverlayBody');
        if (initialTab === 'kanban') {
            body.innerHTML = `
                <div style="display:flex;gap:8px;flex-wrap:wrap;">
                    <input id="kbNewTitle" type="text" placeholder="New Kanban task title..." style="flex:2;min-width:200px;padding:7px 10px;">
                    <select id="kbNewPriority" style="padding:7px 10px;"><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option><option value="low">Low</option></select>
                    <button id="kbAddBtn" type="button" class="btn-primary">Add Card</button>
                </div>
                <div class="hermes-kanban-grid" id="kbGrid"></div>
            `;
            $('#kbAddBtn').onclick = async () => {
                const title = $('#kbNewTitle').value.trim();
                if (!title) return;
                await api('/api/hermes/kanban', { method: 'POST', body: JSON.stringify({ title, priority: $('#kbNewPriority').value }) });
                openKanbanOverlay('kanban');
            };
            const grid = $('#kbGrid');
            const cols = data.columns || ['todo', 'in_progress', 'review', 'done', 'blocked'];
            cols.forEach((col) => {
                const colEl = document.createElement('div');
                colEl.className = 'hermes-kanban-col';
                const tasks = (data.tasks || []).filter((t) => t.column_name === col);
                colEl.innerHTML = `<div class="hermes-kanban-col-head"><span>${esc(col.replace('_', ' ').toUpperCase())}</span><span>${tasks.length}</span></div>`;
                tasks.forEach((t) => {
                    const card = document.createElement('div');
                    card.className = 'hermes-kanban-card';
                    card.innerHTML = `<div class="hermes-kanban-card-title">${esc(t.title)}</div><div style="font-size:11px;color:var(--pa-text-secondary);">${esc(t.priority)} · ${esc(t.assignee)}${t.run_id ? ` · run ${esc(t.run_id.slice(0, 8))}` : ''}</div>`;
                    const acts = document.createElement('div');
                    acts.className = 'hermes-kanban-actions';
                    const sel = document.createElement('select');
                    sel.style.cssText = 'font-size:11px;padding:2px 4px;';
                    cols.forEach((c) => { const o = document.createElement('option'); o.value = c; o.textContent = c; o.selected = c === col; sel.append(o); });
                    sel.onchange = async () => { await api(`/api/hermes/kanban/${t.id}`, { method: 'PATCH', body: JSON.stringify({ column_name: sel.value }) }); openKanbanOverlay('kanban'); };
                    const disp = document.createElement('button');
                    disp.type = 'button'; disp.className = 'hermes-strip-btn'; disp.textContent = 'Run';
                    disp.onclick = async () => {
                        const model = window.selectedModelId?.startsWith('ollama/') ? window.selectedModelId : 'ollama/llama3.2';
                        await api(`/api/hermes/kanban/${t.id}/dispatch`, { method: 'POST', body: JSON.stringify({ model, routing_policy: 'local_only' }) });
                        window.showToast?.('Dispatched to Agent Workspace');
                        openKanbanOverlay('kanban');
                    };
                    const del = document.createElement('button');
                    del.type = 'button'; del.className = 'hermes-strip-btn'; del.textContent = '×';
                    del.onclick = async () => { await api(`/api/hermes/kanban/${t.id}`, { method: 'DELETE' }); openKanbanOverlay('kanban'); };
                    acts.append(sel, disp, del);
                    card.append(acts);
                    colEl.append(card);
                });
                grid.append(colEl);
            });
        } else {
            const [autoRes, schedRes] = await Promise.all([
                api('/api/automations').catch(() => ({ automations: [] })),
                api('/api/schedules').catch(() => ({ schedules: [] })),
            ]);
            const autos = autoRes.automations || [];
            const jobs = schedRes.schedules || [];
            const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
            const dayCells = days.map((d, idx) => {
                const count = autos.filter((a) => {
                    if (!a.enabled) return false;
                    const dow = (a.cron_expr || '').split(/\s+/)[4] || '*';
                    return dow === '*' || dow.split(',').includes(String(idx)) || (dow === '1-5' && idx >= 1 && idx <= 5);
                }).length;
                return `<div style="flex:1;min-width:60px;padding:6px;border:1px solid var(--pa-border);border-radius:4px;text-align:center;font-size:11px;"><div style="font-weight:600;">${d}</div><div style="color:var(--pa-accent);">${count} run(s)</div></div>`;
            }).join('');

            body.innerHTML = `
                <div style="display:flex;flex-direction:column;gap:8px;padding:10px;border:1px solid var(--pa-border);border-radius:6px;margin-bottom:10px;">
                    <div style="font-weight:600;font-size:13px;">One-Sentence Automation</div>
                    <div style="display:flex;gap:8px;flex-wrap:wrap;">
                        <input id="autoSentenceInput" type="text" placeholder="e.g. Every Monday at 9 AM summarize weekend errors" style="flex:1;min-width:240px;padding:7px 10px;">
                        <button type="button" class="hermes-strip-btn" id="autoPreviewBtn">Preview Cron</button>
                        <button type="button" class="btn-primary" id="autoCreateBtn">Save Automation</button>
                    </div>
                    <div id="autoParsePreview" style="font-size:11.5px;color:var(--pa-text-secondary);"></div>
                </div>
                <div style="display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap;" id="autoCalendarStrip">${dayCells}</div>
                <div id="cronOverlayList"></div>
            `;

            let parsedDraft = null;
            $('#autoPreviewBtn').onclick = async () => {
                const sentence = $('#autoSentenceInput').value.trim();
                if (!sentence) return;
                parsedDraft = await api('/api/automations/parse', { method: 'POST', body: JSON.stringify({ sentence }) });
                $('#autoParsePreview').textContent = `Cron: ${parsedDraft.cron_expr} (${parsedDraft.confidence}) · Prompt: "${parsedDraft.prompt}"`;
            };
            $('#autoCreateBtn').onclick = async () => {
                const sentence = $('#autoSentenceInput').value.trim();
                if (!sentence) return;
                await api('/api/automations', { method: 'POST', body: JSON.stringify({ nl_prompt: sentence }) });
                window.showToast?.('Automation scheduled');
                openKanbanOverlay('cron');
            };

            const list = $('#cronOverlayList');
            if (!autos.length && !jobs.length) {
                list.textContent = 'No cron automations configured yet.';
                return;
            }
            autos.forEach((a) => {
                const row = document.createElement('div');
                row.className = 'hermes-list-row';
                row.innerHTML = `<div><strong>${esc(a.name)}</strong> <span class="hermes-badge-sm">${esc(a.cron_expr)} · ${a.enabled ? 'active' : 'paused'}</span><div style="font-size:12px;color:var(--pa-text-secondary);margin-top:4px;">${esc(a.prompt)}</div></div>`;
                const acts = document.createElement('div');
                acts.style.cssText = 'display:flex;gap:6px;';
                const runBtn = document.createElement('button');
                runBtn.type = 'button'; runBtn.className = 'hermes-strip-btn'; runBtn.textContent = 'Run';
                runBtn.onclick = async () => { await api(`/api/automations/${a.id}/run`, { method: 'POST' }); window.showToast?.('Dispatched automation'); };
                const togBtn = document.createElement('button');
                togBtn.type = 'button'; togBtn.className = 'hermes-strip-btn'; togBtn.textContent = a.enabled ? 'Pause' : 'Enable';
                togBtn.onclick = async () => { await api(`/api/automations/${a.id}/toggle`, { method: 'POST' }); openKanbanOverlay('cron'); };
                const delBtn = document.createElement('button');
                delBtn.type = 'button'; delBtn.className = 'hermes-strip-btn'; delBtn.textContent = 'Delete';
                delBtn.onclick = async () => { await api(`/api/automations/${a.id}`, { method: 'DELETE' }); openKanbanOverlay('cron'); };
                acts.append(runBtn, togBtn, delBtn);
                row.append(acts);
                list.append(row);
            });
            jobs.forEach((j) => {
                const row = document.createElement('div');
                row.className = 'hermes-list-row';
                row.innerHTML = `<div><strong>${esc(j.name)}</strong> <span class="hermes-badge-sm">${j.enabled ? 'active' : 'paused'} · every ${j.interval_seconds}s</span><div style="font-size:12px;color:var(--pa-text-secondary);margin-top:4px;">${esc(j.prompt)}</div></div>`;
                const btn = document.createElement('button');
                btn.type = 'button'; btn.className = 'hermes-strip-btn'; btn.textContent = j.enabled ? 'Pause' : 'Enable';
                btn.onclick = async () => { await api(`/api/schedules/${j.id}/enabled`, { method: 'POST', body: JSON.stringify({ enabled: !j.enabled }) }); openKanbanOverlay('cron'); };
                row.append(btn);
                list.append(row);
            });
        }
    }

    async function openSkillsOverlay(initialTab = 'skills') {
        state.overlayMode = 'skills';
        state.overlayTab = initialTab;
        const host = ensureOverlayHost();
        host.hidden = false;
        host.innerHTML = `
            <div class="hermes-overlay-dialog" role="dialog" aria-modal="true" aria-label="Hermes Skills Hub and Soul">
                <div class="hermes-overlay-header">
                    <div style="display:flex;align-items:center;gap:14px;">
                        <strong><i class="fa-solid fa-brain" style="color:var(--pa-accent);margin-right:6px;"></i>Skills Hub & Identity</strong>
                        <div class="hermes-overlay-tabs">
                            <button type="button" class="hermes-overlay-tab ${initialTab === 'skills' ? 'active' : ''}" data-otab="skills">Skills Library</button>
                            <button type="button" class="hermes-overlay-tab ${initialTab === 'soul' ? 'active' : ''}" data-otab="soul">Memory & SOUL.md</button>
                            <button type="button" class="hermes-overlay-tab ${initialTab === 'import' ? 'active' : ''}" data-otab="import">Import Config</button>
                        </div>
                    </div>
                    <button type="button" class="icon-btn" id="hermesOverlayClose" aria-label="Close"><i class="fa-solid fa-xmark"></i></button>
                </div>
                <div class="hermes-overlay-body" id="hermesOverlayBody"></div>
            </div>
        `;
        $('#hermesOverlayClose').onclick = closeOverlay;
        host.querySelectorAll('[data-otab]').forEach((btn) => { btn.onclick = () => openSkillsOverlay(btn.dataset.otab); });
        const body = $('#hermesOverlayBody');
        if (initialTab === 'skills') {
            body.innerHTML = `
                <div style="display:flex;gap:8px;flex-wrap:wrap;">
                    <input id="hubSkillQuery" type="text" placeholder="Search skills..." style="flex:1;padding:7px 10px;">
                    <select id="hubSkillStatus" style="padding:7px 10px;"><option value="all">All active</option><option value="published">Published</option><option value="draft">Drafts</option><option value="archived">Archived</option></select>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;min-height:0;flex:1;">
                    <div id="hubSkillsList" style="overflow:auto;border-right:1px solid var(--pa-border);padding-right:12px;"></div>
                    <pre id="hubSkillPreview" style="margin:0;padding:12px;background:var(--pa-panel);border:1px solid var(--pa-border);border-radius:6px;overflow:auto;font-size:12px;white-space:pre-wrap;">Select a skill to inspect SKILL.md</pre>
                </div>
            `;
            const refreshList = async () => {
                const q = $('#hubSkillQuery')?.value || '';
                const status = $('#hubSkillStatus')?.value || 'all';
                const data = await api(`/api/hermes/skills?status=${encodeURIComponent(status)}&q=${encodeURIComponent(q)}`);
                const box = $('#hubSkillsList');
                if (!box) return;
                box.replaceChildren();
                (data.skills || []).forEach((s) => {
                    const row = document.createElement('div');
                    row.className = 'hermes-list-row';
                    row.innerHTML = `<div><strong>${s.pinned ? '★ ' : ''}${esc(s.name)}</strong> <span class="hermes-badge-sm">${esc(s.status)}</span><div style="font-size:11.5px;color:var(--pa-text-secondary);margin-top:3px;">${esc(s.description)}</div></div>`;
                    const acts = document.createElement('div');
                    acts.style.cssText = 'display:flex;gap:4px;flex-wrap:wrap;';
                    const view = document.createElement('button');
                    view.type = 'button'; view.className = 'hermes-strip-btn'; view.textContent = 'View';
                    view.onclick = async () => { const full = await api(`/api/hermes/skills/${encodeURIComponent(s.name)}`); $('#hubSkillPreview').textContent = full.content; };
                    const pin = document.createElement('button');
                    pin.type = 'button'; pin.className = 'hermes-strip-btn'; pin.textContent = s.pinned ? 'Unpin' : 'Pin';
                    pin.onclick = async () => { await api(`/api/hermes/skills/${encodeURIComponent(s.name)}/${s.pinned ? 'unpin' : 'pin'}`, { method: 'POST' }); refreshList(); };
                    acts.append(view, pin);
                    if (s.status === 'draft') {
                        const pub = document.createElement('button');
                        pub.type = 'button'; pub.className = 'hermes-strip-btn'; pub.textContent = 'Publish';
                        pub.onclick = async () => { await api(`/api/hermes/skills/${encodeURIComponent(s.name)}/approve`, { method: 'POST' }); refreshList(); };
                        acts.append(pub);
                    }
                    row.append(acts);
                    box.append(row);
                });
            };
            $('#hubSkillQuery').oninput = refreshList;
            $('#hubSkillStatus').onchange = refreshList;
            await refreshList();
        } else if (initialTab === 'import') {
            body.innerHTML = `
                <div style="display:flex;flex-direction:column;gap:10px;">
                    <h3>Import from Other Agents</h3>
                    <div style="font-size:12px;color:var(--pa-text-secondary);">Non-destructively preview and import memory, identity, and SKILL.md rules (secrets stripped).</div>
                    <div style="display:flex;gap:8px;flex-wrap:wrap;">
                        <select id="impSourceSelect" style="padding:7px 10px;">
                            <option value="claude-code">Claude Code (~/.claude)</option>
                            <option value="codex">Codex CLI (~/.codex)</option>
                            <option value="cursor">Cursor (~/.cursor)</option>
                            <option value="hermes">Hermes (~/.hermes)</option>
                            <option value="openclaw">OpenClaw (~/.openclaw)</option>
                        </select>
                        <input id="impSourceDir" type="text" placeholder="Optional override directory path" style="flex:1;min-width:220px;padding:7px 10px;">
                        <button type="button" class="hermes-strip-btn" id="impPreviewBtn">Dry-Run Preview</button>
                        <button type="button" class="btn-primary" id="impApplyBtn">Apply Import</button>
                    </div>
                    <pre id="impResultBox" style="margin:0;padding:12px;background:var(--pa-panel);border:1px solid var(--pa-border);border-radius:6px;min-height:180px;overflow:auto;font-size:12px;white-space:pre-wrap;">Select a source and run Dry-Run Preview.</pre>
                </div>
            `;
            $('#impPreviewBtn').onclick = async () => {
                const res = await api('/api/import/preview', { method: 'POST', body: JSON.stringify({ source: $('#impSourceSelect').value, source_dir: $('#impSourceDir').value }) });
                $('#impResultBox').textContent = JSON.stringify(res, null, 2);
            };
            $('#impApplyBtn').onclick = async () => {
                const res = await api('/api/import/apply', { method: 'POST', body: JSON.stringify({ source: $('#impSourceSelect').value, source_dir: $('#impSourceDir').value }) });
                $('#impResultBox').textContent = JSON.stringify(res, null, 2);
                window.showToast?.('Import applied');
                await loadInspectorExtras();
            };
        } else {
            const [pData, filesData, ctxData] = await Promise.all([
                api('/api/hermes/personalities'),
                api('/api/hermes/memory/files'),
                api('/api/hermes/context-files').catch(() => ({ files: [] })),
            ]);
            const ctxSummary = (ctxData.files || []).map((f) => `${f.relpath} (${f.chars} chars)`).join(', ') || 'None detected in workspace';
            body.innerHTML = `
                <div><h3 style="margin-bottom:8px;">Active Personality</h3><div id="soulPersonalitiesGrid" style="display:flex;flex-wrap:wrap;gap:6px;"></div></div>
                <div style="font-size:12px;color:var(--pa-text-secondary);">Project Context Files: <code>${esc(ctxSummary)}</code></div>
                <div style="display:flex;gap:8px;">
                    <button type="button" class="hermes-pill active" data-memfile="soul">SOUL.md</button>
                    <button type="button" class="hermes-pill" data-memfile="memory">MEMORY.md</button>
                    <button type="button" class="hermes-pill" data-memfile="user">USER.md</button>
                </div>
                <div style="display:flex;flex-direction:column;gap:8px;flex:1;">
                    <textarea id="soulMdEditor" rows="10" style="width:100%;padding:10px;font-family:var(--font-mono);font-size:12.5px;">${esc(filesData.soul?.content || '')}</textarea>
                    <button id="soulMdSaveBtn" type="button" class="btn-primary" style="align-self:flex-start;">Save File</button>
                </div>
            `;
            let activeMemTarget = 'soul';
            host.querySelectorAll('[data-memfile]').forEach((btn) => {
                btn.onclick = () => {
                    activeMemTarget = btn.dataset.memfile;
                    host.querySelectorAll('[data-memfile]').forEach((b) => b.classList.toggle('active', b === btn));
                    $('#soulMdEditor').value = filesData[activeMemTarget]?.content || '';
                };
            });
            const pGrid = $('#soulPersonalitiesGrid');
            (pData.personalities || []).forEach((p) => {
                const chip = document.createElement('button');
                chip.type = 'button';
                chip.className = 'hermes-pill' + (p.active ? ' active' : '');
                chip.textContent = p.name;
                chip.onclick = async () => {
                    await api('/api/hermes/personality', { method: 'POST', body: JSON.stringify({ name: p.name }) });
                    await loadPersonalities();
                    openSkillsOverlay('soul');
                };
                pGrid.append(chip);
            });
            $('#soulMdSaveBtn').onclick = async () => {
                await api('/api/hermes/memory/files', { method: 'PUT', body: JSON.stringify({ target: activeMemTarget, content: $('#soulMdEditor').value }) });
                window.showToast?.(`Saved ${activeMemTarget.toUpperCase()}.md`);
                await loadInspectorExtras();
            };
        }
    }

    // -----------------------------------------------------------------------
    // Initialization
    // -----------------------------------------------------------------------
    let initialized = false;
    async function init() {
        if (initialized) return;
        initialized = true;
        setupSlashInput();
        renderComposerStrips();
        document.addEventListener('click', (e) => {
            const menu = $('#hermesPersonalityMenu');
            if (menu && !menu.hidden && !e.target.closest('#hermesPersonalityBtn') && !e.target.closest('#hermesPersonalityMenu')) {
                menu.hidden = true;
            }
            const pop = $('#hermesSlashPopover');
            if (pop && !pop.hidden && !e.target.closest('#hermesSlashPopover') && !e.target.closest('#userInput')) {
                hideSlashPopover();
            }
        });
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && state.overlayMode) closeOverlay();
        });
        if (window.privateAgentReady) {
            try { await window.privateAgentReady; } catch { /* ignore */ }
        }
        try {
            const res = await api('/api/hermes/commands');
            if (Array.isArray(res.commands) && res.commands.length) state.commands = res.commands;
        } catch {
            // Retain fallback commands
        }
        await loadPersonalities();
        await refreshContextMeter();
        await loadInspectorExtras();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    window.PrivateAgentHermes = {
        handleSlashCommand,
        refreshContextMeter,
        recordChatContext,
        onModelChanged: refreshContextMeter,
        onTurnFinished: () => { refreshContextMeter(); loadInspectorExtras(); drainNextQueuedPrompt(); },
        togglePersonalityMenu,
        openCommandCenter,
        openKanbanOverlay,
        openSkillsOverlay,
        loadInspectorExtras,
        loadWorkspaceFiles,
        clearStandingGoal: () => setStandingGoal(''),
        clearQueue: () => { state.queue = []; saveQueue(); },
        getStandingGoalPrefix: () => (state.standingGoal ? `[Standing Goal: ${state.standingGoal}]\n\n` : ''),
        addCuratedMemoryFromInspector: async () => {
            const input = $('#detailsCuratedMemoryInput');
            const tgt = $('#detailsCuratedMemoryTarget')?.value || 'memory';
            if (!input || !input.value.trim()) return;
            try {
                await api('/api/hermes/memory', { method: 'POST', body: JSON.stringify({ action: 'add', target: tgt, content: input.value.trim() }) });
                input.value = '';
                await loadInspectorExtras();
            } catch (err) {
                window.showToast?.(err.message);
            }
        },
    };
})();

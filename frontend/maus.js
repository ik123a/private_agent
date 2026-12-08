/* OpenMausBot / MausBot capabilities controller for Private Agent */
(() => {
    'use strict';

    const state = {
        contexts: [],
        activeContext: 'all',
        allBots: [],
        bots: [],
        channels: [],
        triggers: [],
        triggerRuns: [],
        pendingApprovals: [],
        activeTarget: null, // { type: 'bot'|'channel', id: string } | null
        inspectedBotId: 'chief',
        showHiddenBots: false,
        overlayTab: 'triggers',
        overlayOpen: false,
        oneTimeSecrets: {}, // triggerId -> secret shown once after creation/rotation
        recognition: null,
        listening: false,
        speakingBtn: null,
        activeAudio: null,
    };

    const $ = (sel) => document.querySelector(sel);
    const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const safeColor = (v) => (/^#[0-9a-f]{3,8}$/i.test(String(v || '').trim()) ? String(v).trim() : '');
    let overlayReturnFocus = null;

    async function api(url, opts = {}) {
        const res = await fetch(url, {
            headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
            ...opts,
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
        return data;
    }

    function stripMarkdownForSpeech(raw) {
        return String(raw || '')
            .replace(/```[\s\S]*?```/g, ' Code snippet omitted. ')
            .replace(/`([^`]+)`/g, '$1')
            .replace(/!\[[^\]]*\]\([^)]+\)/g, '')
            .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
            .replace(/[#>*_~|-]+/g, ' ')
            .replace(/\s+/g, ' ')
            .trim();
    }

    function stopSpeech() {
        try { window.speechSynthesis?.cancel?.(); } catch { /* ignore */ }
        if (state.activeAudio) {
            try { state.activeAudio.pause(); } catch { /* ignore */ }
            state.activeAudio = null;
        }
        if (state.speakingBtn) {
            state.speakingBtn.classList.remove('maus-speaking-active');
            state.speakingBtn = null;
        }
    }

    async function speakText(text, btn = null) {
        const clean = stripMarkdownForSpeech(text);
        if (!clean) {
            window.showToast?.('Nothing to read aloud');
            return;
        }
        const activeBot = state.activeTarget?.type === 'bot'
            ? state.bots.find((b) => b.id === state.activeTarget.id)
            : state.bots.find((b) => b.id === state.inspectedBotId);
        const profile = activeBot?.voice_profile || 'browser';
        if (profile === 'none') {
            window.showToast?.('Bot voice is muted');
            return;
        }
        if (btn && state.speakingBtn === btn) {
            stopSpeech();
            return;
        }
        stopSpeech();
        if (profile === 'sapi') {
            try {
                if (btn) { btn.classList.add('maus-speaking-active'); state.speakingBtn = btn; }
                const res = await fetch('/api/connectors/voice/synthesize', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ text: clean.slice(0, 1200) }),
                });
                if (res.ok) {
                    const blob = await res.blob();
                    const url = URL.createObjectURL(blob);
                    const audio = new Audio(url);
                    state.activeAudio = audio;
                    audio.onended = () => {
                        URL.revokeObjectURL(url);
                        if (btn) btn.classList.remove('maus-speaking-active');
                        if (state.speakingBtn === btn) state.speakingBtn = null;
                        state.activeAudio = null;
                    };
                    audio.onerror = audio.onended;
                    await audio.play();
                    return;
                }
            } catch { /* fallback to browser speech */ }
        }
        if (!('speechSynthesis' in window) || typeof SpeechSynthesisUtterance === 'undefined') {
            window.showToast?.('Voice playback unavailable in this browser');
            return;
        }
        const utter = new SpeechSynthesisUtterance(clean.slice(0, 4000));
        utter.rate = 1.03;
        if (btn) {
            btn.classList.add('maus-speaking-active');
            state.speakingBtn = btn;
        }
        utter.onend = () => {
            if (btn) btn.classList.remove('maus-speaking-active');
            if (state.speakingBtn === btn) state.speakingBtn = null;
        };
        utter.onerror = utter.onend;
        window.speechSynthesis.speak(utter);
    }

    function speakMessageButton(btn) {
        const msg = btn?.closest('.message');
        const text = msg?.querySelector('.final-response')?.innerText || msg?.querySelector('.message-wrapper')?.innerText || '';
        speakText(text, btn);
    }

    function toggleDictation() {
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        const micBtn = $('#mausMicBtn');
        const input = $('#userInput');
        if (!SpeechRec) {
            window.showToast?.('Voice dictation requires a browser with Web Speech API');
            return;
        }
        if (state.listening && state.recognition) {
            state.recognition.stop();
            state.listening = false;
            micBtn?.classList.remove('active');
            return;
        }
        const rec = new SpeechRec();
        rec.continuous = false;
        rec.interimResults = false;
        rec.lang = 'en-US';
        rec.onresult = (event) => {
            const transcript = Array.from(event.results || []).map((r) => r[0]?.transcript || '').join(' ').trim();
            if (input && transcript) {
                input.value = (input.value ? input.value + ' ' : '') + transcript;
                input.dispatchEvent(new Event('input'));
                input.focus();
            }
        };
        rec.onend = () => {
            state.listening = false;
            micBtn?.classList.remove('active');
        };
        rec.onerror = () => {
            state.listening = false;
            micBtn?.classList.remove('active');
            window.showToast?.('Dictation stopped');
        };
        state.recognition = rec;
        state.listening = true;
        micBtn?.classList.add('active');
        rec.start();
    }

    async function refreshState() {
        try {
            const [data, ctxRes, botsRes] = await Promise.all([
                api('/api/maus/state'),
                api('/api/contexts').catch(() => ({ contexts: [] })),
                api('/api/bots?include_hidden=true').catch(() => ({ bots: [] })),
            ]);
            state.contexts = ctxRes.contexts || [];
            state.allBots = (botsRes.bots && botsRes.bots.length ? botsRes.bots : (data.bots || []));
            state.bots = state.allBots.filter((b) => state.showHiddenBots || !b.hidden);
            state.channels = data.channels || [];
            state.pendingApprovals = data.pending_approvals || [];
            state.triggers = data.triggers || [];
            if (!state.allBots.find((b) => b.id === state.inspectedBotId) && state.allBots[0]) {
                state.inspectedBotId = state.allBots[0].id;
            }
            renderRoster();
            renderTargetBar();
            if (document.getElementById('detailsTabContent-mausbot')?.style.display !== 'none') {
                await loadBotInspector();
            }
        } catch {
            // ignore transient boot error
        }
    }

    function closeContextMenu() {
        document.querySelectorAll('.maus-context-menu').forEach((n) => n.remove());
    }

    function openContextMenu(x, y, items) {
        closeContextMenu();
        const menu = document.createElement('div');
        menu.className = 'maus-context-menu';
        menu.style.left = `${Math.min(x, window.innerWidth - 200)}px`;
        menu.style.top = `${Math.min(y, window.innerHeight - 240)}px`;
        items.forEach((item) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            if (item.danger) btn.className = 'danger';
            btn.innerHTML = `<i class="fa-solid ${esc(item.icon)}"></i><span>${esc(item.label)}</span>`;
            btn.onclick = async (ev) => {
                ev.stopPropagation();
                closeContextMenu();
                await item.onClick();
            };
            menu.append(btn);
        });
        document.body.append(menu);
    }

    function renderRoster() {
        const host = $('#mausRosterList');
        if (!host) return;
        host.replaceChildren();

        if (state.contexts.length) {
            const ctxBar = document.createElement('div');
            ctxBar.className = 'maus-context-bar';
            const allPill = document.createElement('button');
            allPill.type = 'button';
            allPill.className = 'maus-context-pill' + (state.activeContext === 'all' ? ' active' : '');
            allPill.textContent = 'All';
            allPill.onclick = () => { state.activeContext = 'all'; renderRoster(); };
            ctxBar.append(allPill);
            state.contexts.forEach((c) => {
                const pill = document.createElement('button');
                pill.type = 'button';
                pill.className = 'maus-context-pill' + (state.activeContext === c.id ? ' active' : '');
                pill.textContent = c.name;
                pill.onclick = () => { state.activeContext = c.id; renderRoster(); };
                ctxBar.append(pill);
            });
            host.append(ctxBar);
        }

        const hiddenCount = state.allBots.filter((b) => b.hidden).length;
        const botHeader = document.createElement('div');
        botHeader.className = 'maus-group-label';
        botHeader.innerHTML = `<span>Bots (${state.bots.length})</span>${hiddenCount ? `<button type="button" class="maus-mini-btn" id="mausToggleHiddenBtn">${state.showHiddenBots ? 'Hide hidden' : `Hidden (${hiddenCount})`}</button>` : ''}`;
        host.append(botHeader);
        if (hiddenCount) {
            $('#mausToggleHiddenBtn').onclick = () => {
                state.showHiddenBots = !state.showHiddenBots;
                state.bots = state.allBots.filter((b) => state.showHiddenBots || !b.hidden);
                renderRoster();
            };
        }

        state.bots.forEach((bot) => {
            const row = document.createElement('div');
            const isActive = state.activeTarget?.type === 'bot' && state.activeTarget?.id === bot.id;
            row.className = 'maus-contact-row' + (isActive ? ' active' : '');
            row.dataset.mausBot = bot.id;
            const dotColor = bot.status === 'waiting_approval' ? 'var(--pa-warning)' : (bot.status === 'working' ? 'var(--pa-success)' : 'var(--pa-text-secondary)');
            const botTint = safeColor(bot.color);
            const avatarStyle = botTint
                ? `background:color-mix(in srgb, ${esc(botTint)} 18%, var(--pa-surface));color:var(--pa-text);border:1px solid color-mix(in srgb, ${esc(botTint)} 45%, var(--pa-border));`
                : 'background:var(--pa-accent-subtle);color:var(--pa-accent);border:1px solid var(--pa-border);';
            row.innerHTML = `
                <div class="maus-avatar" style="${avatarStyle}">
                    ${esc(bot.avatar_initials)}
                    <span class="maus-avatar-dot" style="background:${dotColor};"></span>
                </div>
                <div class="maus-contact-meta">
                    <div class="maus-contact-name">
                        <span>${esc(bot.name)}</span>
                        ${bot.pinned ? '<i class="fa-solid fa-thumbtack" style="font-size:9px;opacity:0.6;"></i>' : ''}
                    </div>
                    <div class="maus-contact-sub">@${esc(bot.handle || bot.slug)} · ${esc((bot.model_id || '').split('/').pop())}</div>
                </div>
                ${bot.unread_count > 0 ? `<span class="maus-unread-badge">${bot.unread_count}</span>` : ''}
                <button type="button" class="maus-row-more" title="Bot actions" aria-label="Actions for ${esc(bot.name)}">
                    <i class="fa-solid fa-ellipsis"></i>
                </button>
            `;
            row.onclick = async () => {
                if (bot.unread_count > 0) {
                    await api(`/api/bots/${encodeURIComponent(bot.id)}/unread?unread_count=0`, { method: 'POST' }).catch(() => {});
                }
                await openTarget('bot', bot.id);
            };
            const triggerMenu = (e) => {
                e.preventDefault();
                e.stopPropagation();
                openContextMenu(e.clientX || 260, e.clientY || 260, [
                    { icon: 'fa-thumbtack', label: bot.pinned ? 'Unpin bot' : 'Pin bot', onClick: async () => { await api(`/api/bots/${encodeURIComponent(bot.id)}/pin?pinned=${!bot.pinned}`, { method: 'POST' }); await refreshState(); } },
                    { icon: 'fa-envelope', label: bot.unread_count > 0 ? 'Mark read' : 'Mark unread', onClick: async () => { await api(`/api/bots/${encodeURIComponent(bot.id)}/unread?unread_count=${bot.unread_count > 0 ? 0 : 1}`, { method: 'POST' }); await refreshState(); } },
                    { icon: 'fa-sliders', label: 'Edit profile & Computer', onClick: async () => { await inspectBot(bot.id); } },
                    { icon: 'fa-copy', label: 'Duplicate bot', onClick: async () => { await api(`/api/bots/${encodeURIComponent(bot.id)}/duplicate`, { method: 'POST' }); await refreshState(); } },
                    { icon: 'fa-id-badge', label: 'Copy conversation ID', onClick: async () => { try { await navigator.clipboard.writeText(`bot:${bot.id}`); window.showToast?.(`Copied bot:${bot.id}`); } catch { window.showToast?.(`bot:${bot.id}`); } } },
                    { icon: bot.hidden ? 'fa-eye' : 'fa-eye-slash', label: bot.hidden ? 'Unhide bot' : 'Hide bot', onClick: async () => { await api(`/api/bots/${encodeURIComponent(bot.id)}/hide?hidden=${!bot.hidden}`, { method: 'POST' }); if (!bot.hidden && state.activeTarget?.id === bot.id) exitTarget(); await refreshState(); } },
                    { icon: 'fa-file-export', label: 'Export bot.md', onClick: async () => { await exportTemplate('bot', bot.id); } },
                    { icon: 'fa-trash', label: 'Delete bot', danger: true, onClick: async () => { if (!window.confirm(`Delete @${bot.handle || bot.slug}?`)) return; await api(`/api/bots/${encodeURIComponent(bot.id)}`, { method: 'DELETE' }); if (state.activeTarget?.id === bot.id) exitTarget(); await refreshState(); } },
                ]);
            };
            row.oncontextmenu = triggerMenu;
            row.querySelector('.maus-row-more').onclick = triggerMenu;
            host.append(row);
        });

        const visibleChannels = state.channels.filter((ch) => state.activeContext === 'all' || (ch.context_id || 'work') === state.activeContext);
        const chHeader = document.createElement('div');
        chHeader.className = 'maus-group-label';
        chHeader.style.marginTop = '4px';
        chHeader.innerHTML = `<span>Channels (${visibleChannels.length})</span>`;
        host.append(chHeader);

        visibleChannels.forEach((ch) => {
            const row = document.createElement('div');
            const isActive = state.activeTarget?.type === 'channel' && state.activeTarget?.id === ch.id;
            row.className = 'maus-contact-row' + (isActive ? ' active' : '');
            row.dataset.mausChannel = ch.id;
            const rule = ch.responder_rule || ch.responder_mode;
            row.innerHTML = `
                <div class="maus-avatar maus-channel-avatar" style="background:var(--pa-accent-subtle);color:var(--pa-accent);border:1px solid color-mix(in srgb, var(--pa-accent) 40%, var(--pa-border));border-radius:8px;">#</div>
                <div class="maus-contact-meta">
                    <div class="maus-contact-name"><span>${esc(ch.name)}</span></div>
                    <div class="maus-contact-sub">${esc(ch.department)} · ${esc(rule)}</div>
                </div>
                <button type="button" class="maus-row-more" title="Channel actions" aria-label="Actions for ${esc(ch.name)}">
                    <i class="fa-solid fa-ellipsis"></i>
                </button>
            `;
            row.onclick = () => openTarget('channel', ch.id);
            const triggerChMenu = (e) => {
                e.preventDefault();
                e.stopPropagation();
                openContextMenu(e.clientX || 260, e.clientY || 320, [
                    { icon: 'fa-shuffle', label: `Routing: ${rule === 'auto' ? 'Switch to @Mention' : 'Switch to Auto'}`, onClick: async () => { await api(`/api/channels/${encodeURIComponent(ch.id)}`, { method: 'PATCH', body: JSON.stringify({ responder_rule: rule === 'auto' ? 'mentions_only' : 'auto' }) }); await refreshState(); } },
                    { icon: 'fa-id-badge', label: 'Copy channel ID', onClick: async () => { try { await navigator.clipboard.writeText(ch.id); window.showToast?.(`Copied ${ch.id}`); } catch { window.showToast?.(ch.id); } } },
                    { icon: 'fa-file-export', label: 'Export team.md', onClick: async () => { await exportTemplate('channel', ch.id); } },
                    { icon: 'fa-trash', label: 'Delete channel', danger: true, onClick: async () => { if (!window.confirm(`Delete ${ch.name}?`)) return; await api(`/api/channels/${encodeURIComponent(ch.id)}`, { method: 'DELETE' }); if (state.activeTarget?.id === ch.id) exitTarget(); await refreshState(); } },
                ]);
            };
            row.oncontextmenu = triggerChMenu;
            row.querySelector('.maus-row-more').onclick = triggerChMenu;
            host.append(row);
        });
    }

    function botModelOptions(bot) {
        const models = (window.availableModels || []).filter(model => !model.chat_only);
        return Array.from(new Set([bot.model_id, ...models.map(m => m.id || m)].filter(Boolean)));
    }

    function renderTargetBar() {
        const bar = $('#mausTargetBar');
        if (!bar) return;
        if (!state.activeTarget) {
            bar.hidden = true;
            return;
        }
        bar.hidden = false;
        if (state.activeTarget.type === 'bot') {
            const bot = state.bots.find((b) => b.id === state.activeTarget.id);
            if (!bot) { bar.hidden = true; return; }
            const mergedOptions = botModelOptions(bot);
            const optsHtml = mergedOptions.map((mid) => `<option value="${esc(mid)}"${mid === bot.model_id ? ' selected' : ''}>${esc(mid)}</option>`).join('');
            const targetTint = safeColor(bot.color);
            const targetAvatarStyle = targetTint
                ? `background:color-mix(in srgb, ${esc(targetTint)} 18%, var(--pa-surface));color:var(--pa-text);border:1px solid color-mix(in srgb, ${esc(targetTint)} 45%, var(--pa-border));`
                : 'background:var(--pa-accent-subtle);color:var(--pa-accent);border:1px solid var(--pa-border);';
            bar.innerHTML = `
                <div class="maus-target-bar-left">
                    <div class="maus-avatar" style="${targetAvatarStyle}">${esc(bot.avatar_initials)}</div>
                    <div>
                        <div style="font-weight:600;color:var(--pa-text);">${esc(bot.name)} <span style="font-weight:400;opacity:0.65;">@${esc(bot.slug)}</span></div>
                        <div style="font-size:11px;color:var(--pa-text-secondary);">${esc(bot.tagline || bot.computer_mode)}</div>
                    </div>
                </div>
                <div class="maus-target-bar-right">
                    <select id="mausTargetModelSelect" class="maus-select" style="width:auto;max-width:210px;padding:3px 8px;font-size:11px;" aria-label="Per-bot model picker">${optsHtml}</select>
                    <span class="maus-chip"><i class="fa-solid fa-desktop"></i> ${esc(bot.computer_mode.replace('_', ' '))}</span>
                    <span class="maus-chip"><i class="fa-solid fa-shield-halved"></i> ${esc(bot.access_mode)}</span>
                    <button type="button" class="maus-mini-btn" id="mausInspectBotBtn"><i class="fa-solid fa-sliders"></i> Bot Panel</button>
                    <button type="button" class="maus-mini-btn" id="mausExitTargetBtn">Default Chat</button>
                </div>
            `;
            $('#mausTargetModelSelect').onchange = async (e) => {
                await api(`/api/bots/${encodeURIComponent(bot.id)}/model`, { method: 'POST', body: JSON.stringify({ model_id: e.target.value }) });
                window.showToast?.(`Switched @${bot.slug} model`);
                await refreshState();
                await loadActiveThread();
            };
            $('#mausInspectBotBtn').onclick = () => inspectBot(bot.id);
            $('#mausExitTargetBtn').onclick = exitTarget;
        } else {
            const ch = state.channels.find((c) => c.id === state.activeTarget.id);
            if (!ch) { bar.hidden = true; return; }
            bar.innerHTML = `
                <div class="maus-target-bar-left">
                    <div class="maus-avatar maus-channel-avatar" style="background:var(--pa-accent-subtle);color:var(--pa-accent);border:1px solid color-mix(in srgb, var(--pa-accent) 40%, var(--pa-border));border-radius:8px;">#</div>
                    <div>
                        <div style="font-weight:600;color:var(--pa-text);">${esc(ch.name)} <span class="maus-chip" style="margin-left:6px;">${esc(ch.department)}</span></div>
                        <div style="font-size:11px;color:var(--pa-text-secondary);">${esc(ch.instructions || 'Team channel — use @slug or Auto routing')}</div>
                    </div>
                </div>
                <div class="maus-target-bar-right">
                    <select id="mausChannelResponderSelect" class="maus-select" style="width:auto;padding:3px 8px;font-size:11px;" aria-label="Channel responder mode">
                        <option value="auto"${ch.responder_mode === 'auto' ? ' selected' : ''}>Routing: Auto</option>
                        <option value="mention"${ch.responder_mode === 'mention' ? ' selected' : ''}>Routing: @Mention</option>
                        <option value="manual"${ch.responder_mode === 'manual' ? ' selected' : ''}>Routing: Lead</option>
                    </select>
                    <button type="button" class="maus-mini-btn" id="mausExportChannelBtn"><i class="fa-solid fa-file-export"></i> Share</button>
                    <button type="button" class="maus-mini-btn" id="mausExitTargetBtn">Default Chat</button>
                </div>
            `;
            $('#mausChannelResponderSelect').onchange = async (e) => {
                const map = { auto: 'auto', mention: 'mentions_only', manual: 'lead' };
                await api(`/api/channels/${encodeURIComponent(ch.id)}`, { method: 'PATCH', body: JSON.stringify({ responder_rule: map[e.target.value] || 'auto' }) });
                await refreshState();
            };
            $('#mausExportChannelBtn').onclick = () => exportTemplate('channel', ch.id);
            $('#mausExitTargetBtn').onclick = exitTarget;
        }
    }

    function buildCardHtml(msg) {
        const p = msg.card_payload || {};
        if (msg.card_type === 'approval') {
            const isPending = p.status === 'pending';
            return `
                <div class="maus-card approval" data-approval-id="${esc(p.id)}">
                    <div class="maus-card-title">
                        <span><i class="fa-solid fa-shield-halved"></i> ${esc(p.title || msg.content)}</span>
                        <span class="maus-chip">${esc(p.status || 'pending')}</span>
                    </div>
                    ${p.detail ? `<div class="maus-card-detail">${esc(p.detail)}</div>` : ''}
                    ${isPending ? `
                    <div class="maus-card-actions">
                        <button type="button" class="maus-btn primary" data-decide="allow" data-aid="${esc(p.id)}">Allow Once</button>
                        <button type="button" class="maus-btn" data-decide="always_allow" data-aid="${esc(p.id)}">Always Allow</button>
                        <button type="button" class="maus-btn danger" data-decide="deny" data-aid="${esc(p.id)}">Deny</button>
                    </div>` : `<div style="font-size:11.5px;opacity:0.75;">Decision recorded: <strong>${esc(p.status)}</strong></div>`}
                </div>
            `;
        }
        if (msg.card_type === 'question') {
            const isPending = p.status === 'pending';
            return `
                <div class="maus-card approval" data-approval-id="${esc(p.id)}">
                    <div class="maus-card-title">
                        <span><i class="fa-solid fa-circle-question"></i> ${esc(p.title || msg.content)}</span>
                        <span class="maus-chip">${esc(p.status || 'pending')}</span>
                    </div>
                    ${p.detail ? `<div style="font-size:12px;color:var(--pa-text-secondary);">${esc(p.detail)}</div>` : ''}
                    ${isPending ? `
                    <div style="display:flex;gap:6px;">
                        <input type="text" class="maus-input" id="mausQuestionInput-${esc(p.id)}" placeholder="Type your answer...">
                        <button type="button" class="maus-btn primary" data-decide="answer" data-aid="${esc(p.id)}">Answer</button>
                    </div>` : `<div style="font-size:12px;">Answer: <strong>${esc(p.answer || '')}</strong></div>`}
                </div>
            `;
        }
        if (msg.card_type === 'trigger' || msg.card_type === 'trigger_run') {
            const tid = p.trigger_id || p.id;
            return `
                <div class="maus-card trigger">
                    <div class="maus-card-title">
                        <span><i class="fa-solid fa-bolt"></i> ${esc(p.name || 'Trigger Activity')}</span>
                        <span class="maus-chip">${esc(p.status || (p.enabled === false ? 'paused' : 'active'))}</span>
                    </div>
                    <div style="font-size:12px;color:var(--pa-text-secondary);">${esc(msg.content)}</div>
                    ${tid ? `
                    <div class="maus-card-actions">
                        <button type="button" class="maus-btn" data-trigger-run="${esc(tid)}">Run Now</button>
                        <button type="button" class="maus-btn" data-trigger-toggle="${esc(tid)}">${p.enabled === false ? 'Resume' : 'Pause'}</button>
                        <button type="button" class="maus-btn danger" data-trigger-del="${esc(tid)}">Undo / Delete</button>
                    </div>` : ''}
                </div>
            `;
        }
        return '';
    }

    function renderThreadMessage(msg) {
        if (typeof window.appendMessage !== 'function') return;
        if (msg.card_type) {
            const el = window.appendMessage(buildCardHtml(msg), 'agent', true, msg.model_id || null);
            const hdrName = el?.querySelector('.message-sender-name');
            const senderTint = safeColor(msg.sender_color);
            if (hdrName) {
                hdrName.textContent = msg.sender_name || 'Bot';
                hdrName.classList.add('maus-sender-name');
                hdrName.style.color = senderTint ? `color-mix(in srgb, ${senderTint} 45%, var(--pa-text))` : 'var(--pa-accent)';
            }
            return;
        }
        if (msg.role === 'user') {
            window.appendMessage(msg.content, 'user', false, null, null);
            return;
        }
        let bodyContent = (msg.content || '').replace(/<think\b[^>]*>[\s\S]*?(?:<\/think\s*>|$)/gi, '').trim();
        const approach = msg.card_payload?.approach;
        const approachHtml = typeof approach === 'string' && approach ? window.chatApproachMarkup?.(approach) || '' : '';
        let whoHtml = '';
        const whoIdx = bodyContent.indexOf('### Who did what');
        if (whoIdx >= 0) {
            const whoMd = bodyContent.slice(whoIdx + '### Who did what'.length).trim();
            bodyContent = bodyContent.slice(0, whoIdx).trim();
            const whoParsed = window.marked ? window.marked.parse(whoMd) : `<pre>${esc(whoMd)}</pre>`;
            const whoSafe = window.DOMPurify ? window.DOMPurify.sanitize(whoParsed) : whoParsed;
            whoHtml = `<details class="maus-who-did-what"><summary><i class="fa-solid fa-users-gear"></i> Who did what</summary><div class="maus-who-body">${whoSafe}</div></details>`;
        }
        const rendered = window.marked ? window.marked.parse(bodyContent) : `<pre>${esc(bodyContent)}</pre>`;
        const safe = window.DOMPurify ? window.DOMPurify.sanitize(rendered) : rendered;
        const el = window.appendMessage(`${approachHtml}<div class="final-response">${safe}${whoHtml}</div>`, 'agent', true, msg.model_id || null);
        const hdrName = el?.querySelector('.message-sender-name');
        const avatar = el?.querySelector('.avatar');
        const senderTint = safeColor(msg.sender_color);
        if (hdrName) {
            hdrName.textContent = `${msg.sender_name || 'Bot'} (${(msg.model_id || '').split('/').pop() || 'NIM'})`;
            hdrName.classList.add('maus-sender-name');
            hdrName.style.color = senderTint ? `color-mix(in srgb, ${senderTint} 45%, var(--pa-text))` : 'var(--pa-accent)';
        }
        if (avatar) {
            const initials = (msg.sender_name || 'MB').split(/\s+/).map((s) => s[0]).join('').slice(0, 2).toUpperCase();
            avatar.textContent = initials || 'MB';
            avatar.classList.add('maus-sender-avatar');
            avatar.style.background = senderTint ? `color-mix(in srgb, ${senderTint} 18%, var(--pa-surface))` : 'var(--pa-accent-subtle)';
            avatar.style.color = 'var(--pa-text)';
            avatar.style.borderColor = senderTint ? `color-mix(in srgb, ${senderTint} 45%, var(--pa-border))` : 'var(--pa-border)';
            avatar.style.fontWeight = '700';
            avatar.style.fontSize = '12px';
        }
    }

    async function loadActiveThread() {
        if (!state.activeTarget) return;
        const threadKey = `${state.activeTarget.type}:${state.activeTarget.id}`;
        const data = await api(`/api/maus/threads/${encodeURIComponent(threadKey)}`);
        const box = $('#messages');
        if (!box) return;
        box.replaceChildren();
        const messages = data.messages || [];
        if (!messages.length) {
            const label = state.activeTarget.type === 'bot' ? `@${state.activeTarget.id}` : `#${state.activeTarget.id}`;
            window.appendMessage(`Started direct workspace thread with **${label}**. Type a message, use \`@slug\` to route, or ask to create triggers/approvals.`, 'agent', false);
        } else {
            messages.forEach(renderThreadMessage);
        }
        window.PrivateAgentHermes?.refreshContextMeter?.();
    }

    async function openTarget(type, id) {
        window.switchTab?.('chat');
        state.activeTarget = { type, id };
        if (type === 'bot') state.inspectedBotId = id;
        renderRoster();
        renderTargetBar();
        await loadActiveThread();
        if (type === 'bot') await loadBotInspector();
    }

    function exitTarget() {
        if (!state.activeTarget) return;
        state.activeTarget = null;
        renderRoster();
        renderTargetBar();
    }

    async function sendToActiveTarget(text) {
        if (!state.activeTarget) return;
        const input = $('#userInput');
        if (input) {
            input.value = '';
            input.style.height = 'auto';
        }
        window.appendMessage?.(text, 'user', false, null, null);
        const loading = window.appendMessage?.('Request in progress.', 'agent', false, null);
        const status = loading?.querySelector('.message-wrapper');
        if (status) {
            status.textContent = 'Thinking…';
            status.classList.add('chat-progress-status');
            status.setAttribute('role', 'status');
        }
        try {
            if (state.activeTarget.type === 'channel') {
                const chId = state.activeTarget.id;
                const postRes = await api(`/api/channels/${encodeURIComponent(chId)}/messages`, {
                    method: 'POST',
                    body: JSON.stringify({ body_md: text, wait: false, include_approach: true }),
                });
                const seenIds = new Set();
                const attemptBuf = {};
                await new Promise((resolve) => {
                    const es = new EventSource(`/api/channels/${encodeURIComponent(chId)}/stream`);
                    es.onmessage = (evt) => {
                        try {
                            const ev = JSON.parse(evt.data);
                            if (seenIds.has(ev.id)) return;
                            seenIds.add(ev.id);
                            if (ev.type === 'model_token' && ev.payload?.attempt_id) {
                                attemptBuf[ev.payload.attempt_id] = (attemptBuf[ev.payload.attempt_id] || '') + (ev.payload.text || '');
                                const wrap = loading?.querySelector('.message-wrapper');
                                if (wrap) {
                                    wrap.className = 'message-wrapper maus-provisional-delta';
                                    wrap.textContent = attemptBuf[ev.payload.attempt_id];
                                }
                            } else if (ev.type === 'run_completed' || ev.type === 'run_failed' || ev.type === 'run_blocked') {
                                // Check when stream closes
                            }
                        } catch { /* ignore */ }
                    };
                    es.onerror = () => {
                        es.close();
                        resolve();
                    };
                });
                loading?.remove();
                if (postRes.route_reason) {
                    const who = (postRes.responders || []).map((r) => `@${r.handle || r.slug}`).join(', ');
                    window.showToast?.(`Channel route (${postRes.route_reason}): ${who}`);
                }
                await loadActiveThread();
                await refreshState();
                return;
            }
            const res = await api('/api/maus/send', {
                method: 'POST',
                body: JSON.stringify({
                    target_type: state.activeTarget.type,
                    target_id: state.activeTarget.id,
                    message: text,
                    include_approach: true,
                }),
            });
            loading?.remove();
            (res.bot_messages || []).forEach(renderThreadMessage);
            await loadActiveThread();
            await refreshState();
        } catch (err) {
            loading?.remove();
            window.appendMessage?.(`MausBot error: ${err.message}`, 'agent', false);
        }
    }

    async function inspectBot(botId) {
        state.inspectedBotId = botId;
        const panel = $('#detailsPanel');
        if (panel && panel.classList.contains('collapsed')) {
            window.toggleDetailsPanel?.();
        }
        window.switchDetailsTab?.('mausbot');
        await loadBotInspector();
    }

    async function loadBotInspector() {
        const box = $('#detailsMausBotBox');
        if (!box) return;
        const bot = state.bots.find((b) => b.id === state.inspectedBotId) || state.bots[0];
        if (!bot) {
            box.innerHTML = '<div style="font-size:12px;color:var(--pa-text-secondary);">No bots configured.</div>';
            return;
        }
        let comp = { workspace_dir: '.', entries: [] };
        let allConnectors = [];
        try {
            const [cRes, connRes] = await Promise.all([
                api(`/api/maus/bots/${encodeURIComponent(bot.id)}/computer`),
                api('/api/connectors').catch(() => ({ connectors: [] })),
            ]);
            comp = cRes;
            allConnectors = connRes.connectors || [];
        } catch { /* ignore */ }
        const modelOptions = botModelOptions(bot);
        const botSelect = state.bots.map((b) => `<option value="${esc(b.id)}"${b.id === bot.id ? ' selected' : ''}>${esc(b.name)} (@${esc(b.slug)})</option>`).join('');
        const modelSelect = modelOptions.map((mid) => `<option value="${esc(mid)}"${mid === bot.model_id ? ' selected' : ''}>${esc(mid)}</option>`).join('');
        const filesHtml = (comp.entries || []).slice(0, 14).map((e) => `<div style="font-size:11px;font-family:monospace;">${e.is_dir ? '[dir]' : 'file'} ${esc(e.name)}</div>`).join('') || '<div style="font-size:11px;opacity:0.65;">Empty workspace</div>';
        const enabledConn = new Set(Array.isArray(bot.enabled_connectors) ? bot.enabled_connectors : []);
        const connHtml = allConnectors.map((c) => `
            <label class="maus-connector-chip">
                <input type="checkbox" class="inspBotConnectorCb" value="${esc(c.id)}"${enabledConn.has(c.id) ? ' checked' : ''}>
                <span>${esc(c.name)}</span>
                <span class="maus-chip">${c.configured ? 'ready' : 'key unset'}</span>
            </label>
        `).join('') || '<span style="font-size:11px;opacity:0.65;">No connectors registered.</span>';
        const voiceProfile = bot.voice_profile || 'browser';
        box.innerHTML = `
            <div style="display:flex;flex-direction:column;gap:10px;">
                <div>
                    <div class="details-section-title">Selected Bot</div>
                    <select id="inspBotSelector" class="maus-select">${botSelect}</select>
                </div>
                <div>
                    <div class="details-section-title">Model Brain</div>
                    <select id="inspBotModel" class="maus-select">${modelSelect}</select>
                </div>
                <div class="maus-field-row">
                    <div>
                        <div class="details-section-title">Computer &amp; Terminal</div>
                        <select id="inspBotComputer" class="maus-select">
                            <option value="host_workspace"${bot.computer_mode === 'host_workspace' ? ' selected' : ''}>Host Workspace (PowerShell)</option>
                            <option value="isolated_sandbox"${bot.computer_mode === 'isolated_sandbox' ? ' selected' : ''}>Isolated Sandbox</option>
                            <option value="browser_viewport"${bot.computer_mode === 'browser_viewport' ? ' selected' : ''}>Browser Viewport</option>
                            <option value="powershell"${bot.computer_mode === 'powershell' ? ' selected' : ''}>Terminal: Windows PowerShell</option>
                            <option value="docker"${bot.computer_mode === 'docker' ? ' selected' : ''}>Terminal: Docker Container</option>
                            <option value="wsl"${bot.computer_mode === 'wsl' ? ' selected' : ''}>Terminal: WSL2 Linux</option>
                            <option value="ssh"${bot.computer_mode === 'ssh' ? ' selected' : ''}>Terminal: Remote SSH</option>
                        </select>
                    </div>
                    <div>
                        <div class="details-section-title">Access Policy</div>
                        <select id="inspBotAccess" class="maus-select">
                            <option value="ask"${bot.access_mode === 'ask' ? ' selected' : ''}>Ask (Approvals)</option>
                            <option value="full_access"${bot.access_mode === 'full_access' ? ' selected' : ''}>Full Access</option>
                            <option value="read_only"${bot.access_mode === 'read_only' ? ' selected' : ''}>Read-Only</option>
                        </select>
                    </div>
                </div>
                <div>
                    <div class="details-section-title">Voice Profile</div>
                    <select id="inspBotVoice" class="maus-select">
                        <option value="browser"${voiceProfile === 'browser' ? ' selected' : ''}>Browser Web Speech</option>
                        <option value="sapi"${voiceProfile === 'sapi' ? ' selected' : ''}>Windows SAPI</option>
                        <option value="openai"${voiceProfile === 'openai' ? ' selected' : ''}>OpenAI Voice</option>
                        <option value="elevenlabs"${voiceProfile === 'elevenlabs' ? ' selected' : ''}>ElevenLabs</option>
                        <option value="none"${voiceProfile === 'none' ? ' selected' : ''}>Muted</option>
                    </select>
                </div>
                <div>
                    <div class="details-section-title">Connected Apps</div>
                    <div style="display:flex;gap:6px;flex-wrap:wrap;" id="inspConnectorsGrid">${connHtml}</div>
                </div>
                <div class="maus-computer-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                        <div class="details-section-title" style="margin:0;">Computer Preview (${esc(bot.computer_mode)})</div>
                        <button type="button" class="maus-mini-btn" id="inspRefreshComputerBtn"><i class="fa-solid fa-rotate"></i> Refresh</button>
                    </div>
                    <div class="maus-card-detail" style="max-height:110px;overflow:auto;">${esc(comp.workspace_dir)}\n---\n${filesHtml}</div>
                </div>
                <div>
                    <div class="details-section-title">Bot Plaintext Memory</div>
                    <textarea id="inspBotMemory" rows="4" class="maus-textarea">${esc(bot.memory_notes || '')}</textarea>
                    <div style="display:flex;gap:6px;margin-top:6px;">
                        <button type="button" class="maus-btn primary" id="inspSaveBotBtn">Save Bot Settings</button>
                        <button type="button" class="maus-btn" id="inspExportBotBtn">Export .md</button>
                    </div>
                </div>
            </div>
        `;
        $('#inspBotSelector').onchange = async (e) => {
            state.inspectedBotId = e.target.value;
            await loadBotInspector();
        };
        $('#inspRefreshComputerBtn').onclick = () => loadBotInspector();
        $('#inspSaveBotBtn').onclick = async () => {
            const selectedConnectors = [...document.querySelectorAll('.inspBotConnectorCb:checked')].map((el) => el.value);
            await api(`/api/bots/${encodeURIComponent(bot.id)}`, {
                method: 'PATCH',
                body: JSON.stringify({
                    model_id: $('#inspBotModel').value,
                    computer_backend: $('#inspBotComputer').value,
                    access_mode: $('#inspBotAccess').value,
                    voice_profile: $('#inspBotVoice').value,
                    enabled_connectors: selectedConnectors,
                    memory_notes: $('#inspBotMemory').value,
                    channel_id: state.activeTarget?.type === 'channel' ? state.activeTarget.id : null,
                }),
            });
            window.showToast?.(`Saved @${bot.slug}`);
            if (state.activeTarget) await loadActiveThread();
            await refreshState();
        };
        $('#inspExportBotBtn').onclick = () => exportTemplate('bot', bot.id);
    }

    async function exportTemplate(kind, id) {
        const res = await api(`/api/maus/${kind === 'channel' ? 'channels' : 'bots'}/${encodeURIComponent(id)}/export`);
        await openOverlay('playbooks', { exported: res });
    }

    async function openOverlay(tab = 'triggers', extra = {}) {
        if (!state.overlayOpen && document.activeElement && !$('#mausOverlay')?.contains(document.activeElement)) {
            overlayReturnFocus = document.activeElement;
        }
        state.overlayTab = tab;
        state.overlayOpen = true;
        const wrap = $('#mausOverlay');
        if (!wrap) return;
        wrap.hidden = false;
        await renderOverlay(extra);
        $('#mausOverlayClose')?.focus();
    }

    function closeOverlay() {
        state.overlayOpen = false;
        const wrap = $('#mausOverlay');
        if (wrap) wrap.hidden = true;
        if (overlayReturnFocus?.isConnected) {
            overlayReturnFocus.focus();
        }
        overlayReturnFocus = null;
    }

    async function renderOverlay(extra = {}) {
        const body = $('#mausOverlayBody');
        if (!body) return;
        document.querySelectorAll('.maus-overlay-tab').forEach((btn) => {
            btn.classList.toggle('active', btn.dataset.mausTab === state.overlayTab);
        });

        if (state.overlayTab === 'triggers') {
            const data = await api('/api/maus/triggers');
            state.triggers = data.triggers || [];
            state.triggerRuns = data.runs || [];
            const botOpts = state.bots.map((b) => `<option value="${esc(b.id)}">@${esc(b.slug)} (${esc(b.name)})</option>`).join('');
            const trigRows = state.triggers.map((t) => {
                const secret = state.oneTimeSecrets[t.id];
                return `
                    <div class="maus-card trigger">
                        <div class="maus-card-title">
                            <span>${esc(t.name)} <span class="maus-chip">${esc(t.kind)}</span> <span class="maus-chip">@${esc(t.bot_id)}</span></span>
                            <span class="maus-chip">${t.enabled ? 'active' : 'paused'} · ${t.run_count} runs</span>
                        </div>
                        <div style="font-size:12px;color:var(--pa-text-secondary);">${esc(t.prompt)}</div>
                        ${t.kind === 'webhook' ? `<div class="maus-card-detail">Endpoint: POST ${esc(location.origin)}/api/maus/hooks/${esc(t.webhook_slug)}${secret ? `\nOne-Time Secret (copy now): ${esc(secret)}` : '\nHeader: Authorization: Bearer <webhook_secret>'}</div>` : ''}
                        <div class="maus-card-actions">
                            <button type="button" class="maus-btn" data-trigger-run="${esc(t.id)}">Run Now</button>
                            <button type="button" class="maus-btn" data-trigger-toggle="${esc(t.id)}">${t.enabled ? 'Pause' : 'Resume'}</button>
                            ${t.kind === 'webhook' ? `<button type="button" class="maus-btn" data-trigger-rotate="${esc(t.id)}">Rotate Secret</button>` : ''}
                            <button type="button" class="maus-btn danger" data-trigger-del="${esc(t.id)}">Delete</button>
                        </div>
                    </div>
                `;
            }).join('') || '<div style="font-size:12px;opacity:0.7;">No triggers created yet.</div>';
            const runsHtml = state.triggerRuns.slice(0, 8).map((r) => `<div style="font-size:11.5px;border-bottom:1px solid var(--pa-border);padding:4px 0;">[${esc(r.source)}] <strong>${esc(r.status)}</strong> — ${esc(r.summary)}</div>`).join('') || '<div style="font-size:11.5px;opacity:0.65;">No trigger deliveries yet.</div>';

            body.innerHTML = `
                <div class="maus-card">
                    <div class="maus-card-title"><span>Create Schedule or Webhook Trigger</span></div>
                    <div class="maus-field-row">
                        <input id="trgNewName" class="maus-input" placeholder="Trigger name (e.g. Morning Brief)">
                        <select id="trgNewKind" class="maus-select">
                            <option value="schedule">Interval Schedule</option>
                            <option value="webhook">Incoming Webhook</option>
                        </select>
                        <select id="trgNewBot" class="maus-select">${botOpts}</select>
                        <input id="trgNewInterval" type="number" class="maus-input" min="5" max="1440" value="60" placeholder="Minutes">
                    </div>
                    <textarea id="trgNewPrompt" rows="2" class="maus-textarea" placeholder="Prompt executed when triggered..."></textarea>
                    <div><button type="button" class="maus-btn primary" id="trgCreateBtn">Create Trigger</button></div>
                </div>
                <div>${trigRows}</div>
                <div class="maus-card"><div class="maus-card-title"><span>Recent Trigger Receipts</span></div>${runsHtml}</div>
            `;
            $('#trgCreateBtn').onclick = async () => {
                const name = $('#trgNewName').value.trim();
                const prompt = $('#trgNewPrompt').value.trim();
                if (!name || !prompt) return window.showToast?.('Name and prompt are required');
                const res = await api('/api/maus/triggers', {
                    method: 'POST',
                    body: JSON.stringify({
                        name,
                        kind: $('#trgNewKind').value,
                        bot_id: $('#trgNewBot').value,
                        interval_minutes: parseInt($('#trgNewInterval').value || '60', 10) || 60,
                        prompt,
                    }),
                });
                if (res.trigger?.one_time_secret) {
                    state.oneTimeSecrets[res.trigger.id] = res.trigger.one_time_secret;
                }
                await refreshState();
                await renderOverlay();
            };
            return;
        }

        if (state.overlayTab === 'playbooks') {
            const exported = extra.exported;
            const pkgData = await api('/api/packages').catch(() => ({ packages: [] }));
            const pkgCards = (pkgData.packages || []).map((pkg) => `
                <div class="maus-card" data-package-card="${esc(pkg.id)}">
                    <div class="maus-card-title">
                        <span>${esc(pkg.name)} <span class="maus-chip">${esc(pkg.department)}</span></span>
                        <span class="maus-chip">${pkg.bot_count} bots</span>
                    </div>
                    <div style="font-size:11.5px;color:var(--pa-text-secondary);">${(pkg.bots || []).map((b) => `@${esc(b.slug)}`).join(' · ')}</div>
                    <div class="maus-card-actions">
                        <button type="button" class="maus-btn ${pkg.installed ? '' : 'primary'}" data-install-package="${esc(pkg.id)}"${pkg.installed ? ' disabled' : ''}>${pkg.installed ? 'Installed' : 'Install Team Package'}</button>
                    </div>
                </div>
            `).join('');
            const samplePlaybook = `---\nformat: botmrr-markdown-v2\nkind: team\nname: Launch Ops\ndepartment: Growth\nchief: planner\nresponder_mode: auto\nbots:\n  - slug: planner\n    name: Launch Planner\n    tagline: Coordinates release checklists\n    computer_mode: host_workspace\n  - slug: auditor\n    name: QA Auditor\n    tagline: Verifies builds and regression tests\n    computer_mode: isolated_sandbox\nroutines:\n  - name: Daily Launch Check\n    bot: auditor\n    interval_minutes: 120\n    prompt: Review workspace test readiness\n---\n# Launch Ops Playbook\nCoordinate release prep safely.`;
            body.innerHTML = `
                <div class="maus-card">
                    <div class="maus-card-title"><span>Curated Team Packages (Local-First)</span></div>
                    <div id="pkgCatalogGrid" style="display:flex;flex-direction:column;gap:8px;">${pkgCards || '<div style="font-size:12px;opacity:0.7;">No team packages found.</div>'}</div>
                </div>
                ${exported ? `
                <div class="maus-card trigger">
                    <div class="maus-card-title">
                        <span>Exported ${esc(exported.filename)}</span>
                        <span class="maus-chip">${exported.secrets_redacted} secrets scrubbed</span>
                    </div>
                    <textarea id="pbExportText" rows="8" class="maus-textarea" readonly>${esc(exported.markdown)}</textarea>
                    <div class="maus-card-actions">
                        <button type="button" class="maus-btn primary" id="pbDownloadExportBtn">Download ${esc(exported.filename)}</button>
                    </div>
                </div>` : ''}
                <div class="maus-card">
                    <div class="maus-card-title"><span>Import Portable Bot / Team Playbook (.md)</span></div>
                    <textarea id="pbImportText" rows="9" class="maus-textarea" placeholder="Paste BotMRR Markdown v2 (team.md or bot.md)...">${esc(samplePlaybook)}</textarea>
                    <div class="maus-card-actions">
                        <button type="button" class="maus-btn" id="pbPreviewBtn">Preview Playbook</button>
                        <button type="button" class="maus-btn primary" id="pbImportBtn">Install Team / Bot</button>
                    </div>
                    <div id="pbPreviewBox"></div>
                </div>
            `;
            if (exported && $('#pbDownloadExportBtn')) {
                $('#pbDownloadExportBtn').onclick = () => {
                    const blob = new Blob([exported.markdown], { type: 'text/markdown' });
                    const a = document.createElement('a');
                    a.href = URL.createObjectURL(blob);
                    a.download = exported.filename;
                    a.click();
                };
            }
            body.querySelectorAll('[data-install-package]').forEach((btn) => {
                btn.onclick = async () => {
                    const pid = btn.dataset.installPackage;
                    const res = await api(`/api/packages/${encodeURIComponent(pid)}/install`, { method: 'POST' });
                    window.showToast?.(res.already_installed ? 'Team package already installed' : `Installed ${(res.created_bots || []).length} teammate(s)`);
                    await refreshState();
                    await renderOverlay();
                };
            });
            $('#pbPreviewBtn').onclick = async () => {
                const prev = await api('/api/maus/playbooks/preview', {
                    method: 'POST',
                    body: JSON.stringify({ markdown: $('#pbImportText').value }),
                });
                $('#pbPreviewBox').innerHTML = `
                    <div class="maus-card">
                        <div class="maus-card-title"><span>Preview: ${esc(prev.name)} (${esc(prev.kind)})</span><span class="maus-chip">${prev.secrets_redacted} secrets scrubbed</span></div>
                        <div style="font-size:12px;">Bots: ${(prev.bots || []).map((b) => `@${esc(b.slug)}`).join(', ')} · Paused routines: ${(prev.routines || []).length}</div>
                    </div>
                `;
            };
            $('#pbImportBtn').onclick = async () => {
                const res = await api('/api/maus/playbooks/import', {
                    method: 'POST',
                    body: JSON.stringify({ markdown: $('#pbImportText').value }),
                });
                window.showToast?.(`Imported ${(res.created_bots || []).length} bot(s)`);
                await refreshState();
                closeOverlay();
            };
            return;
        }

        // Create Bot / Channel tab
        const botChecks = state.bots.map((b) => `<label class="maus-chip"><input type="checkbox" class="newChMember" value="${esc(b.id)}" checked> @${esc(b.slug)}</label>`).join('');
        body.innerHTML = `
            <div class="maus-card">
                <div class="maus-card-title"><span>Create New Bot Contact</span></div>
                <div class="maus-field-row">
                    <input id="newBotName" class="maus-input" placeholder="Bot name (e.g. Security Reviewer)">
                    <input id="newBotTagline" class="maus-input" placeholder="Role / tagline">
                    <select id="newBotComputer" class="maus-select">
                        <option value="host_workspace">Host Workspace</option>
                        <option value="isolated_sandbox">Isolated Sandbox</option>
                        <option value="browser_viewport">Browser Viewport</option>
                    </select>
                    <select id="newBotAccess" class="maus-select">
                        <option value="ask">Ask (Approval Cards)</option>
                        <option value="full_access">Full Access</option>
                        <option value="read_only">Read-Only</option>
                    </select>
                </div>
                <textarea id="newBotInstructions" rows="2" class="maus-textarea" placeholder="System instructions..."></textarea>
                <div><button type="button" class="maus-btn primary" id="createBotSubmitBtn">Create Bot</button></div>
            </div>
            <div class="maus-card">
                <div class="maus-card-title"><span>Create Department Channel</span></div>
                <div class="maus-field-row">
                    <input id="newChName" class="maus-input" placeholder="#channel-name">
                    <input id="newChDept" class="maus-input" value="Workspace" placeholder="Department">
                    <select id="newChMode" class="maus-select">
                        <option value="auto">Responder: Auto</option>
                        <option value="mention">Responder: @Mention</option>
                        <option value="manual">Responder: Lead</option>
                    </select>
                </div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;">${botChecks}</div>
                <textarea id="newChInstructions" rows="2" class="maus-textarea" placeholder="Shared channel instructions..."></textarea>
                <div><button type="button" class="maus-btn primary" id="createChannelSubmitBtn">Create Channel</button></div>
            </div>
        `;
        $('#createBotSubmitBtn').onclick = async () => {
            const name = $('#newBotName').value.trim();
            if (!name) return window.showToast?.('Bot name required');
            await api('/api/maus/bots', {
                method: 'POST',
                body: JSON.stringify({
                    name,
                    tagline: $('#newBotTagline').value.trim(),
                    computer_mode: $('#newBotComputer').value,
                    access_mode: $('#newBotAccess').value,
                    instructions: $('#newBotInstructions').value.trim(),
                }),
            });
            await refreshState();
            closeOverlay();
        };
        $('#createChannelSubmitBtn').onclick = async () => {
            const name = $('#newChName').value.trim();
            if (!name) return window.showToast?.('Channel name required');
            const members = [...document.querySelectorAll('.newChMember:checked')].map((c) => c.value);
            await api('/api/maus/channels', {
                method: 'POST',
                body: JSON.stringify({
                    name,
                    department: $('#newChDept').value.trim() || 'Workspace',
                    responder_mode: $('#newChMode').value,
                    member_bot_ids: members,
                    instructions: $('#newChInstructions').value.trim(),
                }),
            });
            await refreshState();
            closeOverlay();
        };
    }

    function wireDelegatedEvents() {
        document.addEventListener('click', async (e) => {
            if (!e.target.closest('.maus-context-menu') && !e.target.closest('.maus-row-more')) {
                closeContextMenu();
            }
            const decideBtn = e.target.closest('[data-decide]');
            if (decideBtn) {
                const aid = decideBtn.dataset.aid;
                const decision = decideBtn.dataset.decide;
                const ans = decision === 'answer' ? $(`#mausQuestionInput-${CSS.escape(aid)}`)?.value : null;
                await api(`/api/maus/approvals/${encodeURIComponent(aid)}/decide`, {
                    method: 'POST',
                    body: JSON.stringify({ decision, answer: ans }),
                });
                if (state.activeTarget) await loadActiveThread();
                await refreshState();
                return;
            }
            const runBtn = e.target.closest('[data-trigger-run]');
            if (runBtn) {
                await api(`/api/maus/triggers/${encodeURIComponent(runBtn.dataset.triggerRun)}/run`, { method: 'POST' });
                if (state.activeTarget) await loadActiveThread();
                if (state.overlayOpen && state.overlayTab === 'triggers') await renderOverlay();
                return;
            }
            const togBtn = e.target.closest('[data-trigger-toggle]');
            if (togBtn) {
                await api(`/api/maus/triggers/${encodeURIComponent(togBtn.dataset.triggerToggle)}/toggle`, { method: 'POST' });
                if (state.activeTarget) await loadActiveThread();
                if (state.overlayOpen && state.overlayTab === 'triggers') await renderOverlay();
                return;
            }
            const rotBtn = e.target.closest('[data-trigger-rotate]');
            if (rotBtn) {
                const res = await api(`/api/maus/triggers/${encodeURIComponent(rotBtn.dataset.triggerRotate)}/rotate-secret`, { method: 'POST' });
                if (res.trigger?.one_time_secret) state.oneTimeSecrets[res.trigger.id] = res.trigger.one_time_secret;
                if (state.overlayOpen && state.overlayTab === 'triggers') await renderOverlay();
                return;
            }
            const delBtn = e.target.closest('[data-trigger-del]');
            if (delBtn) {
                await api(`/api/maus/triggers/${encodeURIComponent(delBtn.dataset.triggerDel)}`, { method: 'DELETE' });
                await refreshState();
                if (state.overlayOpen && state.overlayTab === 'triggers') await renderOverlay();
            }
        });

        $('#chatHistorySection')?.addEventListener('click', (e) => {
            if (e.target.closest('.new-chat-btn') || e.target.closest('.history-item')) {
                exitTarget();
            }
        });

        document.querySelectorAll('.maus-overlay-tab').forEach((btn) => {
            btn.addEventListener('click', () => {
                state.overlayTab = btn.dataset.mausTab;
                renderOverlay();
            });
        });
        $('#mausOverlayClose')?.addEventListener('click', closeOverlay);
        $('#mausOverlay')?.addEventListener('click', (e) => {
            if (e.target === $('#mausOverlay')) closeOverlay();
        });
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && state.overlayOpen) {
                e.preventDefault();
                closeOverlay();
            }
        });
    }

    let booted = false;
    async function init() {
        if (booted) return;
        booted = true;
        wireDelegatedEvents();
        if (window.privateAgentReady) {
            try { await window.privateAgentReady; } catch { /* ignore */ }
        }
        await refreshState();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    window.PrivateAgentMaus = {
        init,
        refreshState,
        openTarget,
        exitTarget,
        hasActiveTarget: () => Boolean(state.activeTarget),
        sendToActiveTarget,
        openOverlay,
        closeOverlay,
        inspectBot,
        loadBotInspector,
        speakMessageButton,
        speakLatest: () => {
            const msgs = [...document.querySelectorAll('#messages .agent-message')];
            const last = msgs.at(-1);
            const btn = last?.querySelector('.message-actions button[title="Listen aloud"]');
            if (last) speakText(last.querySelector('.final-response')?.innerText || last.querySelector('.message-wrapper')?.innerText || '', btn || null);
        },
        stopSpeech,
        toggleDictation,
    };
})();

/* Phase 3 REA Inspector Controller */
(() => {
    'use strict';

    const state = {
        cases: [],
        activeCaseId: null,
        activeCase: null,
        subTab: 'evidence',
        statusInfo: null,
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

    function renderCaseDetail() {
        const detail = $('#reaCaseDetail');
        if (!detail) return;
        const c = state.activeCase;
        if (!c) {
            detail.innerHTML = '<div style="font-size:11.5px;color:var(--pa-text-secondary);">Create or select an REA case to inspect workspace binaries, packages, strings, or HAR captures with evidence.</div>';
            return;
        }
        const findings = c.findings || [];
        const latest = findings[0] || null;
        const ev = latest?.evidence || {};
        const lims = latest?.limitations_list || [];

        let bodyHtml = '';
        if (!latest) {
            bodyHtml = '<div style="font-size:11.5px;color:var(--pa-text-secondary);">No inspections run yet in this case.</div>';
        } else if (state.subTab === 'evidence') {
            bodyHtml = `<pre class="rea-pre">${esc(JSON.stringify({ format: ev.format, sha256: ev.sha256, size_bytes: ev.size_bytes, machine: ev.machine, dotnet_clr: ev.dotnet_clr, sections: ev.sections,hosts: ev.hosts, status_counts: ev.status_counts, embedded_signatures: ev.embedded_signatures }, null, 2))}</pre>`;
        } else if (state.subTab === 'strings') {
            bodyHtml = `<pre class="rea-pre">${esc(JSON.stringify({ imports: ev.imports, entries: ev.entries, strings: ev.strings, endpoints: ev.endpoints }, null, 2))}</pre>`;
        } else {
            const listHtml = lims.map((l) => `<li>${esc(l)}</li>`).join('') || '<li>No explicit limitations recorded.</li>';
            bodyHtml = `<div class="rea-limitations"><ul style="margin:4px 0;padding-left:16px;">${listHtml}</ul></div>`;
        }

        detail.innerHTML = `
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                <strong>${esc(c.title)}</strong>
                <span style="font-size:11px;color:var(--pa-text-secondary);">${findings.length} finding(s)</span>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px;">
                <input id="reaInspectPath" type="text" value="${esc(c.target_path || '')}" placeholder="Workspace path (e.g. build/app.exe or trace.har)" style="flex:1;min-width:120px;padding:5px 7px;font-size:11.5px;">
                <select id="reaInspectKind" style="padding:5px 6px;font-size:11.5px;">
                    <option value="auto">Auto</option>
                    <option value="binary">Binary</option>
                    <option value="strings">Strings</option>
                    <option value="package">Package / ASAR / APK</option>
                    <option value="web_capture">Web HAR / DOM</option>
                </select>
                <input id="reaStringsQuery" type="text" placeholder="String filter (optional)" style="width:120px;padding:5px 7px;font-size:11.5px;">
                <button type="button" class="hermes-strip-btn" id="reaRunInspectBtn">Inspect</button>
            </div>
            <div class="rea-subtabs" style="margin-bottom:6px;">
                <button type="button" class="rea-subtab ${state.subTab === 'evidence' ? 'active' : ''}" data-rea-sub="evidence">Evidence</button>
                <button type="button" class="rea-subtab ${state.subTab === 'strings' ? 'active' : ''}" data-rea-sub="strings">Imports &amp; Strings</button>
                <button type="button" class="rea-subtab ${state.subTab === 'limitations' ? 'active' : ''}" data-rea-sub="limitations">Limitations</button>
            </div>
            ${bodyHtml}
        `;

        detail.querySelectorAll('[data-rea-sub]').forEach((btn) => {
            btn.onclick = () => { state.subTab = btn.dataset.reaSub; renderCaseDetail(); };
        });
        $('#reaRunInspectBtn').onclick = async () => {
            const p = $('#reaInspectPath')?.value?.trim();
            if (!p) return;
            try {
                const res = await api(`/api/rea/cases/${encodeURIComponent(c.id)}/inspect`, {
                    method: 'POST',
                    body: JSON.stringify({
                        path: p,
                        kind: $('#reaInspectKind')?.value || 'auto',
                        query: $('#reaStringsQuery')?.value || '',
                    }),
                });
                state.activeCase = res.case;
                await refresh();
            } catch (err) {
                window.showToast?.(err.message, 'error');
            }
        };
    }

    function renderPanel() {
        const host = $('#detailsReaBox');
        if (!host) return;
        const tools = state.statusInfo?.builtin_static_analyzers?.length || 4;
        const caseRows = state.cases.map((c) => `
            <div class="rea-row ${c.id === state.activeCaseId ? 'active' : ''}" data-rea-case="${esc(c.id)}">
                <span style="font-weight:500;">${esc(c.title)}</span>
                <span style="font-size:10.5px;color:var(--pa-text-secondary);">${esc(c.target_kind)}</span>
            </div>
        `).join('') || '<div style="font-size:11px;color:var(--pa-text-secondary);">No REA cases yet.</div>';

        host.innerHTML = `
            <div class="rea-box">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <span style="font-weight:600;">REA Static &amp; Evidence Analyzer</span>
                    <span style="font-size:10.5px;color:var(--pa-accent);">${tools} analyzers ready</span>
                </div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;">
                    <input id="reaNewTitle" type="text" placeholder="New case title..." style="flex:1;min-width:110px;padding:5px 7px;font-size:11.5px;">
                    <input id="reaNewTarget" type="text" placeholder="Target path..." style="flex:1;min-width:110px;padding:5px 7px;font-size:11.5px;">
                    <button type="button" class="hermes-strip-btn" id="reaCreateCaseBtn">New Case</button>
                </div>
            </div>
            <div class="rea-box" id="reaCasesList">${caseRows}</div>
            <div class="rea-box" id="reaCaseDetail"></div>
        `;

        host.querySelectorAll('[data-rea-case]').forEach((el) => {
            el.onclick = async () => {
                try {
                    state.activeCaseId = el.dataset.reaCase;
                    const res = await api(`/api/rea/cases/${encodeURIComponent(state.activeCaseId)}`);
                    state.activeCase = res.case;
                    renderPanel();
                } catch (err) {
                    window.showToast?.(err.message);
                }
            };
        });
        $('#reaCreateCaseBtn').onclick = async () => {
            const title = $('#reaNewTitle')?.value?.trim();
            if (!title) return;
            try {
                const res = await api('/api/rea/cases', {
                    method: 'POST',
                    body: JSON.stringify({ title, target_path: $('#reaNewTarget')?.value?.trim() || '' }),
                });
                state.activeCaseId = res.case.id;
                state.activeCase = res.case;
                await refresh();
            } catch (err) {
                window.showToast?.(err.message, 'error');
            }
        };
        renderCaseDetail();
    }

    async function refresh() {
        try {
            const [st, cs] = await Promise.all([
                api('/api/rea/status'),
                api('/api/rea/cases'),
            ]);
            state.statusInfo = st;
            state.cases = cs.cases || [];
            if (state.activeCaseId) {
                const found = await api(`/api/rea/cases/${encodeURIComponent(state.activeCaseId)}`).catch(() => null);
                state.activeCase = found?.case || null;
            }
            renderPanel();
        } catch {
            // Silent when offline/unauthenticated
        }
    }

    async function init() {
        if (window.privateAgentReady) {
            try { await window.privateAgentReady; } catch { /* ignore */ }
        }
        await refresh();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    window.PrivateAgentRea = { refresh };
})();

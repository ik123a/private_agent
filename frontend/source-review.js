/* Inert, bounded file review shared by task evidence and artifact approvals. */
(() => {
    'use strict';
    const make = (tag, text) => {
        const element = document.createElement(tag);
        if (text !== undefined) element.textContent = text;
        return element;
    };
    async function read(url, {limit, unavailable, signal}) {
        await window.privateAgentReady;
        const response = await fetch(url, {cache: 'no-store', signal});
        if (!response.ok || !response.body) throw new Error(unavailable);
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let text = '';
        let size = 0;
        try {
            while (true) {
                const {value, done} = await reader.read();
                if (done) break;
                size += value.byteLength;
                if (size > limit) throw new Error('Source review limit exceeded.');
                text += decoder.decode(value, {stream: true});
            }
            return JSON.parse(text + decoder.decode());
        } catch (error) {
            await reader.cancel().catch(() => {});
            throw error;
        } finally {
            reader.releaseLock();
        }
    }

    function render(files, {fileLabel, textLabel, textId, limit, metadata}) {
        if (!Array.isArray(files) || !files.length || files.length > limit
            || !files.every(file => typeof file?.path === 'string' && typeof file.content === 'string')) {
            throw new Error('No viewable source files were returned.');
        }
        const section = make('div');
        section.className = 'source-review';
        const label = make('label', 'File');
        const select = make('select');
        select.setAttribute('aria-label', fileLabel);
        for (const file of files) {
            const option = make('option', file.path);
            option.value = file.path;
            select.append(option);
        }
        label.append(select);
        const pre = make('pre');
        if (textId) pre.id = textId;
        pre.className = 'source-review-text';
        pre.tabIndex = 0;
        pre.setAttribute('aria-label', textLabel);
        pre.setAttribute('role', 'region');
        const info = make('p');
        info.className = 'source-review-meta';
        info.setAttribute('role', 'status');
        const choose = () => {
            const file = files[select.selectedIndex];
            pre.textContent = file.content;
            pre.scrollTop = 0;
            pre.scrollLeft = 0;
            info.textContent = metadata?.(file) || '';
        };
        select.addEventListener('change', choose);
        choose();
        section.append(label, pre, info);
        return section;
    }
    window.PrivateAgentSourceReview = {read, render};
})();

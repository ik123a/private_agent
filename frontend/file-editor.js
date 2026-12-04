(() => {
    const form = document.getElementById('fileEditForm');
    const patch = document.getElementById('filePatch');
    const status = document.getElementById('editStatus');
    const approve = document.getElementById('approveEdit');
    const verify = document.getElementById('verifyEdit');
    const undo = document.getElementById('undoEdit');
    const discard = document.getElementById('discardEdit');
    let review = null;

    async function run(action) {
        const controls = [...form.elements, approve, verify, undo, discard];
        controls.forEach(node => node.disabled = true);
        try {
            const preview = action === 'preview';
            const forget = action === 'discard';
            const url = preview ? '/preview' : '/' + review + (forget ? '' : '/' + action);
            const body = preview ? Object.fromEntries([...form.querySelectorAll('input')].map(
                input => [input.name, input.value])) : undefined;
            const response = await fetch('/api/file-edits' + url, {
                method: forget ? 'DELETE' : 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(body)
            });
            const result = await response.json();
            if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Invalid edit.');
            if (action === 'verify') {
                status.textContent = 'Verified. File matches the approved patch byte for byte.';
                return;
            }
            if (preview) {
                review = result.id;
                patch.textContent = result.patch;
            } else if (forget || action === 'undo') {
                review = null;
                patch.textContent = '';
            }
            approve.hidden = !preview;
            undo.hidden = action !== 'approve';
            verify.hidden = undo.hidden;
            discard.hidden = !review;
            discard.textContent = undo.hidden ? 'Discard review' : 'Finish without undo';
            status.textContent = {preview: 'Review the patch before approving.', approve: 'Patch applied. Undo is available for one hour in this tab.',
                undo: 'Original file restored.', discard: 'Review closed.'}[action];
        } catch (error) {
            status.textContent = error.message;
        } finally {
            controls.forEach(node => node.disabled = false);
            form.hidden = Boolean(review);
        }
    }
    form.addEventListener('submit', event => { event.preventDefault(); run('preview'); });
    approve.onclick = () => run('approve');
    verify.onclick = () => run('verify');
    undo.onclick = () => run('undo');
    discard.onclick = () => run('discard');
})();

/* Human review prompts adapted from the sources in notices/design-review.
   Only the contrast result is computed. All review data stays in this tab. */
(() => {
    const byId = id => document.getElementById(id);
    const dialog = byId('designReview');
    const prompts = [
        ['Keyboard access', 'Complete the main action using only the keyboard. Check that the focus indicator stays visible.'],
        ['Control names', 'Inspect icon buttons and fields. Verify that each has a meaningful accessible name.'],
        ['Narrow layout', 'At a narrow viewport, follow the main flow and check for clipped controls or sideways scrolling.'],
        ['Reduced motion', 'Enable reduced motion and repeat the main action. Verify that feedback remains understandable.']
    ];
    const choices = ['Unchecked', 'Pass', 'Needs work', 'Not applicable'];
    const fields = prompts.map(([name, instruction]) => {
        const label = document.createElement('label');
        label.append(instruction);
        const select = document.createElement('select');
        select.setAttribute('aria-label', name);
        for (const choice of choices) select.add(new Option(choice, choice));
        label.append(select);
        byId('reviewChecks').append(label);
        return select;
    });

    function luminance(hex) {
        const [r, g, b] = hex.slice(1).match(/../g).map(pair => {
            const channel = parseInt(pair, 16) / 255;
            return channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4;
        });
        return .2126 * r + .7152 * g + .0722 * b;
    }
    function measure() {
        const colors = [byId('reviewFg'), byId('reviewBg')];
        const valid = colors.map(input => /^#[0-9a-f]{6}$/i.test(input.value));
        colors.forEach((input, i) => input.setAttribute('aria-invalid', String(!valid[i])));
        let result = 'Enter two valid #RRGGBB colors.';
        if (valid.every(Boolean)) {
            const [a, b] = colors.map(input => luminance(input.value));
            const ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
            result = ratio.toFixed(3) + ':1 · Normal text (AA, 4.5:1): ' + (ratio >= 4.5 ? 'Pass' : 'Below threshold');
        }
        byId('reviewContrast').textContent = result;
        byId('downloadReview').disabled = !valid.every(Boolean);
    }
    byId('openDesignReview').onclick = () => dialog.showModal();
    byId('closeDesignReview').onclick = () => dialog.close();
    byId('reviewFg').oninput = byId('reviewBg').oninput = measure;
    byId('downloadReview').onclick = () => {
        const report = ['Interface review', byId('reviewSubject').value.trim() || 'Untitled screen', '',
            'Measured solid text / background: ' + byId('reviewFg').value + ' / ' + byId('reviewBg').value,
            byId('reviewContrast').textContent, '', 'Manual observations',
            ...prompts.map(([name], i) => name + ': ' + fields[i].value),
            '', 'Evidence or follow-up', byId('reviewNotes').value || 'None recorded', ''].join('\n');
        const url = URL.createObjectURL(new Blob([report], {type:'text/plain;charset=utf-8'}));
        const link = document.createElement('a');
        link.href = url;
        link.download = 'interface-review.txt';
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    };
    measure();
})();

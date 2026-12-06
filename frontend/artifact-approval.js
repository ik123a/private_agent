/* F1 exact source inspection. No generated HTML is mounted or evaluated. */
(() => {
    'use strict';
    const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
    let current=null;
    async function review(runId,actionId){
        const id=/^[a-f0-9-]{36}$/;
        if(!id.test(runId)||!id.test(actionId))throw new Error('Invalid source reference.');
        const sourceReview = window.PrivateAgentSourceReview;
        const data = await sourceReview.read('/api/runs/'+encodeURIComponent(runId)+'/pending-artifact', {
            limit: 98304, unavailable: 'Artifact source review is unavailable or stale.',
        });
        if(data.run_id!==runId||data.action_id!==actionId)
            throw new Error('Artifact source does not match the approval.');
        const sources = sourceReview.render(data.files, {
            limit: 8, fileLabel: 'Artifact source file', textLabel: 'Artifact source text',
            textId: 'artifactSourceText', metadata: () => data.digest,
        });
        if(current)current.close();
        const dialog=make('dialog');dialog.className='shell-dialog';dialog.id='artifactSourceReview';
        dialog.setAttribute('aria-label','Artifact source review');
        const header=make('div');header.className='shell-command-header';
        const title=make('strong',data.title+(Number.isInteger(data.expected_version)?' · replace head v'+data.expected_version:''));title.style.overflowWrap='anywhere';
        const close=make('button');close.className='shell-icon';close.type='button';close.title='Close source review';close.setAttribute('aria-label',close.title);
        const icon=make('i');icon.className='fa-solid fa-xmark';close.append(icon);close.addEventListener('click',()=>dialog.close());
        header.append(title,close);
        dialog.append(header,sources);document.body.append(dialog);current=dialog;
        dialog.addEventListener('keydown',(event)=>{if(event.key==='Escape'){event.preventDefault();event.stopPropagation();dialog.close();}});
        dialog.addEventListener('close',()=>{dialog.replaceChildren();dialog.remove();if(current===dialog)current=null;},{once:true});
        dialog.showModal();close.focus();
    }
    window.PrivateAgentArtifacts={review};
})();

/* F1 exact source inspection. No generated HTML is mounted or evaluated. */
(() => {
    'use strict';
    const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
    let current=null;
    async function review(runId,actionId){
        const id=/^[a-f0-9-]{36}$/;
        if(!id.test(runId)||!id.test(actionId))throw new Error('Invalid source reference.');
        await window.privateAgentReady;
        const response=await fetch('/api/runs/'+encodeURIComponent(runId)+'/pending-artifact',{cache:'no-store'});
        if(!response.ok)throw new Error('Artifact source review is unavailable or stale.');
        const reader=response.body.getReader(),decoder=new TextDecoder();let text='',size=0;
        try{while(true){const {value,done}=await reader.read();if(done)break;size+=value.byteLength;
            if(size>98304)throw new Error('Artifact source review limit exceeded.');text+=decoder.decode(value,{stream:true});}
            text+=decoder.decode();
        }catch(error){await reader.cancel();throw error;}finally{reader.releaseLock();}
        const data=JSON.parse(text);
        if(data.run_id!==runId||data.action_id!==actionId||!Array.isArray(data.files)||data.files.length>8)
            throw new Error('Artifact source does not match the approval.');
        if(current)current.close();
        const dialog=make('dialog');dialog.className='shell-dialog';dialog.id='artifactSourceReview';
        dialog.setAttribute('aria-label','Artifact source review');
        const header=make('div');header.className='shell-command-header';
        const title=make('strong',data.title+(Number.isInteger(data.expected_version)?' · replace head v'+data.expected_version:''));title.style.overflowWrap='anywhere';
        const close=make('button');close.className='shell-icon';close.type='button';close.title='Close source review';close.setAttribute('aria-label',close.title);
        const icon=make('i');icon.className='fa-solid fa-xmark';close.append(icon);close.addEventListener('click',()=>dialog.close());
        header.append(title,close);
        const label=make('label','File');label.style.display='block';label.style.padding='12px 16px';
        const select=make('select');select.setAttribute('aria-label','Artifact source file');select.style.marginLeft='12px';
        for(const file of data.files){const option=make('option',file.path);option.value=file.path;select.append(option);}
        label.append(select);
        const pre=make('pre');pre.id='artifactSourceText';pre.tabIndex=0;pre.setAttribute('aria-label','Artifact source text');pre.style.cssText='padding:16px;margin:0;max-height:48dvh;overflow:auto;white-space:pre;font:12px/1.6 var(--font-mono);';
        const choose=()=>{pre.textContent=data.files.find(f=>f.path===select.value)?.content||'';};select.addEventListener('change',choose);choose();
        const digest=make('p',data.digest);digest.style.cssText='font:11px var(--font-mono);overflow-wrap:anywhere;padding:0 16px;';
        dialog.append(header,label,pre,digest);document.body.append(dialog);current=dialog;
        dialog.addEventListener('keydown',(event)=>{if(event.key==='Escape'){event.preventDefault();dialog.close();}});
        dialog.addEventListener('close',()=>{dialog.replaceChildren();dialog.remove();if(current===dialog)current=null;},{once:true});
        dialog.showModal();close.focus();
    }
    window.PrivateAgentArtifacts={review};
})();

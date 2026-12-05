/* Native workspace interactions; no provider requests or execution ownership. */
(() => {
    'use strict';
    const $=s=>document.querySelector(s);
    const make=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n;};
    const iconButton=(icon,label,action)=>{
        const b=make('button','shell-icon');b.type='button';b.title=label;b.setAttribute('aria-label',label);
        const i=make('i','fa-solid '+icon);i.setAttribute('aria-hidden','true');b.append(i);b.addEventListener('click',action);return b;
    };
    const visible=n=>!!n.getClientRects().length&&getComputedStyle(n).visibility!=='hidden';
    const focusable=n=>[...n.querySelectorAll('button,input,select,textarea,[tabindex="0"],a[href],summary')].filter(e=>!e.disabled&&visible(e));
    let toastTimer;
    window.showToast=message=>{
        let n=$('#shellToast');if(!n){n=make('div','shell-toast');n.id='shellToast';n.setAttribute('role','status');document.body.append(n);}
        n.textContent=String(message);n.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>{n.hidden=true;},3000);
    };
    const nav=$('.nav-menu');
    nav.setAttribute('aria-label','Workspace navigation');
    const route=(label,icon,fn,id)=>{
        const b=iconButton(icon,label,fn);b.className='nav-item';if(id)b.id=id;
        b.append(make('span','',label));nav.append(b);return b;
    };
    const commandButton=route('Search workspace','fa-magnifying-glass',()=>openCommand(),'shellCommandButton');
    nav.prepend(commandButton);
    route('Research','fa-magnifying-glass-chart',()=>{window.switchTab('documents');$('.tab[data-tab="research"]')?.click();},'shellResearchButton');
    route('Models','fa-layer-group',e=>{window.switchTab('chat');window.toggleModelDropdown(e);$('#modelSearchInput')?.focus();},'shellModelsButton');
    route('Command Center','fa-compass',()=>window.PrivateAgentHermes?.openCommandCenter('sessions'),'shellCommandCenterButton');
    route('Kanban & Cron','fa-table-columns',()=>window.PrivateAgentHermes?.openKanbanOverlay('kanban'),'shellKanbanButton');
    route('Skills & Soul','fa-masks-theater',()=>window.PrivateAgentHermes?.openSkillsOverlay('skills'),'shellSkillsHubButton');
    route('Triggers & Teams','fa-bolt',()=>window.PrivateAgentMaus?.openOverlay('triggers'),'shellMausTriggersButton');
    const attach=iconButton('fa-paperclip','Attach files',e=>window.triggerFileAttachment(e));
    $('.toolbar-left')?.prepend(attach);
    const inspectorToggle=iconButton('fa-sidebar','Toggle context panel',()=>window.toggleDetailsPanel());
    inspectorToggle.id='shellInspectorToggle';inspectorToggle.querySelector('i').className='fa-solid fa-table-columns';
    inspectorToggle.classList.add('details-panel-toggle-btn');
    $('#detailsPanelToggle').replaceWith(inspectorToggle);
    // The inspector is real system context today; F can reuse its size contract.
    const inspector=$('#detailsPanel');
    if(localStorage.getItem('detailsPanelCollapsed')===null)inspector.classList.add('collapsed');
    const resize=make('div','shell-resize');resize.id='shellInspectorResize';resize.tabIndex=0;
    resize.setAttribute('role','separator');resize.setAttribute('aria-orientation','vertical');resize.setAttribute('aria-label','Resize context panel');
    resize.setAttribute('aria-valuemin','280');resize.setAttribute('aria-valuemax','560');
    inspector.prepend(resize);
    const setWidth=value=>{
        const width=Math.max(280,Math.min(560,Math.round(Number(value)||320)));
        document.body.style.setProperty('--inspector-width',width+'px');resize.setAttribute('aria-valuenow',String(width));return width;
    };
    setWidth(localStorage.getItem('privateAgent.inspectorWidth'));
    const saveWidth=()=>localStorage.setItem('privateAgent.inspectorWidth',resize.getAttribute('aria-valuenow'));
    resize.addEventListener('keydown',e=>{
        if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;e.preventDefault();
        const current=Number(resize.getAttribute('aria-valuenow'));
        setWidth(e.key==='Home'?280:e.key==='End'?560:current+(e.key==='ArrowLeft'?16:-16));saveWidth();
    });
    resize.addEventListener('pointerdown',e=>{
        if(e.button!==0)return;e.preventDefault();resize.setPointerCapture(e.pointerId);
        const move=p=>setWidth(innerWidth-p.clientX);
        const finish=()=>{resize.removeEventListener('pointermove',move);resize.removeEventListener('pointerup',finish);resize.removeEventListener('pointercancel',finish);saveWidth();};
        resize.addEventListener('pointermove',move);resize.addEventListener('pointerup',finish);resize.addEventListener('pointercancel',finish);
    });
    const mobile=matchMedia('(max-width:600px)');
    let narrowEntered=false,sidebarBefore=false;
    const fit=()=>{
        const sidebar=$('.sidebar');
        if(mobile.matches){
            if(!narrowEntered)sidebarBefore=sidebar.classList.contains('collapsed');
            narrowEntered=true;sidebar.classList.add('collapsed');inspector.classList.add('collapsed');
        }else if(narrowEntered){
            const saved=localStorage.getItem('sidebarCollapsed');
            sidebar.classList.toggle('collapsed',saved===null?sidebarBefore:saved==='true');narrowEntered=false;
        }
    };
    fit();mobile.addEventListener('change',fit);
    document.addEventListener('DOMContentLoaded',()=>{if(localStorage.getItem('detailsPanelCollapsed')===null)inspector.classList.add('collapsed');fit();});
    const dialog=make('dialog','shell-dialog');dialog.id='shellCommandDialog';dialog.setAttribute('aria-label','Search workspace');
    const header=make('div','shell-command-header');header.append(make('i','fa-solid fa-magnifying-glass'));
    const search=make('input');search.id='shellCommandSearch';search.placeholder='Search workspace';search.setAttribute('aria-label','Search workspace commands');
    header.append(search,iconButton('fa-xmark','Close search',()=>dialog.close()));
    const results=make('div','shell-command-list');dialog.append(header,results);document.body.append(dialog);
    const commands=[...nav.querySelectorAll('.nav-item')].filter(n=>n!==commandButton).map(n=>({label:n.textContent.trim(),run:()=>n.click()}));
    commands.push(
        {label:'New chat',run:()=>{window.switchTab('chat');window.newChat();}},
        {label:'Settings',run:()=>window.toggleSettings()},
        {label:'Toggle theme',run:()=>window.toggleTheme()},
        {label:'Compress context (/compress)',run:()=>window.PrivateAgentHermes?.handleSlashCommand('/compress')},
        {label:'Usage & Insights (/insights)',run:()=>window.PrivateAgentHermes?.openCommandCenter('insights')},
        {label:'Search sessions (FTS5)',run:()=>window.PrivateAgentHermes?.openCommandCenter('sessions')},
        {label:'Kanban board',run:()=>window.PrivateAgentHermes?.openKanbanOverlay('kanban')},
        {label:'Cron schedules',run:()=>window.PrivateAgentHermes?.openKanbanOverlay('cron')},
        {label:'Skills Hub & SOUL.md',run:()=>window.PrivateAgentHermes?.openSkillsOverlay('skills')},
        {label:'MausBot Triggers & Webhooks',run:()=>window.PrivateAgentMaus?.openOverlay('triggers')},
        {label:'Import Bot / Team Playbook (.md)',run:()=>window.PrivateAgentMaus?.openOverlay('playbooks')},
        {label:'Create New Bot or Channel',run:()=>window.PrivateAgentMaus?.openOverlay('create')}
    );
    function renderCommands(){
        results.replaceChildren();
        commands.filter(c=>c.label.toLowerCase().includes(search.value.toLowerCase())).forEach(c=>{
            const b=make('button','',c.label);b.type='button';b.addEventListener('click',()=>{dialog.close();c.run();});results.append(b);
        });
        if(!results.childElementCount)results.append(make('p','','No matching commands.'));
    }
    function openCommand(){search.value='';renderCommands();if(!dialog.open)dialog.showModal();search.focus();}
    search.addEventListener('input',renderCommands);
    search.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();results.querySelector('button')?.click();}if(e.key==='ArrowDown'){e.preventDefault();results.querySelector('button')?.focus();}});
    let activeModal=null,returnFocus=null;
    const enhanced=new WeakSet();
    function enhance(){
        document.querySelectorAll('div[onclick],span[onclick]').forEach(n=>{
            if(enhanced.has(n))return;enhanced.add(n);
            if(n.querySelector('button,input,textarea,select')||n.closest('.message-wrapper'))return;
            n.setAttribute('role','button');n.tabIndex=0;
            if(!n.getAttribute('aria-label')&&n.title)n.setAttribute('aria-label',n.title);
            n.addEventListener('keydown',e=>{if(e.target===n&&['Enter',' '].includes(e.key)){e.preventDefault();n.click();}});
        });
        document.querySelectorAll('button[title]:not([aria-label])').forEach(n=>n.setAttribute('aria-label',n.title));
        document.querySelectorAll('.nav-item,.sidebar-footer,.new-chat-btn,.settings-menu-item').forEach(n=>{
            if(!n.hasAttribute('aria-label'))n.setAttribute('aria-label',n.textContent.trim());
            if(!n.title)n.title=n.getAttribute('aria-label');
        });
        document.querySelectorAll('.close-btn:not([aria-label])').forEach(n=>{n.setAttribute('aria-label','Close dialog');n.title='Close dialog';});
        document.querySelectorAll('input:not([aria-label]),textarea:not([aria-label]),select:not([aria-label])').forEach(n=>{
            if(n.closest('label')||(n.id&&document.querySelector('label[for="'+CSS.escape(n.id)+'"]')))return;
            const label=n.closest('.form-group')?.querySelector('label,.form-label')?.textContent.trim()||n.placeholder;
            if(label)n.setAttribute('aria-label',label);
        });
        document.querySelectorAll('.nav-item').forEach(n=>n.setAttribute('aria-current',n.classList.contains('active')?'page':'false'));
        document.querySelectorAll('.tab,.brain-tab,.details-tab-btn,.settings-menu-item').forEach(n=>n.setAttribute('aria-pressed',String(n.classList.contains('active'))));
        document.querySelectorAll('.message-wrapper pre:not([data-shell-code])').forEach(pre=>{
            pre.dataset.shellCode='true';
            if(pre.querySelector('.shell-code-copy'))return;
            const b=iconButton('fa-copy','Copy code',()=>{});b.className='shell-code-copy';pre.append(b);
        });
        const modal=[...document.querySelectorAll('.modal-overlay')].filter(visible).at(-1)||null;
        if(modal!==activeModal){
            if(modal){returnFocus=document.activeElement;modal.setAttribute('role','dialog');modal.setAttribute('aria-modal','true');modal.setAttribute('aria-label',modal.querySelector('h2,h3')?.textContent||'Dialog');activeModal=modal;focusable(modal)[0]?.focus();}
            else {activeModal=null;if(returnFocus?.isConnected)returnFocus.focus();returnFocus=null;}
        }
    }
    let scheduled=false;
    const observer=new MutationObserver(()=>{if(!scheduled){scheduled=true;requestAnimationFrame(()=>{scheduled=false;enhance();});}});
    observer.observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['class','style']});enhance();
    // Delegation keeps copied/restored conversation HTML controls functional.
    document.addEventListener('click',async e=>{
        const button=e.target.closest('.shell-code-copy');if(!button)return;
        const pre=button.closest('pre');
        try{await navigator.clipboard.writeText(pre.querySelector('code')?.textContent||pre.textContent);window.showToast('Code copied');}
        catch{window.showToast('Clipboard unavailable');}
    });
    document.addEventListener('keydown',e=>{
        if([...document.querySelectorAll('.modal-overlay')].filter(visible).at(-1)!==activeModal)enhance();
        if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openCommand();return;}
        if(e.key==='Escape'){
            if(dialog.open)return;
            if(activeModal){e.preventDefault();if(activeModal.id==='settingsModal')window.toggleSettings();else activeModal.style.display='none';return;}
            for(const selector of ['#modelDropdown','#creativeDropdown']){const n=$(selector);if(n&&visible(n))n.style.display='none';}
            return;
        }
        if(activeModal&&e.key==='Tab'){
            const items=focusable(activeModal);if(!items.length)return;e.preventDefault();
            const index=items.indexOf(document.activeElement);items[(index+(e.shiftKey?-1:1)+items.length)%items.length].focus();
        }
        if(e.key==='ArrowDown'||e.key==='ArrowUp'){
            const parent=document.activeElement?.closest('.shell-command-list,.model-dropdown-popup,.creative-dropdown-menu');
            if(parent){const items=focusable(parent);const i=items.indexOf(document.activeElement);e.preventDefault();items[(i+(e.key==='ArrowDown'?1:-1)+items.length)%items.length]?.focus();}
        }
    });
    $('#userInput').setAttribute('aria-label','Message Private Agent');
    const modelTrigger=$('.active-model-indicator');modelTrigger.setAttribute('aria-label','Select model');modelTrigger.setAttribute('aria-haspopup','dialog');
    $('#modelDropdown').setAttribute('role','dialog');$('#modelDropdown').setAttribute('aria-label','Model selection');
    $('#modelSearchInput').setAttribute('aria-label','Search models');
    $('.add-model-btn')?.addEventListener('click',()=>{window.toggleModelDropdown();window.toggleSettings();window.switchSettingsTab('models');});
    window.PrivateAgentShell={setInspectorWidth:setWidth,openCommand};
})();

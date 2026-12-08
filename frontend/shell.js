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
    const moreNav=$('#shellMoreNav');
    const secondaryNav=$('#shellSecondaryNav');
    nav.setAttribute('aria-label','Workspace navigation');
    const route=(label,icon,fn,id,target=secondaryNav)=>{
        const b=iconButton(icon,label,fn);b.className='nav-item';if(id)b.id=id;
        b.append(make('span','',label));target.append(b);return b;
    };
    const commandButton=route('Search workspace','fa-magnifying-glass',()=>openCommand(),'shellCommandButton',nav);
    nav.insertBefore(commandButton,moreNav);
    route('Research','fa-magnifying-glass-chart',()=>{window.switchTab('documents');$('.tab[data-tab="research"]')?.click();},'shellResearchButton');
    route('Models','fa-layer-group',e=>{window.switchTab('chat');window.toggleModelDropdown(e);$('#modelSearchInput')?.focus();},'shellModelsButton');
    route('Command Center','fa-compass',()=>window.PrivateAgentHermes?.openCommandCenter('sessions'),'shellCommandCenterButton');
    route('Kanban & Cron','fa-table-columns',()=>window.PrivateAgentHermes?.openKanbanOverlay('kanban'),'shellKanbanButton');
    route('Skills & Soul','fa-masks-theater',()=>window.PrivateAgentHermes?.openSkillsOverlay('skills'),'shellSkillsHubButton');
    const attach=iconButton('fa-paperclip','Attach files',e=>window.triggerFileAttachment(e));
    $('.toolbar-left')?.prepend(attach);
    const inspectorToggle=iconButton('fa-sidebar','Toggle context panel',()=>window.toggleDetailsPanel());
    inspectorToggle.id='shellInspectorToggle';inspectorToggle.querySelector('i').className='fa-solid fa-table-columns';
    inspectorToggle.classList.add('details-panel-toggle-btn');
    $('#detailsPanelToggle').replaceWith(inspectorToggle);
    // The inspector is real system context today; F can reuse its size contract.
    const inspector=$('#detailsPanel');
    const syncInspectorButtons=()=>{
        const expanded=inspector?!inspector.classList.contains('collapsed'):false;
        document.querySelectorAll('.details-panel-toggle-btn').forEach(b=>{
            b.classList.toggle('active',expanded);
            b.setAttribute('aria-expanded',String(expanded));
        });
    };
    if(localStorage.getItem('detailsPanelCollapsed')===null)inspector.classList.add('collapsed');
    syncInspectorButtons();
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
    const sidebar=$('.sidebar');
    const sidebarButton=$('#sidebarCollapseBtn');
    const main=$('.main-content');
    let narrowEntered=false,sidebarBefore=false;
    const syncSidebarControl=()=>{
        const expanded=!sidebar.classList.contains('collapsed');
        sidebarButton.setAttribute('aria-expanded',String(expanded));
        sidebarButton.setAttribute('aria-label',expanded?'Collapse sidebar':'Expand sidebar');
        sidebarButton.title=expanded?'Collapse sidebar':'Expand sidebar';
        main.inert=expanded&&mobile.matches;
    };
    const fit=()=>{
        if(mobile.matches){
            if(!narrowEntered)sidebarBefore=sidebar.classList.contains('collapsed');
            narrowEntered=true;sidebar.classList.add('collapsed');inspector.classList.add('collapsed');
        }else if(narrowEntered){
            const saved=localStorage.getItem('sidebarCollapsed');
            sidebar.classList.toggle('collapsed',saved===null?sidebarBefore:saved==='true');narrowEntered=false;
        }
        syncSidebarControl();
    };
    new MutationObserver(syncSidebarControl).observe(sidebar,{attributes:true,attributeFilter:['class']});
    nav.addEventListener('click',event=>{
        if(mobile.matches&&!sidebar.classList.contains('collapsed')&&event.target.closest('button')){
            window.toggleSidebar();
        }
    });
    fit();mobile.addEventListener('change',fit);
    document.addEventListener('DOMContentLoaded',()=>{if(localStorage.getItem('detailsPanelCollapsed')===null)inspector.classList.add('collapsed');fit();syncInspectorButtons();});
    const dialog=make('dialog','shell-dialog');dialog.id='shellCommandDialog';dialog.setAttribute('aria-label','Search workspace');
    const header=make('div','shell-command-header');header.append(make('i','fa-solid fa-magnifying-glass'));
    const search=make('input');search.id='shellCommandSearch';search.type='search';
    search.placeholder='Find a command or recent task';
    search.setAttribute('aria-label','Search commands and recent tasks');
    header.append(search,iconButton('fa-xmark','Close search',()=>dialog.close()));
    const results=make('div','shell-command-list');results.id='shellCommandResults';
    const commandRows=make('section','shell-command-group');
    const taskRows=make('section','shell-command-group');
    const empty=make('p','shell-command-status','No matching commands or recent tasks.');
    empty.setAttribute('role','status');
    search.setAttribute('aria-controls',results.id);
    results.append(commandRows,taskRows,empty);
    dialog.append(header,results);document.body.append(dialog);
    const aliases={
        shellCommandCenterButton:'search sessions history transcripts',
        shellKanbanButton:'kanban board schedule cron automation',
        shellSkillsHubButton:'skills hub memory soul.md',
    };
    const commands=[...nav.querySelectorAll('button.nav-item')].filter(n=>n!==commandButton).map(n=>({
        label:n.textContent.trim(), keywords:aliases[n.id], icon:n.querySelector('i')?.className,
        run:()=>n.click(),
    }));
    commands.push(
        {label:'New chat',run:()=>{window.switchTab('chat');window.newChat();}},
        {label:'Draft a plan',keywords:'plan current prompt read only',icon:'fa-solid fa-list-check',run:()=>window.openRunFromChat('plan')},
        {label:'Settings',run:()=>window.toggleSettings()},
        {label:'Toggle theme',run:()=>window.toggleTheme()},
        {label:'Compress context (/compress)',run:()=>window.PrivateAgentHermes?.handleSlashCommand('/compress')},
        {label:'Usage & Insights (/insights)',run:()=>window.PrivateAgentHermes?.openCommandCenter('insights')},
        {label:'Cron schedules',run:()=>window.PrivateAgentHermes?.openKanbanOverlay('cron')},
        {label:'Triggers & Teams',keywords:'mausbot webhooks',icon:'fa-solid fa-bolt',run:()=>$('#mausTriggersOpenBtn').click()},
        {label:'Import Bot / Team Playbook (.md)',run:()=>window.PrivateAgentMaus?.openOverlay('playbooks')},
        {label:'Create New Bot or Channel',run:()=>window.PrivateAgentMaus?.openOverlay('create')}
    );
    let recentTasks=[], taskSearch=null, taskStatus='';
    const query=()=>search.value.trim().toLowerCase();
    const matches=(text,queryText)=>queryText.split(/\s+/).every(term=>text.toLowerCase().includes(term));
    function renderGroup(group,label,items){
        group.hidden=items.length===0;
        group.replaceChildren(make('h2','shell-command-group-title',label));
        for(const item of items){
            const button=make('button');button.type='button';
            const icon=make('i',item.icon||'fa-solid fa-arrow-turn-down');
            icon.setAttribute('aria-hidden','true');
            button.append(icon,make('span','shell-command-label',item.label));
            if(item.status)button.append(make('small','shell-command-state',item.status));
            button.addEventListener('click',()=>{
                dialog.close();
                Promise.resolve().then(item.run).catch(error=>window.showToast(error.message));
            });
            group.append(button);
        }
    }
    function matchingTasks(text){
        return recentTasks.filter(run=>matches(run.goal+' '+run.id+' '+run.state.replaceAll('_',' ')+' '+run.mode,text))
            .slice(0,6).map(run=>({
                label:run.goal,
                icon:run.mode==='plan'?'fa-solid fa-list-check':'fa-solid fa-clock',
                status:run.state.toLowerCase().replaceAll('_',' '),
                run:()=>window.openWorkspaceTask(run.id),
            }));
    }
    function renderTasks(){
        renderGroup(taskRows,'Recent tasks',matchingTasks(query()));
        empty.hidden=!taskStatus&&(!commandRows.hidden||!taskRows.hidden);
        empty.textContent=taskStatus||'No matching commands or recent tasks.';
    }
    function renderSearch(){
        const text=query();
        const items=commands.filter(c=>matches(c.label+' '+(c.keywords||''),text));
        const exact=items.findIndex(item=>item.label.toLowerCase()===text);
        if(exact>0)items.unshift(...items.splice(exact,1));
        renderGroup(commandRows,'Commands',text?items:items.slice(0,8));
        renderTasks();
    }
    function openCommand(){
        if(dialog.open){search.focus();return;}
        search.value='';recentTasks=[];taskStatus='Loading recent tasks…';
        renderSearch();dialog.showModal();search.focus();
        const request=new AbortController();taskSearch=request;
        fetch('/api/runs?summary=true',{signal:request.signal}).then(async response=>{
            if(!response.ok)throw new Error('Recent tasks unavailable.');
            const data=await response.json();
            if(taskSearch!==request)return;
            recentTasks=data.runs||[];taskStatus='';renderTasks();
        }).catch(()=>{
            if(taskSearch===request){taskStatus='Recent tasks unavailable.';renderTasks();}
        });
    }
    dialog.addEventListener('close',()=>{
        if(dialog.open)return;
        taskSearch?.abort();taskSearch=null;
    });
    search.addEventListener('input',renderSearch);
    dialog.addEventListener('keydown',e=>{
        if(e.key==='Escape'){
            e.preventDefault();e.stopPropagation();dialog.close();return;
        }
        const buttons=[...results.querySelectorAll('section:not([hidden]) button')];
        if(!buttons.length)return;
        if(e.target===search && e.key==='Enter' && !e.isComposing){
            e.preventDefault();buttons[0].click();return;
        }
        if(!['ArrowDown','ArrowUp'].includes(e.key)||!(e.target===search||buttons.includes(e.target)))return;
        e.preventDefault();
        const index=buttons.indexOf(e.target);
        if(e.key==='ArrowUp'&&index<=0){
            (index<0?buttons.at(-1):search).focus();
        }else{
            buttons[(index+(e.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length].focus();
        }
    });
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
            if(n.id==='themeToggleBtn'||(n.getAttribute('onclick')||'').includes('toggleTheme'))return;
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
    const enhancedState='.modal-overlay,.nav-item,.tab,.brain-tab,.details-tab-btn,.settings-menu-item';
    const observer=new MutationObserver(records=>{
        if(scheduled||!records.some(record=>{
            if(record.target.closest?.('.activity-panel,#agentWorkspace,#shellCommandDialog'))return false;
            if(record.type==='attributes')return record.target.matches(enhancedState);
            return [...record.addedNodes].some(node=>node.nodeType===Node.ELEMENT_NODE);
        }))return;
        scheduled=true;
        requestAnimationFrame(()=>{scheduled=false;enhance();});
    });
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
            if(activeModal){
                e.preventDefault();
                if(activeModal.id==='settingsModal')window.toggleSettings();
                else if(activeModal.id==='promptModal'&&typeof window.closePromptTemplates==='function')window.closePromptTemplates();
                else activeModal.style.display='none';
                return;
            }
            const tools=$('#creativeDropdown');
            if(visible(tools)){window.toggleCreativeDropdown();$('#creativeToolsBtn').focus();return;}
            const models=$('#modelDropdown');
            if(visible(models)){window.toggleModelDropdown();$('.active-model-indicator').focus();return;}
            if(mobile.matches&&!sidebar.classList.contains('collapsed')){window.toggleSidebar();sidebarButton.focus();}
            return;
        }
        if(activeModal&&e.key==='Tab'){
            const items=focusable(activeModal);if(!items.length)return;e.preventDefault();
            const index=items.indexOf(document.activeElement);items[(index+(e.shiftKey?-1:1)+items.length)%items.length].focus();
        }
        if(e.key==='ArrowDown'||e.key==='ArrowUp'){
            const parent=document.activeElement?.closest('.model-dropdown-popup,.creative-dropdown-menu');
            if(parent){const items=focusable(parent);const i=items.indexOf(document.activeElement);e.preventDefault();items[(i+(e.key==='ArrowDown'?1:-1)+items.length)%items.length]?.focus();}
        }
    });
    $('#userInput').setAttribute('aria-label','Message Private Agent');
    const modelTrigger=$('.active-model-indicator');modelTrigger.setAttribute('aria-label','Select model');modelTrigger.setAttribute('aria-haspopup','dialog');
    $('#modelDropdown').setAttribute('role','dialog');$('#modelDropdown').setAttribute('aria-label','Model selection');
    $('#modelSearchInput').setAttribute('aria-label','Search models');
    window.PrivateAgentShell={setInspectorWidth:setWidth,openCommand};
})();

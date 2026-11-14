/* Main-origin controller: authorized source text only; execution lives elsewhere. */
(() => {
    'use strict';
    const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
    let panel=null,frame=null,port=null,transferPort=null,source=null,descriptor=null,generation=0,sequence=0,replySequence=0,watch=null,startupWatch=null,abort=null,visibilityListener=null;
    const controls={},enc=new TextEncoder();let exportRequest=null,editor=null,restoreRequest=null;
    let focusReturn=null,conversationView=false;
    const errorLabels={UNSUPPORTED_API:'This artifact uses an unsupported browser API.',UNSUPPORTED_CONTENT:'This artifact uses unsupported HTML or CSS.',CONTENT_LIMIT:'Preview stopped at its content or resource limit.',GUEST_EXECUTION_FAILED:'The artifact script failed. Code is still available.',PREVIEW_PROTOCOL:'Preview connection rejected.',PREVIEW_TIMEOUT:'Preview timed out and was stopped.'};
    function status(text){if(controls.status)controls.status.textContent=text;}
    function stop(){
        exportRequest=null;if(controls.export)controls.export.disabled=true;
        generation++;clearInterval(watch);clearTimeout(startupWatch);watch=null;startupWatch=null;abort?.abort();abort=null;
        if(visibilityListener)document.removeEventListener('visibilitychange',visibilityListener);visibilityListener=null;
        if(port&&descriptor){try{send('stop',{});}catch{}}
        if(port){port.onmessage=null;port.onmessageerror=null;port.close();port=null;}
        transferPort?.close();transferPort=null;if(frame){frame.onload=null;frame.remove();frame=null;}descriptor=null;
    }
    function send(type,payload){port.postMessage({nonce:descriptor.nonce,generation:descriptor.generation,sequence:++sequence,type,payload});}
    async function json(url,options={}){
        const response=await fetch(url,{cache:'no-store',...options});if(!response.ok){const error=Error(response.status===409?'Artifact head changed. Your draft is retained; inspect the latest version.':response.status===422?'Source validation failed. Your draft is retained.':response.status===413?'Artifact storage or source limit reached. Your draft is retained.':response.status===403?'Artifact permission was denied.':'Artifact data is unavailable.');error.status=response.status;throw error;}
        const reader=response.body.getReader();let text='',size=0;const decoder=new TextDecoder();try{while(true){const {value,done}=await reader.read();if(done)break;size+=value.length;if(size>262144)throw Error('Artifact response is too large.');text+=decoder.decode(value,{stream:true});}text+=decoder.decode();}catch(error){await reader.cancel();throw error;}finally{reader.releaseLock();}return JSON.parse(text);
    }
    function build(){
        if(panel)return;panel=make('aside');panel.id='artifactPanel';panel.setAttribute('aria-label','Artifact workspace');panel.hidden=true;
        const handle=make('div');handle.className='artifact-resize';handle.tabIndex=0;handle.setAttribute('role','separator');handle.setAttribute('aria-label','Resize artifact workspace');handle.setAttribute('aria-orientation','vertical');
        controls.handle=handle;
        handle.addEventListener('keydown',event=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(event.key)){event.preventDefault();setWidth(event.key==='Home'?360:event.key==='End'?960:panel.getBoundingClientRect().width+(event.key==='ArrowLeft'?24:-24),true);}});
        handle.addEventListener('pointerdown',event=>{handle.setPointerCapture(event.pointerId);});handle.addEventListener('pointermove',event=>{if(handle.hasPointerCapture(event.pointerId))setWidth(innerWidth-event.clientX,true);});handle.addEventListener('pointerup',event=>handle.releasePointerCapture(event.pointerId));
        const toolbar=make('header');toolbar.className='artifact-toolbar';controls.title=make('strong','Artifact');
        const tabs=make('div');tabs.className='artifact-tabs';tabs.setAttribute('role','tablist');
        for(const view of ['Preview','Code']){const b=make('button',view);b.type='button';b.setAttribute('role','tab');b.addEventListener('click',()=>setView(view.toLowerCase()));tabs.append(b);controls[view==='Code'?'codeTab':'preview']=b;}
        toolbar.append(controls.title,tabs);
        controls.export=make('button');controls.export.type='button';controls.export.title='Export image';controls.export.setAttribute('aria-label','Export image');controls.export.textContent='↓';controls.export.disabled=true;
        controls.export.addEventListener('click',()=>{if(!port||exportRequest)return;exportRequest=crypto.randomUUID();send('export-request',{request_id:exportRequest});});toolbar.append(controls.export);
        for(const[label,icon,fn]of [['Refresh preview','fa-rotate-right',()=>start()],['Copy source','fa-copy',()=>navigator.clipboard.writeText(editor?editor.get(controls.files.value):controls.code.textContent).then(()=>status('Source copied.')).catch(()=>status('Copy unavailable.'))],['Download artifact','fa-download',()=>{const a=make('a');a.href=apiPath()+'/download';a.download='';a.click();}],['Close artifact','fa-xmark',()=>close()]]){
            const b=make('button');b.type='button';b.title=label;b.setAttribute('aria-label',label);const i=make('i');i.className='fa-solid '+icon;b.append(i);b.addEventListener('click',fn);toolbar.append(b);
        }
        controls.status=make('div','');controls.status.className='artifact-status';controls.status.setAttribute('role','status');
        controls.surface=make('div');controls.surface.className='artifact-surface';
        controls.source=make('section');controls.source.className='artifact-code';controls.source.hidden=true;
        controls.files=make('select');controls.files.setAttribute('aria-label','Source file');controls.code=make('pre');controls.code.tabIndex=0;
        controls.files.addEventListener('change',showFile);
        controls.editor=make('textarea');controls.editor.setAttribute('aria-label','Artifact source editor');controls.editor.spellcheck=false;controls.editor.hidden=true;
        controls.editor.addEventListener('input',()=>{editor?.set(controls.files.value,controls.editor.value);});
        controls.diff=make('pre');controls.diff.setAttribute('aria-label','Artifact source comparison');controls.diff.hidden=true;
        const versions=make('div');versions.className='artifact-versionbar';const label=make('label','Version ');controls.versions=make('select');controls.versions.setAttribute('aria-label','Artifact version');label.append(controls.versions);versions.append(label);
        controls.versions.addEventListener('change',()=>{const value=Number(controls.versions.value);if(editor?.dirty&&!confirm('Discard unsaved edits and view this version?')){controls.versions.value=String(source.version);return;}open(source.artifact_id,value).catch(error=>status(error.message));});
        for(const [name,text,fn]of [['edit','Edit source',()=>{setView('code');editor ||=window.PrivateAgentArtifactEditor.createBuffer(source);controls.editor.hidden=false;controls.code.hidden=true;controls.save.hidden=false;showFile();controls.editor.focus();}],
            ['save','Save new version',save],['compare','Compare',compare],['restore','Restore version',restore]]){
            const b=make('button',text);b.type='button';b.addEventListener('click',()=>Promise.resolve(fn()).catch(error=>status(error.message)));controls[name]=b;versions.append(b);
        }
        controls.save.hidden=true;
        controls.source.append(controls.files,controls.code,controls.editor,controls.diff);panel.append(handle,toolbar,versions,controls.status,controls.surface,controls.source);document.querySelector('.app-container').append(panel);
        controls.mobile=make('nav');controls.mobile.className='artifact-mobile-tabs';controls.mobile.hidden=true;controls.mobile.setAttribute('aria-label','Conversation and artifact views');
        for(const [key,text]of [['conversation','Conversation'],['artifact','Artifact']]){const b=make('button',text);b.type='button';b.setAttribute('role','tab');b.addEventListener('click',()=>{conversationView=key==='conversation';if(conversationView)setView('code');layout();if(conversationView)document.getElementById('userInput').focus();else controls.codeTab.focus();});controls[key+'View']=b;controls.mobile.append(b);}
        const dismiss=make('button','×');dismiss.type='button';dismiss.setAttribute('aria-label','Close artifact workspace');dismiss.addEventListener('click',close);controls.mobile.append(dismiss);document.body.append(controls.mobile);
        addEventListener('resize',layout);if(typeof ResizeObserver==='function'){const observer=new ResizeObserver(()=>layout());const sidebar=document.querySelector('.sidebar');if(sidebar)observer.observe(sidebar);}
    }
    let preferredWidth=640;
    try{const saved=Number(localStorage.getItem('privateAgent.artifact.width'));if(saved>=360&&saved<=960)preferredWidth=saved;}catch{}
    function availableWidth(){const side=document.querySelector('.sidebar')?.getBoundingClientRect();return innerWidth-(side?Math.max(0,Math.min(side.right,innerWidth)-Math.max(0,side.left)):0);}
    function setWidth(value,persist=false){preferredWidth=Math.max(360,Math.min(960,value));if(persist)try{localStorage.setItem('privateAgent.artifact.width',String(preferredWidth));}catch{}layout();}
    function layout(){
        if(!panel)return;const compact=availableWidth()<720,active=Boolean(source),overlay=active&&compact&&!conversationView;
        document.body.classList.toggle('artifact-compact',active&&compact);controls.mobile.hidden=!(active&&compact);
        document.querySelector('.main-content').inert=overlay;document.querySelector('.sidebar').inert=overlay;
        if(active){panel.hidden=compact&&conversationView;const width=Math.min(preferredWidth,Math.max(360,availableWidth()-360));panel.style.width=width+'px';controls.handle.setAttribute('aria-valuenow',String(Math.round(width)));controls.handle.setAttribute('aria-valuemin','360');controls.handle.setAttribute('aria-valuemax',String(Math.round(Math.min(960,Math.max(360,availableWidth()-360)))));}
        controls.conversationView?.setAttribute('aria-selected',String(conversationView));controls.artifactView?.setAttribute('aria-selected',String(!conversationView));
    }
    function showFile(){const path=controls.files.value;controls.code.textContent=source.files.find(f=>f.path===path)?.content||'';controls.editor.value=editor?.get(path)||'';controls.diff.hidden=true;}
    async function history(){
        const current=generation,id=source.artifact_id;const value=await json('/api/artifacts/'+id+'/versions');if(current!==generation)return;
        controls.versions.replaceChildren();for(const item of value.versions){const option=make('option','v'+item.version);option.value=String(item.version);controls.versions.append(option);}
        controls.versions.value=String(source.version);const head=Math.max(...value.versions.map(v=>v.version));if(source.current_version!==head)restoreRequest=null;source.current_version=head;controls.restore.disabled=source.version===source.current_version;
    }
    async function save(){
        if(!editor)return;const draft=editor,id=source.artifact_id,current=generation,body=draft.request();controls.save.disabled=true;controls.editor.disabled=true;controls.files.disabled=true;controls.edit.disabled=true;
        try{const result=await json('/api/artifacts/'+id+'/versions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
            if(editor===draft&&source?.artifact_id===id){await open(id,result.version);status('Saved immutable version '+result.version+'. Preview starts only when requested.');}
        }catch(error){if(editor===draft&&source?.artifact_id===id){status(error.message);if(error.status===409)await history();}}
        finally{if(editor===draft){controls.save.disabled=false;controls.editor.disabled=false;controls.files.disabled=false;controls.edit.disabled=false;}}
    }
    async function compare(){
        setView('code');const current=generation,path=controls.files.value;let before=source.files.find(f=>f.path===path)?.content||'',after=editor?.get(path)??before;
        if(!editor&&source.version>1){const previous=await json('/api/artifacts/'+source.artifact_id+'/versions/'+(source.version-1));if(current!==generation)return;before=previous.files.find(f=>f.path===path)?.content||'';}
        controls.diff.textContent=window.PrivateAgentArtifactEditor.compare(before,after);controls.diff.hidden=false;
    }
    async function restore(){
        if(!source||source.version===source.current_version)return;
        if(!confirm('Restore version '+source.version+' as a new immutable version after v'+source.current_version+'?'))return;
        const id=source.artifact_id,current=generation;
        restoreRequest ||= {request_id:crypto.randomUUID(),expected_version:source.current_version,version:source.version,confirmed:true};
        const result=await json('/api/artifacts/'+id+'/restore',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(restoreRequest)});
        if(current===generation){await open(id,result.version);status('Restored as new version '+result.version+'. Preview starts only when requested.');}
    }
    function apiPath(){return '/api/artifacts/'+encodeURIComponent(source.artifact_id)+'/versions/'+source.version;}
    async function start(){
        stop();if(!source)return;controls.surface.hidden=false;controls.source.hidden=true;controls.preview.setAttribute('aria-selected','true');controls.codeTab?.setAttribute('aria-selected','false');
        const current=generation;abort=new AbortController();status('Starting isolated preview...');
        startupWatch=setTimeout(()=>{if(current===generation){stop();status(errorLabels.PREVIEW_TIMEOUT);}},10000);
        try{
            const value=await json(apiPath()+'/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}',signal:abort.signal});if(current!==generation)return;
            if(value.artifact_id!==source.artifact_id||value.version!==source.version||value.digest!==source.source_digest||!/^http:\/\/127\.0\.0\.2:\d+$/.test(value.origin)||value.url!==value.origin+'/renderer.html')throw Error('Invalid preview identity.');
            descriptor=value;sequence=0;replySequence=0;frame=make('iframe');frame.title=source.title+' preview';frame.setAttribute('sandbox','allow-scripts');frame.referrerPolicy='no-referrer';
            frame.setAttribute('allow',"camera 'none'; microphone 'none'; geolocation 'none'; clipboard-read 'none'; clipboard-write 'none'");
            const channel=new MessageChannel();port=channel.port1;transferPort=channel.port2;let seen=performance.now(),count=0,epoch=seen,ready=false;
            visibilityListener=()=>{seen=performance.now();};document.addEventListener('visibilitychange',visibilityListener);
            port.onmessage=async({data})=>{
                try{
                    if(current!==generation)return;const now=performance.now();if(now-epoch>=1000){epoch=now;count=0;}
                    if(++count>30||!data||data.nonce!==descriptor.nonce||data.generation!==descriptor.generation||data.sequence!==replySequence+1||!['ready','status','error','export-result'].includes(data.type)||JSON.stringify(data).length>(data.type==='export-result'?1501000:2048))throw Error('Invalid preview status.');
                    replySequence=data.sequence;seen=now;
                    if(data.type==='export-result'){
                        if(!exportRequest||data.payload?.request_id!==exportRequest)throw Error('Invalid export response.');exportRequest=null;
                        if(data.payload.code==='EXPORT_UNAVAILABLE'){status('No chart image is available.');return;}
                        if(data.payload.mime==='image/svg+xml'){
                            if(typeof data.payload.data!=='string'||data.payload.data.length>524288||!window.DOMPurify)throw Error('Invalid diagram export.');
                            const safe=DOMPurify.sanitize(data.payload.data,{USE_PROFILES:{svg:true},FORBID_TAGS:['script','style','foreignObject','a','image','use','animate','animateMotion','animateTransform','set'],FORBID_ATTR:['href','xlink:href','style']});
                            const url=URL.createObjectURL(new Blob([safe],{type:'image/svg+xml'})),a=make('a');a.href=url;a.download='artifact-'+source.artifact_id+'-v'+source.version+'.svg';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status('Image exported.');return;
                        }
                        if(data.payload.mime!=='image/png'||typeof data.payload.data!=='string'||data.payload.data.length>1500000||!/^data:image\/png;base64,[A-Za-z0-9+/]+=*$/.test(data.payload.data))throw Error('Invalid image export.');
                        const bytes=Uint8Array.from(atob(data.payload.data.split(',')[1]),c=>c.charCodeAt(0));
                        if(bytes.length<8||[137,80,78,71,13,10,26,10].some((v,i)=>bytes[i]!==v))throw Error('Invalid image export.');
                        const url=URL.createObjectURL(new Blob([bytes],{type:'image/png'})),a=make('a');a.href=url;a.download='artifact-'+source.artifact_id+'-v'+source.version+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status('Image exported.');return;
                    }else if(data.type==='ready'){
                        if(ready)throw Error('Repeated preview handshake.');ready=true;send('init',{sha256:value.sha256,digest:value.digest});
                        // Small character chunks also bound JSON escaping below the wire ceiling.
                        let index=0;for(let offset=0;offset<value.wire.length;offset+=2048)send('source-chunk',{index:index++,text:value.wire.slice(offset,offset+2048)});
                        send('start',{chunks:index});
                    }else if(data.type==='error'){
                        const code=data.payload?.code;stop();status(errorLabels[code]||'Preview stopped safely.');
                    }else {
                        if(data.payload?.code==='PREVIEW_RUNNING'){clearTimeout(startupWatch);controls.export.disabled=false;}
                        status(data.payload?.code==='PREVIEW_RUNNING'?'Preview running':data.payload?.code==='PREVIEW_STOPPED'?'Preview stopped':'Loading preview...');
                    }
                }catch{stop();status('Preview connection rejected.');}
            };
            frame.onload=()=>{if(current===generation){frame.contentWindow.postMessage({kind:'preview-init',nonce:value.nonce,generation:value.generation},'*',[channel.port2]);transferPort=null;frame.onload=null;}};
            frame.src=value.url;controls.surface.replaceChildren(frame);
            watch=setInterval(()=>{
                if(document.hidden)return;
                if(performance.now()-seen>6000){stop();status('Preview disconnected and was stopped.');return;}
                if(ready&&port)send('theme',{mode:document.documentElement.dataset.theme==='light'?'light':'dark'});
            },1000);
        }catch(error){if(current===generation){stop();status(error.name==='AbortError'?'Preview stopped':error.message);}}
    }
    function setView(view){if(view==='preview'){start();return;}stop();controls.surface.hidden=true;controls.source.hidden=false;controls.preview.setAttribute('aria-selected','false');controls.codeTab.setAttribute('aria-selected','true');status('Immutable source · version '+source.version);}
    async function open(id,version=1){
        if(!/^[a-f0-9-]{36}$/.test(id)||!Number.isInteger(version)||version<1||version>50)throw Error('Invalid artifact reference.');
        build();if(!source)focusReturn=document.activeElement;stop();const current=generation;await window.privateAgentReady;
        const data=await json('/api/artifacts/'+encodeURIComponent(id)+'/versions/'+version);if(current!==generation)return;
        if(data.artifact_id!==id||data.version!==version||!Array.isArray(data.files))throw Error('Invalid artifact version.');source=data;
        editor=null;restoreRequest=null;controls.editor.hidden=true;controls.editor.disabled=false;controls.files.disabled=false;controls.edit.disabled=false;controls.save.disabled=false;controls.code.hidden=false;controls.save.hidden=true;controls.diff.hidden=true;
        panel.hidden=false;document.body.classList.add('artifact-open');controls.title.textContent=data.title;controls.files.replaceChildren();
        for(const file of data.files){const option=make('option',file.path);option.value=file.path;controls.files.append(option);}
        controls.code.textContent=data.files[0]?.content||'';setView('code');conversationView=false;layout();
        window.dispatchEvent(new CustomEvent('private-agent-artifact-selection',{detail:{artifact_id:id,version,conversation_id:data.conversation_id,title:data.title,entrypoint:data.entrypoint}}));
        const selectedGeneration=generation;await history();if(source===data&&selectedGeneration===generation)controls.codeTab.focus();
    }
    function close(){const wasOpen=Boolean(source);stop();if(panel)panel.hidden=true;source=null;editor=null;restoreRequest=null;if(controls.code)controls.code.textContent='';if(controls.editor)controls.editor.value='';controls.files?.replaceChildren();document.body.classList.remove('artifact-open');layout();if(wasOpen){const target=focusReturn?.isConnected&&!panel?.contains(focusReturn)?focusReturn:document.getElementById('userInput');target?.focus();}focusReturn=null;}
    addEventListener('pagehide',stop);document.addEventListener('keydown',event=>{if(event.key==='Escape'&&panel&&!panel.hidden)close();});
    window.PrivateAgentArtifactPanel={open,close,setView,refreshMetadata:()=>source?history():Promise.resolve()};
})();

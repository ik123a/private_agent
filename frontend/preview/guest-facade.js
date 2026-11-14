/* This function is serialized into QuickJS. It never receives a host object. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.PrivateAgentGuestFacade=factory();})(globalThis,function(){
    return function guestFacade(send,serialized){
        'use strict';
        const parse=JSON.parse,stringify=JSON.stringify,nodes=new Map(),proxies=new Map(),listeners=new Map(),timers=new Map();
        const events=new Set('click input change keydown keyup submit pointerdown pointerup pointermove'.split(' '));
        let next=0,timerId=0,time=0;
        const unsupported=()=>{throw Error('UNSUPPORTED_API');};
        const emit=value=>{const text=stringify(value);if(text.length>32768)throw Error('CONTENT_LIMIT');send(text);};
        const cssName=name=>name.replace(/[A-Z]/g,c=>'-'+c.toLowerCase());
        function register(tree,parent){for(const item of tree){next=Math.max(next,item.id);nodes.set(item.id,{id:item.id,tag:item.tag,attrs:{...item.attributes},children:[],parent,text:item.text||'',value:item.attributes?.value||'',checked:Object.hasOwn(item.attributes||{},'checked'),disabled:Object.hasOwn(item.attributes||{},'disabled'),selected:Object.hasOwn(item.attributes||{},'selected')});nodes.get(parent).children.push(item.id);register(item.children||[],item.id);}}
        nodes.set(0,{id:0,tag:'div',attrs:{},children:[],parent:null,text:''});register(parse(serialized),0);
        function childId(value){if(!value||typeof value!=='object'||!proxies.has(value.__node))unsupported();return value.__node;}
        function attr(n,name,value){emit({op:'attribute',id:n.id,name,value});if(value===null)delete n.attrs[name];else n.attrs[name]=value;}
        function descendants(id){const list=[];for(const child of nodes.get(id).children){list.push(child,...descendants(child));}return list;}
        function query(selector,id=0,all=false){
            if(typeof selector!=='string'||selector.length>65||!/^([#.][A-Za-z][A-Za-z0-9_-]*|[a-z][a-z0-9]*)$/.test(selector))unsupported();
            const matches=descendants(id).filter(key=>{const n=nodes.get(key);return selector[0]==='#'?n.attrs.id===selector.slice(1):selector[0]==='.'?(n.attrs.class||'').split(/\s+/).includes(selector.slice(1)):n.tag===selector;});
            return all?matches.map(proxy):matches.length?proxy(matches[0]):null;
        }
        function read(id){const n=nodes.get(id);return n.text+n.children.map(read).join('');}
        function formScope(n){while(n.parent!==null){if(n.tag==='form')return n.id;n=nodes.get(n.parent);}return n.id;}
        function setChecked(n,value,reflect=true){
            n.checked=value;
            if(value&&n.tag==='input'&&n.attrs.type==='radio'&&n.attrs.name){
                const owner=formScope(n);
                for(const peer of nodes.values())if(peer!==n&&peer.tag==='input'&&peer.attrs.type==='radio'&&peer.attrs.name===n.attrs.name&&peer.checked&&formScope(peer)===owner){
                    peer.checked=false;if(reflect)emit({op:'property',id:peer.id,name:'checked',value:false});
                }
            }
        }
        function options(n){return descendants(n.id).map(id=>nodes.get(id)).filter(item=>item.tag==='option');}
        function optionValue(n){return Object.hasOwn(n.attrs,'value')?n.attrs.value:read(n.id).replace(/[ \n\r\t\f]+/g,' ').trim();}
        function selectOwner(n){while(n.parent!==null){n=nodes.get(n.parent);if(n.tag==='select')return n;}return null;}
        function normalizeSelect(n,preferred=null){
            const list=options(n);if(Object.hasOwn(n.attrs,'multiple'))return;
            const selected=list.filter(item=>item.selected),chosen=preferred||selected[selected.length-1]||list.find(item=>!item.disabled);
            for(const item of list)item.selected=item===chosen;
        }
        function valueOf(n){if(n.tag==='option')return optionValue(n);if(n.tag==='select')return options(n).filter(item=>item.selected).map(optionValue)[0]||'';return n.value||'';}
        function setValue(n,value){
            n.value=value;
            if(n.tag==='option')n.attrs.value=value;
            if(n.tag==='select'){let found=false;for(const item of options(n)){item.selected=!found&&optionValue(item)===value;if(item.selected)found=true;}}
        }
        for(const n of nodes.values()){
            if(n.tag==='textarea')n.value=read(n.id);
            if(n.tag==='input'&&['checkbox','radio'].includes(n.attrs.type)&&!Object.hasOwn(n.attrs,'value'))n.value='on';
            if(n.tag==='input'&&n.attrs.type==='radio')setChecked(n,Object.hasOwn(n.attrs,'checked'),false);
            if(n.tag==='select')normalizeSelect(n);
        }
        function canvas(n){const state={fillStyle:'#000000',strokeStyle:'#000000',lineWidth:1,font:'10px sans-serif',textAlign:'start',textBaseline:'alphabetic'},saved=[];
            const methods=new Set('fillRect strokeRect clearRect beginPath moveTo lineTo closePath arc stroke fill fillText save restore'.split(' '));
            return new Proxy(Object.create(null),{get(_,name){if(methods.has(name))return(...args)=>{
                emit({op:'canvas',id:n.id,name,args});
                if(name==='save')saved.push({...state});
                else if(name==='restore'&&saved.length)Object.assign(state,saved.pop());
            };if(Object.hasOwn(state,name))return state[name];unsupported();},set(_,name,value){if(!Object.hasOwn(state,name))unsupported();emit({op:'canvas',id:n.id,name,args:[value]});state[name]=value;return true;}});
        }
        function proxy(id){
            if(proxies.has(id))return proxies.get(id);const n=nodes.get(id),styles=Object.create(null);
            const style=new Proxy(styles,{get(_,name){
                if(name==='setProperty')return(key,value)=>{emit({op:'style',id,name:key,value:String(value)});styles[key]=String(value);};
                if(name==='getPropertyValue')return key=>styles[key]||'';
                if(typeof name==='string')return styles[cssName(name)]||'';unsupported();
            },set(_,name,value){if(typeof name!=='string')unsupported();const key=cssName(name);emit({op:'style',id,name:key,value:String(value)});styles[key]=String(value);return true;}});
            const classList={contains:value=>(n.attrs.class||'').split(/\s+/).includes(value),add(...values){const all=new Set((n.attrs.class||'').split(/\s+/).filter(Boolean));for(const v of values)all.add(v);attr(n,'class',[...all].join(' '));},remove(...values){attr(n,'class',(n.attrs.class||'').split(/\s+/).filter(v=>!values.includes(v)).join(' '));},toggle(value,force){const has=this.contains(value),want=force===undefined?!has:Boolean(force);if(want)this.add(value);else this.remove(value);return want;}};
            const methods={
                appendChild(value){const child=childId(value);emit({op:'append',id,child});const item=nodes.get(child);if(item.parent!==null){const p=nodes.get(item.parent);p.children=p.children.filter(x=>x!==child);}n.children.push(child);item.parent=id;return value;},
                remove(){emit({op:'remove',id});if(n.parent!==null){const p=nodes.get(n.parent);p.children=p.children.filter(x=>x!==id);n.parent=null;}},
                setAttribute(name,value){attr(n,String(name),String(value));},getAttribute:name=>n.attrs[name]??null,
                removeAttribute(name){attr(n,String(name),null);},
                querySelector:selector=>query(selector,id),querySelectorAll:selector=>query(selector,id,true),
                addEventListener(type,fn){if(!events.has(type)||typeof fn!=='function')unsupported();let size=0;for(const list of listeners.values())size+=list.length;if(size>=1000)throw Error('CONTENT_LIMIT');emit({op:'listen',id,type});const key=id+':'+type;listeners.set(key,[...(listeners.get(key)||[]),fn]);},
                removeEventListener(type,fn){const key=id+':'+type;listeners.set(key,(listeners.get(key)||[]).filter(f=>f!==fn));},
                getContext(type){if(n.tag!=='canvas'||type!=='2d')unsupported();return n.context||(n.context=canvas(n));}
            };
            const value=new Proxy(Object.create(null),{get(_,name){
                if(name==='__node')return id;
                if(Object.hasOwn(methods,name))return methods[name];
                if(name==='textContent')return read(id);if(name==='style')return style;if(name==='classList')return classList;
                if(name==='id')return n.attrs.id||'';if(name==='className')return n.attrs.class||'';
                if(name==='value')return valueOf(n);if(['checked','disabled','selected'].includes(name))return Boolean(n[name]);
                if(['width','height'].includes(name)&&['canvas','img'].includes(n.tag))return Number(n.attrs[name]||(name==='width'?300:150));
                if(name==='children'||name==='childNodes')return n.children.map(proxy);if(name==='parentNode')return n.parent===null?null:proxy(n.parent);
                if(name==='tagName')return n.tag.toUpperCase();if(name==='then')return undefined;unsupported();
            },set(_,name,value){
                if(name==='textContent'){value=String(value);emit({op:'text',id,value});for(const key of n.children)nodes.get(key).parent=null;n.children=[];n.text=value;return true;}
                if(name==='id'||name==='className'){attr(n,name==='id'?'id':'class',String(value));return true;}
                if(['value','checked','disabled','selected'].includes(name)){
                    emit({op:'property',id,name,value});
                    if(name==='value')setValue(n,value);
                    else if(name==='checked')setChecked(n,value);
                    else {n[name]=value;if(name==='selected'){const owner=selectOwner(n);if(owner)normalizeSelect(owner,value?n:null);}}
                    return true;
                }
                if(['width','height'].includes(name)&&['canvas','img'].includes(n.tag)){emit({op:'property',id,name,value});n.attrs[name]=String(value);return true;}
                if(typeof name==='string'&&name.startsWith('on')&&events.has(name.slice(2))){if(typeof value!=='function')unsupported();listeners.set(id+':'+name.slice(2),[value]);emit({op:'listen',id,type:name.slice(2)});return true;}
                unsupported();
            }});proxies.set(id,value);return value;
        }
        function createElement(tag){if(typeof tag!=='string')unsupported();const id=++next;emit({op:'create',id,tag});nodes.set(id,{id,tag,attrs:{},children:[],parent:null,text:'',value:'',checked:false});return proxy(id);}
        globalThis.document=new Proxy(Object.freeze({body:proxy(0),documentElement:proxy(0),createElement,
            getElementById:id=>query('#'+id),querySelector:selector=>query(selector),querySelectorAll:selector=>query(selector,0,true)}),{get(target,key){if(Object.hasOwn(target,key))return target[key];unsupported();}});
        function schedule(fn,delay,interval,animation){if(typeof fn!=='function')unsupported();if(timers.size>=100)throw Error('TIMER_LIMIT');const id=++timerId;delay=Math.max(16,Number(delay)||16);timers.set(id,{fn,due:time+delay,delay,interval,animation});return id;}
        globalThis.setTimeout=(fn,delay)=>schedule(fn,delay,false,false);globalThis.setInterval=(fn,delay)=>schedule(fn,delay,true,false);
        globalThis.clearTimeout=globalThis.clearInterval=id=>timers.delete(id);
        globalThis.requestAnimationFrame=fn=>schedule(fn,16,false,true);globalThis.cancelAnimationFrame=id=>timers.delete(id);
        let visualId=0;const widgets=new Map();
        function visualAPI(kind){
            function owned(id){const w=widgets.get(id);if(!w||w.kind!==kind)unsupported();return w;}
            return Object.freeze({
                create(container,data){const target=container?.__node;if(!nodes.has(target))unsupported();const id=++visualId;
                    emit({op:'visual',kind,action:'create',id,container:target,data});widgets.set(id,{kind,callback:null});return id;},
                update(id,data){owned(id);emit({op:'visual',kind,action:'update',id,data});},
                onSelect(id,callback){if(typeof callback!=='function')unsupported();owned(id).callback=callback;},
                destroy(id){owned(id);emit({op:'visual',kind,action:'destroy',id});widgets.delete(id);}
            });
        }
        globalThis.artifact=Object.freeze({charts:visualAPI('chart'),diagrams:visualAPI('diagram')});
        return {
            selection(serialized){const value=parse(serialized),w=widgets.get(value.id);if(!w||w.kind!==value.kind)unsupported();if(w.callback)w.callback(Object.freeze(value.selection));},
            event(serialized){const event=parse(serialized);if(!events.has(event.type)||!nodes.has(event.target))unsupported();
                const n=nodes.get(event.target);if(typeof event.value==='string')setValue(n,event.value);if(typeof event.checked==='boolean')setChecked(n,event.checked);
                let current=event.target,stopped=false;while(current!==null){const payload=Object.freeze({...event,target:proxy(event.target),currentTarget:proxy(current),preventDefault(){},stopPropagation(){stopped=true;}});
                    for(const fn of [...listeners.get(current+':'+event.type)||[]])fn.call(proxy(current),payload);if(stopped)break;current=nodes.get(current).parent;}
            },
            tick(now){time=now;const due=[...timers].filter(([,t])=>t.due<=time);for(const[id,t]of due){if(!timers.has(id))continue;if(t.interval)t.due=time+t.delay;else timers.delete(id);t.fn(t.animation?time:undefined);}},
            handler(serialized){const h=parse(serialized),fn=Function('event',h.source);proxy(h.node).addEventListener(h.event,fn);}
        };
    };
});

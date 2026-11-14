/* Closed scalar operation validator, shared by worker and trusted renderer. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory(require('./visual-schema.js'));else root.PrivateAgentDOMBroker=factory(root.PrivateAgentVisualSchema);})(globalThis,function(visuals){
    'use strict';
    const EVENTS=new Set('click input change keydown keyup submit pointerdown pointerup pointermove'.split(' '));
    const methods={fillRect:4,strokeRect:4,clearRect:4,beginPath:0,moveTo:2,lineTo:2,closePath:0,arc:6,stroke:0,fill:0,fillText:3,save:0,restore:0};
    function bad(code='UNSUPPORTED_API'){throw Error(code);}
    function exact(value,keys){if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).sort().join(',')!==keys.slice().sort().join(','))bad();}
    function createBroker(policy,{now=()=>performance.now()}={}){
        let nodes=new Map([[0,{id:0,tag:'div',attributes:{},children:[],parent:null,text:''}]]),used=0,windowStart=now(),canvasText=0,visualUpdates=0;
        const widgets=new Map();
        function node(id){if(!Number.isInteger(id)||!nodes.has(id))bad();return nodes.get(id);}
        function depth(id){let n=node(id),count=0;while(n.parent!==null){if(++count>32)bad('CONTENT_LIMIT');n=node(n.parent);}return count;}
        function checkText(){let bytes=0;for(const n of nodes.values())bytes+=new TextEncoder().encode(n.text||'').length;if(bytes>204800)bad('CONTENT_LIMIT');}
        function apply(op){
            if(now()-windowStart>=1000){windowStart=now();used=0;canvasText=0;visualUpdates=0;}if(++used>10000)bad('MUTATION_LIMIT');
            if(!op||typeof op.op!=='string')bad();
            if(op.op==='visual'){
                if(++visualUpdates>20)bad('MUTATION_LIMIT');
                if(!['chart','diagram'].includes(op.kind)||!Number.isInteger(op.id)||op.id<1||op.id>5000)bad();
                if(op.action==='create'){
                    exact(op,['op','kind','action','id','container','data']);
                    const target=node(op.container);if(target.tag!=='div'||widgets.has(op.id)||widgets.size>=8||[...widgets.values()].some(w=>w.container===op.container))bad();
                }else {
                    exact(op,op.action==='update'?['op','kind','action','id','data']:['op','kind','action','id']);
                    if(!['update','destroy'].includes(op.action)||widgets.get(op.id)?.kind!==op.kind)bad();
                }
                if(op.action==='destroy'){widgets.delete(op.id);return;}
                if(JSON.stringify(op.data).length>24000)bad('CONTENT_LIMIT');
                (op.kind==='chart'?visuals.validateChart:visuals.validateGraph)(op.data);
                widgets.set(op.id,{kind:op.kind,container:op.container??widgets.get(op.id).container,data:op.data,revision:(widgets.get(op.id)?.revision||0)+1});return;
            }
            if(op.op==='create'){
                exact(op,['op','id','tag']);if(!Number.isInteger(op.id)||op.id<1||op.id>5000||nodes.has(op.id)||nodes.size>5000)bad('CONTENT_LIMIT');
                if(op.tag!=='#text'&&!policy.tags.includes(op.tag))bad('UNSUPPORTED_CONTENT');
                nodes.set(op.id,{id:op.id,tag:op.tag,attributes:{},children:[],parent:null,text:'',stack:0});return;
            }
            const n=node(op.id);
            if(op.op==='append'){
                exact(op,['op','id','child']);const child=node(op.child);if(op.child===0||op.child===op.id||n.tag==='#text')bad();
                let p=n;while(p.parent!==null){if(p.id===child.id)bad();p=node(p.parent);}if(p.id===child.id)bad();
                function height(item){return item.children.length?1+Math.max(...item.children.map(id=>height(node(id)))):0;}
                if(depth(n.id)+1+height(child)>32)bad('CONTENT_LIMIT');
                if(child.parent!==null){const old=node(child.parent);old.children=old.children.filter(x=>x!==child.id);}
                child.parent=n.id;n.children.push(child.id);return;
            }
            if(op.op==='remove'){
                exact(op,['op','id']);if(op.id===0)bad();
                if(n.parent!==null){const p=node(n.parent);p.children=p.children.filter(x=>x!==n.id);n.parent=null;}return;
            }
            if(op.op==='text'){
                exact(op,['op','id','value']);if(typeof op.value!=='string'||op.value.length>204800)bad('CONTENT_LIMIT');
                for(const id of n.children)node(id).parent=null;n.children=[];n.text=op.value;checkText();return;
            }
            if(op.op==='attribute'){
                exact(op,['op','id','name','value']);if(n.tag==='#text')bad();
                if(op.value===null){policy.attribute(n.tag,op.name,n.attributes[op.name]??'');delete n.attributes[op.name];}
                else n.attributes[op.name]=policy.attribute(n.tag,op.name,op.value);
                if(n.tag==='canvas'&&Number(n.attributes.width||300)*Number(n.attributes.height||150)>2000000)bad('CONTENT_LIMIT');return;
            }
            if(op.op==='property'){
                exact(op,['op','id','name','value']);
                const tags=['input','textarea','select','option','button'];
                if(op.name==='value'&&tags.includes(n.tag)&&typeof op.value==='string'&&op.value.length<=4096)n.value=op.value;
                else if(['width','height'].includes(op.name)&&['canvas','img'].includes(n.tag)&&Number.isInteger(op.value)){
                    policy.attribute(n.tag,op.name,String(op.value));n.attributes[op.name]=String(op.value);
                    if(Number(n.attributes.width||300)*Number(n.attributes.height||150)>2000000)bad('CONTENT_LIMIT');
                }
                else if(['checked','disabled','selected'].includes(op.name)&&typeof op.value==='boolean'){
                    policy.attribute(n.tag,op.name,op.value?'':op.name);n[op.name]=op.value;
                }else bad();return;
            }
            if(op.op==='style'){
                exact(op,['op','id','name','value']);policy.style(op.name,op.value);return;
            }
            if(op.op==='listen'){
                exact(op,['op','id','type']);if(!EVENTS.has(op.type))bad();return;
            }
            if(op.op==='canvas'){
                exact(op,['op','id','name','args']);if(n.tag!=='canvas'||!Array.isArray(op.args)||op.args.length>6)bad();
                if(['fillStyle','strokeStyle'].includes(op.name)){if(op.args.length!==1)bad();policy.style('color',op.args[0]);return;}
                if(op.name==='lineWidth'){if(op.args.length!==1||!Number.isFinite(op.args[0])||op.args[0]<=0||op.args[0]>100)bad();return;}
                if(op.name==='font'){if(op.args.length!==1||!/^\d{1,3}px (?:system-ui|sans-serif|serif|monospace)$/.test(op.args[0])||parseInt(op.args[0])>128)bad();return;}
                const enums={textAlign:['left','right','center','start','end'],textBaseline:['top','hanging','middle','alphabetic','ideographic','bottom']};
                if(enums[op.name]){if(op.args.length!==1||!enums[op.name].includes(op.args[0]))bad();return;}
                if(!Object.hasOwn(methods,op.name))bad();
                const args=op.args.slice();
                if(op.name==='fillText'){
                    if(typeof args[0]!=='string'||args[0].length>4096)bad('CONTENT_LIMIT');canvasText+=args.shift().length;if(canvasText>204800)bad('CONTENT_LIMIT');
                    if(args.length!==2&&args.length!==3)bad();
                }else if(op.name==='arc'){if(args.length===6&&typeof args[5]==='boolean')args.pop();if(args.length!==5)bad();}
                else if(args.length!==methods[op.name])bad();
                if(!args.every(v=>typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=4096))bad();
                if(op.name==='save'&&++n.stack>16)bad('CONTENT_LIMIT');if(op.name==='restore'&&n.stack>0)n.stack--;return;
            }
            bad();
        }
        function initialize(tree){
            const ops=[];
            function add(children,parent){for(const item of children){
                const op={op:'create',id:item.id,tag:item.tag};apply(op);ops.push(op);
                for(const[name,value]of Object.entries(item.attributes||{})){
                    if(name==='style'){for(const d of policy.declarations(value)){const s={op:'style',id:item.id,...d};apply(s);ops.push(s);}continue;}const a={op:'attribute',id:item.id,name,value};apply(a);ops.push(a);
                }
                if(item.text){const t={op:'text',id:item.id,value:item.text};apply(t);ops.push(t);}
                const a={op:'append',id:parent,child:item.id};apply(a);ops.push(a);add(item.children||[],item.id);
            }}add(tree,0);return ops;
        }
        function id(name){for(const n of nodes.values())if(n.attributes.id===name)return n.id;return null;}
        function text(name){const start=node(id(name));function read(n){return n.text+n.children.map(id=>read(node(id))).join('');}return read(start);}
        function selection(kind,id,value,revision){
            const widget=widgets.get(id);
            // Trusted renderer events can cross an in-flight update/destroy.
            // An obsolete event carries no authority over the replacement data.
            if(revision!==undefined&&(!widget||widget.revision!==revision))return false;
            if(!widget||widget.kind!==kind)bad();
            if(kind==='chart'){
                exact(value,['series','index']);if(!Number.isInteger(value.series)||!Number.isInteger(value.index)||value.series<0||value.index<0||!widget.data.series[value.series]||value.index>=widget.data.series[value.series].values.length)bad();
            }else {exact(value,['node']);if(!widget.data.nodes.some(n=>n.id===value.node))bad();}return true;
        }
        function dispose(){nodes.clear();widgets.clear();used=0;canvasText=0;}
        return {apply,initialize,id,text,node,dispose,selection,visualRevision:id=>widgets.get(id)?.revision,events:EVENTS};
    }
    return {createBroker};
});

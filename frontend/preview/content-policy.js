/* Finite inert-content policy. Trusted callers provide reviewed AST parsers. */
(function(root,factory){
    if(typeof module==='object'&&module.exports)module.exports=factory();
    else root.PrivateAgentContentPolicy=factory();
})(typeof globalThis!=='undefined'?globalThis:this,function(){
    'use strict';
    const TAGS='div span p h1 h2 h3 section article header footer main nav aside ul ol li table thead tbody tr th td button label input textarea select option form fieldset legend canvas pre code blockquote strong em br hr img'.split(' ');
    const EVENTS=new Set('click input change keydown keyup submit pointerdown pointerup pointermove'.split(' '));
    const PROPERTIES=new Set(('display box-sizing width height min-width max-width min-height max-height margin margin-top margin-right margin-bottom margin-left padding padding-top padding-right padding-bottom padding-left gap row-gap column-gap flex-direction flex-wrap flex-grow flex-shrink flex-basis align-items align-self justify-content grid-template-columns grid-template-rows grid-column grid-row position top right bottom left overflow overflow-x overflow-y color background-color border border-color border-width border-style border-radius font-family font-size font-weight font-style line-height text-align text-decoration white-space overflow-wrap opacity cursor').split(' '));
    const TOKEN=/^[A-Za-z][A-Za-z0-9_-]{0,63}$/;
    const utf8=new TextEncoder();
    function reject(){throw Error('UNSUPPORTED_CONTENT');}
    function limit(){throw Error('CONTENT_LIMIT');}
    function boundedText(text,max){if(typeof text!=='string')reject();if(text.length>max||utf8.encode(text).length>max)limit();if(/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(text))reject();return text;}
    function raster(value){
        boundedText(value,22000);
        const match=/^data:image\/(png|jpeg);base64,([A-Za-z0-9+/]+={0,2})$/.exec(value);if(!match)reject();
        let bytes;try{bytes=Uint8Array.from(atob(match[2]),c=>c.charCodeAt(0));}catch{reject();}
        if(bytes.length>16384)limit();
        const view=new DataView(bytes.buffer);let width=0,height=0;
        if(match[1]==='png'){
            if(bytes.length<33||[137,80,78,71,13,10,26,10].some((b,i)=>bytes[i]!==b)||view.getUint32(8)!==13||view.getUint32(12)!==0x49484452)reject();
            width=view.getUint32(16);height=view.getUint32(20);
        }else{
            if(bytes.length<4||bytes[0]!==255||bytes[1]!==216)reject();
            let offset=2;
            while(offset+4<=bytes.length){
                if(bytes[offset]!==255)reject();const marker=bytes[offset+1];
                if(marker===217||marker===218)break;
                const size=view.getUint16(offset+2);if(size<2||offset+size+2>bytes.length)reject();
                if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(marker)){
                    if(size<8)reject();height=view.getUint16(offset+5);width=view.getUint16(offset+7);break;
                }
                offset+=size+2;
            }
        }
        if(!width||!height||width>2048||height>2048||width*height>2000000)reject();return value;
    }
    function attribute(tag,name,value){
        if(!TAGS.includes(tag)||typeof name!=='string'||typeof value!=='string')reject();
        if(name==='id'){if(!TOKEN.test(value))reject();return value;}
        if(name==='class'){if(value.length>1024||!value.split(/\s+/).filter(Boolean).every(x=>TOKEN.test(x)))reject();return value;}
        if(name==='title')return boundedText(value,120);
        if(name==='role'){if(!/^[a-z-]{1,32}$/.test(value))reject();return value;}
        if(/^aria-[a-z-]{1,32}$/.test(name))return boundedText(value,256);
        if(tag==='img'&&name==='src')return raster(value);
        if(tag==='img'&&name==='alt')return boundedText(value,256);
        if(name==='type'&&tag==='input'){if(!['text','number','range','checkbox','radio'].includes(value))reject();return value;}
        if(name==='type'&&tag==='button'){if(!['button','submit','reset'].includes(value))reject();return value;}
        if(name==='for'&&tag==='label'){if(!TOKEN.test(value))reject();return value;}
        if(['input','button','textarea','select','option'].includes(tag)&&['value','name','placeholder'].includes(name))return boundedText(value,4096);
        if(['disabled','required','readonly','checked','selected','multiple'].includes(name)){
            const owners={disabled:['button','input','textarea','select','option','fieldset'],required:['input','textarea','select'],readonly:['input','textarea'],checked:['input'],selected:['option'],multiple:['select']};
            if(!owners[name].includes(tag)||!['',name].includes(value))reject();return '';
        }
        if(['width','height'].includes(name)&&['canvas','img'].includes(tag)){
            if(!/^\d{1,4}$/.test(value)||Number(value)<1||Number(value)>2048)reject();return value;
        }
        if(['min','max','step'].includes(name)&&tag==='input'){
            if(!/^-?\d{1,6}(?:\.\d{1,6})?$/.test(value)||Math.abs(Number(value))>100000)reject();return value;
        }
        if(['colspan','rowspan'].includes(name)&&['td','th'].includes(tag)||['rows','cols'].includes(name)&&tag==='textarea'){
            if(!/^\d{1,3}$/.test(value)||Number(value)<1||Number(value)>100)reject();return value;
        }
        reject();
    }
    function query(selector){
        if(typeof selector!=='string'||selector.length>65)reject();
        if(selector.startsWith('#')||selector.startsWith('.')){if(!TOKEN.test(selector.slice(1)))reject();}
        else if(!TAGS.includes(selector))reject();return selector;
    }
    function createPolicy({parseFragment,css}){
        if(typeof parseFragment!=='function'||typeof css?.parse!=='function')throw Error('POLICY_PARSER_UNAVAILABLE');
        const decoded=name=>css.ident.decode(name).toLowerCase();
        function declaration(node){
            const name=decoded(node.property);if(!PROPERTIES.has(name)||node.important)reject();
            if(!css.lexer.matchProperty(name,node.value).matched)reject();
            let depth=0;
            css.walk(node.value,{enter(item){
                if(['Raw','Url','Atrule'].includes(item.type))reject();
                if(item.type==='Function'){
                    if(++depth>4)limit();
                    if(!['minmax','rgb','rgba','hsl','hsla'].includes(decoded(item.name)))reject();
                }
                if(item.type==='Dimension'){
                    if(!['px','rem','em','fr'].includes(decoded(item.unit))||!Number.isFinite(Number(item.value))||Math.abs(Number(item.value))>4096)reject();
                }
                if(['Number','Percentage'].includes(item.type)&&(!Number.isFinite(Number(item.value))||Math.abs(Number(item.value))>10000))reject();
            },leave(item){if(item.type==='Function')depth--;}});
            const value=css.generate(node.value);
            if(name==='position'&&!['static','relative','absolute'].includes(value))reject();
            if(name==='cursor'&&!['auto','default','pointer','text'].includes(value))reject();
            if(name==='font-family'){
                const allowed=new Set(['system-ui','sans-serif','serif','monospace','ui-monospace','arial','helvetica','segoe ui']);
                if(!value.split(',').every(part=>allowed.has(part.replace(/^['"]|['"]$/g,'').trim().toLowerCase())))reject();
            }
            if(name==='opacity'&&(Number(value)<0||Number(value)>1||!Number.isFinite(Number(value))))reject();
            return name+':'+value;
        }
        function style(name,value){
            boundedText(name,64);boundedText(value,4096);
            let tree;try{tree=css.parse(name+':'+value,{context:'declarationList',onParseError:reject});}catch{reject();}
            if(tree.children.size!==1)reject();return declaration(tree.children.first).split(':').slice(1).join(':');
        }
        function declarations(source){
            boundedText(source,32768);let tree;try{tree=css.parse(source,{context:'declarationList',onParseError:reject});}catch{reject();}
            return Array.from(tree.children,node=>{if(node.type!=='Declaration')reject();const text=declaration(node),colon=text.indexOf(':');return {name:text.slice(0,colon),value:text.slice(colon+1)};});
        }
        function selector(node){
            if(node.type!=='Selector')reject();let components=1;
            for(const item of node.children){
                if(item.type==='Combinator'){if(![' ','>'].includes(item.name)||++components>4)reject();}
                else if(item.type==='TypeSelector'){if(!TAGS.includes(decoded(item.name)))reject();}
                else if(['ClassSelector','IdSelector'].includes(item.type)){if(!TOKEN.test(css.ident.decode(item.name)))reject();}
                else if(item.type==='PseudoClassSelector'){if(!['hover','focus-visible','checked'].includes(decoded(item.name))||item.children)reject();}
                else reject();
            }
        }
        function stylesheet(source){
            boundedText(source,32768);let tree,count=0;
            try{tree=css.parse(source,{onParseError:reject});}catch{reject();}
            css.walk(tree,node=>{if(node.type==='Raw')reject();});
            function rules(children,mediaDepth){
                for(const node of children){
                    if(++count>256)limit();
                    if(node.type==='Rule'){
                        if(node.prelude.type!=='SelectorList'||node.prelude.children.size>8)reject();
                        for(const s of node.prelude.children)selector(s);
                        for(const d of node.block.children){if(d.type!=='Declaration')reject();declaration(d);}
                    }else if(node.type==='Atrule'){
                        if(decoded(node.name)!=='media'||mediaDepth||!node.prelude||!node.block)reject();
                        const query=css.generate(node.prelude).replace(/\s+/g,'');
                        if(!/^\((?:(?:min|max)-width:(?:\d{1,4}(?:\.\d{1,2})?)(?:px|rem)|prefers-color-scheme:(?:dark|light)|prefers-reduced-motion:(?:reduce|no-preference))\)$/.test(query))reject();
                        rules(node.block.children,mediaDepth+1);
                    }else reject();
                }
            }
            rules(tree.children,0);return css.generate(tree);
        }
        function compile(source){
            boundedText(source,32768);let count=0,textBytes=0;const scripts=[],handlers=[],styles=[],ids=new Set();
            const fragment=parseFragment(source);
            function children(parent,depth){
                if(depth>32)limit();const result=[];
                for(const node of parent.childNodes||[]){
                    if(node.nodeName==='#comment')continue;
                    if(++count>5000)limit();
                    if(node.nodeName==='#text'){
                        textBytes+=utf8.encode(node.value).length;if(textBytes>204800)limit();
                        result.push({id:count,tag:'#text',text:node.value});continue;
                    }
                    if(node.namespaceURI!=='http://www.w3.org/1999/xhtml')reject();
                    if(['script','style'].includes(node.tagName)){
                        if(node.attrs.length)reject();
                        const value=(node.childNodes||[]).map(n=>n.value||'').join('');
                        if(node.tagName==='script')scripts.push(value);else styles.push(value);continue;
                    }
                    if(!TAGS.includes(node.tagName))reject();
                    const id=count,attributes=Object.create(null);
                    for(const attr of node.attrs){
                        if(attr.namespace||attr.prefix)reject();
                        if(attr.name.startsWith('on')){
                            const event=attr.name.slice(2);if(!EVENTS.has(event))reject();
                            handlers.push({node:id,event,source:boundedText(attr.value,16384)});
                        }else if(attr.name==='style'){
                            const declarations=css.parse(attr.value,{context:'declarationList',onParseError:reject});
                            attributes.style=Array.from(declarations.children,n=>{if(n.type!=='Declaration')reject();return declaration(n);}).join(';');
                        }else attributes[attr.name]=attribute(node.tagName,attr.name,attr.value);
                    }
                    if(attributes.id){if(ids.has(attributes.id))reject();ids.add(attributes.id);}
                    if(node.tagName==='canvas'&&Number(attributes.width||300)*Number(attributes.height||150)>2000000)limit();
                    result.push({id,tag:node.tagName,attributes,children:children(node,depth+1)});
                }
                return result;
            }
            const tree=children(fragment,0);return {tree,scripts,handlers,css:stylesheet(styles.join('\n'))};
        }
        return Object.freeze({compile,stylesheet,style,declarations,attribute,query,tags:Object.freeze([...TAGS])});
    }
    return Object.freeze({createPolicy});
});

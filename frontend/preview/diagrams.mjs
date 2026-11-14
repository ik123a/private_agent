/* Trusted structured graph -> Mermaid flowchart -> sanitized SVG. */
import mermaid from 'mermaid';
import DOMPurify from 'dompurify';
import schemas from './visual-schema.js';
mermaid.initialize({startOnLoad:false,securityLevel:'strict',suppressErrorRendering:true,maxTextSize:200000,
    theme:'base',layout:'dagre',fontFamily:'system-ui',flowchart:{htmlLabels:false,curve:'linear',defaultRenderer:'dagre-wrapper'},
    deterministicIds:true,deterministicIDSeed:'artifact',secure:['securityLevel','startOnLoad','maxTextSize','flowchart','theme','fontFamily','layout']});
const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
let next=0;
const encode=text=>Array.from(text,c=>'#'+c.codePointAt(0)+';').join('');
export function sanitizeSVG(text){
    if(typeof text!=='string'||text.length>524288)throw Error('CONTENT_LIMIT');
    return DOMPurify.sanitize(text,{USE_PROFILES:{svg:true},FORBID_TAGS:['script','style','foreignObject','a','image','use','animate','animateMotion','animateTransform','set'],FORBID_ATTR:['href','xlink:href','style']});
}
export function createDiagram(container,input,onSelect=()=>{}){
    let data=schemas.validateGraph(input),closed=false,revision=0,svg=null,work=Promise.resolve();
    const host=make('section'),fit=make('button','Fit diagram'),surface=make('div'),status=make('p');
    fit.type='button';status.setAttribute('role','status');status.textContent='Rendering diagram...';host.append(fit,surface,status);container.replaceChildren(host);
    fit.addEventListener('click',()=>{if(svg){svg.style.width='100%';svg.style.height='auto';status.textContent='Diagram fitted to view.';}});
    function render(value){
        data=schemas.validateGraph(value);const graph=JSON.parse(JSON.stringify(data)),current=++revision;
        // Serialize bounded trusted render work; skip superseded updates before layout.
        work=work.then(async()=>{
            if(closed||current!==revision)return;
            const names=new Map(graph.nodes.map((n,i)=>[n.id,'n'+i]));
            const source='flowchart TD\n'+graph.nodes.map((n,i)=>'n'+i+'["'+encode(n.label)+'"]').join('\n')+'\n'+
                graph.edges.map(e=>names.get(e.source)+' -->|"'+encode(e.label)+'"| '+names.get(e.target)).join('\n');
            const temporary=make('div');temporary.style.position='absolute';temporary.style.left='-100000px';document.body.append(temporary);
            let output;try{output=await mermaid.render('artifactDiagram'+(++next),source,temporary);}finally{temporary.remove();}
            if(closed||current!==revision)return;
            const safe=sanitizeSVG(output.svg),documentSVG=new DOMParser().parseFromString(safe,'image/svg+xml'),element=documentSVG.documentElement;
            if(element.localName!=='svg'||documentSVG.querySelector('parsererror'))throw Error('UNSUPPORTED_CONTENT');
            for(const n of element.querySelectorAll('*')){
                for(const attr of [...n.attributes])if(/^on/i.test(attr.name)||(/url\(/i.test(attr.value)&&!/^url\(#[A-Za-z0-9_-]+\)$/.test(attr.value)))n.removeAttribute(attr.name);
                if(['path','line','polyline','rect','polygon','circle','ellipse'].includes(n.localName)){n.setAttribute('stroke','#7760b6');n.setAttribute('fill',n.localName==='path'?'none':'#eee9f5');}
                if(n.localName==='text'){n.setAttribute('fill','#282331');n.setAttribute('font-family','system-ui');n.setAttribute('font-size','14');}
            }
            svg=document.importNode(element,true);svg.setAttribute('role','group');svg.setAttribute('aria-label','Interactive diagram');svg.style.width='100%';svg.style.height='auto';
            graph.nodes.forEach((node,index)=>{
                const target=svg.querySelector('[id*="flowchart-n'+index+'-"]');if(!target)throw Error('UNSUPPORTED_CONTENT');
                target.setAttribute('role','button');target.setAttribute('tabindex','0');target.setAttribute('aria-label',node.label);
                const select=()=>{if(closed||current!==revision)return;status.textContent='Selected: '+node.label;for(const other of svg.querySelectorAll('[aria-pressed]'))other.setAttribute('aria-pressed','false');target.setAttribute('aria-pressed','true');onSelect({node:node.id});};
                target.addEventListener('click',select);target.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();select();}});
            });
            surface.replaceChildren(svg);status.textContent='Choose a diagram node.';
        });return work;
    }
    const ready=render(data);
    return {ready,update:render,exportSVG(){if(!svg||closed)throw Error('UNSUPPORTED_API');return sanitizeSVG(new XMLSerializer().serializeToString(svg));},
        destroy(){closed=true;revision++;svg=null;host.remove();}};
}

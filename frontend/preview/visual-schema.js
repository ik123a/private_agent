/* Closed data schemas, shared by VM boundary and renderer. No options/callbacks. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.PrivateAgentVisualSchema=factory();})(globalThis,function(){
    'use strict';
    const bad=()=>{throw Error('UNSUPPORTED_CONTENT');};
    function exact(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![null,Object.prototype].includes(Object.getPrototypeOf(o))||Object.keys(o).sort().join(',')!==keys.slice().sort().join(','))bad();}
    function text(s,empty=false){if(typeof s!=='string'||Array.from(s).length>120||(!empty&&!s.length)||/[\x00-\x1f<>]|%%|https?:|javascript:|data:|www\./i.test(s))bad();}
    function array(a,min,max){if(!Array.isArray(a)||a.length<min||a.length>max||Object.keys(a).length!==a.length)bad();}
    function number(n){if(typeof n!=='number'||!Number.isFinite(n)||Math.abs(n)>1e12)bad();}
    function validateChart(c){
        exact(c,['kind','labels','series']);if(!['bar','line','scatter'].includes(c.kind))bad();
        array(c.labels,0,1000);c.labels.forEach(s=>text(s,true));array(c.series,1,8);let count=0;
        for(const s of c.series){exact(s,['label','values']);text(s.label);array(s.values,1,1000);count+=s.values.length;if(count>1000)bad();
            if(c.kind==='scatter'){if(c.labels.length)bad();for(const p of s.values){exact(p,['x','y']);number(p.x);number(p.y);}}
            else {if(!c.labels.length||s.values.length!==c.labels.length)bad();s.values.forEach(number);}
        }
        return c;
    }
    function validateGraph(g){
        exact(g,['nodes','edges']);array(g.nodes,1,100);array(g.edges,0,200);const ids=new Set();
        for(const n of g.nodes){exact(n,['id','label']);if(typeof n.id!=='string'||!/^[A-Za-z][A-Za-z0-9_-]{0,39}$/.test(n.id)||ids.has(n.id))bad();text(n.label);ids.add(n.id);}
        for(const e of g.edges){exact(e,['source','target','label']);if(!ids.has(e.source)||!ids.has(e.target))bad();text(e.label,true);}
        return g;
    }
    return {validateChart,validateGraph};
});

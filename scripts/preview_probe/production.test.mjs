import test from 'node:test';
import assert from 'node:assert/strict';
import {parseFragment} from 'parse5';
import * as css from 'css-tree';
import policyModule from '../../frontend/preview/content-policy.js';
import {createRuntime} from '../../frontend/preview/runtime.mjs';
import {fixtures} from './fixtures.mjs';
import {getQuickJS} from 'quickjs-emscripten';
const policy=policyModule.createPolicy({parseFragment,css});
const engine=await getQuickJS();
const load=async fixture=>{const batches=[];const runtime=await createRuntime({engine,policy,emit:batch=>batches.push(batch)});try{runtime.load(fixture.html,[fixture.script]);return {runtime,batches};}catch(error){runtime.dispose();throw error;}};

test('dashboard chart create/update/select/destroy keeps callbacks in the VM',async()=>{
    const {runtime,batches}=await load({html:'<div id="chart"></div><p id="selection"></p>',script:`
        const chart=artifact.charts.create(document.getElementById('chart'),{kind:'bar',labels:['A','B'],series:[{label:'Sales',values:[2,5]}]});
        artifact.charts.onSelect(chart,p=>{document.getElementById('selection').textContent=p.series+':'+p.index;
            artifact.charts.update(chart,{kind:'line',labels:['A','B'],series:[{label:'Sales',values:[9,4]}]});});`});
    try{
        const op=batches.flat().find(o=>o.op==='visual'&&o.action==='create');assert.ok(op);
        runtime.selection('chart',op.id,{series:0,index:1});assert.equal(runtime.text('selection'),'0:1');
        assert.ok(batches.flat().some(o=>o.op==='visual'&&o.action==='update'&&o.data.series[0].values[0]===9));
        assert.throws(()=>runtime.selection('chart',op.id,{series:9,index:1}));
    }finally{runtime.dispose();}
});
test('dashboard graph selection updates structured data and destroy revokes the handle',async()=>{
    const {runtime,batches}=await load({html:'<div id="graph"></div><p id="selection"></p>',script:`
        const id=artifact.diagrams.create(document.getElementById('graph'),{nodes:[{id:'a',label:'Start'}],edges:[]});
        artifact.diagrams.onSelect(id,p=>{document.getElementById('selection').textContent=p.node;
            artifact.diagrams.update(id,{nodes:[{id:'b',label:'Finish'}],edges:[]});artifact.diagrams.destroy(id);});`});
    try{const op=batches.flat().find(o=>o.op==='visual');runtime.selection('diagram',op.id,{node:'a'});
        assert.equal(runtime.text('selection'),'a');assert.ok(batches.flat().some(o=>o.action==='destroy'));
        assert.throws(()=>runtime.selection('diagram',op.id,{node:'b'}));
    }finally{runtime.dispose();}
});
test('visual bridge rejects spoofed types, options and unbounded redraw rates',async()=>{
    for(const script of [
        `artifact.charts.create(document.getElementById('v'),{kind:'bar',labels:['A'],series:[{label:'A',values:[1]}],options:{}})`,
        `for(let i=0;i<21;i++){const id=artifact.charts.create(document.getElementById('v'),{kind:'bar',labels:['A'],series:[{label:'A',values:[1]}]});artifact.charts.destroy(id);}`]){
        await assert.rejects(load({html:'<div id="v"></div>',script}));
    }
});

test('production calculator uses closed operations, no native DOM objects',async()=>{
    const {runtime,batches}=await load(fixtures.calculator);
    try{runtime.event({type:'input',target:runtime.id('amount'),value:'21',checked:false});runtime.event({type:'click',target:runtime.id('calculate')});
        assert.equal(runtime.text('result'),'42');assert.ok(batches.flat().some(x=>x.op==='text'));
    }finally{runtime.dispose();}
});
test('dynamic nodes, attributes, styles, selectors and classList work',async()=>{
    const {runtime}=await load({html:'<div id="app"></div>',script:`const p=document.createElement('p');p.id='result';p.classList.add('item');p.style.color='red';p.textContent='dynamic';document.getElementById('app').appendChild(p);document.querySelector('.item').textContent+=' updated';`});
    try{assert.equal(runtime.text('result'),'dynamic updated');}finally{runtime.dispose();}
});
test('forms and finite events are VM-local and scalar',async()=>{
    const {runtime}=await load({html:'<form id="f"><input id="agree" type="checkbox"><p id="result"></p></form>',script:`document.getElementById('f').addEventListener('submit',e=>{e.preventDefault();document.getElementById('result').textContent=String(document.getElementById('agree').checked)});`});
    try{runtime.event({type:'change',target:runtime.id('agree'),checked:true,value:''});runtime.event({type:'submit',target:runtime.id('f')});assert.equal(runtime.text('result'),'true');}finally{runtime.dispose();}
});
test('canvas, interval, animation tick, clear and reset are bounded',async()=>{
    const {runtime,batches}=await load(fixtures.sorting);
    try{runtime.event({type:'click',target:runtime.id('start')});runtime.tick(1000);assert.equal(runtime.text('values'),'1,2,3');assert.ok(batches.flat().some(x=>x.op==='canvas'&&x.name==='fillRect'));runtime.event({type:'click',target:runtime.id('reset')});assert.equal(runtime.text('values'),'3,1,2');}finally{runtime.dispose();}
});
test('network, host API, innerHTML and unknown CSS fail with safe compatibility errors',async()=>{
    for(const script of ['fetch("http://127.0.0.1")','document.body.innerHTML="<iframe>"','document.body.style.backgroundImage="url(x)"','document.body.setAttribute("onclick","bad()")','document.body.getBoundingClientRect()']){
        const runtime=await createRuntime({engine,policy,emit:()=>{}});
        try{assert.throws(()=>runtime.load('<p>x</p>',[script]),/UNSUPPORTED_API|UNSUPPORTED_CONTENT|GUEST_EXECUTION_FAILED/);assert.equal(runtime.state,'failed');}finally{runtime.dispose();}
    }
});
test('runaway scripts, heap allocation and jobs fail closed, poisoned VM cannot resume',async()=>{
    for(const script of ['while(true){}','new ArrayBuffer(64*1024*1024)','function spin(){Promise.resolve().then(spin)}spin()']){
        const runtime=await createRuntime({engine,policy,emit:()=>{}});
        try{assert.throws(()=>runtime.load('<p>x</p>',[script]));assert.equal(runtime.state,'failed');assert.throws(()=>runtime.tick(1));}finally{runtime.dispose();}
    }
});
test('node creation and timer quotas reject abuse',async()=>{
    for(const script of ['for(let i=0;i<5100;i++)document.createElement("div")','for(let i=0;i<101;i++)setTimeout(()=>{},1000)']){
        const runtime=await createRuntime({engine,policy,emit:()=>{}});
        try{assert.throws(()=>runtime.load('<p>x</p>',[script]));}finally{runtime.dispose();}
    }
});

test('canvas finite API covers paths, state, text and explicit dimensions',async()=>{
    const {runtime}=await load({html:'<canvas id="c"></canvas>',script:`const n=document.getElementById('c');n.width=200;n.height=100;const c=n.getContext('2d');c.fillStyle='red';c.strokeStyle='#000';c.lineWidth=2;c.font='12px system-ui';c.textAlign='center';c.textBaseline='middle';c.save();c.beginPath();c.moveTo(1,1);c.lineTo(10,10);c.arc(20,20,10,0,6.28);c.closePath();c.fill();c.stroke();c.strokeRect(0,0,20,20);c.fillText('safe',50,50);c.restore();`});
    runtime.dispose();
});

test('stopPropagation preserves same-node handlers but prevents ancestor actions',async()=>{
    const {runtime}=await load({html:'<div id="parent"><button id="child">Go</button></div><p id="result"></p>',script:`
        const result=document.getElementById('result');
        document.getElementById('parent').addEventListener('click',()=>{result.textContent='ancestor';});
        document.getElementById('child').addEventListener('click',e=>{e.stopPropagation();result.textContent='child';});
        document.getElementById('child').addEventListener('click',()=>{result.textContent+=' second';});`});
    try{runtime.event({type:'click',target:runtime.id('child')});assert.equal(runtime.text('result'),'child second');}finally{runtime.dispose();}
});

test('canvas restore returns guest drawing properties to the saved state',async()=>{
    const {runtime}=await load({html:'<canvas id="c"></canvas><p id="result"></p>',script:`
        const c=document.getElementById('c').getContext('2d');c.fillStyle='red';c.font='12px system-ui';c.save();
        c.fillStyle='blue';c.font='20px monospace';c.restore();
        document.getElementById('result').textContent=c.fillStyle+' '+c.font;`});
    try{assert.equal(runtime.text('result'),'red 12px system-ui');}finally{runtime.dispose();}
});

test('untouched form reads saved textarea/select and boolean defaults',async()=>{
    const {runtime}=await load({html:'<textarea id="note">Saved note</textarea><select id="pick"><option value="a">A</option><option id="chosen" value="b" selected>B</option></select><input id="locked" disabled><p id="result"></p>',script:`
        document.getElementById('result').textContent=[document.getElementById('note').value,document.getElementById('pick').value,document.getElementById('chosen').selected,document.getElementById('locked').disabled].join('|');`});
    try{assert.equal(runtime.text('result'),'Saved note|b|true|true');}finally{runtime.dispose();}
});

test('radio input events uncheck peers in the same form only',async()=>{
    const {runtime}=await load({html:'<form><input id="a" type="radio" name="choice" checked><input id="b" type="radio" name="choice"><button id="read">Read</button></form><form><input id="other" type="radio" name="choice" checked></form><p id="result"></p>',script:`
        document.getElementById('read').addEventListener('click',()=>{document.getElementById('result').textContent=['a','b','other'].map(id=>document.getElementById(id).checked).join('|');});`});
    try{runtime.event({type:'change',target:runtime.id('b'),checked:true});runtime.event({type:'click',target:runtime.id('read')});assert.equal(runtime.text('result'),'false|true|true');}finally{runtime.dispose();}
});

test('programmatic radio selection keeps peer state consistent',async()=>{
    const {runtime}=await load({html:'<input id="a" type="radio" name="choice" checked><input id="b" type="radio" name="choice"><p id="result"></p>',script:`
        document.getElementById('b').checked=true;document.getElementById('result').textContent=document.getElementById('a').checked+'|'+document.getElementById('b').checked;`});
    try{assert.equal(runtime.text('result'),'false|true');}finally{runtime.dispose();}
});

test('implicit select default and last checked radio match saved HTML',async()=>{
    const {runtime}=await load({html:'<select id="pick"><option> First option </option><option>Second</option></select><input id="a" type="radio" name="r" checked><input id="b" type="radio" name="r" checked><p id="result"></p>',script:`
        document.getElementById('result').textContent=[document.getElementById('pick').value,document.getElementById('a').checked,document.getElementById('b').checked].join('|');`});
    try{assert.equal(runtime.text('result'),'First option|false|true');}finally{runtime.dispose();}
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {parseFragment} from 'parse5';
import * as css from 'css-tree';
import {getQuickJS} from 'quickjs-emscripten';
import policyModule from '../../frontend/preview/content-policy.js';
import {createRuntime} from '../../frontend/preview/runtime.mjs';

test('queued selections from superseded or destroyed visual revisions have no effect',async()=>{
    const engine=await getQuickJS(),policy=policyModule.createPolicy({parseFragment,css});
    const runtime=await createRuntime({engine,policy,emit:()=>{}});
    try{
        runtime.load('<div id="graph"></div><button id="update">Update</button><button id="destroy">Destroy</button><p id="selected">none</p>',[`
            const id=artifact.diagrams.create(document.getElementById('graph'),{nodes:[{id:'old',label:'Old'}],edges:[]});
            artifact.diagrams.onSelect(id,p=>document.getElementById('selected').textContent=p.node);
            document.getElementById('update').addEventListener('click',()=>artifact.diagrams.update(id,{nodes:[{id:'new',label:'New'}],edges:[]}));
            document.getElementById('destroy').addEventListener('click',()=>artifact.diagrams.destroy(id));
        `]);
        runtime.event({type:'click',target:runtime.id('update')});
        runtime.selection('diagram',1,{node:'old'},1);
        assert.equal(runtime.state,'running');assert.equal(runtime.text('selected'),'none');
        runtime.selection('diagram',1,{node:'new'},2);assert.equal(runtime.text('selected'),'new');
        runtime.event({type:'click',target:runtime.id('destroy')});
        runtime.selection('diagram',1,{node:'new'},2);assert.equal(runtime.state,'running');
    }finally{runtime.dispose();}
});

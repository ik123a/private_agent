import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {validateChart,validateGraph}=require('../../frontend/preview/visual-schema.js');
const chart={kind:'bar',labels:['Q1','Q2'],series:[{label:'Revenue',values:[3,7]}]};
test('chart schema permits finite bar/line/scatter data and rejects executable or excess data',()=>{
    assert.deepEqual(validateChart(chart),chart);
    validateChart({...chart,kind:'line'});
    validateChart({kind:'scatter',labels:[],series:[{label:'A',values:[{x:1,y:2}]}]});
    for(const value of [{...chart,plugins:[]},{...chart,series:chart.series.concat(Array(8).fill(chart.series[0]))},
        {...chart,series:[{label:'A',values:[NaN,2]}]},{...chart,labels:['<img>','Q2']},
        {...chart,series:[{label:'A',values:[true,2]}]},
        {...chart,labels:Array(1001).fill('A'),series:[{label:'A',values:Array(1001).fill(1)}]}])assert.throws(()=>validateChart(value));
});
test('graph schema rejects duplicate/unknown references, raw directives and links',()=>{
    const graph={nodes:[{id:'a',label:'Start'},{id:'b',label:'Finish'}],edges:[{source:'a',target:'b',label:'Next'}]};
    assert.deepEqual(validateGraph(graph),graph);
    for(const value of [{...graph,nodes:[graph.nodes[0],graph.nodes[0]]},
        {...graph,edges:[{source:'a',target:'missing',label:''}]},
        {...graph,nodes:[{id:'a',label:'%%{init:evil}%%'}]},
        {...graph,nodes:[{id:'a',label:'A',href:'https://example.com'}]}])assert.throws(()=>validateGraph(value));
});

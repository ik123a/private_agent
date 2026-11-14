import test from 'node:test';
import assert from 'node:assert/strict';
import {parseFragment} from 'parse5';
import * as css from 'css-tree';
import policyModule from '../../frontend/preview/content-policy.js';
const policy=policyModule.createPolicy({parseFragment,css});

test('HTML compiles inert tree, script source and normalized CSS separately',()=>{
    const value=policy.compile('<div id="app"><button id="add">Add</button><p>Safe &amp; exact</p></div><style>#app { display: grid; gap: 12px }</style><script>let x=1;</script>');
    assert.equal(value.scripts[0],'let x=1;');
    assert.equal(value.tree[0].tag,'div');
    assert.ok(value.css.includes('display:grid'));
    assert.ok(!JSON.stringify(value.tree).includes('let x'));
});
test('finite HTML set includes forms and tables but excludes active elements',()=>{
    for(const tag of policy.tags)assert.doesNotThrow(()=>policy.compile(`<${tag}></${tag}>`),tag);
    for(const tag of ['iframe','object','embed','video','audio','a','base','meta','link','svg','math','custom-tag'])
        assert.throws(()=>policy.compile(`<${tag}></${tag}>`),/UNSUPPORTED_CONTENT/,tag);
});
test('source, nodes, tree depth and rendered text are bounded',()=>{
    assert.throws(()=>policy.compile('x'.repeat(32769)),/CONTENT_LIMIT/);
    assert.throws(()=>policy.compile('<div>'.repeat(34)+'</div>'.repeat(34)),/CONTENT_LIMIT/);
    assert.throws(()=>policy.compile('<br>'.repeat(5001)),/CONTENT_LIMIT/);
});
test('form attributes are typed, inert and no navigation or password/file access',()=>{
    policy.compile('<form id="f"><input type="number" min="0" max="100" value="5"><label for="f">Amount</label></form>');
    for(const html of ['<form action="http://127.0.0.1/"></form>','<input type="file">','<input type="password">',
        '<button formaction="/api/session">x</button>','<div tabindex="999">x</div>','<input autofocus>',
        '<img src="data:image/svg+xml;base64,PHN2Zy8+">','<img src="http://127.0.0.1/x">'])
        assert.throws(()=>policy.compile(html),/UNSUPPORTED_CONTENT/);
});
test('handlers are inert guest descriptors, not browser event attributes',()=>{
    const value=policy.compile('<button onclick="this.textContent=42">Go</button>');
    assert.equal(value.handlers[0].event,'click');assert.equal(value.handlers[0].source,'this.textContent=42');
    assert.equal(Object.hasOwn(value.tree[0].attributes,'onclick'),false);
    assert.throws(()=>policy.compile('<div onload="bad()"></div>'),/UNSUPPORTED_CONTENT/);
});
test('raster image validation checks PNG dimensions before rendering',()=>{
    const data='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=';
    policy.compile(`<img src="${data}">`);
    assert.throws(()=>policy.compile('<img src="data:image/png;base64,eA==">'),/UNSUPPORTED_CONTENT/);
});
test('responsive grid, system fonts, selectors and media queries work',()=>{
    const text='.grid > div:hover {display:grid;grid-template-columns:minmax(0px,1fr) 2fr;font-family:system-ui;position:relative;color:rgb(20,30,40)} @media (max-width:600px){.grid {display:flex}}';
    assert.ok(policy.stylesheet(text).includes('@media'));
    assert.equal(policy.style('width','100%'),'100%');
});
test('CSS denies fetching, custom properties, escaped URLs and parser recovery',()=>{
    for(const text of ['@import "http://127.0.0.1";','@font-face{font-family:x;src:url(x)}',
        'p{color:var(--x)}','p{background-image:url(x)}','p{background-color:u\\72l(x)}',
        'p{color:}','p{--x:red}','p{font-family:remote-font}','p{position:fixed}',
        'p{cursor:url(x)}','p{width:expression(alert(1))}','p{width:999999px}',
        'p:has(img){color:red}','p[data-url]{color:red}','p{animation:spin 1s}',
        '@supports(display:grid){p{display:grid}}'])
        assert.throws(()=>policy.stylesheet(text),/UNSUPPORTED_CONTENT|CONTENT_LIMIT/,text);
});
test('CSS count, selector depth and nested media are bounded',()=>{
    for(const text of ['p{color:red}'.repeat(257),'a b c d p{color:red}',
        '@media(max-width:600px){@media(min-width:1px){p{color:red}}}'])
        assert.throws(()=>policy.stylesheet(text),/UNSUPPORTED_CONTENT|CONTENT_LIMIT/);
    assert.throws(()=>policy.compile('<style>p{color:red}</style>'.repeat(257)),/CONTENT_LIMIT/);
});
test('dynamic policy rejects unknown attributes/styles and supports finite selectors',()=>{
    assert.equal(policy.attribute('button','title','Safe'),'Safe');
    for(const name of ['href','style','srcdoc','constructor','onerror'])
        assert.throws(()=>policy.attribute('div',name,'x'),/UNSUPPORTED_CONTENT/);
    for(const selector of ['#app','.item','button'])assert.equal(policy.query(selector),selector);
    for(const selector of ['#app button','[id]','body > *','iframe','*'])assert.throws(()=>policy.query(selector),/UNSUPPORTED_CONTENT/);
});

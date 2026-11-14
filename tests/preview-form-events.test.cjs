const test=require('node:test'),assert=require('node:assert/strict');
const {implicitSubmit}=require('../frontend/preview/form-events.js');
test('Enter submits text inputs, not buttons, textarea, select or checkbox',()=>{
    assert.equal(implicitSubmit('keydown','Enter','INPUT','text'),true);
    assert.equal(implicitSubmit('keydown','Enter','INPUT','number'),true);
    for(const[tag,type]of [['BUTTON','button'],['BUTTON','reset'],['BUTTON','submit'],['TEXTAREA','textarea'],['SELECT','select-one'],['INPUT','checkbox'],['INPUT','radio']])
        assert.equal(implicitSubmit('keydown','Enter',tag,type),false,tag+':'+type);
    assert.equal(implicitSubmit('keyup','Enter','INPUT','text'),false);
    assert.equal(implicitSubmit('keydown','Escape','INPUT','text'),false);
});

/* Finite implicit-submit rule; button keyboard activation remains native/local. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.PrivateAgentFormEvents=factory();})(globalThis,function(){
    function implicitSubmit(eventType,key,tag,type){return eventType==='keydown'&&key==='Enter'&&tag==='INPUT'&&['text','number'].includes(type);}
    return {implicitSubmit};
});

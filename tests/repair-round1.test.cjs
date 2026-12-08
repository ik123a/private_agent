const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('frontend/app.js','utf8'),html=fs.readFileSync('frontend/index.html','utf8');
test('service worker activation never reloads an active workspace automatically',()=>{
  const fragment=html.match(/^        navigator\.serviceWorker\.addEventListener\('controllerchange',[\s\S]*?^        \}\);/m);
  assert.ok(fragment);let callback,reloads=0,notices=0;
  vm.runInNewContext(fragment[0],{navigator:{serviceWorker:{addEventListener:(name,fn)=>callback=fn}},window:{location:{reload:()=>reloads++}},showUpdateToast(){notices++;},hadController:false,refreshing:false});
  callback();assert.equal(notices,0);
  callback();assert.equal(notices,1);assert.equal(reloads,0);
});
test('entry document retains local security and durable workspace/artifact integration',()=>{
  const assets = Array.from(html.matchAll(/(?:src|href)="([^"?]+)(?:\?v=\d+)?"/g), match => match[1]);
  for(const asset of ['security.js','workspace.js','activity-state.js','activity.js','shell.js','artifact-chat.js','artifact-panel.js','vendor/purify.min.js','vendor/marked.umd.js','atelier.css','workspace.css','artifact.css'])assert.ok(assets.includes(asset),asset+' missing');
  for(const id of ['agentWorkspace','runForm','runModel','chatActivityHost','artifactComposer','artifactTaskMode','artifactSourceConsent','conversationArtifacts','artifactCards','artifactTrayTitle','mcpServerEndpoint'])assert.ok(html.includes('id="'+id+'"'),id+' missing');
  assert.doesNotMatch(html,/Create completely isolated workspaces/);
  const appScript = html.match(/<script src="(app\.js\?v=\d+)"><\/script>/);
  assert.ok(appScript && html.indexOf('"security.js"') < appScript.index);
  assert.ok(fs.readFileSync('frontend/sw.js', 'utf8').includes("'/" + appScript[1] + "'"));
  assert.doesNotMatch(html,/(?:src|href)="https?:\/\//);
  assert.doesNotMatch(html,/FRONTEND_(?:ERROR|REJECTION):.*message|model: 'nvidia\/llama-3.1-8b'/);
});
test('experimental execution entries and unsupported Brain toggles explain unavailability',()=>{
  for(const id of ['orchRunPipelineBtn','orchExecuteRouteBtn','memoriesEnabledToggle','skillsEnabledToggle']){
    const tag=[...html.matchAll(/<(?:button|input)\b[^>]*>/g)].find(m=>m[0].includes('id="'+id+'"'));
    assert.ok(tag,id+' missing');assert.match(tag[0],/\bdisabled\b/);assert.match(tag[0],/title="[^"]+"/);
    assert.doesNotMatch(tag[0],/onclick=/);
  }
});
function fn(name,context={}) {
  const match=source.match(new RegExp('window\\.'+name+' = (?:async )?function[^]*?\\n};'));
  assert.ok(match,'missing '+name);const scope={window:{},...context};vm.runInNewContext(match[0],scope);return scope.window[name];
}
test('all twelve audited controls have a handler or explicit disabled explanation',()=>{
  const names=['submitSubagentChild','closeDocTab','addDocTab','duplicateDocument','startNewResearch','exportReport','shareReport','showReportSection'];
  let controls=0;
  for(const tag of html.matchAll(/<button\b[^>]*>/g)){
    if(names.some(n=>tag[0].includes(n+'('))){controls++; const handler=names.find(n=>tag[0].includes(n+'('));
      assert.ok(source.includes('window.'+handler+' = '),handler+' missing');}
  }
  const unavailable=[...html.matchAll(/<button\b[^>]*data-audit-unavailable[^>]*>/g)];
  unavailable.forEach(m=>{assert.match(m[0],/\bdisabled\b/);assert.match(m[0],/title="[^"]+"/);assert.doesNotMatch(m[0],/onclick=/);});
  assert.equal(controls+unavailable.length,12);
});
test('child creation control describes creation without promising execution',()=>{
  const button=[...html.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/g)].find(m=>/\bid="subagentDelegateBtn"/.test(m[1]));
  assert.ok(button,'child creation control missing');
  assert.match(button[1],/\bonclick="submitSubagentChild\(\)"/);
  assert.equal(button[2].replace(/<[^>]*>/g,'').trim(),'Create child');
});
test('duplicate produces an unsaved draft and keeps source text',()=>{
  const els={docTitle:{value:'original'},docEditor:{value:'source text'},deleteDocBtn:{style:{}}};let draft=false;
  fn('duplicateDocument',{document:{getElementById:id=>els[id]},createNewDocument:()=>{draft=true;els.docTitle.value='';els.docEditor.value='';}})();
  assert.equal(draft,true);assert.equal(els.docTitle.value,'original copy');assert.equal(els.docEditor.value,'source text');
});
test('Brain audit does not report invented health',()=>{
  const messages=[];fn('auditAllSkills',{showToast:t=>messages.push(t),setTimeout:f=>f()})();
  assert.ok(messages.some(t=>/unavailable|not implemented|not verified/i.test(t)));
  assert.ok(!messages.some(t=>/optimal health|80%|audit complete/i.test(t)));
});
test('templates contain real line breaks',()=>{
  const text=source.match(/const PROMPT_TEMPLATES = \{[^]*?\n};/)[0];const scope={};vm.runInNewContext(text+';this.templates=PROMPT_TEMPLATES;',scope);
  for(const value of Object.values(scope.templates)){assert.ok(value.includes('\n'));assert.ok(!value.includes('\\n'));}
});
test('profile creation persists browser records before selecting them',()=>{
  let persisted=false,selected=false;
  const option={dataset:{}};const select={appendChild(){}};
  const scope={window:{switchProfile(){selected=true;assert.ok(persisted);}},prompt:()=> 'Repair Profile',alert(){},
    localStorage:{getItem:()=>null,setItem:(k,v)=>{if(k==='private-agent-browser-profiles'){const records=JSON.parse(v);assert.ok(records.some(r=>r.id==='repair-profile'));persisted=true;}}},
    document:{getElementById:()=>select,createElement:()=>option}};
  fn('createNewProfile',scope)();assert.ok(persisted);assert.ok(selected);
});
test('activity preserves explicit completion evidence on reload',()=>{
  const A=require('../frontend/activity-state.js');
  const state=A.createState({id:'r',state:'COMPLETED',updated_at:1,completion_verified:false,completion_basis:'response_only',acceptance_results:[]});
  assert.equal(state.run.completion_basis,'response_only');
  assert.equal(state.run.completion_verified,false);
});

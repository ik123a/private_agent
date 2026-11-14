import {build} from 'esbuild';
import {mkdir,writeFile,readFile,readdir,copyFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const root=new URL('../../',import.meta.url),out=new URL('frontend/vendor/artifacts/',root);
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const excluded=new Set(),shipped=new Set();
// Pinned Mermaid 12.2.0 flowchart + dagre only. Unused renderers/math/ELK
// fail closed at build-generated stubs rather than entering shipped assets.
const dynamicAllowlist=new Set(['./chunks/mermaid.core/flowDiagram-IUGLLWBU.mjs','./dagre-NK4GIZVX.mjs']);
const flowchartOnly={name:'structured-flowchart-only',setup(b){
    b.onResolve({filter:/.*/},args=>{
        if(args.kind==='dynamic-import'&&args.importer.replaceAll('\\','/').includes('/mermaid/')&&!dynamicAllowlist.has(args.path)){
            excluded.add(args.path);return {path:args.path,namespace:'unsupported-diagram'};
        }
    });
    b.onLoad({filter:/.*/,namespace:'unsupported-diagram'},()=>({contents:'throw Error("UNSUPPORTED_CONTENT");export default {};export const diagram={};',loader:'js'}));
}};
await mkdir(out,{recursive:true});
for(const [entry,name]of [['runtime-worker.mjs','worker.js'],['renderer.mjs','renderer.template.js']]){
    const result=await build({entryPoints:[fileURLToPath(new URL('frontend/preview/'+entry,root))],outfile:fileURLToPath(new URL(name,out)),bundle:true,minify:true,platform:'browser',format:'iife',conditions:['browser'],loader:{'.wasm':'binary'},nodePaths:[fileURLToPath(new URL('node_modules/',import.meta.url))],logLevel:'warning',metafile:true,plugins:entry==='renderer.mjs'?[flowchartOnly]:[]});
    for(const output of Object.values(result.metafile.outputs))for(const [path,info]of Object.entries(output.inputs)){
        if(!info.bytesInOutput)continue;
        const matches=[...path.replaceAll('\\','/').matchAll(/node_modules\/((?:@[^/]+\/)?[^/]+)/g)];if(matches.length)shipped.add(matches.at(-1)[1]);
    }
}
await writeFile(new URL('renderer.html',out),'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Artifact preview</title><style>body{margin:0;font:14px/1.5 system-ui;background:white;color:#202124}#artifact-root{display:block;min-height:100vh;padding:16px;box-sizing:border-box}</style></head><body><main id="artifact-root"></main><script src="/renderer.js"></script></body></html>');
const packages=[...new Set([...shipped,'@jitl/quickjs-ffi-types','mdn-data','source-map-js'])].sort();
const dependencies=[];await mkdir(new URL('licenses/',out),{recursive:true});
for(const name of packages){
    const directory=new URL('node_modules/'+name+'/',import.meta.url),pkg=JSON.parse(await readFile(new URL('package.json',directory)));
    const license=(await readdir(directory)).find(n=>/^licen[cs]e(?:\.|$)/i.test(n));if(!license)throw Error('Missing license '+name);
    const licenseText=await readFile(new URL(license,directory),'utf8');
    const declared=pkg.license||(name==='khroma'&&licenseText.includes('The MIT License')?'MIT':null);
    const selected=declared==='(MPL-2.0 OR Apache-2.0)'?'Apache-2.0':declared;
    if(!['MIT','ISC','BSD-2-Clause','BSD-3-Clause','Apache-2.0','CC0-1.0','Unlicense'].includes(selected))throw Error('Unapproved shipped license: '+name+' '+declared);
    const notice=name.replaceAll('/','-').replace('@','')+'.txt';await copyFile(new URL(license,directory),new URL('licenses/'+notice,out));
    dependencies.push({name,version:pkg.version,license:declared,selected_license:selected,notice,notice_sha256:hash(await readFile(new URL(license,directory)))});
}
const assets={};for(const name of ['worker.js','renderer.template.js','renderer.html']){const bytes=await readFile(new URL(name,out));assets[name]={sha256:hash(bytes),bytes:bytes.length};}
const inputs={};for(const name of ['runtime.mjs','guest-facade.js','dom-broker.js','content-policy.js','protocol.js','source-integrity.js','form-events.js','runtime-worker.mjs','renderer.mjs','visual-schema.js','charts.mjs','diagrams.mjs'])inputs['frontend/preview/'+name]=hash(await readFile(new URL('frontend/preview/'+name,root)));
inputs['scripts/preview_probe/build-production.mjs']=hash(await readFile(new URL('build-production.mjs',import.meta.url)));
if(Object.values(assets).reduce((n,a)=>n+a.bytes,0)>4*1024*1024)throw Error('Preview asset budget exceeded');
await writeFile(new URL('manifest.json',out),JSON.stringify({profile:'restricted-dom-v1',assets,inputs,dependencies,mermaid_dynamic_allowlist:[...dynamicAllowlist],excluded_dynamic_modules:[...excluded].sort(),lock_sha256:hash(await readFile(new URL('package-lock.json',import.meta.url)))},null,2)+'\n');
console.log(JSON.stringify(assets));

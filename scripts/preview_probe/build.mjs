import {build} from 'esbuild';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const root=new URL('./',import.meta.url);
await mkdir(new URL('dist/',root),{recursive:true});
await build({entryPoints:[new URL('browser-worker.mjs',root).pathname.replace(/^\/([A-Za-z]:)/,'$1')],outfile:new URL('dist/worker.js',root).pathname.replace(/^\/([A-Za-z]:)/,'$1'),bundle:true,minify:true,platform:'browser',format:'iife',loader:{'.wasm':'binary'},conditions:['browser'],logLevel:'warning'});
const bytes=await readFile(new URL('dist/worker.js',root));
await writeFile(new URL('dist/build.json',root),JSON.stringify({bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')},null,2));
console.log('Probe worker bytes:',bytes.length);

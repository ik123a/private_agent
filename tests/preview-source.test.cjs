const test=require('node:test'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const {verifyManifest}=require('../frontend/preview/source-integrity.js');
test('canonical immutable manifest digest is checked before runtime creation',async()=>{
    const files=[{path:'index.html',media_type:'text/html',content:'<p>safe</p>'}];
    const canonical='[{"content":"<p>safe</p>","media_type":"text/html","path":"index.html"}]';
    const digest=createHash('sha256').update(canonical).digest('hex');
    await verifyManifest({files,source_digest:digest},digest);
    await assert.rejects(verifyManifest({files:[{...files[0],content:'changed'}],source_digest:digest},digest),/SOURCE_DIGEST_INVALID/);
    await assert.rejects(verifyManifest({files:[],source_digest:digest},digest),/SOURCE_DIGEST_INVALID/);
});

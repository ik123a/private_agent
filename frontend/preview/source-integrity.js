/* Canonical F1 file digest, verified in the trusted wrapper before worker startup. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.PrivateAgentSourceIntegrity=factory();})(globalThis,function(){
    async function verifyManifest(source,expected){
        const fail=()=>{throw Error('SOURCE_DIGEST_INVALID');};
        if(!/^[a-f0-9]{64}$/.test(expected)||source?.source_digest!==expected||!Array.isArray(source.files)||!source.files.length||source.files.length>8)fail();
        const files=source.files.map(file=>{
            if(!file||!['path','media_type','content'].every(key=>typeof file[key]==='string'))fail();
            return {content:file.content,media_type:file.media_type,path:file.path};
        }).sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
        const text=JSON.stringify(files),bytes=new TextEncoder().encode(text);if(bytes.length>49152)fail();
        const actual=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
        if(actual!==expected)fail();return true;
    }
    return {verifyManifest};
});

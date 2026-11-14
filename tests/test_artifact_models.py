import unittest

from backend.core.artifact_models import ArtifactCreateInput, ArtifactReadInput, canonical_digest


def manifest(content='<!doctype html><p>Source only</p>', path='index.html'):
    return {'type':'html_app','title':'Synthetic app','entrypoint':path,
            'files':[{'path':path,'media_type':'text/html','content':content}]}


class ArtifactModelTests(unittest.TestCase):
    def test_exact_source_and_digest(self):
        item=ArtifactCreateInput.model_validate(manifest('a\r\nb'))
        self.assertEqual(item.files[0].content,'a\r\nb')
        self.assertEqual(canonical_digest(item),canonical_digest(item))
        self.assertNotEqual(canonical_digest(item),canonical_digest(ArtifactCreateInput.model_validate(manifest('a\nb'))))

    def test_utf8_file_limit(self):
        ArtifactCreateInput.model_validate(manifest('x'*16384))
        for source in ['x'*16385,'\u20ac'*6000]:
            with self.subTest(size=len(source)),self.assertRaises(ValueError):
                ArtifactCreateInput.model_validate(manifest(source))

    def test_version_and_count_limits(self):
        value=manifest('x'*16384)
        value['files'] += [{'path':'extra.txt','media_type':'text/plain','content':'x'*16384}]
        ArtifactCreateInput.model_validate(value)
        value['files'].append({'path':'over.txt','media_type':'text/plain','content':'x'})
        with self.assertRaises(ValueError): ArtifactCreateInput.model_validate(value)
        value=manifest()
        value['files'] += [{'path':f'{n}.txt','media_type':'text/plain','content':''} for n in range(8)]
        with self.assertRaises(ValueError): ArtifactCreateInput.model_validate(value)

    def test_windows_aliases(self):
        for path in ['../a.html','a/b.html','a\\b.html','C:a.html','\\\\host\\x.html',
                     'CON.txt','nul.html','COM1.js','.env','a%2ehtml','a.html:stream',
                     'a.html.','INDEX.HTML ','\x00.html','\uff41.html']:
            with self.subTest(path=path),self.assertRaises(ValueError):
                ArtifactCreateInput.model_validate(manifest(path=path))

    def test_types_mimes_duplicates_and_extra_fields(self):
        for kind in ['chart','diagram','python','HTML_APP']:
            v=manifest();v['type']=kind
            with self.subTest(kind=kind),self.assertRaises(ValueError): ArtifactCreateInput.model_validate(v)
        v=manifest();v['files'].append({'path':'INDEX.HTML','media_type':'text/html','content':'x'})
        with self.assertRaises(ValueError): ArtifactCreateInput.model_validate(v)
        v=manifest();v['files'][0]['media_type']='application/javascript'
        with self.assertRaises(ValueError): ArtifactCreateInput.model_validate(v)
        v=manifest();v['run_id']='forged'
        with self.assertRaises(ValueError): ArtifactCreateInput.model_validate(v)

    def test_read_schema_is_closed_and_paged(self):
        import uuid
        ArtifactReadInput(artifact_id=str(uuid.uuid4()),version=1,path='index.html')
        for field,value in [('limit',3001),('offset',-1),('path','../file'),('version',0)]:
            args=dict(artifact_id=str(uuid.uuid4()),version=1,path='index.html');args[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError): ArtifactReadInput(**args)

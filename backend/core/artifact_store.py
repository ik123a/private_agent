"""Transaction-local artifact reads. Source is never executable HTTP content."""
import hashlib
import json
from backend.core.artifact_schema import migrate
from backend.core.artifact_models import ArtifactError,ArtifactCreateInput,canonical_digest,valid_id


class ArtifactStore:
    migrate=staticmethod(migrate)

    @staticmethod
    def get_metadata(db,identifier):
        valid_id(identifier)
        row=db.execute('SELECT id,conversation_id,parent_run_id,type,title,current_version,created_at,updated_at FROM artifacts WHERE id=?',(identifier,)).fetchone()
        if not row: raise ArtifactError('ARTIFACT_NOT_FOUND',404)
        value=dict(zip(('artifact_id','conversation_id','parent_run_id','type','title','current_version','created_at','updated_at'),row))
        head=db.execute('SELECT digest,source_bytes FROM artifact_versions WHERE artifact_id=? AND version=?',
                        (identifier,value['current_version'])).fetchone()
        if not head:raise ArtifactError('ARTIFACT_CORRUPT',409)
        return {**value,'source_digest':head[0],'byte_count':head[1],'render_status':'not_started','error_state':None}

    @staticmethod
    def list_metadata(db,scope,cursor=0,limit=25):
        rows=db.execute('SELECT id FROM artifacts WHERE conversation_id=? ORDER BY created_at,id LIMIT ? OFFSET ?',
                        (scope,limit,cursor)).fetchall()
        return [ArtifactStore.get_metadata(db,r[0]) for r in rows]

    @staticmethod
    def get_version(db,identifier,version):
        meta=ArtifactStore.get_metadata(db,identifier)
        row=db.execute('SELECT digest,source_bytes,metadata FROM artifact_versions WHERE artifact_id=? AND version=?',
                       (identifier,version)).fetchone()
        if not row: raise ArtifactError('ARTIFACT_VERSION_NOT_FOUND',404)
        files=[dict(zip(('path','media_type','content','sha256'),r)) for r in db.execute(
            'SELECT path,media_type,content_utf8,sha256 FROM artifact_files WHERE artifact_id=? AND version=? ORDER BY path',
            (identifier,version))]
        try:
            revision=json.loads(row[2])
            value=ArtifactCreateInput(type=meta['type'],title=meta['title'],entrypoint=revision['entrypoint'],
                files=[{k:f[k] for k in ('path','media_type','content')} for f in files])
            if canonical_digest(value)!=row[0] or sum(len(f['content'].encode()) for f in files)!=row[1]: raise ValueError()
            if any(hashlib.sha256(f['content'].encode()).hexdigest()!=f['sha256'] for f in files): raise ValueError()
        except (ValueError,KeyError,TypeError): raise ArtifactError('ARTIFACT_CORRUPT',409) from None
        return {**meta,**revision,'version':version,'source_digest':row[0],'byte_count':row[1],
                'files':files,'render_status':'not_started','error_state':None}

    @staticmethod
    def get_receipt(db,action_id):
        row=db.execute('SELECT run_id,draft_id,digest,receipt FROM artifact_mutations WHERE action_id=?',(action_id,)).fetchone()
        return row

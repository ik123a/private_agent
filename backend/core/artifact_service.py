"""Inert artifact policy and persistence. No preview, interpreter or network client."""
import copy
import hashlib
import io
import json
import sqlite3
import time
import uuid
import zipfile
from contextlib import closing

from backend.core.artifact_models import (ArtifactCreateInput,ArtifactReadInput,ArtifactContext,
    PreparedArtifactAction,ArtifactError,ArtifactUpdateInput,ArtifactUserUpdate,ArtifactRestore,canonical_digest,compact,valid_conversation,
    valid_id,safe_path,STORAGE_LIMIT,DATABASE_LIMIT,check_depth,ARGUMENT_LIMIT)
from backend.core.artifact_store import ArtifactStore
from backend.core.approval_policy import approval_is_current


class ArtifactService:
    storage_limit=STORAGE_LIMIT
    database_limit=DATABASE_LIMIT

    def __init__(self,store,enabled=False,conversation_loader=None):
        self.store,self.enabled,self.conversation_loader=store,bool(enabled),conversation_loader
        self.fault=lambda step:None
        self.initialization_error=None
        if self.enabled:
            try:
                with closing(store.connect()) as db,db:
                    db.execute('BEGIN IMMEDIATE');ArtifactStore.migrate(db)
            except (sqlite3.Error,ValueError):
                self.enabled=False;self.initialization_error='ARTIFACT_SCHEMA_UNAVAILABLE'

    def require_enabled(self):
        if not self.enabled: raise ArtifactError('ARTIFACTS_DISABLED',403)

    def capabilities(self):
        import os
        from backend.core.preview_sessions import preview_manager
        available=self.enabled and os.getenv('PRIVATE_AGENT_PREVIEWS_ENABLED','false').lower()=='true' and preview_manager.available()
        return {'enabled':self.enabled,'phase':'F5' if self.enabled else 'disabled','accepted_types':['html_app','markdown','code','chart','diagram'] if self.enabled else [],
                'conversation_integration':self.enabled,'version_scoped_references':self.enabled,
                'versioned_editing':self.enabled,'max_versions':50,
                'preview_types':['html_app','markdown','code','chart','diagram'] if available else [],'runtime_installed':available,'max_files':8,'max_file_bytes':16384,
                'max_source_bytes':32768,'max_argument_bytes':49152,'max_body_bytes':98304,
                'initialization_error':self.initialization_error}

    def validate_binding(self,conversation_id,model,disclosure,artifact_ids=(),references=()):
        self.require_enabled();valid_conversation(conversation_id)
        if not model.startswith('ollama/') and not disclosure: raise ArtifactError('ARTIFACT_DISCLOSURE_DENIED',403)
        if not self.conversation_loader or not any(isinstance(c,dict) and c.get('id')==conversation_id for c in self.conversation_loader()):
            raise ArtifactError('ARTIFACT_CONVERSATION_NOT_FOUND',404)
        with closing(self.store.connect()) as db:
            for identifier in artifact_ids:
                if ArtifactStore.get_metadata(db,identifier)['conversation_id']!=conversation_id:
                    raise ArtifactError('ARTIFACT_SCOPE_DENIED',403)
            for reference in references:
                if reference['artifact_id'] not in artifact_ids:raise ArtifactError('ARTIFACT_SCOPE_DENIED',403)
                source=ArtifactStore.get_version(db,reference['artifact_id'],reference['version'])
                self.reject_secrets({'title':source['title'],'files':source['files']})

    def context(self,run,action_id,attempt_id=None):
        identifiers=list(run.get('artifact_ids',[]))+[x['artifact_id'] for x in run.get('interactive_artifacts',[])]
        refs=run.get('artifact_references',[])
        versions=tuple((x['artifact_id'],x['version']) for x in [*refs,*run.get('interactive_artifacts',[])]) if refs else ()
        return ArtifactContext(run['id'],run.get('conversation_id') or '',attempt_id,action_id,
            (run.get('active_model') or run['model']).partition('/')[0],run.get('allow_artifacts',False),
            run.get('allow_artifact_source_disclosure',False),tuple(identifiers),versions)

    def authorize(self,context):
        self.require_enabled()
        if not isinstance(context,ArtifactContext) or not context.allow_artifacts:
            raise ArtifactError('ARTIFACT_PERMISSION_DENIED',403)
        run=self.store.get(context.run_id)
        if not run.get('allow_artifacts') or run.get('conversation_id')!=context.conversation_id:
            raise ArtifactError('ARTIFACT_SCOPE_DENIED',403)
        if context.provider!='ollama' and not run.get('allow_artifact_source_disclosure'):
            raise ArtifactError('ARTIFACT_DISCLOSURE_DENIED',403)

    def reject_secrets(self,value):
        policy=self.store.policy_loader()
        strings=[]
        def collect(v):
            if isinstance(v,str): strings.append(v)
            elif isinstance(v,list):
                for x in v:collect(x)
            elif isinstance(v,dict):
                for x in v.values():collect(x)
        collect(value)
        content=''.join(f.get('content','') for f in value.get('files',[])) if isinstance(value,dict) else ''
        if policy.contains_secret(value) or any(s in ''.join(strings) or s in content for s in policy.secrets):
            raise ArtifactError('ARTIFACT_SECRET_REJECTED',403)

    def prepare(self,name,args,context):
        self.authorize(context)
        try:
            check_depth(args)
            if len(compact(args).encode())>ARGUMENT_LIMIT: raise ArtifactError('ARTIFACT_ARGUMENT_LIMIT',413)
            model={'artifact_create':ArtifactCreateInput,'artifact_read':ArtifactReadInput,'artifact_update':ArtifactUpdateInput}.get(name)
            if model is None: raise ArtifactError('ARTIFACT_TOOL_UNAVAILABLE')
            value=model.model_validate(args).model_dump()
        except ArtifactError: raise
        except (ValueError,TypeError,UnicodeError): raise ArtifactError() from None
        self.reject_secrets(value)
        if name=='artifact_read': self.read_page(value,context)
        if name=='artifact_update':
            if value['artifact_id'] not in context.allowed_artifact_ids:raise ArtifactError('ARTIFACT_SCOPE_DENIED',403)
            current=self.get_metadata(value['artifact_id'])
            if current['conversation_id']!=context.conversation_id:raise ArtifactError('ARTIFACT_SCOPE_DENIED',403)
            if current['current_version']!=value['expected_version']:raise ArtifactError('ARTIFACT_VERSION_CONFLICT',409)
            if current['type']!=value['type'] or current['title']!=value['title']:raise ArtifactError('ARTIFACT_IDENTITY_CONFLICT',409)
        digest=hashlib.sha256(compact([name,value]).encode()).hexdigest()
        return PreparedArtifactAction(context,name,value,digest)

    def check_quota(self,db,source_bytes=0,conversation_id=None):
        total=db.execute('SELECT COALESCE(SUM(source_bytes),0) FROM artifact_versions').fetchone()[0]
        total+=db.execute('SELECT COALESCE(SUM(source_bytes),0) FROM artifact_drafts').fetchone()[0]
        db_bytes=db.execute('PRAGMA page_count').fetchone()[0]*db.execute('PRAGMA page_size').fetchone()[0]
        if total+source_bytes>self.storage_limit or db_bytes>=self.database_limit:
            raise ArtifactError('ARTIFACT_STORAGE_LIMIT',413)
        if conversation_id is not None:
            count=db.execute('SELECT COUNT(*) FROM artifacts').fetchone()[0]
            local=db.execute('SELECT COUNT(*) FROM artifacts WHERE conversation_id=?',(conversation_id,)).fetchone()[0]
            if count>=1000 or local>=100: raise ArtifactError('ARTIFACT_COUNT_LIMIT',413)

    def stage_in(self,db,run,prepared):
        self.authorize(prepared.context)
        ctx=prepared.context
        if run['id']!=ctx.run_id or run['state'] in {'COMPLETED','FAILED','CANCELLED'}: raise ArtifactError('ARTIFACT_STALE',409)
        old=db.execute('SELECT id,digest FROM artifact_drafts WHERE action_id=?',(ctx.action_id,)).fetchone()
        if old:
            if old[1]!=prepared.digest: raise ArtifactError('ARTIFACT_CONFLICT',409)
            return {'draft_id':old[0],'digest':old[1],'operation':prepared.operation}
        args=prepared.canonical_arguments
        size=sum(len(f['content'].encode()) for f in args['files']) if prepared.operation!='artifact_read' else 0
        self.reject_secrets(args);self.check_quota(db,size,ctx.conversation_id if prepared.operation=='artifact_create' else None)
        identifier=str(uuid.uuid4())
        db.execute('INSERT OR IGNORE INTO artifact_conversations VALUES (?,?)',(ctx.conversation_id,time.time()))
        db.execute('INSERT INTO artifact_drafts VALUES (?,?,?,?,?,?,?,?,?)',
            (identifier,ctx.run_id,ctx.attempt_id,ctx.action_id,prepared.digest,
             compact({'operation':prepared.operation,'arguments':args}),'pending',time.time(),size))
        self.fault('draft_inserted')
        return {'draft_id':identifier,'digest':prepared.digest,'operation':prepared.operation}

    def draft_in(self,db,run_id,ref):
        if not isinstance(ref,dict) or set(ref)!={'draft_id','digest','operation'}: raise ArtifactError('ARTIFACT_REFERENCE_INVALID')
        valid_id(ref['draft_id'])
        row=db.execute('SELECT action_id,digest,payload,state FROM artifact_drafts WHERE id=? AND run_id=?',
                       (ref['draft_id'],run_id)).fetchone()
        if not row: raise ArtifactError('ARTIFACT_DRAFT_NOT_FOUND',404)
        try:
            value=json.loads(row[2]);expected=hashlib.sha256(compact([value['operation'],value['arguments']]).encode()).hexdigest()
            if row[1]!=ref['digest'] or row[1]!=expected or value['operation']!=ref['operation']: raise ValueError()
        except (ValueError,KeyError,TypeError): raise ArtifactError('ARTIFACT_CORRUPT',409) from None
        return row[0],value,row[3]

    def commit_in(self,db,run,ref):
        self.require_enabled()
        action_id,value,state=self.draft_in(db,run['id'],ref)
        old=ArtifactStore.get_receipt(db,action_id)
        if old:
            if old[:3]!=(run['id'],ref['draft_id'],ref['digest']): raise ArtifactError('ARTIFACT_CONFLICT',409)
            return json.loads(old[3])
        action=run.get('in_flight')
        if run['state']!='RUNNING' or not action or action['id']!=action_id or not action.get('approved') or state!='pending':
            raise ArtifactError('ARTIFACT_APPROVAL_REQUIRED',409)
        if value['operation'] != 'artifact_read' and not approval_is_current(action):
            raise ArtifactError('ARTIFACT_APPROVAL_EXPIRED',409)
        if action.get('arguments',{}).get('artifact_ref')!=ref: raise ArtifactError('ARTIFACT_CONFLICT',409)
        ctx=self.context(run,action_id)
        prepared=self.prepare(value['operation'],value['arguments'],ctx)
        if prepared.digest!=ref['digest']: raise ArtifactError('ARTIFACT_CONFLICT',409)
        next_bytes=sum(len(f['content'].encode()) for f in value['arguments'].get('files',[]))
        self.check_quota(db,next_bytes,conversation_id=run['conversation_id'] if value['operation']=='artifact_create' else None)
        if value['operation']=='artifact_read':
            result={'verified':True,'artifact_page_ref':ref,'disclosure_class':'artifact'}
        elif value['operation']=='artifact_update':
            args=prepared.canonical_arguments
            result=self.append_version(db,args['artifact_id'],args,args['expected_version'],
                {'origin':'model_action','producing_run_id':run['id'],'action_id':action_id,
                 'attempt_id':action.get('attempt_id'),'change_summary':args['change_summary'],'restored_from_version':None})
            result.update(action_id=action_id,verified=True,disclosure_class='artifact')
        else:
            args=prepared.canonical_arguments;identifier=str(uuid.uuid4());now=time.time()
            db.execute('INSERT INTO artifacts VALUES (?,?,?,?,?,?,?,?)',
                (identifier,run['conversation_id'],run['id'],args['type'],args['title'],1,now,now))
            meta={'entrypoint':args['entrypoint'],'created_at':now,'origin':'model_action',
                  'producing_run_id':run['id'],'action_id':action_id,'attempt_id':action.get('attempt_id'),
                  'base_version':None,'change_summary':'','restored_from_version':None}
            source_digest=canonical_digest(args)
            size=sum(len(f['content'].encode()) for f in args['files'])
            db.execute('INSERT INTO artifact_versions VALUES (?,?,?,?,?)',(identifier,1,source_digest,size,compact(meta)))
            self.fault('version_inserted')
            for f in args['files']:
                db.execute('INSERT INTO artifact_files VALUES (?,?,?,?,?,?)',
                    (identifier,1,f['path'],f['media_type'],f['content'],hashlib.sha256(f['content'].encode()).hexdigest()))
            result={'artifact_id':identifier,'version':1,'digest':source_digest,'action_id':action_id,
                    'verified':True,'disclosure_class':'artifact'}
        db.execute('INSERT INTO artifact_mutations VALUES (?,?,?,?,?)',
                   (action_id,run['id'],ref['draft_id'],ref['digest'],compact(result)))
        db.execute("UPDATE artifact_drafts SET state='committed' WHERE id=?",(ref['draft_id'],))
        self.fault('receipt_inserted')
        return result

    def append_version(self,db,identifier,args,expected,provenance):
        current=ArtifactStore.get_metadata(db,identifier)
        if current['current_version']!=expected:raise ArtifactError('ARTIFACT_VERSION_CONFLICT',409)
        if expected>=50:raise ArtifactError('ARTIFACT_VERSION_LIMIT',413)
        # Stable identity: this slice edits source, not artifact type/title.
        model=ArtifactCreateInput.model_validate({k:args[k] for k in ('type','title','entrypoint','files')})
        if model.type!=current['type'] or model.title!=current['title']:raise ArtifactError('ARTIFACT_IDENTITY_CONFLICT',409)
        value=model.model_dump();self.reject_secrets(value)
        size=sum(len(f['content'].encode()) for f in value['files']);self.check_quota(db,size)
        version=expected+1;now=time.time();digest=canonical_digest(value)
        meta={'entrypoint':value['entrypoint'],'created_at':now,'base_version':expected,**provenance}
        db.execute('INSERT INTO artifact_versions VALUES (?,?,?,?,?)',(identifier,version,digest,size,compact(meta)))
        self.fault('version_inserted')
        for f in value['files']:
            db.execute('INSERT INTO artifact_files VALUES (?,?,?,?,?,?)',
                (identifier,version,f['path'],f['media_type'],f['content'],hashlib.sha256(f['content'].encode()).hexdigest()))
        db.execute('UPDATE artifacts SET current_version=?,updated_at=? WHERE id=?',(version,now,identifier))
        self.fault('head_updated')
        return {'artifact_id':identifier,'version':version,'digest':digest}

    def user_mutation(self,identifier,body,operation):
        self.require_enabled();valid_id(identifier)
        try:
            check_depth(body)
            if len(compact(body).encode())>ARGUMENT_LIMIT:raise ArtifactError('ARTIFACT_ARGUMENT_LIMIT',413)
            request=(ArtifactUserUpdate if operation=='user_edit' else ArtifactRestore).model_validate(body).model_dump()
        except ArtifactError:raise
        except (ValueError,TypeError,UnicodeError):raise ArtifactError() from None
        self.reject_secrets(request)
        if operation=='restore' and not request['confirmed']:raise ArtifactError('ARTIFACT_RESTORE_CONFIRMATION_REQUIRED',403)
        digest=hashlib.sha256(compact([operation,identifier,request]).encode()).hexdigest()
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            old=db.execute('SELECT artifact_id,digest,receipt FROM artifact_user_mutations WHERE request_id=?',(request['request_id'],)).fetchone()
            if old:
                if old[:2]!=(identifier,digest):raise ArtifactError('ARTIFACT_REQUEST_CONFLICT',409)
                return json.loads(old[2])
            current=ArtifactStore.get_metadata(db,identifier)
            if current['current_version']!=request['expected_version']:raise ArtifactError('ARTIFACT_VERSION_CONFLICT',409)
            restored=None
            if operation=='restore':
                restored=request['version'];source=ArtifactStore.get_version(db,identifier,restored)
                args={k:source[k] for k in ('type','title','entrypoint','files')}
                args['files']=[{k:f[k] for k in ('path','media_type','content')} for f in args['files']]
            else:args={'type':current['type'],'title':current['title'],'entrypoint':request['entrypoint'],'files':request['files']}
            result=self.append_version(db,identifier,args,request['expected_version'],
                {'origin':operation,'producing_run_id':None,'action_id':None,'attempt_id':None,
                 'change_summary':request.get('change_summary',''),'restored_from_version':restored})
            db.execute('INSERT INTO artifact_user_mutations VALUES (?,?,?,?)',(request['request_id'],identifier,digest,compact(result)))
            self.fault('receipt_inserted')
            self.store._event(db,current['parent_run_id'],'artifact_version_created',{**result,'conversation_id':current['conversation_id'],'origin':operation})
            self.fault('events_inserted')
            return result

    def user_update(self,identifier,body):return self.user_mutation(identifier,body,'user_edit')

    def restore(self,identifier,body):return self.user_mutation(identifier,body,'restore')

    def read_page(self,args,context):
        if args['artifact_id'] not in context.allowed_artifact_ids: raise ArtifactError('ARTIFACT_SCOPE_DENIED',403)
        if context.allowed_artifact_versions and (args['artifact_id'],args['version']) not in context.allowed_artifact_versions:
            raise ArtifactError('ARTIFACT_VERSION_SCOPE_DENIED',403)
        value=self.get_version(args['artifact_id'],args['version'])
        if value['conversation_id']!=context.conversation_id: raise ArtifactError('ARTIFACT_SCOPE_DENIED',403)
        item=next((f for f in value['files'] if f['path']==args['path']),None)
        if item is None: raise ArtifactError('ARTIFACT_FILE_NOT_FOUND',404)
        text=item['content'];offset=args['offset']
        if offset>len(text): raise ArtifactError('ARTIFACT_OFFSET_INVALID')
        end=min(len(text),offset+args['limit'])
        return {'artifact_id':args['artifact_id'],'version':args['version'],'path':args['path'],
            'type':value['type'],'title':value['title'],'entrypoint':value['entrypoint'],'file_names':[f['path'] for f in value['files']],
            'content':text[offset:end],'offset':offset,'offset_unit':'characters',
            'byte_count':len(text[offset:end].encode()),'truncated':end<len(text),'next_offset':end if end<len(text) else None,'verified':True}

    def resolve_history(self,history,context):
        self.authorize(context);result=copy.deepcopy(history)
        def owned_arguments(ref):
            with closing(self.store.connect()) as db:_,draft,_=self.draft_in(db,context.run_id,ref)
            self.reject_secrets(draft['arguments'])
            return draft
        def resolve(value):
            if isinstance(value,dict):
                if set(value)=={'artifact_source_ref'}:
                    return owned_arguments(value['artifact_source_ref'])['arguments']
                if 'artifact_page_ref' in value:
                    draft=owned_arguments(value['artifact_page_ref'])
                    return self.read_page(draft['arguments'],context)
                return {k:resolve(v) for k,v in value.items()}
            if isinstance(value,list): return [resolve(v) for v in value]
            return value
        # Provider wire strings must be rebuilt without persisting them again.
        for message in result:
            if message.get('role')=='assistant' and message.get('content'):
                try:body=json.loads(message['content'])
                except (ValueError,TypeError):body=None
                if isinstance(body,dict) and set(body)=={'artifact_json_action_ref'}:
                    draft=owned_arguments(body['artifact_json_action_ref'])
                    message['content']=compact({'tool':draft['operation'],'arguments':draft['arguments']})
            for call in message.get('tool_calls',[]):
                if call.get('function',{}).get('name','').startswith('artifact_'):
                    args=json.loads(call['function']['arguments'])
                    call['function']['arguments']=compact(resolve(args))
            if message.get('role')=='tool':
                try:content=json.loads(message['content'])
                except (ValueError,TypeError):continue
                message['content']=compact(resolve(content))
        return result

    def list_metadata(self,conversation_id,cursor=0,limit=25):
        self.require_enabled();valid_conversation(conversation_id)
        with closing(self.store.connect()) as db:value=ArtifactStore.list_metadata(db,conversation_id,cursor,limit)
        return self.store.policy_loader().project(value)

    def get_metadata(self,identifier):
        self.require_enabled()
        with closing(self.store.connect()) as db:value=ArtifactStore.get_metadata(db,identifier)
        return self.store.policy_loader().project(value)

    def get_version(self,identifier,version):
        self.require_enabled()
        with closing(self.store.connect()) as db:value=ArtifactStore.get_version(db,identifier,version)
        self.reject_secrets({'title':value['title'],'files':value['files']})
        return value

    def versions(self,identifier):
        self.get_metadata(identifier)
        with closing(self.store.connect()) as db:
            result=[]
            for r in db.execute('SELECT version,digest,source_bytes,metadata FROM artifact_versions WHERE artifact_id=? ORDER BY version',(identifier,)):
                try:entrypoint=safe_path(json.loads(r[3])['entrypoint'])
                except (ValueError,TypeError,KeyError):raise ArtifactError('ARTIFACT_CORRUPT',409) from None
                self.reject_secrets({'entrypoint':entrypoint})
                result.append({'version':r[0],'source_digest':r[1],'byte_count':r[2],'entrypoint':entrypoint})
            return result

    def download(self,identifier,version):
        data=self.get_version(identifier,version);buffer=io.BytesIO()
        manifest={'artifact_id':identifier,'version':version,'digest':data['source_digest'],
                  'runtime_profile':'restricted-dom-v1','warning':'Source export only. External execution is outside Private Agent isolation.'}
        with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_STORED) as archive:
            for name,content in [('manifest.json',compact(manifest))]+[(f['path'],f['content']) for f in data['files']]:
                info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.external_attr=0o600<<16
                archive.writestr(info,content.encode('utf-8'))
        return buffer.getvalue()

"""Authenticated inert-source APIs. There is deliberately no HTML preview route."""
import json
from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse,Response
from pydantic import ValidationError
from backend.core.artifact_models import ArtifactError,BODY_LIMIT,check_depth,valid_conversation

PRIVATE_HEADERS={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'}


async def bounded_json(request):
    if request.headers.get('content-encoding','identity')!='identity': raise ArtifactError('ARTIFACT_ENCODING_UNSUPPORTED')
    chunks=[];size=0
    async for chunk in request.stream():
        size+=len(chunk)
        if size>BODY_LIMIT: raise ArtifactError('ARTIFACT_BODY_LIMIT',413)
        chunks.append(chunk)
    try:
        def invalid_constant(_):raise ValueError()
        value=json.loads(b''.join(chunks),parse_constant=invalid_constant)
        check_depth(value)
        if not isinstance(value,dict): raise ValueError()
        return value
    except (ValueError,TypeError,RecursionError,UnicodeError):raise ArtifactError('ARTIFACT_REQUEST_INVALID') from None


def failure(error):
    return JSONResponse({'detail':error.code},status_code=error.status,headers=PRIVATE_HEADERS)


def build_artifact_router(get_store):
    router=APIRouter()

    def output(operation):
        try:return JSONResponse(operation(),headers=PRIVATE_HEADERS)
        except ArtifactError as error:return failure(error)
        except (ValueError,TypeError,KeyError,ValidationError):return failure(ArtifactError())
        except Exception:return failure(ArtifactError('ARTIFACT_STORAGE_UNAVAILABLE',503))

    @router.get('/api/artifacts/capabilities')
    def capabilities():return output(lambda:get_store().artifacts.capabilities())

    @router.get('/api/artifacts')
    def listing(conversation_id:str,cursor:str='0',limit:str='25'):
        def fetch():
            valid_conversation(conversation_id)
            start,count=int(cursor),int(limit)
            if start<0 or start>1000 or not 1<=count<=100:raise ArtifactError('ARTIFACT_PAGE_INVALID')
            records=get_store().artifacts.list_metadata(conversation_id,start,count)
            return {'artifacts':records,'next_cursor':start+count if len(records)==count else None}
        return output(fetch)

    @router.get('/api/artifacts/{identifier}')
    def metadata(identifier:str):return output(lambda:get_store().artifacts.get_metadata(identifier))

    @router.get('/api/artifacts/{identifier}/versions')
    def versions(identifier:str):return output(lambda:{'versions':get_store().artifacts.versions(identifier)})

    @router.post('/api/artifacts/{identifier}/versions')
    async def save_version(identifier:str,request:Request):
        try:
            import asyncio
            body=await asyncio.wait_for(bounded_json(request),timeout=5)
            return output(lambda:get_store().artifacts.user_update(identifier,body))
        except ArtifactError as error:return failure(error)
        except (TimeoutError,asyncio.TimeoutError):return failure(ArtifactError('ARTIFACT_REQUEST_TIMEOUT',408))

    @router.post('/api/artifacts/{identifier}/restore')
    async def restore(identifier:str,request:Request):
        try:
            import asyncio
            body=await asyncio.wait_for(bounded_json(request),timeout=5)
            return output(lambda:get_store().artifacts.restore(identifier,body))
        except ArtifactError as error:return failure(error)
        except (TimeoutError,asyncio.TimeoutError):return failure(ArtifactError('ARTIFACT_REQUEST_TIMEOUT',408))

    def revision(version):
        value=int(version)
        if not 1<=value<=50:raise ArtifactError('ARTIFACT_VERSION_INVALID')
        return value

    @router.get('/api/artifacts/{identifier}/versions/{version}')
    def source(identifier:str,version:str):
        return output(lambda:get_store().artifacts.get_version(identifier,revision(version)))

    @router.get('/api/artifacts/{identifier}/versions/{version}/download')
    def download(identifier:str,version:str):
        try:
            number=revision(version);service=get_store().artifacts
            content=service.download(identifier,number)
            return Response(content,media_type='application/zip',headers={**PRIVATE_HEADERS,
                'Content-Disposition':f'attachment; filename="artifact-{identifier}-v{number}.zip"'})
        except ArtifactError as error:return failure(error)
        except (ValueError,TypeError):return failure(ArtifactError())
        except Exception:return failure(ArtifactError('ARTIFACT_STORAGE_UNAVAILABLE',503))

    @router.post('/api/artifacts/{identifier}/versions/{version}/preview')
    async def preview(identifier:str,version:str,request:Request):
        try:
            import os
            import asyncio
            import ipaddress
            if os.getenv('PRIVATE_AGENT_PREVIEWS_ENABLED','false').lower()!='true':raise ArtifactError('PREVIEWS_DISABLED',403)
            if not request.client or not ipaddress.ip_address(request.client.host).is_loopback:raise ArtifactError('PREVIEW_LOCAL_ONLY',403)
            body=await asyncio.wait_for(bounded_json(request),timeout=5)
            if body:raise ArtifactError('ARTIFACT_REQUEST_INVALID')
            source=get_store().artifacts.get_version(identifier,revision(version))
            from backend.core.preview_sessions import preview_manager
            parent=request.url.scheme+'://'+request.headers['host']
            return JSONResponse(preview_manager.open(source,parent),headers=PRIVATE_HEADERS)
        except ArtifactError as error:return failure(error)
        except (ValueError,OSError,TimeoutError,asyncio.TimeoutError):return failure(ArtifactError('PREVIEW_UNAVAILABLE',503))

    @router.get('/api/runs/{run_id}/pending-artifact')
    def pending(run_id:str):
        def fetch():
            from contextlib import closing
            store=get_store();store.artifacts.require_enabled()
            try:run=store.get(run_id)
            except KeyError:raise ArtifactError('ARTIFACT_RUN_NOT_FOUND',404) from None
            action=run.get('pending_action')
            if run['state'] not in {'WAITING_FOR_APPROVAL','PAUSED','BLOCKED'} or not action or action['tool'] not in {'artifact_create','artifact_update'}:
                raise ArtifactError('ARTIFACT_APPROVAL_STALE',409)
            ref=action.get('arguments',{}).get('artifact_ref')
            with closing(store.connect()) as db:
                action_id,value,state=store.artifacts.draft_in(db,run_id,ref)
            if action_id!=action['id'] or state!='pending':raise ArtifactError('ARTIFACT_APPROVAL_STALE',409)
            store.artifacts.reject_secrets(value)
            return {'run_id':run_id,'action_id':action_id,'digest':ref['digest'],**value['arguments']}
        return output(fetch)

    return router

import asyncio
import json
from typing import Literal
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.requests import ClientDisconnect
from pydantic import BaseModel, Field, ConfigDict, field_validator
from pydantic import ValidationError
from backend.core.artifact_models import ArtifactError,ArtifactReference,valid_conversation,valid_id
from backend.api.artifact_routes import bounded_json,failure
from backend.core.paths import DATA_DIR, workspace_root
from backend.core.healing import HealingModule
from backend.core.runs import RunStore, RunEngine, TERMINAL
from backend.core.tool_registry import MAX_CONTEXT_FILES, ToolRegistry
from backend.core.execution_model import ExecutionModel
from backend.core.capabilities import ModelCapabilities
from backend.core.provider_policy import MAX_COMPLETION_TOKENS, check_provider_chain
from backend.core.goal_acceptance import AcceptanceCheck

run_router = APIRouter(prefix='/api/runs')
store = RunStore(DATA_DIR / 'runs.sqlite3')
execution_model = ExecutionModel()
engine = RunEngine(store, ToolRegistry(workspace_root(), hermes_tools_enabled=True), execution_model)


class RunEventResponse(StreamingResponse):
    send_timeout=10

    async def __call__(self,scope,receive,send):
        timed_out = False
        async def bounded_send(message):
            nonlocal timed_out
            try:
                await asyncio.wait_for(send(message),self.send_timeout)
            except TimeoutError:
                timed_out = True
                raise
        try:
            await super().__call__(scope,receive,bounded_send)
        except ClientDisconnect as exc:
            # Python 3.11+ TimeoutError subclasses OSError, which Starlette maps to ClientDisconnect.
            if timed_out:
                raise TimeoutError("stream send timed out") from exc
            raise


class RunRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    goal: str = Field(min_length=1, max_length=20000)
    model: str = Field(default='ollama/llama3.2', max_length=200)
    mode: Literal['execute', 'plan'] = 'execute'
    source_run_id: str | None = Field(default=None, min_length=36, max_length=36)
    workspace_files: list[str] = Field(default_factory=list, max_length=MAX_CONTEXT_FILES)
    max_model_calls: int = Field(default=12, ge=1, le=100)
    max_tool_calls: int = Field(default=10, ge=1, le=100)
    max_seconds: int = Field(default=300, ge=1, le=3600)
    routing_policy: Literal['local_only', 'balanced', 'nvidia_only', 'selected_model', 'custom_chain'] = 'local_only'
    fallback_models: list[str] = Field(default_factory=list, max_length=5)
    allow_workspace_content: bool = False
    allow_cross_provider_fallback: bool = False
    streaming: bool = True
    allow_provider_reasoning: bool = False
    reasoning_effort: str | None = Field(default=None, max_length=8)
    max_output_tokens: int | None = Field(default=None, strict=True, ge=1, le=MAX_COMPLETION_TOKENS)
    conversation_id:str | None=Field(default=None,max_length=128)
    allow_artifacts:bool=False
    allow_artifact_source_disclosure:bool=False
    artifact_ids:list[str]=Field(default_factory=list,max_length=10)
    artifact_references:list[ArtifactReference]=Field(default_factory=list,max_length=10)
    acceptance_checks:list[AcceptanceCheck] | None=Field(default=None,max_length=10)


def get_run(run_id):
    try:
        return store.public_snapshot(run_id)
    except KeyError:
        raise HTTPException(404, 'Run not found.') from None


@run_router.get('')
def list_runs(summary: bool = False):
    return {'runs': store.public_runs(summary=summary)}


@run_router.post('')
async def create_run(request: Request):
    try:
        req=RunRequest.model_validate(await bounded_json(request))
        for identifier in req.artifact_ids:valid_id(identifier)
    except ArtifactError as error:return failure(error)
    except (ValueError,TypeError,ValidationError):return failure(ArtifactError('RUN_REQUEST_INVALID'))
    try:
        check_provider_chain(req.model, req.fallback_models, req.routing_policy, req.allow_cross_provider_fallback)
    except (ValueError, PermissionError) as exc:
        raise HTTPException(400, str(exc)) from None
    if req.routing_policy == 'local_only' and any(not m.startswith('ollama/') for m in [req.model] + req.fallback_models):
        raise HTTPException(400, 'Local-only runs require Ollama models.')
    if req.workspace_files and not req.allow_workspace_content and any(
        not candidate.startswith('ollama/') for candidate in [req.model, *req.fallback_models]
    ):
        raise HTTPException(403, 'Allow workspace content for this task before using selected files with a cloud model.')
    try:
        snapshot = None
        if req.workspace_files:
            snapshot = await asyncio.to_thread(
                engine.registry.workspace_file_snapshot, req.workspace_files, policy=store.policy_loader()
            )
        run = store.create(**req.model_dump(exclude={'workspace_files'}), _workspace_file_snapshot=snapshot)
    except ArtifactError as error:
        return failure(error)
    except KeyError:
        raise HTTPException(404, 'Source task not found.') from None
    except PermissionError as error:
        raise HTTPException(403, str(error)) from None
    except (OSError, UnicodeError):
        raise HTTPException(400, 'A selected workspace file could not be read as UTF-8 text.') from None
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    await engine.start(run['id'])
    return store.public_snapshot(run['id'])


class CreateChildRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    key: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=200)
    goal: str = Field(min_length=1, max_length=20000)
    max_model_calls: int = Field(default=2, ge=1, le=100)
    max_seconds: int = Field(default=60, ge=1, le=3600)
    owned_paths: list[str] = Field(default_factory=list, max_length=100)
    required_fields: list[str] = Field(default_factory=list, max_length=100)
    dependencies: list[str] = Field(default_factory=list, max_length=100)

    @field_validator('max_model_calls', 'max_seconds', mode='before')
    @classmethod
    def reject_bool_budget(cls, v):
        if type(v) is not int:
            raise ValueError('Budgets must be strict integers, not booleans, strings, or floats.')
        return v

    @field_validator('key', 'role', 'goal')
    @classmethod
    def reject_blank_strings(cls, v):
        if not isinstance(v, str) or not v.strip():
            raise ValueError('Must be a non-empty string.')
        return v

    @field_validator('owned_paths', 'required_fields', 'dependencies')
    @classmethod
    def validate_string_sequence(cls, v):
        if not isinstance(v, list):
            raise ValueError('Must be a list.')
        for item in v:
            if not isinstance(item, str) or not item.strip() or len(item) > 1024:
                raise ValueError('List items must be non-empty strings.')
        return v


@run_router.post('/{parent_id}/children')
async def create_child(parent_id: str, request: Request):
    get_run(parent_id)
    try:
        body = await bounded_json(request)
        req = CreateChildRequest.model_validate(body)
    except ArtifactError as error:
        return failure(error)
    except (ValueError, TypeError, ValidationError) as exc:
        raise HTTPException(400, f'Invalid child request: {exc}') from None

    try:
        child, created = store.create_child(
            parent_id,
            key=req.key,
            role=req.role,
            goal=req.goal,
            max_model_calls=req.max_model_calls,
            max_seconds=req.max_seconds,
            owned_paths=req.owned_paths,
            required_fields=req.required_fields,
            dependencies=req.dependencies,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None

    return JSONResponse(
        content={'child': store.public_snapshot(child['id']), 'created': created},
        status_code=201 if created else 200,
    )


@run_router.get('/{parent_id}/children')
def get_children(parent_id: str):
    get_run(parent_id)
    try:
        results = store.get_child_results(parent_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    return results


@run_router.get('/tools')
def tools():
    return {'tools': engine.registry.schemas(), 'workspace': str(engine.registry.root)}


@run_router.get('/workspace-files')
async def workspace_files(path: str = '.'):
    try:
        return await asyncio.to_thread(engine.registry.workspace_directory, path)
    except PermissionError as error:
        raise HTTPException(403, str(error)) from None
    except OSError:
        raise HTTPException(400, 'Could not open this workspace folder.') from None
    except ValueError as error:
        raise HTTPException(400, str(error)) from None


@run_router.get('/capabilities')
def capabilities():
    return {'models':execution_model.capabilities.list()}


@run_router.put('/capabilities')
def configure_capabilities(record: ModelCapabilities):
    if record.verification_status not in {'configured', 'unverified'}:
        raise HTTPException(400, 'Manual entries must be labeled configured, not probed or documented.')
    return execution_model.capabilities.put(record).model_dump()


@run_router.get('/{run_id}')
def read_run(run_id: str):
    return get_run(run_id)


@run_router.get('/{run_id}/events')
def events(run_id: str, after: int = 0):
    get_run(run_id)
    return {'events': store.events(run_id, max(0, after))}


@run_router.get('/{run_id}/stream')
async def stream(run_id: str, request: Request, after: int = 0):
    get_run(run_id)
    try:
        after = max(after, int(request.headers.get('last-event-id', '0')))
    except ValueError:
        raise HTTPException(400, 'Invalid event cursor.') from None

    async def generate():
        cursor = max(0, after)
        while not await request.is_disconnected():
            records = store.event_page(run_id, cursor)
            for event in records:
                if await request.is_disconnected(): return
                cursor = event['id']
                yield 'id: ' + str(cursor) + '\ndata: ' + json.dumps(event) + '\n\n'
            state = store.get(run_id)['state']
            if not records and state not in {'QUEUED', 'PLANNING', 'RUNNING', 'VERIFYING', 'RECOVERING'}:
                break
            yield ': heartbeat\n\n'
            await asyncio.sleep(0.5)
    return RunEventResponse(generate(), media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})


class ApprovalRequest(BaseModel):
    approved: bool
    action_id: str = Field(min_length=1, max_length=128)


class RunRpcRequest(BaseModel):
    tool: str = Field(min_length=1, max_length=128)
    arguments: dict = Field(default_factory=dict)
    rpc_token: str = Field(default='', max_length=256)


@run_router.get('/{run_id}/pending-action/{action_id}')
def pending_action_review(run_id: str, action_id: str):
    try:
        action = store.pending_action_review(run_id, action_id)
    except KeyError:
        raise HTTPException(404, 'Run not found.') from None
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    return JSONResponse(action, headers={'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})


@run_router.get('/{run_id}/workspace-evidence')
def workspace_evidence(run_id: str):
    try:
        files = store.workspace_evidence(run_id)
    except KeyError:
        raise HTTPException(404, 'Run not found.') from None
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    if not files:
        raise HTTPException(404, 'This task has no saved workspace excerpts.')
    return JSONResponse({'run_id': run_id, 'files': files},
                        headers={'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})


@run_router.post('/{run_id}/rpc')
async def run_rpc(run_id: str, req: RunRpcRequest, request: Request):
    get_run(run_id)
    token = request.headers.get('x-rpc-token') or req.rpc_token or ''
    status, body = await engine.execute_rpc(run_id, token, req.tool, req.arguments)
    if status != 200:
        raise HTTPException(status, body.get('error', 'RPC call rejected.'))
    return body


@run_router.post('/{run_id}/approval')
async def approval(run_id: str, req: ApprovalRequest):
    get_run(run_id)
    try:
        await engine.approve(run_id, req.approved, req.action_id)
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    return store.public_snapshot(run_id)


@run_router.post('/{run_id}/{operation}')
async def control(run_id: str, operation: Literal['pause', 'resume', 'cancel', 'start']):
    get_run(run_id)
    try:
        if operation in {'resume', 'start'}:
            await engine.start(run_id)
        else:
            await engine.stop(run_id, 'PAUSED' if operation == 'pause' else 'CANCELLED')
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    return store.public_snapshot(run_id)

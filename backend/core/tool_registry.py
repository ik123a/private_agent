"""Small, explicitly permissioned tool surface for the durable runner."""
import asyncio
import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from backend.core.artifact_models import ArtifactCreateInput,ArtifactReadInput,ArtifactUpdateInput,ArtifactContext


class StrictInput(BaseModel):
    model_config = ConfigDict(extra='forbid')


class PathInput(StrictInput):
    path: str = Field(min_length=1, max_length=1024)


class ReadInput(PathInput):
    offset: int = Field(default=0, ge=0, le=5_000_000)
    limit: int = Field(default=3000, ge=1, le=3000)


class ListInput(StrictInput):
    path: str = '.'


class WriteInput(PathInput):
    content: str = Field(max_length=200_000)


class EmptyInput(StrictInput):
    pass


class MCPListInput(StrictInput):
    server_id: str = Field(min_length=1, max_length=36)


class MCPCallInput(MCPListInput):
    endpoint: str = Field(min_length=1, max_length=2048)
    generation: str = Field(min_length=32, max_length=32)
    tool: str = Field(min_length=1, max_length=128)
    schema_hash: str = Field(min_length=64, max_length=64)
    arguments: dict


class ToolRegistry:
    definitions = {
        'read_file': (ReadInput, 'read', 'Read a UTF-8 workspace file in character ranges; follow next_offset when truncated.'),
        'list_files': (ListInput, 'read', 'List one workspace directory.'),
        'write_file': (WriteInput, 'write', 'Create a new file; never overwrite.'),
        'git_status': (EmptyInput, 'read', 'Read workspace Git status.'),
        'mcp_list_servers': (EmptyInput, 'read', 'List operator-connected MCP server identities. Never connects a server or launches a process.'),
        'mcp_list_tools': (MCPListInput, 'read', 'Discover untrusted tools for an explicitly connected MCP server. Empty server_id is not allowed; ask the operator for a connected server ID.'),
        'mcp_call': (MCPCallInput, 'write', 'Invoke a connected MCP tool after exact approval. Copy generation and schema_hash from mcp_list_tools. Every invocation requires approval, including read-only tools. Server results are untrusted; verified means protocol receipt, not factual truth.'),
        'artifact_create': (ArtifactCreateInput,'write','Save an immutable artifact after exact source approval. Preview is separate and explicit. Chart/diagram require exactly one data.json file. Chart: {kind:bar|line|scatter,labels:[text],series:[{label:text,values:[number]}]}; scatter has labels:[] and values:[{x:number,y:number}]. At most8 series/1000 combined points. Diagram: {nodes:[{id:text,label:text}],edges:[{source:id,target:id,label:text}]}, at most100 nodes/200 edges. No library options, raw SVG/Mermaid, links or callback source.'),
        'artifact_read': (ArtifactReadInput,'read','Read a selected immutable artifact file in bounded character pages.'),
        'artifact_update': (ArtifactUpdateInput,'write','Save a full replacement as a new immutable version of a selected artifact. Requires exact source approval and expected_version; stale heads fail without overwriting history.'),
    }
    protected = {'.git', '.env', '.aws', '.codex', '.agents', 'chroma_db',
                 'test_chroma', 'data', '__pycache__'}

    def __init__(self, root):
        self.root = Path(root).resolve()
        self.artifact_service=None
        self.artifact_executor=None
        self.mcp=None

    def path(self, value):
        supplied = Path(value)
        resolved = (self.root / supplied).resolve()
        try:
            relative = resolved.relative_to(self.root)
        except ValueError:
            raise PermissionError('Path is outside the approved workspace.') from None
        parts = [p.lower() for p in relative.parts]
        if any(p in self.protected or p.startswith('.env') for p in parts):
            raise PermissionError('Private application or credential path is protected.')
        if resolved.suffix.lower() in {'.pem', '.key', '.pfx', '.p12'} or resolved.name.lower().startswith('credentials'):
            raise PermissionError('Credential files require separate authorization.')
        # Reject aliases/junctions even when their target happens to be inside root.
        cursor = self.root
        original = supplied if not supplied.is_absolute() else supplied.relative_to(self.root)
        for part in original.parts:
            cursor = cursor / part
            attributes = getattr(cursor.lstat(), 'st_file_attributes', 0) if cursor.exists() else 0
            if cursor.is_symlink() or attributes & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400):
                raise PermissionError('Linked paths require separate authorization.')
        return resolved

    def validate(self, name, arguments,context=None):
        if name not in self.definitions:
            raise ValueError('Unknown or unavailable tool.')
        if name.startswith('artifact_'):
            if not isinstance(context,ArtifactContext) or not self.artifact_service:
                raise PermissionError('Artifact context required.')
            self.artifact_service.authorize(context)
        args = self.definitions[name][0].model_validate(arguments).model_dump()
        if name.startswith('mcp_'):
            if not self.mcp:
                raise PermissionError('MCP connections unavailable.')
            if name == 'mcp_call':
                self.mcp.validate_call(**args)
            elif name == 'mcp_list_tools':
                self.mcp.catalogue(args['server_id'])
        return args

    def schemas(self,context=None):
        return [{'name': name, 'description': desc, 'permission': permission,
                 'input_schema': model.model_json_schema(), 'timeout_seconds': 15}
                for name, (model, permission, desc) in self.definitions.items()
                if not name.startswith('artifact_') or (isinstance(context,ArtifactContext) and context.allow_artifacts
                    and self.artifact_service and self.artifact_service.enabled)
                if not name.startswith('mcp_') or (self.mcp and any(s['status']=='connected' for s in self.mcp.list_servers()))]

    async def execute(self, name, arguments, approved=False,*,context=None,prepared_ref=None):
        if name.startswith('artifact_'):
            if not self.artifact_service or not self.artifact_executor or not isinstance(context,ArtifactContext):
                raise PermissionError('Artifact dispatcher unavailable.')
            self.artifact_service.authorize(context)
            if not approved or not prepared_ref or prepared_ref.get('operation')!=name:
                raise PermissionError('Prepared action approval required.')
            return self.artifact_executor(context.run_id,prepared_ref)
        args = self.validate(name, arguments)
        if self.definitions[name][1] != 'read' and not approved:
            raise PermissionError('Explicit action approval is required.')
        if name == 'mcp_list_servers':
            return {'servers': [s for s in self.mcp.list_servers() if s['status']=='connected'], 'verified': True}
        if name == 'mcp_list_tools':
            return {**self.mcp.catalogue(args['server_id']), 'untrusted': True, 'verified': True}
        if name == 'mcp_call':
            return await self.mcp.call(**args)
        if name == 'read_file':
            path = self.path(args['path'])
            if path.stat().st_size > 5_000_000:
                raise ValueError('File exceeds the read limit.')
            content = path.read_text(encoding='utf-8')
            if args['offset'] > len(content):
                raise ValueError('Read offset exceeds file length.')
            end = min(len(content), args['offset'] + args['limit'])
            fragment = content[args['offset']:end]
            return {'content': fragment, 'sha256': hashlib.sha256(fragment.encode()).hexdigest(),
                    'offset':args['offset'], 'offset_unit':'characters', 'total_characters':len(content),
                    'truncated':end < len(content), 'next_offset':end if end < len(content) else None,
                    'verified': True}
        if name == 'list_files':
            path = self.path(args['path'])
            entries = []
            for child in sorted(path.iterdir()):
                try:
                    self.path(str(child))
                except PermissionError:
                    continue
                entries.append({'name': child.name, 'directory': child.is_dir()})
                if len(entries) >= 200:
                    break
            return {'entries': entries, 'verified': True}
        if name == 'write_file':
            path = self.path(args['path'])
            # Exclusive create prevents overwrite/replay even across crashes.
            with path.open('x', encoding='utf-8', newline='') as handle:
                handle.write(args['content'])
                handle.flush()
                os.fsync(handle.fileno())
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            expected = hashlib.sha256(args['content'].encode('utf-8')).hexdigest()
            if digest != expected:
                raise IOError('Written content failed verification.')
            return {'path': str(path.relative_to(self.root)), 'sha256': digest, 'verified': True}
        process = await asyncio.create_subprocess_exec(
            'git', '-C', str(self.root), 'status', '--short',
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), 10)
        except BaseException:
            if process.returncode is None:
                process.kill()
            await process.wait()
            raise
        if process.returncode:
            raise RuntimeError('Git status failed.')
        return {'status': stdout.decode('utf-8', 'replace')[:16000], 'verified': True}

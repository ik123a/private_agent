"""Small, explicitly permissioned tool surface for the durable runner."""
import asyncio
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
import secrets
import shutil
import stat
import sys
import tempfile
import threading
from pathlib import Path, PureWindowsPath
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from backend.core.artifact_models import ArtifactCreateInput,ArtifactReadInput,ArtifactUpdateInput,ArtifactContext
from backend.core.windows_apps import WindowsApp, open_windows_app

MAX_CONTEXT_FILES = 4
CONTEXT_FILE_CHARACTERS = 1000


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


class WindowsAppInput(StrictInput):
    app: WindowsApp


class MCPListInput(StrictInput):
    server_id: str = Field(min_length=1, max_length=36)


class MCPCallInput(MCPListInput):
    endpoint: str = Field(min_length=1, max_length=2048)
    generation: str = Field(min_length=32, max_length=32)
    tool: str = Field(min_length=1, max_length=128)
    schema_hash: str = Field(min_length=64, max_length=64)
    arguments: dict


class SearchFilesInput(StrictInput):
    query: str = Field(min_length=1, max_length=256)
    path: str = '.'
    limit: int = Field(default=30, ge=1, le=100)


class PatchFileInput(PathInput):
    old_text: str = Field(min_length=1, max_length=50_000)
    new_text: str = Field(max_length=50_000)


class TodoItemInput(StrictInput):
    id: str = Field(min_length=1, max_length=64)
    content: str = Field(min_length=1, max_length=4000)
    status: Literal['pending', 'in_progress', 'completed', 'cancelled'] = 'pending'
    parent: str | None = Field(default=None, max_length=64)


class TodoListInput(StrictInput):
    todos: list[TodoItemInput] | None = Field(default=None, max_length=100)
    merge: bool = False
    session_id: str = Field(default='default', max_length=128)


class MemoryManageInput(StrictInput):
    action: Literal['list', 'add', 'patch', 'remove'] = 'list'
    target: Literal['memory', 'user', 'soul'] = 'memory'
    content: str = Field(default='', max_length=8000)
    old_text: str = Field(default='', max_length=1000)


class SpawnSubagentInput(StrictInput):
    role: str = Field(min_length=1, max_length=80)
    prompt: str = Field(min_length=1, max_length=4000)
    model_id: str = Field(default='ollama/qwen2.5:3b', max_length=160)


class ExecuteCodeInput(StrictInput):
    code: str = Field(min_length=1, max_length=20_000)
    timeout_seconds: int = Field(default=10, ge=1, le=20)


class RunTerminalInput(StrictInput):
    command: str = Field(min_length=1, max_length=4000)
    backend: Literal['powershell', 'local', 'docker', 'wsl', 'ssh'] = 'powershell'
    timeout_seconds: int = Field(default=15, ge=2, le=45)


class CreateAutomationInput(StrictInput):
    sentence: str = Field(min_length=3, max_length=500)
    bot_id: str = Field(default='chief', max_length=64)
    channel_id: str = Field(default='', max_length=64)


class SessionSearchInput(StrictInput):
    query: str = Field(default='', max_length=256)
    session_id: str | None = Field(default=None, max_length=128)
    after: str | None = Field(default=None, max_length=32)
    limit: int = Field(default=8, ge=1, le=25)


class SkillViewInput(StrictInput):
    name: str = Field(min_length=1, max_length=80)


class SkillManageInput(StrictInput):
    action: Literal['create', 'patch'] = 'create'
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default='', max_length=1024)
    when_to_use: str = Field(default='', max_length=1024)
    how: str = Field(default='', max_length=20_000)
    old_text: str = Field(default='', max_length=10_000)
    new_text: str = Field(default='', max_length=10_000)
    tags: list[str] = Field(default_factory=list, max_length=12)


class MausDelegateInput(StrictInput):
    target_bot: str = Field(min_length=1, max_length=64)
    task: str = Field(min_length=1, max_length=4000)
    channel_id: str | None = Field(default=None, max_length=64)


class MausTriggerInput(StrictInput):
    action: Literal['list', 'create', 'pause', 'resume'] = 'list'
    trigger_id: str | None = Field(default=None, max_length=64)
    name: str = Field(default='', max_length=120)
    kind: Literal['schedule', 'webhook'] = 'schedule'
    bot_id: str = Field(default='chief', max_length=64)
    prompt: str = Field(default='', max_length=4000)
    interval_minutes: int = Field(default=60, ge=5, le=1440)


class MausAskUserInput(StrictInput):
    bot_id: str = Field(default='chief', max_length=64)
    thread_key: str = Field(default='bot:chief', max_length=80)
    title: str = Field(min_length=1, max_length=240)
    detail: str = Field(default='', max_length=2000)


class ReaStringsInput(PathInput):
    query: str = Field(default='', max_length=200)
    min_len: int = Field(default=5, ge=4, le=32)
    limit: int = Field(default=80, ge=1, le=200)


class ReaSaveFindingInput(PathInput):
    case_id: str = Field(min_length=1, max_length=64)
    kind: Literal['binary', 'strings', 'package', 'web_capture'] = 'binary'
    query: str = Field(default='', max_length=200)


_HERMES_TOOL_NAMES = {
    'search_files', 'patch_file', 'todo_list', 'memory_manage',
    'session_search', 'skill_view', 'skill_manage',
    'spawn_subagent', 'execute_code', 'run_terminal', 'create_automation',
    'maus_delegate', 'maus_trigger', 'maus_ask_user',
    'rea_inspect_binary', 'rea_strings_search', 'rea_inspect_package',
    'rea_inspect_web_capture', 'rea_save_finding',
}


class ToolRegistry:
    definitions = {
        'read_file': (ReadInput, 'read', 'Read a UTF-8 workspace file in character ranges; follow next_offset when truncated.'),
        'list_files': (ListInput, 'read', 'List one workspace directory.'),
        'write_file': (WriteInput, 'write', 'Create a new file; never overwrite.'),
        'git_status': (EmptyInput, 'read', 'Read workspace Git status.'),
        'open_windows_app': (WindowsAppInput, 'write', 'Request that Windows open Notepad, Calculator, or File Explorer. Requires approval. The receipt confirms Windows accepted the process launch, not window visibility.'),
        'search_files': (SearchFilesInput, 'read', 'Search text across workspace files (bounded, ignores protected dirs).'),
        'patch_file': (PatchFileInput, 'write', 'Patch an existing UTF-8 workspace file by replacing a unique old_text span.'),
        'todo_list': (TodoListInput, 'read', 'Read or update the active session task checklist.'),
        'memory_manage': (MemoryManageInput, 'write', 'Read, add, patch, or remove MEMORY.md / USER.md / SOUL.md.'),
        'session_search': (SessionSearchInput, 'read', 'Search past conversations using SQLite FTS5 or read a session transcript.'),
        'skill_view': (SkillViewInput, 'read', 'Load full SKILL.md instructions for a named skill.'),
        'skill_manage': (SkillManageInput, 'write', 'Create or patch a procedural SKILL.md skill.'),
        'spawn_subagent': (SpawnSubagentInput, 'write', 'Spawn a bounded subagent worker after exact-action approval.'),
        'execute_code': (ExecuteCodeInput, 'write', 'Run bounded Python code in sandboxed scratch space with read-only loopback tool RPC.'),
        'run_terminal': (RunTerminalInput, 'write', 'Execute a command via powershell/docker/wsl/ssh backend after exact-action approval.'),
        'create_automation': (CreateAutomationInput, 'write', 'Schedule a recurring cron automation from one natural-language sentence.'),
        'maus_delegate': (MausDelegateInput, 'write', 'Hand off a task to a named MausBot teammate (@slug) with a message receipt.'),
        'maus_trigger': (MausTriggerInput, 'read', 'List, create, pause, or resume MausBot schedule or webhook triggers (never reveals webhook secrets).'),
        'maus_ask_user': (MausAskUserInput, 'read', 'Post an interactive Question card in the active bot or channel thread.'),
        'rea_inspect_binary': (PathInput, 'read', 'Inspect PE/COFF (.NET CLR), ELF, or Mach-O binary headers, sections, imports, and SHA-256 evidence with limitations.'),
        'rea_strings_search': (ReaStringsInput, 'read', 'Extract bounded ASCII/UTF-16LE strings with exact byte offsets from a workspace file.'),
        'rea_inspect_package': (PathInput, 'read', 'Inspect ZIP/APK/JAR, Electron ASAR, JS/package.json, or firmware entropy container metadata.'),
        'rea_inspect_web_capture': (PathInput, 'read', 'Analyze a recorded HAR network capture or local HTML DOM file with sensitive headers redacted.'),
        'rea_save_finding': (ReaSaveFindingInput, 'write', 'Run an REA static inspector and persist its evidence/limitations into an REA investigation case.'),
        'mcp_list_servers': (EmptyInput, 'read', 'List operator-connected MCP server identities. Never connects a server or launches a process.'),
        'mcp_list_tools': (MCPListInput, 'read', 'Discover untrusted tools for an explicitly connected MCP server. Empty server_id is not allowed; ask the operator for a connected server ID.'),
        'mcp_call': (MCPCallInput, 'write', 'Invoke a connected MCP tool after exact approval. Copy generation and schema_hash from mcp_list_tools. Every invocation requires approval, including read-only tools. Server results are untrusted; verified means protocol receipt, not factual truth.'),
        'artifact_create': (ArtifactCreateInput,'write','Save an immutable artifact after exact source approval. Preview is separate and explicit. Chart/diagram require exactly one data.json file. Chart: {kind:bar|line|scatter,labels:[text],series:[{label:text,values:[number]}]}; scatter has labels:[] and values:[{x:number,y:number}]. At most8 series/1000 combined points. Diagram: {nodes:[{id:text,label:text}],edges:[{source:id,target:id,label:text}]}, at most100 nodes/200 edges. No library options, raw SVG/Mermaid, links or callback source.'),
        'artifact_read': (ArtifactReadInput,'read','Read a selected immutable artifact file in bounded character pages.'),
        'artifact_update': (ArtifactUpdateInput,'write','Save a full replacement as a new immutable version of a selected artifact. Requires exact source approval and expected_version; stale heads fail without overwriting history.'),
    }
    protected = {'.git', '.env', '.aws', '.codex', '.agents', 'chroma_db',
                 'test_chroma', 'data', '__pycache__'}

    def __init__(self, root, *, hermes_tools_enabled: bool = False):
        self.root = Path(root).resolve()
        self.artifact_service=None
        self.artifact_executor=None
        self.mcp=None
        self.hermes_tools_enabled = hermes_tools_enabled
        self.windows_desktop_enabled = False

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

    def relative_workspace_path(self, value):
        if Path(value).anchor or PureWindowsPath(value).anchor or (os.name == 'nt' and ':' in value):
            raise ValueError('Use a path relative to the workspace.')
        return self.path(value)

    @staticmethod
    def _read_text_range(path, offset, limit, *, policy=None):
        if not path.is_file():
            raise ValueError('Choose a workspace file.')
        if path.stat().st_size > 5_000_000:
            raise ValueError('File exceeds the read limit.')
        content = path.read_text(encoding='utf-8')
        if policy is not None and policy.contains_secret(content):
            raise PermissionError('A selected workspace file contains protected information.')
        if offset > len(content):
            raise ValueError('Read offset exceeds file length.')
        end = min(len(content), offset + limit)
        fragment = content[offset:end]
        return {'content': fragment, 'sha256': hashlib.sha256(fragment.encode()).hexdigest(),
                'offset':offset, 'offset_unit':'characters', 'total_characters':len(content),
                'truncated':end < len(content), 'next_offset':end if end < len(content) else None,
                'verified': True}

    def workspace_file_snapshot(self, paths, *, policy=None):
        if len(paths) > MAX_CONTEXT_FILES:
            raise ValueError(f'Choose at most {MAX_CONTEXT_FILES} workspace files.')
        snapshots = []
        # Case-insensitive Windows paths and relative aliases identify the same file.
        resolved_paths = set()
        for item in paths:
            path = self.relative_workspace_path(PathInput(path=item).path)
            if path in resolved_paths:
                continue
            resolved_paths.add(path)
            excerpt = self._read_text_range(path, 0, CONTEXT_FILE_CHARACTERS, policy=policy)
            snapshots.append({'path': path.relative_to(self.root).as_posix(), **excerpt})
        return snapshots

    def _directory_entries(self, path):
        entries = []
        for child in sorted(path.iterdir()):
            try:
                self.path(str(child))
            except PermissionError:
                continue
            entries.append({'name': child.name, 'directory': child.is_dir()})
            if len(entries) >= 200:
                break
        return entries

    def workspace_directory(self, value):
        path = self.relative_workspace_path(PathInput(path=value).path)
        directory = path.relative_to(self.root)
        return {
            'path': directory.as_posix(), 'parent': directory.parent.as_posix() if path != self.root else None,
            'entries': self._directory_entries(path),
        }

    def validate(self, name, arguments,context=None):
        if name not in self.definitions:
            raise ValueError('Unknown or unavailable tool.')
        if name == 'open_windows_app' and not self.windows_desktop_enabled:
            raise PermissionError('Start Private Agent in Windows desktop mode to launch apps.')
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
                if name not in _HERMES_TOOL_NAMES or self.hermes_tools_enabled
                if name != 'open_windows_app' or self.windows_desktop_enabled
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
        if name == 'open_windows_app':
            return open_windows_app(args['app'])
        if name == 'mcp_list_servers':
            return {'servers': [s for s in self.mcp.list_servers() if s['status']=='connected'], 'verified': True}
        if name == 'mcp_list_tools':
            return {**self.mcp.catalogue(args['server_id']), 'untrusted': True, 'verified': True}
        if name == 'mcp_call':
            return await self.mcp.call(**args)
        if name == 'read_file':
            path = self.path(args['path'])
            return self._read_text_range(path, args['offset'], args['limit'])
        if name == 'list_files':
            return {'entries': self._directory_entries(self.path(args['path'])), 'verified': True}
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
        if name == 'search_files':
            base = self.path(args['path'])
            needle = args['query'].lower()
            matches = []
            for candidate in sorted(base.rglob('*')):
                if len(matches) >= args['limit']:
                    break
                if not candidate.is_file():
                    continue
                try:
                    resolved = self.path(str(candidate))
                except PermissionError:
                    continue
                if resolved.stat().st_size > 500_000:
                    continue
                try:
                    lines = resolved.read_text(encoding='utf-8').splitlines()
                except (OSError, UnicodeDecodeError):
                    continue
                for line_no, line_text in enumerate(lines, start=1):
                    if needle in line_text.lower():
                        matches.append({
                            'path': str(resolved.relative_to(self.root)).replace('\\', '/'),
                            'line': line_no,
                            'text': line_text[:240],
                        })
                        if len(matches) >= args['limit']:
                            break
            return {'matches': matches, 'count': len(matches), 'verified': True}
        if name == 'patch_file':
            path = self.path(args['path'])
            if not path.is_file():
                raise FileNotFoundError('Target file does not exist.')
            original = path.read_text(encoding='utf-8')
            count = original.count(args['old_text'])
            if count != 1:
                raise ValueError(f'Expected unique old_text match; found {count}.')
            updated = original.replace(args['old_text'], args['new_text'], 1)
            tmp = path.with_suffix(path.suffix + '.tmp')
            with tmp.open('w', encoding='utf-8', newline='') as handle:
                handle.write(updated)
                handle.flush()
                os.fsync(handle.fileno())
            tmp.replace(path)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            return {'path': str(path.relative_to(self.root)).replace('\\', '/'), 'sha256': digest, 'verified': True}
        if name == 'todo_list':
            from backend.core.hermes_runtime import todo_store
            if args['todos'] is not None:
                res = todo_store.write(args['todos'], session_id=args['session_id'], merge=args['merge'])
                return {**res, 'verified': True}
            return {**todo_store.snapshot(args['session_id']), 'verified': True}
        if name == 'memory_manage':
            from backend.core.hermes_memory import curated_memory_store
            act, tgt = args['action'], args['target']
            if tgt == 'soul':
                if act == 'list':
                    return {'content': curated_memory_store.read_workspace_files()['soul']['content'], 'verified': True}
                if act in ('add', 'patch'):
                    return {**curated_memory_store.save_workspace_file('soul', args['content']), 'verified': True}
                raise ValueError('SOUL.md supports list, add, or patch.')
            if act == 'list':
                return {'entries': curated_memory_store.read_entries(tgt), 'usage': curated_memory_store.usage(tgt), 'verified': True}
            if act == 'add':
                return {**curated_memory_store.add(tgt, args['content']), 'verified': True}
            if act == 'patch':
                return {**curated_memory_store.patch(tgt, args['old_text'], args['content']), 'verified': True}
            return {**curated_memory_store.remove(tgt, args['old_text']), 'verified': True}
        if name == 'session_search':
            from backend.core.hermes_sessions import session_search_index
            session_search_index.sync_from_conversations_file()
            if args['session_id'] and not args['query']:
                return {**session_search_index.read_session(args['session_id']), 'verified': True}
            hits = session_search_index.search(args['query'], limit=args['limit'], after=args['after'], session_id=args['session_id'])
            return {'results': hits, 'count': len(hits), 'verified': True}
        if name == 'skill_view':
            from backend.core.hermes_skills import hermes_skill_engine
            return {**hermes_skill_engine.view_skill(args['name'], record_use=True), 'verified': True}
        if name == 'skill_manage':
            from backend.core.hermes_skills import hermes_skill_engine
            if args['action'] == 'create':
                created = hermes_skill_engine.create_skill(
                    name=args['name'], description=args['description'], how=args['how'],
                    when_to_use=args['when_to_use'], tags=args['tags']
                )
                return {'skill': created, 'verified': True}
            patched = hermes_skill_engine.patch_skill(args['name'], args['old_text'], args['new_text'])
            return {'skill': patched, 'verified': True}
        if name == 'spawn_subagent':
            from backend.core.subagents import SubagentManager
            sub = SubagentManager.spawn(role=args['role'], prompt=args['prompt'], model_id=args['model_id'])
            return {'subagent': sub.to_dict(), 'verified': True}
        if name == 'run_terminal':
            from backend.core.terminal_backends import execute_terminal_command
            return await execute_terminal_command(
                args['command'],
                backend=args['backend'],
                cwd=self.root,
                timeout_seconds=args['timeout_seconds'],
            )
        if name == 'create_automation':
            from backend.scheduler.cron_service import automation_service
            created = automation_service.create_automation(
                nl_prompt=args['sentence'],
                bot_id=args['bot_id'],
                channel_id=args['channel_id'],
            )
            return {'automation': created, 'verified': True}
        if name == 'execute_code':
            return await self._execute_code_with_rpc(args['code'], timeout_seconds=args['timeout_seconds'])
        if name == 'maus_delegate':
            from backend.core.maus_bot import maus_store
            bot = maus_store.get_bot(args['target_bot'])
            if not bot:
                raise ValueError('Unknown MausBot teammate.')
            thread_key = f"channel:{args['channel_id']}" if args['channel_id'] else f"bot:{bot['id']}"
            msg = maus_store.add_message(
                thread_key, role='system', bot_id=bot['id'], sender_name=bot['name'],
                sender_color=bot['color'], content=f"Delegated task to @{bot['slug']}: {args['task']}",
            )
            return {'delegated_to': bot['slug'], 'message_id': msg['id'], 'verified': True}
        if name == 'maus_trigger':
            from backend.core.maus_bot import maus_store
            act = args['action']
            if act == 'list':
                return {'triggers': maus_store.list_triggers(), 'verified': True}
            if act in ('pause', 'resume'):
                if not args['trigger_id']:
                    raise ValueError('trigger_id is required.')
                return {'trigger': maus_store.set_trigger_enabled(args['trigger_id'], act == 'resume'), 'verified': True}
            trig = maus_store.create_trigger(
                name=args['name'] or 'Agent Trigger', kind=args['kind'],
                bot_id=args['bot_id'], prompt=args['prompt'] or 'Check workspace status.',
                interval_minutes=args['interval_minutes'],
            )
            trig.pop('one_time_secret', None)
            return {'trigger': trig, 'verified': True}
        if name == 'maus_ask_user':
            from backend.core.maus_bot import maus_store
            card = maus_store.create_approval(
                bot_id=args['bot_id'], thread_key=args['thread_key'],
                action_kind='question', title=args['title'], detail=args['detail'],
            )
            return {'question_card': card, 'verified': True}
        if name == 'rea_inspect_binary':
            from backend.core.rea_tools import inspect_binary
            return inspect_binary(self.path(args['path']))
        if name == 'rea_strings_search':
            from backend.core.rea_tools import extract_strings
            return extract_strings(self.path(args['path']), query=args['query'], min_len=args['min_len'], limit=args['limit'])
        if name == 'rea_inspect_package':
            from backend.core.rea_tools import inspect_package
            return inspect_package(self.path(args['path']))
        if name == 'rea_inspect_web_capture':
            from backend.core.rea_tools import inspect_web_capture
            return inspect_web_capture(self.path(args['path']))
        if name == 'rea_save_finding':
            from backend.core.rea_tools import extract_strings, inspect_binary, inspect_package, inspect_web_capture, rea_store
            target = self.path(args['path'])
            kind = args['kind']
            if kind == 'binary':
                res = inspect_binary(target)
            elif kind == 'strings':
                res = extract_strings(target, query=args['query'])
            elif kind == 'package':
                res = inspect_package(target)
            else:
                res = inspect_web_capture(target)
            case = rea_store.record_inspection(args['case_id'], rel_path=str(target.relative_to(self.root)).replace('\\', '/'), result=res)
            return {'case': case, 'inspection': res, 'verified': True}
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

    async def rpc_call_tool(self, tool: str, arguments: dict | None = None) -> tuple[int, dict]:
        """Execute one read-only tool over loopback RPC; deny any mutating tool cleanly."""
        tool_name = str(tool or '').strip()
        if tool_name not in self.definitions:
            return 404, {'error': f'Unknown tool: {tool_name}', 'verified': False}
        if tool_name in _HERMES_TOOL_NAMES and not self.hermes_tools_enabled:
            return 403, {'error': f'Tool {tool_name} is not enabled for this workspace.', 'verified': False}
        if self.definitions[tool_name][1] != 'read':
            return 403, {'error': f'Write tool {tool_name!r} denied over RPC; requires explicit approval.', 'verified': False}
        try:
            result = await self.execute(tool_name, arguments or {}, approved=False)
            return 200, {'ok': True, 'result': result}
        except Exception as exc:
            return 400, {'error': f'{type(exc).__name__}: {exc}', 'verified': False}

    async def _execute_code_with_rpc(self, code: str, *, timeout_seconds: int = 10) -> dict:
        """Run bounded Python code in an isolated scratch folder with a read-only loopback RPC server."""
        from backend.core.terminal_backends import _sanitized_env

        registry = self
        loop = asyncio.get_running_loop()
        rpc_token = secrets.token_urlsafe(24)

        class _RpcHandler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def _send_json(self, status: int, body: dict):
                raw = json.dumps(body).encode('utf-8')
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_POST(self):
                try:
                    if self.path != '/rpc':
                        self._send_json(404, {'ok': False, 'error': 'Not found'})
                        return
                    auth = self.headers.get('Authorization', '')
                    expected = f'Bearer {rpc_token}'
                    if not hmac.compare_digest(auth, expected):
                        self._send_json(401, {'ok': False, 'error': 'Invalid RPC token'})
                        return
                    length = int(self.headers.get('Content-Length', '0') or '0')
                    if length <= 0 or length > 65536:
                        self._send_json(400, {'ok': False, 'error': 'Invalid payload size'})
                        return
                    payload = json.loads(self.rfile.read(length).decode('utf-8'))
                    fut = asyncio.run_coroutine_threadsafe(
                        registry.rpc_call_tool(payload.get('tool', ''), payload.get('arguments') or {}),
                        loop,
                    )
                    status, body = fut.result(timeout=10)
                    self._send_json(status, body)
                except Exception as exc:
                    self._send_json(500, {'ok': False, 'error': f'{type(exc).__name__}: {exc}'})

        server = ThreadingHTTPServer(('127.0.0.1', 0), _RpcHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]

        try:
            with tempfile.TemporaryDirectory(prefix='pa-rpc-exec-') as tmp_dir:
                tmp_path = Path(tmp_dir)
                helper = (
                    "import http.client, json, os, urllib.parse\n"
                    "def call_tool(tool, arguments=None):\n"
                    "    u = urllib.parse.urlsplit(os.environ['PRIVATE_AGENT_RPC_URL'])\n"
                    "    conn = http.client.HTTPConnection(u.hostname, u.port, timeout=10)\n"
                    "    try:\n"
                    "        conn.request(\n"
                    "            'POST', u.path,\n"
                    "            body=json.dumps({'tool': tool, 'arguments': arguments or {}}),\n"
                    "            headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['PRIVATE_AGENT_RPC_TOKEN']},\n"
                    "        )\n"
                    "        resp = conn.getresponse()\n"
                    "        raw = resp.read().decode('utf-8', 'replace')\n"
                    "        data = json.loads(raw) if raw.strip().startswith('{') else {'error': raw or resp.reason}\n"
                    "        if resp.status != 200:\n"
                    "            return {'ok': False, 'status': resp.status, 'error': data.get('error', raw or resp.reason)}\n"
                    "        return data\n"
                    "    finally:\n"
                    "        conn.close()\n"
                )
                (tmp_path / 'pa_rpc.py').write_text(helper, encoding='utf-8')
                script_path = tmp_path / 'script.py'
                script_path.write_text('from pa_rpc import call_tool\n' + code + '\n', encoding='utf-8')
                env = _sanitized_env()
                env['PRIVATE_AGENT_RPC_URL'] = f'http://127.0.0.1:{port}/rpc'
                env['PRIVATE_AGENT_RPC_TOKEN'] = rpc_token
                env['PYTHONPATH'] = str(tmp_path)
                proc = await asyncio.create_subprocess_exec(
                    sys.executable, str(script_path),
                    cwd=str(tmp_path),
                    env=env,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                try:
                    out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=timeout_seconds)
                except BaseException:
                    if proc.returncode is None:
                        proc.kill()
                    await proc.wait()
                    raise
                return {
                    'returncode': int(proc.returncode or 0),
                    'stdout': out_b.decode('utf-8', 'replace')[:12000],
                    'stderr': err_b.decode('utf-8', 'replace')[:6000],
                    'verified': True,
                }
        finally:
            server.shutdown()
            server.server_close()

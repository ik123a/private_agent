"""Hermes Agent unified API routes & slash command dispatcher."""
from __future__ import annotations

import json
import os
import shlex
import subprocess
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.core.credentials import load_settings
from backend.core.hermes_memory import curated_memory_store, discover_workspace_context_files
from backend.core.hermes_runtime import (
    BUILTIN_PERSONALITIES,
    KANBAN_COLUMNS,
    KANBAN_PRIORITIES,
    active_personality_prompt,
    compress_history,
    context_metrics,
    kanban_board,
    load_soul_md,
    save_soul_md,
    todo_store,
)
from backend.core.hermes_sessions import session_search_index
from backend.core.hermes_skills import hermes_skill_engine
from backend.core.paths import DATA_DIR, workspace_root
from backend.core.router import DEFAULT_NVIDIA_CHAT_MODEL, router
from backend.core.scheduler import cron_scheduler
from backend.core.tool_registry import ToolRegistry

hermes_router = APIRouter(prefix="/api/hermes", tags=["hermes"])

SLASH_COMMANDS: list[dict[str, Any]] = [
    {"name": "help", "aliases": ["commands"], "category": "Info", "args_hint": "[filter]", "description": "List available Hermes slash commands and skills"},
    {"name": "new", "aliases": ["reset"], "category": "Session", "args_hint": "[title]", "description": "Start a fresh conversation session"},
    {"name": "retry", "aliases": [], "category": "Session", "args_hint": "", "description": "Retry the last user message"},
    {"name": "undo", "aliases": [], "category": "Session", "args_hint": "[N]", "description": "Back up N user turns and re-prompt"},
    {"name": "title", "aliases": [], "category": "Session", "args_hint": "<name>", "description": "Rename the current conversation"},
    {"name": "save", "aliases": [], "category": "Session", "args_hint": "[md|json]", "description": "Export the current conversation as Markdown or JSON"},
    {"name": "compress", "aliases": ["compact"], "category": "Context", "args_hint": "[here N | focus <topic> | --preview]", "description": "Compact older turns into a summary while preserving recent turns"},
    {"name": "context", "aliases": ["ctx"], "category": "Context", "args_hint": "", "description": "Show context window usage gauge (supports 1M NIM models)"},
    {"name": "status", "aliases": [], "category": "Info", "args_hint": "", "description": "Show active model, personality, memory, routing, and workspace status"},
    {"name": "usage", "aliases": [], "category": "Info", "args_hint": "[days]", "description": "Show token usage, turns, and per-model breakdown"},
    {"name": "insights", "aliases": [], "category": "Info", "args_hint": "[days]", "description": "Open analytics & insights across sessions"},
    {"name": "personality", "aliases": [], "category": "Configuration", "args_hint": "[name]", "description": "Switch active Hermes personality or list presets", "subcommands": sorted(BUILTIN_PERSONALITIES.keys())},
    {"name": "model", "aliases": [], "category": "Configuration", "args_hint": "[provider/model]", "description": "Switch active model or open model picker"},
    {"name": "memory", "aliases": [], "category": "Tools & Skills", "args_hint": "[list|add <text>|user <text>|pending|approve <id>|reject <id>]", "description": "Inspect or update curated MEMORY.md / USER.md", "subcommands": ["list", "add", "user", "pending", "approve", "reject"]},
    {"name": "skills", "aliases": [], "category": "Tools & Skills", "args_hint": "[list|view <name>|approve <name>|pin <name>]", "description": "Browse, view, approve, or pin procedural skills", "subcommands": ["list", "view", "approve", "pin"]},
    {"name": "learn", "aliases": [], "category": "Tools & Skills", "args_hint": "<topic or goal>", "description": "Synthesize a reusable SKILL.md from this chat or topic"},
    {"name": "refine", "aliases": [], "category": "Tools & Skills", "args_hint": "[focus]", "description": "Review this conversation and save durable lessons to memory/skills"},
    {"name": "plan", "aliases": [], "category": "Session", "args_hint": "<task>", "description": "Draft a structured markdown implementation plan without executing changes"},
    {"name": "review", "aliases": [], "category": "Session", "args_hint": "[instructions]", "description": "Run a critical code/work review over current changes or conversation"},
    {"name": "diff", "aliases": [], "category": "Info", "args_hint": "[--stat]", "description": "Inspect workspace git status and diff"},
    {"name": "goal", "aliases": [], "category": "Session", "args_hint": "[text | show | clear]", "description": "Pin a standing goal displayed across turns"},
    {"name": "queue", "aliases": ["q"], "category": "Session", "args_hint": "[add <prompt> | list | clear]", "description": "Queue follow-up prompts for sequential execution"},
    {"name": "btw", "aliases": [], "category": "Session", "args_hint": "<question>", "description": "Ask a quick side question without altering the main thread"},
    {"name": "bg", "aliases": [], "category": "Session", "args_hint": "<goal>", "description": "Launch a background durable run in Agent Workspace"},
    {"name": "kanban", "aliases": [], "category": "Background & Automation", "args_hint": "[list|add <title>]", "description": "Open or update the multi-agent Kanban board", "subcommands": ["list", "add"]},
    {"name": "cron", "aliases": [], "category": "Background & Automation", "args_hint": "[list|open]", "description": "Manage scheduled recurring automations"},
    {"name": "agents", "aliases": ["tasks"], "category": "Background & Automation", "args_hint": "", "description": "View active subagents and durable runs"},
    {"name": "yolo", "aliases": [], "category": "Configuration", "args_hint": "[on|off]", "description": "Toggle auto-approval for chat commands"},
    {"name": "approvals", "aliases": [], "category": "Configuration", "args_hint": "[manual|smart|off]", "description": "Configure memory/action approval mode", "subcommands": ["manual", "smart", "off"]},
    {"name": "resume", "aliases": ["search"], "category": "Session", "args_hint": "[query]", "description": "Search full session history via SQLite FTS5"},
    {"name": "profile", "aliases": [], "category": "Info", "args_hint": "", "description": "Show active workspace & profile paths"},
    {"name": "version", "aliases": ["v"], "category": "Info", "args_hint": "", "description": "Show Private Agent + Hermes runtime version"},
    {"name": "bots", "aliases": [], "category": "MausBot Team", "args_hint": "[list|open <slug>]", "description": "List or switch between MausBot contacts in your roster"},
    {"name": "channel", "aliases": ["room"], "category": "MausBot Team", "args_hint": "[list|open <slug>]", "description": "Open or inspect a MausBot department channel"},
    {"name": "triggers", "aliases": [], "category": "MausBot Team", "args_hint": "[list|open]", "description": "Inspect scheduled routines and incoming webhook triggers"},
    {"name": "import-team", "aliases": [], "category": "MausBot Team", "args_hint": "", "description": "Import a portable bot.md or team.md Markdown playbook"},
    {"name": "voice", "aliases": ["speak"], "category": "MausBot Team", "args_hint": "[read|stop]", "description": "Read the latest reply aloud or stop spoken audio"},
]


def _save_settings_patch(patch: dict[str, Any]) -> dict[str, Any]:
    settings_path = DATA_DIR / "settings.json"
    current = {}
    if settings_path.is_file():
        try:
            current = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            current = {}
    current.update(patch)
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = settings_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(current, indent=2), encoding="utf-8")
    tmp.replace(settings_path)
    return current


@hermes_router.get("/status")
async def get_hermes_status():
    settings = load_settings()
    personality_name, _ = active_personality_prompt(settings.get("settingPersonality"))
    session_search_index.sync_from_conversations_file()
    insights = session_search_index.usage_insights(30)
    skills = hermes_skill_engine.list_skills(status="all")
    drafts = hermes_skill_engine.list_skills(status="draft")
    kanban = kanban_board.list_tasks()
    return {
        "personality": personality_name,
        "personalities": sorted(BUILTIN_PERSONALITIES.keys()),
        "routing_policy": settings.get("settingRoutingPolicy", "local_only"),
        "memory": {
            "memory": curated_memory_store.usage("memory"),
            "user": curated_memory_store.usage("user"),
            "pending_count": len(curated_memory_store.list_pending()),
            "approval_required": bool(settings.get("settingMemoryWriteApproval", False)),
        },
        "skills": {
            "published_count": len([s for s in skills if s["status"] == "published"]),
            "draft_count": len(drafts),
            "pinned_count": len([s for s in skills if s.get("pinned")]),
        },
        "kanban": {col: sum(1 for t in kanban if t["column_name"] == col) for col in KANBAN_COLUMNS},
        "schedules_count": len([j for j in cron_scheduler.list_jobs() if not j.get("archived")]),
        "insights": insights,
        "workspace_root": str(workspace_root()),
        "data_dir": str(DATA_DIR),
    }


@hermes_router.get("/commands")
async def get_slash_commands():
    return {"commands": SLASH_COMMANDS}


class MemoryOpRequest(BaseModel):
    action: Literal["add", "patch", "remove"] = "add"
    target: Literal["memory", "user"] = "memory"
    content: str = ""
    old_text: str = ""
    stage: bool | None = None


@hermes_router.get("/memory")
async def get_hermes_memory():
    settings = load_settings()
    return {
        "memory": {"entries": curated_memory_store.read_entries("memory"), "usage": curated_memory_store.usage("memory")},
        "user": {"entries": curated_memory_store.read_entries("user"), "usage": curated_memory_store.usage("user")},
        "pending": curated_memory_store.list_pending(),
        "approval_required": bool(settings.get("settingMemoryWriteApproval", False)),
        "soul": load_soul_md(),
    }


@hermes_router.post("/memory")
async def mutate_hermes_memory(req: MemoryOpRequest):
    settings = load_settings()
    should_stage = req.stage if req.stage is not None else bool(settings.get("settingMemoryWriteApproval", False))
    if should_stage:
        res = curated_memory_store.stage(req.action, req.target, content=req.content, old_text=req.old_text)
    elif req.action == "add":
        res = curated_memory_store.add(req.target, req.content)
    elif req.action == "patch":
        res = curated_memory_store.patch(req.target, req.old_text, req.content)
    else:
        res = curated_memory_store.remove(req.target, req.old_text)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Memory operation failed."))
    return res


@hermes_router.post("/memory/pending/{pending_id}/{decision}")
async def decide_pending_memory(pending_id: str, decision: Literal["approve", "reject"]):
    if decision == "approve":
        res = curated_memory_store.approve_pending(pending_id)
    else:
        res = curated_memory_store.reject_pending(pending_id)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("error", "Pending item not found."))
    return res


class WorkspaceFileSaveRequest(BaseModel):
    target: Literal["memory", "user", "soul"]
    content: str = Field(max_length=16000)


@hermes_router.get("/memory/files")
async def get_workspace_memory_files():
    return curated_memory_store.read_workspace_files()


@hermes_router.put("/memory/files")
async def save_workspace_memory_file(req: WorkspaceFileSaveRequest):
    res = curated_memory_store.save_workspace_file(req.target, req.content)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Save failed."))
    return res


@hermes_router.get("/memory/nudges")
async def list_memory_nudges(run_id: str = "", limit: int = 30):
    return {"nudges": session_search_index.list_memory_nudges(run_id=run_id or None, limit=limit)}


@hermes_router.get("/context-files")
async def list_context_files(folder: str = ""):
    base = workspace_root()
    if folder.strip():
        candidate = (base / folder).resolve()
        try:
            candidate.relative_to(base.resolve())
        except ValueError:
            raise HTTPException(status_code=403, detail="Folder outside workspace.") from None
        target = candidate
    else:
        target = base
    return {"workspace": str(target), "files": discover_workspace_context_files(target)}


@hermes_router.get("/terminal-backends")
async def get_terminal_backends():
    from backend.core.terminal_backends import list_terminal_backends
    return {"backends": list_terminal_backends()}


class SoulUpdateRequest(BaseModel):
    content: str = Field(max_length=16000)


@hermes_router.get("/soul")
async def get_soul():
    return {"content": load_soul_md()}


@hermes_router.put("/soul")
async def update_soul(req: SoulUpdateRequest):
    saved = save_soul_md(req.content)
    _save_settings_patch({"settingSoulMd": saved})
    return {"status": "saved", "content": saved}


class PersonalitySelectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=64)


@hermes_router.get("/personalities")
async def list_personalities():
    current, _ = active_personality_prompt()
    return {
        "active": current,
        "personalities": [
            {"name": k, "prompt": v, "active": k == current}
            for k, v in BUILTIN_PERSONALITIES.items()
        ],
    }


@hermes_router.post("/personality")
async def select_personality(req: PersonalitySelectRequest):
    key = req.name.strip().lower()
    if key in ("none", "default"):
        key = "neutral"
    if key not in BUILTIN_PERSONALITIES:
        raise HTTPException(status_code=400, detail=f"Unknown personality: {req.name}")
    _save_settings_patch({"settingPersonality": key})
    return {"active": key, "prompt": BUILTIN_PERSONALITIES[key]}


class SessionSummarizeRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=200)
    save_to_memory: bool = False
    max_highlights: int = Field(default=8, ge=2, le=20)


@hermes_router.get("/sessions/search")
async def search_sessions(q: str = "", after: str = "", before: str = "", limit: int = 15):
    session_search_index.sync_from_conversations_file()
    results = session_search_index.search(q, limit=limit, after=after or None, before=before or None)
    return {"results": results, "count": len(results)}


@hermes_router.post("/sessions/summarize")
async def summarize_indexed_session(req: SessionSummarizeRequest):
    session_search_index.sync_from_conversations_file()
    summary = session_search_index.summarize_session(req.session_id, max_highlights=req.max_highlights)
    if not summary.get("found"):
        raise HTTPException(status_code=404, detail="Session not found.")
    if req.save_to_memory and summary.get("highlights"):
        snippet = f"Session '{summary['title']}': " + "; ".join(summary["highlights"][:3])
        summary["staged_memory"] = curated_memory_store.stage("add", "memory", content=snippet[:800])
    return summary


@hermes_router.get("/sessions/{session_id}")
async def read_indexed_session(session_id: str):
    session_search_index.sync_from_conversations_file()
    data = session_search_index.read_session(session_id)
    if not data.get("found"):
        raise HTTPException(status_code=404, detail="Session not found.")
    return data


@hermes_router.get("/insights")
async def get_insights(days: int = 30):
    session_search_index.sync_from_conversations_file()
    return session_search_index.usage_insights(days=days)


class ContextCompressRequest(BaseModel):
    history: list[dict[str, Any]] = Field(default_factory=list)
    model: str = DEFAULT_NVIDIA_CHAT_MODEL
    keep_recent: int = Field(default=4, ge=1, le=20)
    focus: str | None = None
    preview: bool = False


@hermes_router.post("/context/metrics")
async def get_context_metrics(req: ContextCompressRequest):
    return context_metrics(req.history, req.model)


@hermes_router.post("/context/compress")
async def run_context_compress(req: ContextCompressRequest):
    return await compress_history(
        req.history,
        model_id=req.model,
        keep_recent=req.keep_recent,
        focus=req.focus,
        preview_only=req.preview,
    )


@hermes_router.get("/skills")
async def list_hermes_skills(status: str = "all", q: str = ""):
    items = hermes_skill_engine.list_skills(status=status, query=q)
    return {"skills": items, "count": len(items)}


@hermes_router.get("/skills/proposals")
async def list_skill_proposals(status: str = "pending"):
    return {"proposals": session_search_index.list_skill_proposals(status=status)}


@hermes_router.post("/skills/proposals/{proposal_id}/{decision}")
async def resolve_skill_proposal(proposal_id: str, decision: Literal["approve", "reject"]):
    try:
        return hermes_skill_engine.apply_skill_proposal(
            proposal_id, approve=(decision == "approve"), sessions_index=session_search_index
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@hermes_router.get("/skills/{name}")
async def get_hermes_skill(name: str):
    try:
        return hermes_skill_engine.view_skill(name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None


class SkillCreateOrPatchRequest(BaseModel):
    action: Literal["create", "patch"] = "create"
    name: str = Field(min_length=1, max_length=80)
    description: str = ""
    when_to_use: str = ""
    how: str = ""
    tags: list[str] = Field(default_factory=list)
    category: str = "general"
    draft: bool = False
    old_text: str = ""
    new_text: str = ""


@hermes_router.post("/skills")
async def create_or_patch_hermes_skill(req: SkillCreateOrPatchRequest):
    try:
        if req.action == "patch":
            skill = hermes_skill_engine.patch_skill(req.name, req.old_text, req.new_text)
        else:
            if not req.description.strip() or not req.how.strip():
                raise ValueError("Description and procedure ('how') are required.")
            skill = hermes_skill_engine.create_skill(
                name=req.name,
                description=req.description,
                when_to_use=req.when_to_use,
                how=req.how,
                tags=req.tags,
                category=req.category,
                draft=req.draft,
            )
        return {"status": "saved", "skill": skill}
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@hermes_router.post("/skills/{name}/{action}")
async def skill_flag_action(name: str, action: Literal["approve", "pin", "unpin", "archive", "restore"]):
    try:
        if action == "approve":
            skill = hermes_skill_engine.approve_draft(name)
        elif action == "pin":
            skill = hermes_skill_engine.set_flag(name, pinned=True)
        elif action == "unpin":
            skill = hermes_skill_engine.set_flag(name, pinned=False)
        elif action == "archive":
            skill = hermes_skill_engine.set_flag(name, archived=True)
        else:
            skill = hermes_skill_engine.set_flag(name, archived=False)
        return {"status": "ok", "skill": skill}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None


@hermes_router.get("/todos")
async def get_todos(session_id: str = "default"):
    return todo_store.snapshot(session_id)


class TodoUpdateRequest(BaseModel):
    session_id: str = "default"
    todos: list[dict[str, Any]] = Field(default_factory=list)
    merge: bool = False


@hermes_router.put("/todos")
async def put_todos(req: TodoUpdateRequest):
    return todo_store.write(req.todos, session_id=req.session_id, merge=req.merge)


@hermes_router.get("/kanban")
async def list_kanban(board: str = "default"):
    return {"tasks": kanban_board.list_tasks(board=board), "columns": list(KANBAN_COLUMNS)}


class KanbanCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str = ""
    column_name: str = "todo"
    priority: str = "medium"
    assignee: str = "agent"
    board: str = "default"


@hermes_router.post("/kanban")
async def create_kanban_task(req: KanbanCreateRequest):
    try:
        task = kanban_board.create_task(
            req.title,
            description=req.description,
            column_name=req.column_name,
            priority=req.priority,
            assignee=req.assignee,
            board=req.board,
        )
        return {"task": task}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


class KanbanPatchRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    column_name: str | None = None
    priority: str | None = None
    assignee: str | None = None
    comment: str | None = None


@hermes_router.patch("/kanban/{task_id}")
async def patch_kanban_task(task_id: str, req: KanbanPatchRequest):
    try:
        task = kanban_board.update_task(
            task_id,
            title=req.title,
            description=req.description,
            column_name=req.column_name,
            priority=req.priority,
            assignee=req.assignee,
            comment=req.comment,
        )
        return {"task": task}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None


@hermes_router.delete("/kanban/{task_id}")
async def delete_kanban_task(task_id: str):
    if not kanban_board.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Kanban task not found.")
    return {"status": "deleted"}


class KanbanDispatchRequest(BaseModel):
    model: str = "ollama/llama3.2"
    routing_policy: str = "local_only"


@hermes_router.post("/kanban/{task_id}/dispatch")
async def dispatch_kanban_task(task_id: str, req: KanbanDispatchRequest):
    from backend.api.run_routes import engine as run_engine, store as run_store
    from backend.core.provider_policy import check_provider_chain

    tasks = kanban_board.list_tasks()
    match = next((t for t in tasks if t["id"] == task_id), None)
    if not match:
        raise HTTPException(status_code=404, detail="Kanban task not found.")
    try:
        check_provider_chain(req.model, [], req.routing_policy, False)
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    goal = f"[Kanban {match['id']}] {match['title']}\n\n{match['description']}".strip()
    run = run_store.create(goal=goal, model=req.model, routing_policy=req.routing_policy)
    await run_engine.start(run["id"])
    updated = kanban_board.update_task(task_id, column_name="in_progress", run_id=run["id"], comment=f"Dispatched durable run {run['id']}")
    return {"task": updated, "run": run_store.public_snapshot(run["id"])}


@hermes_router.get("/workspace/files")
async def list_workspace_files(path: str = "."):
    reg = ToolRegistry(workspace_root())
    try:
        res = await reg.execute("list_files", {"path": path})
    except (PermissionError, ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    return {"path": path, "entries": res["entries"]}


@hermes_router.get("/workspace/file")
async def read_workspace_file(path: str, offset: int = 0, limit: int = 3000):
    reg = ToolRegistry(workspace_root())
    try:
        return await reg.execute("read_file", {"path": path, "offset": offset, "limit": limit})
    except (PermissionError, ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


# ---------------------------------------------------------------------------
# Unified Slash Command Dispatcher
# ---------------------------------------------------------------------------

class SlashCommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=20000)
    session_id: str = "default"
    model: str = DEFAULT_NVIDIA_CHAT_MODEL
    history: list[dict[str, Any]] = Field(default_factory=list)
    allow_private_context: bool = False


@hermes_router.post("/slash")
async def execute_slash_command(req: SlashCommandRequest):
    raw = req.command.strip()
    if not raw.startswith("/"):
        raise HTTPException(status_code=400, detail="Slash command must begin with '/'.")
    body = raw[1:].strip()
    if not body:
        body = "help"
    try:
        tokens = shlex.split(body)
    except ValueError:
        tokens = body.split()
    cmd = tokens[0].lower().replace("_", "-")
    rest_tokens = tokens[1:]
    rest_text = body[len(tokens[0]):].strip()

    alias_map = {a: c["name"] for c in SLASH_COMMANDS for a in c.get("aliases", [])}
    cmd = alias_map.get(cmd, cmd)

    if cmd == "help":
        filt = rest_text.lower()
        rows = [
            c for c in SLASH_COMMANDS
            if not filt or filt in c["name"] or filt in c["description"].lower() or filt in c["category"].lower()
        ]
        lines = ["### Hermes Slash Commands\n"]
        for c in rows:
            hint = f" `{c['args_hint']}`" if c["args_hint"] else ""
            lines.append(f"- **`/{c['name']}`**{hint} — {c['description']} *({c['category']})*")
        return {"handled": True, "kind": "info", "title": "Slash Commands", "markdown": "\n".join(lines), "data": {"commands": rows}}

    if cmd == "version":
        return {"handled": True, "kind": "info", "title": "Version", "markdown": "**Private Agent** `v2.0-hermes` — Hermes Learning Loop + Obsidian Atelier + NVIDIA NIM 1M"}

    if cmd == "profile":
        return {"handled": True, "kind": "info", "title": "Profile", "markdown": f"- **Workspace:** `{workspace_root()}`\n- **Data dir:** `{DATA_DIR}`"}

    if cmd == "status":
        st = await get_hermes_status()
        md = (
            f"### Workspace Status\n"
            f"- **Model:** `{req.model}`\n"
            f"- **Personality:** `{st['personality']}`\n"
            f"- **Routing Policy:** `{st['routing_policy']}`\n"
            f"- **Memory:** `{st['memory']['memory']['chars_used']}/{st['memory']['memory']['char_limit']}` chars "
            f"({st['memory']['pending_count']} pending)\n"
            f"- **User Profile:** `{st['memory']['user']['chars_used']}/{st['memory']['user']['char_limit']}` chars\n"
            f"- **Skills:** {st['skills']['published_count']} published, {st['skills']['draft_count']} drafts\n"
            f"- **Schedules:** {st['schedules_count']} active"
        )
        return {"handled": True, "kind": "info", "title": "Status", "markdown": md, "data": st}

    if cmd == "context":
        metrics = context_metrics(req.history, req.model)
        b = metrics["breakdown"]
        md = (
            f"### Context Window (`{metrics['model']}`)\n"
            f"- **Usage:** `{metrics['used_tokens']:,}` / `{metrics['context_window']:,}` tokens (**{metrics['percent_used']}%**)\n"
            f"- **Remaining:** `{metrics['remaining_tokens']:,}` tokens\n"
            f"- **Breakdown:** User `{b['user_tokens']:,}` · Assistant `{b['assistant_tokens']:,}` · Tool `{b['tool_tokens']:,}`"
        )
        return {"handled": True, "kind": "info", "title": "Context Usage", "markdown": md, "data": metrics}

    if cmd in ("usage", "insights"):
        days = int(rest_tokens[0]) if rest_tokens and rest_tokens[0].isdigit() else 30
        ins = session_search_index.usage_insights(days=days)
        md = (
            f"### Usage & Insights ({days}d)\n"
            f"- **Indexed Sessions:** {ins['sessions_indexed']} ({ins['messages_indexed']} messages)\n"
            f"- **Turns:** {ins['turns']} · **Tool Calls:** {ins['tool_calls']}\n"
            f"- **Tokens:** `{ins['total_tokens']:,}` (Prompt `{ins['prompt_tokens']:,}` / Completion `{ins['completion_tokens']:,}`)\n"
        )
        if ins["by_model"]:
            md += "\n**By Model:**\n" + "\n".join(
                f"- `{m['model']}`: {m['turns']} turns, `{m['total_tokens']:,}` tokens" for m in ins["by_model"][:8]
            )
        return {"handled": True, "kind": "info", "title": "Usage & Insights", "markdown": md, "data": ins, "ui_effect": {"open_overlay": "command-center"} if cmd == "insights" else None}

    if cmd == "personality":
        if not rest_text:
            active, _ = active_personality_prompt()
            names = ", ".join(f"`{k}`" for k in sorted(BUILTIN_PERSONALITIES.keys()))
            return {"handled": True, "kind": "info", "title": "Personalities", "markdown": f"**Active:** `{active}`\n\n**Available:** {names}"}
        try:
            res = await select_personality(PersonalitySelectRequest(name=rest_text))
            return {"handled": True, "kind": "config", "title": "Personality Updated", "markdown": f"Personality switched to **`{res['active']}`**.", "data": res, "ui_effect": {"personality": res["active"]}}
        except HTTPException as exc:
            return {"handled": True, "kind": "error", "title": "Personality Error", "markdown": str(exc.detail)}

    if cmd == "memory":
        sub = rest_tokens[0].lower() if rest_tokens else "list"
        if sub == "list":
            mem = curated_memory_store.read_entries("memory")
            usr = curated_memory_store.read_entries("user")
            md = "### Curated Memory\n**MEMORY.md:**\n" + ("\n".join(f"- {e}" for e in mem) or "_Empty_")
            md += "\n\n**USER.md:**\n" + ("\n".join(f"- {e}" for e in usr) or "_Empty_")
            return {"handled": True, "kind": "info", "title": "Curated Memory", "markdown": md}
        if sub in ("add", "user"):
            target = "user" if sub == "user" else "memory"
            content = rest_text[len(rest_tokens[0]):].strip()
            res = curated_memory_store.add(target, content)
            if not res.get("success"):
                return {"handled": True, "kind": "error", "title": "Memory Error", "markdown": res.get("error", "Failed")}
            return {"handled": True, "kind": "memory", "title": "Memory Saved", "markdown": f"Saved entry to `{target.upper()}.md`."}
        if sub == "pending":
            pend = curated_memory_store.list_pending()
            if not pend:
                return {"handled": True, "kind": "info", "title": "Pending Memory", "markdown": "No pending memory writes."}
            md = "\n".join(f"- `{p['id']}` ({p['action']} → {p['target']}): {p.get('content') or p.get('old_text')}" for p in pend)
            return {"handled": True, "kind": "info", "title": "Pending Memory Writes", "markdown": md}
        if sub in ("approve", "reject") and len(rest_tokens) >= 2:
            res = curated_memory_store.approve_pending(rest_tokens[1]) if sub == "approve" else curated_memory_store.reject_pending(rest_tokens[1])
            return {"handled": True, "kind": "memory", "title": f"Memory {sub}", "markdown": json.dumps(res)}
        return {"handled": True, "kind": "info", "title": "Memory Help", "markdown": "Usage: `/memory [list | add <text> | user <text> | pending | approve <id> | reject <id>]`"}

    if cmd == "skills":
        sub = rest_tokens[0].lower() if rest_tokens else "list"
        if sub == "list":
            items = hermes_skill_engine.list_skills(status="all")[:25]
            md = "### Skills\n" + ("\n".join(f"- `{s['name']}` *({s['status']})* — {s['description'][:100]}" for s in items) or "_No skills found._")
            return {"handled": True, "kind": "info", "title": "Skills", "markdown": md, "ui_effect": {"open_overlay": "skills"} if not rest_tokens else None}
        if sub == "view" and len(rest_tokens) >= 2:
            try:
                sk = hermes_skill_engine.view_skill(rest_tokens[1])
                return {"handled": True, "kind": "info", "title": sk["name"], "markdown": f"```markdown\n{sk['content'][:6000]}\n```"}
            except FileNotFoundError as exc:
                return {"handled": True, "kind": "error", "title": "Skill Not Found", "markdown": str(exc)}
        if sub == "approve" and len(rest_tokens) >= 2:
            sk = hermes_skill_engine.approve_draft(rest_tokens[1])
            return {"handled": True, "kind": "info", "title": "Skill Approved", "markdown": f"Published `{sk['name']}`."}
        if sub == "pin" and len(rest_tokens) >= 2:
            sk = hermes_skill_engine.set_flag(rest_tokens[1], pinned=True)
            return {"handled": True, "kind": "info", "title": "Skill Pinned", "markdown": f"Pinned `{sk['name']}`."}
        return {"handled": True, "kind": "info", "title": "Skills", "markdown": "Usage: `/skills [list | view <name> | approve <name> | pin <name>]`"}

    if cmd == "compress":
        preview = "--preview" in rest_tokens or "--dry-run" in rest_tokens
        keep_recent = 4
        focus = None
        if "here" in rest_tokens:
            idx = rest_tokens.index("here")
            if idx + 1 < len(rest_tokens) and rest_tokens[idx + 1].isdigit():
                keep_recent = int(rest_tokens[idx + 1])
        if "focus" in rest_tokens:
            idx = rest_tokens.index("focus")
            focus = " ".join(rest_tokens[idx + 1:])
        res = await compress_history(req.history, model_id=req.model, keep_recent=keep_recent, focus=focus, preview_only=preview)
        if preview:
            md = f"### Compression Preview\n- Turns to compact: **{res.get('turns_compacted', 0)}**\n- Estimated tokens saved: **{res.get('tokens_saved', 0):,}**"
            return {"handled": True, "kind": "info", "title": "Compression Preview", "markdown": md, "data": res}
        if not res.get("compressed"):
            return {"handled": True, "kind": "info", "title": "Context Compression", "markdown": res.get("reason", "No compression needed."), "data": res}
        md = (
            f"### Context Compressed\n"
            f"- Compacted **{res['turns_compacted']}** turns (kept recent **{res['turns_kept']}**)\n"
            f"- Saved **{res['tokens_saved']:,}** tokens (`{res['before']['used_tokens']:,}` → `{res['after']['used_tokens']:,}`)"
        )
        return {"handled": True, "kind": "compress", "title": "Context Compressed", "markdown": md, "data": res, "ui_effect": {"replace_history": res["messages"]}}

    if cmd == "diff":
        stat_only = "--stat" in rest_tokens
        args = ["git", "diff", "--stat"] if stat_only else ["git", "status", "--short"]
        try:
            proc = subprocess.run(args, cwd=str(workspace_root()), capture_output=True, text=True, timeout=5)
            out = proc.stdout.strip() or "(clean working tree)"
        except Exception as exc:
            out = f"Git unavailable: {exc}"
        return {"handled": True, "kind": "info", "title": "Workspace Diff", "markdown": f"```text\n{out[:8000]}\n```"}

    if cmd == "resume":
        session_search_index.sync_from_conversations_file()
        hits = session_search_index.search(rest_text, limit=10)
        if not hits:
            return {"handled": True, "kind": "info", "title": "Session Search", "markdown": "No matching sessions found."}
        lines = ["### Matching Sessions\n"]
        for h in hits:
            if "snippet" in h:
                lines.append(f"- **{h.get('title') or h['session_id']}** (`{h['session_id']}`): {h['snippet']}")
            else:
                lines.append(f"- **{h.get('title') or h['id']}** (`{h['id']}`) — {h.get('message_count', 0)} messages")
        return {"handled": True, "kind": "info", "title": "Session Search", "markdown": "\n".join(lines), "data": {"results": hits}}

    if cmd == "kanban":
        sub = rest_tokens[0].lower() if rest_tokens else "list"
        if sub == "add" and len(rest_tokens) >= 2:
            title = rest_text[len(rest_tokens[0]):].strip()
            task = kanban_board.create_task(title)
            return {"handled": True, "kind": "kanban", "title": "Kanban Task Added", "markdown": f"Created **{task['id']}**: {task['title']}", "data": task, "ui_effect": {"open_overlay": "kanban"}}
        tasks = kanban_board.list_tasks()
        md = "\n".join(f"- `[{t['column_name']}]` **{t['id']}** — {t['title']}" for t in tasks[:20]) or "_Kanban board is empty._"
        return {"handled": True, "kind": "info", "title": "Kanban Board", "markdown": md, "ui_effect": {"open_overlay": "kanban"}}

    if cmd == "cron":
        jobs = [j for j in cron_scheduler.list_jobs() if not j.get("archived")]
        md = "\n".join(f"- **{j['name']}** (`{'enabled' if j.get('enabled') else 'paused'}`, every {j['interval_seconds']}s)" for j in jobs) or "_No active cron jobs._"
        return {"handled": True, "kind": "info", "title": "Cron Schedules", "markdown": md, "ui_effect": {"open_overlay": "cron"}}

    if cmd == "approvals":
        if not rest_text:
            cur = "smart" if load_settings().get("settingMemoryWriteApproval") else "manual"
            return {"handled": True, "kind": "info", "title": "Approval Mode", "markdown": f"Current memory gate: `{cur}`. Use `/approvals manual|smart|off`."}
        mode = rest_tokens[0].lower()
        _save_settings_patch({"settingMemoryWriteApproval": mode in ("manual", "smart")})
        return {"handled": True, "kind": "config", "title": "Approvals Updated", "markdown": f"Memory write approval gate set to `{mode}`."}

    if cmd == "yolo":
        flag = rest_tokens[0].lower() if rest_tokens else "toggle"
        return {"handled": True, "kind": "ui", "title": "YOLO Mode", "markdown": f"YOLO auto-approve command mode: `{flag}`.", "ui_effect": {"yolo": flag}}

    if cmd in ("new", "retry", "undo", "title", "save", "model", "goal", "queue", "agents"):
        return {"handled": True, "kind": "ui", "title": f"/{cmd}", "markdown": "", "ui_effect": {"client_command": cmd, "args": rest_text, "tokens": rest_tokens}}

    if cmd in ("learn", "refine", "plan", "review", "btw"):
        if cmd == "btw" and rest_text:
            try:
                ans = await router.call_model(f"Answer this quick side question concisely:\n{rest_text}", model_id=req.model, max_tokens=600)
                return {"handled": True, "kind": "info", "title": "Side Question (/btw)", "markdown": ans}
            except Exception as exc:
                return {"handled": True, "kind": "error", "title": "/btw Error", "markdown": str(exc)}
        if cmd == "learn" and rest_text:
            prompt = (
                f"Synthesize a reusable procedural skill (JSON with keys name, description, when_to_use, how, tags) "
                f"for: {rest_text}"
            )
            try:
                raw_skill = await router.call_model(prompt, model_id=req.model, max_tokens=1200)
                cleaned = raw_skill.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(cleaned)
                sk = hermes_skill_engine.create_skill(
                    name=parsed.get("name", "learned-skill"),
                    description=parsed.get("description", rest_text[:120]),
                    when_to_use=parsed.get("when_to_use", rest_text),
                    how=parsed.get("how", raw_skill),
                    tags=parsed.get("tags") or ["learned"],
                    draft=True,
                )
                return {"handled": True, "kind": "info", "title": "Skill Learned (Draft)", "markdown": f"Created draft skill **`{sk['name']}`** — review in Skills Hub to publish."}
            except Exception:
                pass
        return {
            "handled": True,
            "kind": "delegate_prompt",
            "title": f"/{cmd}",
            "markdown": "",
            "ui_effect": {"run_prompt": f"[Hermes /{cmd.upper()}] {rest_text or 'Analyze current conversation and workspace.'}"},
        }

    if cmd == "bg":
        if not rest_text:
            return {"handled": True, "kind": "error", "title": "/bg", "markdown": "Usage: `/bg <goal>`"}
        return {"handled": True, "kind": "ui", "title": "Background Run", "markdown": "", "ui_effect": {"launch_bg_run": rest_text}}

    if cmd in ("bots", "channel", "triggers", "import-team", "voice"):
        from backend.core.maus_bot import maus_store
        if cmd == "bots":
            bots = maus_store.list_bots()
            md = "\n".join(f"- **@{b['slug']}** ({b['name']}) — `{b['model_id']}` · `{b['computer_mode']}` · `{b['access_mode']}`" for b in bots)
            return {"handled": True, "kind": "info", "title": "MausBot Roster", "markdown": md, "ui_effect": {"maus_action": "open_bot", "arg": rest_text}}
        if cmd == "channel":
            channels = maus_store.list_channels()
            md = "\n".join(f"- **{c['name']}** (`{c['department']}`) — routing: `{c['responder_mode']}`" for c in channels)
            return {"handled": True, "kind": "info", "title": "MausBot Channels", "markdown": md, "ui_effect": {"maus_action": "open_channel", "arg": rest_text}}
        if cmd == "triggers":
            trigs = maus_store.list_triggers()
            md = "\n".join(f"- **{t['name']}** (`{t['kind']}`, `{'enabled' if t['enabled'] else 'paused'}`) → `@{t['bot_id']}`" for t in trigs) or "_No triggers configured yet._"
            return {"handled": True, "kind": "info", "title": "MausBot Triggers & Webhooks", "markdown": md, "ui_effect": {"maus_action": "open_triggers"}}
        if cmd == "import-team":
            return {"handled": True, "kind": "ui", "title": "Import Team Playbook", "markdown": "Opening BotMRR Markdown playbook importer...", "ui_effect": {"maus_action": "open_import"}}
        if cmd == "voice":
            return {"handled": True, "kind": "ui", "title": "Voice Playback", "markdown": "", "ui_effect": {"maus_action": "voice", "arg": rest_text or "read"}}

    return {"handled": False, "kind": "unknown", "title": "Unknown Command", "markdown": f"Unknown command `/{cmd}`. Try `/help`."}

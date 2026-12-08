import datetime
import os
import re
import sys
import uuid
from typing import List, Optional, Literal

import uvicorn
import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from backend.core.command_manager import CommandManager
from backend.core.plugin_manager import PluginManager
from backend.core.orchestrator import AgentOrchestrator
from backend.core.router import router
from backend.core.media import MediaEngine, MEDIA_DIR
from backend.core.subagents import SubagentManager
from backend.core.scheduler import cron_scheduler
from backend.scheduler.cron_service import automation_service
from backend.core.paths import DATA_DIR, FRONTEND_DIR, PLUGINS_DIR, workspace_root
from backend.core.credentials import CredentialStore, SECRET_FIELDS, load_settings
from backend.api.security import LocalSecurityMiddleware
from backend.api.run_routes import run_router, store as run_store, engine as run_engine
from backend.api.artifact_routes import build_artifact_router
from backend.api.mcp_routes import build_mcp_router
from backend.core.mcp_client import MCPManager

from backend.gateway.slack_connector import slack_router
from backend.gateway.discord_connector import discord_router
from backend.api.orchestrator_routes import orchestrator_router
from backend.api.hermes_routes import hermes_router
from backend.api.maus_routes import maus_router
from backend.api.team_routes import team_router
from backend.api.automation_routes import automation_router
from backend.api.rea_routes import rea_router
from backend.api.connector_routes import connector_router

app = FastAPI(title="Private Downloadable Agent API")

# CORS Configuration
# For production, set PRIVATE_AGENT_ALLOWED_ORIGINS env var (comma-separated URLs)
# Example: PRIVATE_AGENT_ALLOWED_ORIGINS=http://localhost:8080,http://127.0.0.1:8080
_allowed_origins = ["http://127.0.0.1:8002", "http://localhost:8002"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)
app.add_middleware(LocalSecurityMiddleware)
app.include_router(run_router)
app.include_router(build_artifact_router(lambda:run_store))
mcp_manager = MCPManager(DATA_DIR / 'mcp_servers.json')
run_engine.registry.mcp = mcp_manager
app.include_router(build_mcp_router(mcp_manager))

# OpenClaw Integrations
app.include_router(slack_router)
app.include_router(discord_router)

# Multi-Model Orchestrator & Lifecycle
app.include_router(orchestrator_router)
app.include_router(hermes_router)
app.include_router(maus_router)
app.include_router(team_router)
app.include_router(automation_router)
app.include_router(rea_router)
app.include_router(connector_router)

@app.middleware("http")
async def add_no_cache_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

class ChatRequest(BaseModel):
    message: str
    model: str = "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"
    mode: Optional[str] = "agent"
    web_search: Optional[bool] = False
    terminal: Optional[bool] = False
    deep_research: Optional[bool] = False
    auto_approve: Optional[bool] = False
    prompt_engineer: Optional[bool] = False
    images: Optional[List[str]] = None
    history: Optional[List[dict]] = None
    allow_private_context: bool = False
    include_approach: bool = False
    auto_route: bool = False
    multi_model: bool = False


class ChatRecommendation(BaseModel):
    prompt: str = Field(max_length=16000)
    images: bool = False

plugin_manager = PluginManager()
orchestrator = AgentOrchestrator()

@app.on_event("startup")
async def startup_event():
    cron_scheduler.bind(run_engine)
    automation_service.bind(run_engine)
    run_store.recover_interrupted()
    # Automatically download/update skills and dependencies on startup
    await plugin_manager.initialize_plugins()
    await cron_scheduler.start()
    await automation_service.start()
    
    # Seed default USER.md and MEMORY.md if they do not exist
    try:
        from backend.core.documents import DocumentsManager, DOCS_DIR
        user_md_path = os.path.join(DOCS_DIR, "USER.md")
        if not os.path.exists(user_md_path):
            DocumentsManager.save_document("USER.md", """# User Profile & Preferences

## Personal Details
- **Name**: User
- **Role**: Software Developer
- **Organization**: Private Workspace

## Development Preferences
- **Editor**: VS Code / Cursor
- **Coding Style**: Concise, modular, commented functions
- **Language Preferences**: Python, JavaScript, HTML/CSS

## Communication Preferences
- **Response Style**: Direct and professional, avoid conversational filler
- **Form of Address**: Casual / Direct""")

        memory_md_path = os.path.join(DOCS_DIR, "MEMORY.md")
        if not os.path.exists(memory_md_path):
            DocumentsManager.save_document("MEMORY.md", f"""# System Facts & Environment Memory

## Working Directory
- **Workspace Path**: `{workspace_root()}`
- **OS**: Windows (PowerShell/CMD)

## Configured Tools
- **Command Execution**: Enabled (cmd/powershell)
- **Science Skills**: AlphaFold, ChemBL, ClinicalTrials, ClinVar, dbSNP, Ensembl, PubMed, reactome, STRING, etc.
- **Local Models**: Supported (Ollama)

## System Integration Notes
- The agent executes tasks in an autonomous loop with self-healing diagnostics.
- Command permissions are monitored and prompt authorization cards when required.""")
            print("Seeded default MEMORY.md and USER.md memory files successfully.")
    except Exception as e:
        print(f"Error seeding memory files: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    await cron_scheduler.stop()
    await automation_service.stop()
    await run_engine.shutdown()
    await mcp_manager.shutdown()
    from backend.core.preview_sessions import preview_manager
    preview_manager.close()

@app.get("/health")
async def health_check():
    """Health check endpoint to verify backend status."""
    return {
        "status": "ok",
        "version": "v2.0-private-agent",
        "plugins": plugin_manager.plugin_dir,
        "memory_db": memory_store.db_path,
    }

@app.get("/api/models")
async def get_models():
    """Returns available models from the Model Router."""
    return await router.get_model_catalog()

SETTINGS_PATH = str(DATA_DIR / 'settings.json')

@app.get("/api/settings")
async def get_settings():
    config = load_settings()
    public = {key: value for key, value in config.items() if key not in SECRET_FIELDS}
    public['configuredCredentials'] = {key: bool(config.get(key)) for key in SECRET_FIELDS}
    return public

@app.post("/api/settings")
async def save_settings(request: Request):
    import json
    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise HTTPException(400, 'Settings must be an object.')
        current = load_settings()
        supplied_secrets = {key: body[key] for key in SECRET_FIELDS
                            if isinstance(body.get(key), str) and body[key]}
        if supplied_secrets and os.name != 'nt':
            raise HTTPException(501, 'Saved credentials require Windows DPAPI; configure credentials through environment variables on this OS.')
        if os.name == 'nt':
            secrets_to_save = {key: current[key] for key in SECRET_FIELDS if current.get(key)}
            secrets_to_save.update(supplied_secrets)
            if secrets_to_save:
                CredentialStore().set_many(secrets_to_save)
        current.update({key: value for key, value in body.items() if key not in SECRET_FIELDS})
        public = {key: value for key, value in current.items() if key not in SECRET_FIELDS}
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        temporary = SETTINGS_PATH + '.tmp'
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump(public, f, indent=2)
        os.replace(temporary, SETTINGS_PATH)
        return {"status": "saved"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

CONVERSATIONS_PATH = str(DATA_DIR / 'conversations.json')

@app.get("/api/conversations")
async def get_conversations():
    import json
    if os.path.exists(CONVERSATIONS_PATH):
        try:
            with open(CONVERSATIONS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error reading conversations.json: {e}")
    return []

@app.post("/api/conversations")
async def save_conversations(request: Request):
    import json
    try:
        body = await request.json()
        os.makedirs(os.path.dirname(CONVERSATIONS_PATH), exist_ok=True)
        with open(CONVERSATIONS_PATH, "w", encoding="utf-8") as f:
            json.dump(body, f, indent=2)
        return {"status": "saved"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/skills")
async def get_skills(include_drafts: bool = False):
    skills = []
    skills_dir = str(PLUGINS_DIR / 'skills')
    if os.path.exists(skills_dir):
        for item in os.listdir(skills_dir):
            skill_path = os.path.join(skills_dir, item, "SKILL.md")
            if os.path.exists(skill_path):
                with open(skill_path, "r", encoding="utf-8") as f:
                    content = f.read()
                    match = re.match(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)
                    name = item
                    desc = "No description available"
                    when_to_use = ""
                    tags = []
                    how = ""
                    
                    if match:
                        try:
                            frontmatter = yaml.safe_load(match.group(1))
                            if frontmatter and isinstance(frontmatter, dict):
                                name = frontmatter.get("name", item)
                                desc = frontmatter.get("description", "No description available")
                                when_to_use = frontmatter.get("when_to_use", "")
                                tags_raw = frontmatter.get("tags", "")
                                if isinstance(tags_raw, list):
                                    tags = tags_raw
                                elif isinstance(tags_raw, str):
                                    tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
                                how = frontmatter.get("how", "")
                        except Exception as e:
                            print(f"Failed to parse YAML for {item}: {e}")
                    
                    # Extract How section from body if present
                    if not how:
                        how_match = re.search(r'## How\s*\n(.*?)(?=\n##|$)', content, re.DOTALL)
                        if how_match:
                            how = how_match.group(1).strip()
                                
                    skills.append({
                        "name": name,
                        "description": desc.strip(),
                        "when_to_use": when_to_use.strip(),
                        "how": how.strip(),
                        "tags": tags,
                        "status": "published"
                    })

    # Skills created in the UI land in generated_skills/ as pending-review
    # drafts (see POST /api/skills). They stay quarantined out of the
    # default installed list; reviewers opt in with ?include_drafts=true.
    generated_dir = str(DATA_DIR / 'generated_skills')
    if include_drafts and os.path.exists(generated_dir):
        seen_names = {s["name"] for s in skills}
        for item in os.listdir(generated_dir):
            skill_path = os.path.join(generated_dir, item, "SKILL.md")
            if not os.path.exists(skill_path):
                continue
            with open(skill_path, "r", encoding="utf-8") as f:
                content = f.read()
            name = item
            desc = "No description available"
            when_to_use = ""
            tags = []
            how = ""
            match = re.match(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)
            if match:
                try:
                    frontmatter = yaml.safe_load(match.group(1))
                    if frontmatter and isinstance(frontmatter, dict):
                        name = frontmatter.get("name", item)
                        desc = frontmatter.get("description", desc)
                        when_to_use = frontmatter.get("when_to_use", "") or ""
                        tags_raw = frontmatter.get("tags", "")
                        if isinstance(tags_raw, list):
                            tags = tags_raw
                        elif isinstance(tags_raw, str):
                            tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
                        how = frontmatter.get("how", "") or ""
                except Exception as e:
                    print(f"Failed to parse YAML for generated skill {item}: {e}")
            if not how:
                how_match = re.search(r'## How\s*\n(.*?)(?=\n##|$)', content, re.DOTALL)
                if how_match:
                    how = how_match.group(1).strip()
            if name in seen_names:
                continue
            seen_names.add(name)
            skills.append({
                "name": name,
                "description": str(desc).strip(),
                "when_to_use": str(when_to_use).strip(),
                "how": str(how).strip(),
                "tags": tags,
                "status": "draft"
            })
    return {"skills": skills}

class SkillAddRequest(BaseModel):
    name: str
    description: str
    when_to_use: str
    how: str
    tags: List[str]

@app.post("/api/skills")
async def add_skill(req: SkillAddRequest):
    try:
        # Sanitize name for folder name
        folder_name = re.sub(r'[^a-zA-Z0-9_-]', '_', req.name.lower().strip())
        skills_dir = str(DATA_DIR / 'generated_skills')
        if not folder_name:
            raise HTTPException(400, 'Skill name is required.')
        os.makedirs(skills_dir, exist_ok=True)
        
        skill_folder = os.path.join(skills_dir, folder_name)
        os.makedirs(skill_folder, exist_ok=True)
        
        skill_path = os.path.join(skill_folder, "SKILL.md")
        
        # Format tags
        tags_str = ", ".join(req.tags)
        
        content = f"""---
name: {req.name}
description: >
  {req.description}
when_to_use: {req.when_to_use}
tags: {tags_str}
---

# {req.name}

## Description
{req.description}

## When to use
{req.when_to_use}

## How
{req.how}
"""
        with open(skill_path, "x", encoding="utf-8") as f:
            f.write(content)
            
        return {"status": "pending_review", "name": req.name}
    except FileExistsError:
        raise HTTPException(409, 'A draft with this name already exists.') from None
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create skill: {e}")


@app.post("/api/chat/recommend")
async def recommend_chat_model(request: ChatRecommendation):
    from backend.core.chat_routing import recommend
    model, reason = recommend(request.prompt, request.images)
    return {'model': model, 'reason': reason}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    if "FRONTEND_ERROR" in request.message or "FRONTEND_REJECTION" in request.message:
        raise HTTPException(status_code=400, detail='Frontend diagnostic reports are not stored. Inspect the browser console.')
    policy = load_settings().get('settingRoutingPolicy', 'local_only')
    opencode_chat = request.model.startswith('opencode/')
    cloud_chat = policy != 'local_only' and request.model.startswith(('nvidia/', 'opencode/'))
    if opencode_chat:
        if policy == 'local_only':
            raise HTTPException(403, 'Local-only routing blocks OpenCode.')
        if request.deep_research or request.terminal:
            raise HTTPException(400, 'Use OpenCode for chat. Choose NVIDIA for Deep Research or terminal workflows.')

    async def event_generator():
        import asyncio
        import json
        
        queue = asyncio.Queue()
        current_logs = []
        
        async def on_draft_update(log_message: str):
            await queue.put({"type": "draft", "message": log_message})

        async def on_progress_update(stage: str):
            await queue.put({"type": "progress", "stage": stage})

        async def on_approach_update(summary: str):
            await queue.put({"type": "approach", "summary": summary})

        async def on_context_update(context: dict):
            await queue.put({"type": "context", "context": context})

        async def on_model_route(route: dict):
            await queue.put({"type": "route", "route": route})
            
        async def run_orchestrator():
            try:
                response = await orchestrator.process_message(
                    request.message,
                    request.model,
                    mode=request.mode or "agent",
                    web_search=request.web_search or False,
                    terminal=request.terminal or False,
                    deep_research=request.deep_research or False,
                    auto_approve=request.auto_approve or False,
                    prompt_engineer=request.prompt_engineer or False,
                    history=request.history,
                    allow_private_context=request.allow_private_context,
                    images=request.images,
                    on_draft=on_draft_update,
                    on_progress=on_progress_update,
                    include_approach=request.include_approach,
                    on_approach=on_approach_update,
                    on_context=on_context_update,
                    # Fallback/orchestration may run whenever the selected
                    # model is already a cloud NVIDIA model (same-provider
                    # failover does not change the privacy class), or when
                    # routing policy already permits cloud chat.
                    auto_route=(cloud_chat or request.model.startswith('nvidia/')) and request.auto_route,
                    multi_model=(cloud_chat or request.model.startswith('nvidia/')) and request.multi_model,
                    on_route=on_model_route,
                    **({'routing_policy': 'selected_model'} if opencode_chat else {}),
                )
                await queue.put({"type": "done", "response": response})
            except Exception as e:
                await queue.put({"type": "error", "error": str(e)})

        # Start the orchestrator task in the background
        task = asyncio.create_task(run_orchestrator())
        
        while not task.done() or not queue.empty():
            try:
                item = await asyncio.wait_for(queue.get(), timeout=0.1)
                if item["type"] == "draft":
                    current_logs.append(item["message"])
                    data_json = json.dumps({"draft": "\n".join(current_logs), "done": False})
                    yield f"data: {data_json}\n\n"
                elif item["type"] == "progress":
                    yield f"data: {json.dumps({'progress': item['stage'], 'done': False})}\n\n"
                elif item["type"] == "approach":
                    yield f"data: {json.dumps({'approach': item['summary'], 'done': False})}\n\n"
                elif item["type"] == "context":
                    yield f"data: {json.dumps({'context': item['context'], 'done': False})}\n\n"
                elif item["type"] == "route":
                    yield f"data: {json.dumps({'route': item['route'], 'done': False})}\n\n"
                elif item["type"] == "done":
                    response = item["response"]
                    final_payload = {
                        "draft": response.get("draft", "\n".join(current_logs)),
                        "final_response": response.get("final_response", ""),
                        "pending_command": response.get("pending_command", None),
                        "done": True
                    }
                    if response.get('approach'):
                        final_payload['approach'] = response['approach']
                    if response.get('model'):
                        final_payload['model'] = response['model']
                    yield f"data: {json.dumps(final_payload)}\n\n"
                elif item["type"] == "error":
                    err_payload = {"error": item["error"], "done": True}
                    yield f"data: {json.dumps(err_payload)}\n\n"
            except asyncio.TimeoutError:
                continue
            
    import json
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/api/commands/{command_id}/approve")
async def approve_command(command_id: str, auto_approve: bool = False, include_approach: bool = False):
    try:
        # Get pending command details before popping/approving
        pending = CommandManager.get_pending(command_id)
        if not pending:
            raise HTTPException(status_code=404, detail="Command not found or already handled")
            
        result = await CommandManager.approve(command_id)
        if result['execution_result'].get('security_rejected') or result['command'].get('execution_uncertain'):
            return {**result, 'updated_response': None}
        
        updated_response = None
        if "conversation_context" in pending:
            context = pending["conversation_context"]
            draft_logs = pending["draft_logs"]
            model_id = pending["model_id"]
            raw_response = pending["raw_response"]
            command = pending["command"]
            
            exec_res = result["execution_result"]
            stdout = exec_res.get("stdout", "")
            stderr = exec_res.get("stderr", "")
            exit_code = exec_res.get("exit_code", 0)
            
            # Call orchestrator to continue the reasoning loop with tool output
            updated_response = await orchestrator.continue_after_command(
                command, stdout, stderr, exit_code, context, draft_logs, model_id, raw_response,
                auto_approve=auto_approve, include_approach=include_approach,
            )
            
        return {
            "command": result["command"],
            "execution_result": result["execution_result"],
            "updated_response": updated_response
        }
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/commands/{command_id}/reject")
async def reject_command(command_id: str):
    try:
        return {"command": CommandManager.reject(command_id)}
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

# =====================================================================
# COMPARE ENDPOINTS
# =====================================================================
from backend.core.compare import ModelCompareManager

class CompareRequest(BaseModel):
    prompt: str
    model_a: str = "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"
    model_b: str = "openai/gpt-4o-mini"

class CompareVoteRequest(BaseModel):
    comp_id: str
    prompt: str
    model_a: str
    model_b: str
    winner: str

@app.post("/api/compare")
async def start_compare(req: CompareRequest):
    return await ModelCompareManager.compare(req.prompt, req.model_a, req.model_b)

@app.post("/api/compare/vote")
async def record_compare_vote(req: CompareVoteRequest):
    return ModelCompareManager.record_vote(req.comp_id, req.prompt, req.model_a, req.model_b, req.winner)

@app.get("/api/compare/history")
async def get_compare_history():
    return {"history": ModelCompareManager.get_history()}

# =====================================================================
# DEEP RESEARCH ENDPOINTS
# =====================================================================
from backend.core.research import DeepResearchManager

class ResearchRequest(BaseModel):
    query: str = Field(min_length=1,max_length=2000)
    model: str = Field(default="nvidia/nvidia/nemotron-3.5-lightning-30b-a3b",min_length=1,max_length=200)
    depth: Optional[Literal["quick", "standard", "deep"]] = "standard"

@app.post("/api/research/start")
async def start_research(req: ResearchRequest):
    try:
        task_id = await DeepResearchManager.start_research(req.query, req.model, depth=req.depth or "standard")
    except PermissionError:
        raise HTTPException(403,'Web research is disabled by privacy policy.') from None
    except ValueError:
        raise HTTPException(400,'Invalid research request.') from None
    return {"task_id": task_id, "status": "running"}

@app.get("/api/research/status/{task_id}")
async def get_research_status(task_id: str):
    status = DeepResearchManager.get_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="Research task not found")
    return status

@app.get("/api/research/reports")
async def list_research_reports():
    return {"reports": DeepResearchManager.list_reports()}

# =====================================================================
# DOCUMENTS ENDPOINTS
# =====================================================================
from backend.core.documents import DocumentsManager

class DocumentSaveRequest(BaseModel):
    name: str
    content: str

class DocumentAiEditRequest(BaseModel):
    content: str
    instruction: str
    model: str = "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"

@app.get("/api/documents")
async def list_documents():
    return {"documents": DocumentsManager.list_documents()}

@app.get("/api/documents/{name}")
async def get_document(name: str):
    try:
        content = DocumentsManager.get_document(name)
        return {"name": name, "content": content}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/documents")
async def save_document(req: DocumentSaveRequest):
    return DocumentsManager.save_document(req.name, req.content)

@app.delete("/api/documents/{name}")
async def delete_document(name: str):
    try:
        return DocumentsManager.delete_document(name)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/documents/ai-edit")
async def ai_edit_document(req: DocumentAiEditRequest):
    revised = await DocumentsManager.ai_edit(req.content, req.instruction, req.model)
    return {"revised_content": revised}

# =====================================================================
# NOTES & TASKS ENDPOINTS
# =====================================================================
from backend.core.notes_tasks import NotesTasksManager

class NoteSaveRequest(BaseModel):
    id: str = None
    title: str
    content: str
    color: str = "#fef08a"

class TaskSaveRequest(BaseModel):
    id: str = None
    text: str
    completed: bool = False
    priority: str = "medium"

@app.get("/api/notes")
async def get_notes():
    return {"notes": NotesTasksManager.get_notes()}

@app.post("/api/notes")
async def save_note(req: NoteSaveRequest):
    return NotesTasksManager.save_note(req.id, req.title, req.content, req.color)

@app.delete("/api/notes/{note_id}")
async def delete_note(note_id: str):
    return NotesTasksManager.delete_note(note_id)

@app.get("/api/tasks")
async def get_tasks():
    return {"tasks": NotesTasksManager.get_tasks()}

@app.post("/api/tasks")
async def save_task(req: TaskSaveRequest):
    return NotesTasksManager.save_task(req.id, req.text, req.completed, req.priority)

@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str):
    return NotesTasksManager.delete_task(task_id)

# =====================================================================
# MEMORY MANAGER ENDPOINTS
# =====================================================================
from backend.memory.local_store import memory_store

class MemorySaveRequest(BaseModel):
    text: str = Field(..., min_length=1)
    source: str = "manual"
    tags: Optional[List[str]] = None

class MemoryUpdateRequest(BaseModel):
    memory_id: Optional[str] = None
    text: str = Field(..., min_length=1)
    source: str = "manual"
    tags: Optional[List[str]] = None

class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    n_results: int = Field(default=5, ge=1, le=25)

@app.get("/api/memories")
async def get_memories(source: str = None, tag: str = None):
    """Get all memories with optional filtering by source or tag."""
    try:
        data = memory_store.collection.get()
        memories = []
        ids = data.get("ids", [])
        documents = data.get("documents", [])
        metadatas = data.get("metadatas", [])
        
        for i in range(len(ids)):
            meta = metadatas[i] if i < len(metadatas) and metadatas[i] else {}
            memory_tags = meta.get("tags", "")
            memory_tags = memory_tags.split(",") if memory_tags else []
            
            if source and meta.get("source") != source:
                continue
            if tag and tag not in memory_tags:
                continue
                
            memories.append({
                "id": ids[i],
                "text": documents[i] if i < len(documents) else "",
                "source": meta.get("source", "manual"),
                "tags": memory_tags,
                "created_at": meta.get("created_at", "")
            })
        return {"memories": memories, "count": len(memories)}
    except Exception as e:
        return {"error": f"Failed to load memories: {e}"}

@app.get("/api/memories/stats")
async def get_memory_stats():
    """Get memory statistics and analytics."""
    try:
        data = memory_store.collection.get()
        ids = data.get("ids", [])
        documents = data.get("documents", [])
        metadatas = data.get("metadatas", [])
        
        total_count = len(ids)
        source_counts = {}
        total_size = 0
        
        for i in range(len(ids)):
            meta = metadatas[i] if i < len(metadatas) and metadatas[i] else {}
            source = meta.get("source", "manual")
            source_counts[source] = source_counts.get(source, 0) + 1
            total_size += len(documents[i]) if i < len(documents) else 0
        
        return {
            "total_count": total_count,
            "total_size_bytes": total_size,
            "total_size_kb": round(total_size / 1024, 2),
            "source_breakdown": source_counts,
            "db_path": memory_store.db_path
        }
    except Exception as e:
        return {"error": f"Failed to get stats: {e}"}

@app.post("/api/memories")
async def save_memory(req: MemorySaveRequest):
    """Add a new memory with optional source and tags."""
    try:
        lesson_id = memory_store.add_lesson(req.text.strip(), source=req.source, tags=req.tags or [])
        return {"status": "saved", "id": lesson_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save memory: {e}")

@app.put("/api/memories/{memory_id}")
async def update_memory(memory_id: str, req: MemoryUpdateRequest):
    """Update an existing memory."""
    try:
        meta = {
            "source": req.source,
            "tags": ",".join(req.tags) if req.tags else "",
            "updated_at": datetime.datetime.now().isoformat()
        }
        memory_store.collection.update(
            ids=[memory_id],
            documents=[req.text],
            metadatas=[meta]
        )
        return {"status": "updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update memory: {e}")

@app.delete("/api/memories/{memory_id}")
async def delete_memory(memory_id: str):
    """Delete a memory by ID."""
    try:
        memory_store.collection.delete(ids=[memory_id])
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete memory: {e}")

@app.post("/api/memories/search")
async def search_memories(req: MemorySearchRequest):
    """Search memories using vector similarity."""
    try:
        count = memory_store.collection.count()
        if count == 0:
            return {"memories": []}
        results = memory_store.collection.query(
            query_texts=[req.query],
            n_results=min(req.n_results, count)
        )
        
        memories = []
        if results and results['ids']:
            for i in range(len(results['ids'][0])):
                memories.append({
                    "id": results['ids'][0][i],
                    "text": results['documents'][0][i],
                    "distance": results['distances'][0][i] if 'distances' in results else None
                })
        return {"memories": memories}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {e}")

@app.get("/api/memories/export")
async def export_memories():
    """Export all memories as JSON."""
    try:
        data = memory_store.collection.get()
        memories = []
        ids = data.get("ids", [])
        documents = data.get("documents", [])
        metadatas = data.get("metadatas", [])
        
        for i in range(len(ids)):
            meta = metadatas[i] if i < len(metadatas) and metadatas[i] else {}
            memories.append({
                "id": ids[i],
                "text": documents[i] if i < len(documents) else "",
                "source": meta.get("source", "manual"),
                "tags": meta.get("tags", "").split(",") if meta.get("tags") else []
            })
        return {"memories": memories, "exported_at": datetime.datetime.now().isoformat()}
    except Exception as e:
        return {"error": f"Export failed: {e}"}

class MemoryImportRequest(BaseModel):
    memories: List[dict]

@app.post("/api/memories/import")
async def import_memories(req: MemoryImportRequest):
    """Import memories from JSON."""
    try:
        count = 0
        for mem in req.memories:
            text = str(mem.get("text", "")).strip()
            if not text:
                continue
            memory_store.add_lesson(text, source=mem.get("source", "imported"), tags=mem.get("tags", []))
            count += 1
        return {"status": "imported", "count": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Import failed: {e}")


# ==========================================
# 1. NVIDIA Generative Visual & Video Studio APIs
# ==========================================
class ImageGenRequest(BaseModel):
    prompt: str
    negative_prompt: Optional[str] = ""
    model: Optional[str] = "black-forest-labs/flux.1-dev"
    aspect_ratio: Optional[str] = "16:9"
    steps: Optional[int] = 28
    cfg_scale: Optional[float] = 3.5
    seed: Optional[int] = None

@app.post("/api/media/generate-image")
async def api_generate_image(req: ImageGenRequest):
    try:
        result = await MediaEngine.generate_image(
            prompt=req.prompt,
            negative_prompt=req.negative_prompt,
            model=req.model,
            aspect_ratio=req.aspect_ratio,
            steps=req.steps,
            cfg_scale=req.cfg_scale,
            seed=req.seed
        )
        return result
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e)) from None
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class VideoGenRequest(BaseModel):
    prompt: str
    model: Optional[str] = "nvidia/cosmos-1.0-diffusion-7b"
    num_frames: Optional[int] = 121
    fps: Optional[int] = 24
    guidance_scale: Optional[float] = 7.0
    seed: Optional[int] = None

@app.post("/api/media/generate-video")
async def api_generate_video(req: VideoGenRequest):
    try:
        result = await MediaEngine.generate_video(
            prompt=req.prompt,
            model=req.model,
            num_frames=req.num_frames,
            fps=req.fps,
            guidance_scale=req.guidance_scale,
            seed=req.seed
        )
        return result
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e)) from None
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/media/gallery")
async def api_get_media_gallery():
    return {"gallery": MediaEngine.get_gallery()}

# ==========================================
# 2. Multi-Agent & Subagent Swarm APIs
# ==========================================
class SubagentSpawnRequest(BaseModel):
    """Durable compatibility spawn body; extra authority, model and routing
    fields are rejected so model/routing always stay inherited from the
    eligible parent run."""
    model_config = ConfigDict(extra='forbid')
    parent_id: str = Field(min_length=1, max_length=128)
    key: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=200)
    prompt: str = Field(min_length=1, max_length=20000)
    max_model_calls: int = Field(default=2, ge=1, le=100)
    max_seconds: int = Field(default=60, ge=1, le=3600)
    owned_paths: Optional[List[str]] = Field(default=None, max_length=20)
    required_fields: Optional[List[str]] = Field(default=None, max_length=20)

@app.post("/api/subagents/spawn")
async def api_spawn_subagent(req: SubagentSpawnRequest):
    """Compatibility entry point: creates a report-only durable child through
    the shared RunStore/RunEngine. HTTP 201 for a new child, 200 for an
    identical retry; duplicates never restart execution."""
    try:
        result = await SubagentManager.spawn_durable(
            parent_id=req.parent_id, key=req.key, role=req.role,
            prompt=req.prompt, max_model_calls=req.max_model_calls,
            max_seconds=req.max_seconds, owned_paths=req.owned_paths,
            required_fields=req.required_fields)
    except KeyError:
        raise HTTPException(status_code=404, detail='Parent run not found.') from None
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    return JSONResponse(result, status_code=201 if result['created'] else 200)

@app.get("/api/subagents/list")
async def api_list_subagents():
    return {"subagents": SubagentManager.list_all()}

class SubagentMsgRequest(BaseModel):
    message: str

@app.post("/api/subagents/{agent_id}/message")
async def api_message_subagent(agent_id: str, req: SubagentMsgRequest):
    if SubagentManager.get(agent_id) is None:
        record = SubagentManager.get_record(agent_id)
        if record is not None:
            # Durable children and saved history cannot take follow-up
            # messages; never fall back to a separate legacy model loop.
            raise HTTPException(status_code=409, detail=(
                'Follow-up messages are not supported for this worker record; '
                'use the durable run controls instead.'))
        raise HTTPException(status_code=404, detail='Subagent not found.')
    try:
        result = await SubagentManager.send_message(agent_id, req.message)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    return result

@app.delete("/api/subagents/{agent_id}")
async def api_kill_subagent(agent_id: str):
    try:
        return await SubagentManager.cancel(agent_id)
    except KeyError:
        raise HTTPException(status_code=404, detail='Subagent not found.') from None

# ==========================================
# 3. 24/7 Async Background Cron Schedules
# ==========================================
class ScheduleAddRequest(BaseModel):
    name: str
    prompt: str
    interval_seconds: int = Field(default=3600, ge=10, le=604800)
    target: Optional[str] = "web"
    model_id: str = 'ollama/llama3.2'
    max_model_calls: int = Field(default=12, ge=1, le=100)
    max_tool_calls: int = Field(default=10, ge=1, le=100)
    max_seconds: int = Field(default=300, ge=1, le=3600)

@app.get("/api/schedules")
async def api_list_schedules():
    return {"schedules": cron_scheduler.list_jobs(), 'scheduler_error': cron_scheduler.error}

@app.post("/api/schedules")
async def api_add_schedule(req: ScheduleAddRequest):
    if req.target != 'web':
        raise HTTPException(400, 'Only local web delivery is implemented.')
    try:
        job = cron_scheduler.add_job(**req.model_dump())
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    return {"status": "created", "job": job}

@app.delete("/api/schedules/{job_id}")
async def api_delete_schedule(job_id: str):
    deleted = cron_scheduler.delete_job(job_id)
    return {"status": "archived" if deleted else "not_found"}


class ScheduleEnabledRequest(BaseModel):
    enabled: bool


@app.post('/api/schedules/{job_id}/enabled')
async def api_enable_schedule(job_id: str, req: ScheduleEnabledRequest):
    try:
        cron_scheduler.set_enabled(job_id, req.enabled)
        return {'schedules': cron_scheduler.list_jobs()}
    except ValueError as error:
        raise HTTPException(409, str(error)) from None


@app.post('/api/schedules/{job_id}/occurrences/{occurrence_id}/{operation}')
async def api_control_occurrence(job_id: str, occurrence_id: str, operation: Literal['pause','resume','cancel']):
    try:
        return await cron_scheduler.control(job_id,occurrence_id,operation)
    except ValueError as error:
        raise HTTPException(409, str(error)) from None

# ==========================================
# 4. Native Git Version Control APIs
# ==========================================
@app.get("/api/git/status")
async def api_git_status():
    import subprocess
    try:
        res = subprocess.run(["git", "status", "--short"], capture_output=True, text=True, timeout=5)
        branch = subprocess.run(['git', 'branch', '--show-current'], capture_output=True, text=True, timeout=5)
        return {"status": res.stdout, "branch": branch.stdout.strip()}
    except Exception as e:
        return {"status": "Git not initialized or error", "error": str(e)}

@app.get("/api/git/diff")
async def api_git_diff():
    import subprocess
    try:
        res = subprocess.run(["git", "diff"], capture_output=True, text=True, timeout=5)
        return {"diff": res.stdout}
    except Exception as e:
        return {"diff": "", "error": str(e)}

# Mount Media static folder
if os.path.exists(MEDIA_DIR):
    app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")

# Serve the frontend
frontend_dir = str(FRONTEND_DIR)
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

if __name__ == "__main__":
    if sys.argv[1:] == ['--desktop']:
        from backend.api.windows_desktop import serve_desktop

        if sys.stdout is None or sys.stderr is None:
            desktop_log = (DATA_DIR / 'desktop.log').open('a', encoding='utf-8', buffering=1)
            sys.stdout = sys.stderr = desktop_log
        serve_desktop(uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8002,
                                                   use_colors=False)),
                      run_engine.registry)
    else:
        uvicorn.run(app, host="127.0.0.1", port=8002)

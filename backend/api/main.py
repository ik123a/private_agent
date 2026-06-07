import datetime
import os
import re
import uuid
from typing import List, Optional

import uvicorn
import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.core.command_manager import CommandManager
from backend.core.plugin_manager import PluginManager
from backend.core.orchestrator import AgentOrchestrator
from backend.core.router import router
from backend.gateway.slack_connector import slack_router
from backend.gateway.discord_connector import discord_router

app = FastAPI(title="Private Downloadable Agent API")

# CORS Configuration
# For production, set PRIVATE_AGENT_ALLOWED_ORIGINS env var (comma-separated URLs)
# Example: PRIVATE_AGENT_ALLOWED_ORIGINS=http://localhost:8080,http://127.0.0.1:8080
_allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)

# OpenClaw Integrations
app.include_router(slack_router)
app.include_router(discord_router)

@app.middleware("http")
async def add_no_cache_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

class ChatRequest(BaseModel):
    message: str
    model: str = "nvidia/llama-3.1-8b"
    mode: Optional[str] = "agent"
    web_search: Optional[bool] = False
    terminal: Optional[bool] = False
    deep_research: Optional[bool] = False
    auto_approve: Optional[bool] = False
    history: Optional[List[dict]] = None

plugin_manager = PluginManager()
orchestrator = AgentOrchestrator()

@app.on_event("startup")
async def startup_event():
    # Automatically download/update skills and dependencies on startup
    await plugin_manager.initialize_plugins()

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
    models = await router.get_available_models()
    return {"models": models}

@app.get("/api/skills")
async def get_skills():
    skills = []
    skills_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "plugins", "skills")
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
                        "tags": tags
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
        skills_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "plugins", "skills")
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
        with open(skill_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        return {"status": "created", "name": req.name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create skill: {e}")


@app.post("/api/chat")
async def chat(request: ChatRequest):
    print(f"CHAT MESSAGE RECEIVED (STREAMING): {request.message} (mode: {request.mode}, search: {request.web_search}, terminal: {request.terminal}, deep_research: {request.deep_research})")
    if "FRONTEND_ERROR" in request.message or "FRONTEND_REJECTION" in request.message:
        return {"response": {"final_response": "Logged frontend error successfully."}}
        
    async def event_generator():
        import asyncio
        import json
        
        queue = asyncio.Queue()
        current_logs = []
        
        async def on_draft_update(log_message: str):
            await queue.put({"type": "draft", "message": log_message})
            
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
                    history=request.history,
                    on_draft=on_draft_update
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
                elif item["type"] == "done":
                    response = item["response"]
                    final_payload = {
                        "draft": response.get("draft", "\n".join(current_logs)),
                        "final_response": response.get("final_response", ""),
                        "pending_command": response.get("pending_command", None),
                        "done": True
                    }
                    yield f"data: {json.dumps(final_payload)}\n\n"
                elif item["type"] == "error":
                    err_payload = {"error": item["error"], "done": True}
                    yield f"data: {json.dumps(err_payload)}\n\n"
            except asyncio.TimeoutError:
                continue
            
    import json
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/api/commands/{command_id}/approve")
async def approve_command(command_id: str, auto_approve: bool = False):
    try:
        # Get pending command details before popping/approving
        pending = CommandManager.get_pending(command_id)
        if not pending:
            raise HTTPException(status_code=404, detail="Command not found or already handled")
            
        result = await CommandManager.approve(command_id)
        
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
                command, stdout, stderr, exit_code, context, draft_logs, model_id, raw_response, auto_approve=auto_approve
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
    model_a: str = "nvidia/llama-3.1-8b"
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
    query: str
    model: str = "nvidia/llama-3.1-8b"

@app.post("/api/research/start")
async def start_research(req: ResearchRequest):
    task_id = await DeepResearchManager.start_research(req.query, req.model)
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
    model: str = "nvidia/llama-3.1-8b"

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

# Serve the frontend
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8002)

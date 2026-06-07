import os
from fastapi import HTTPException
from backend.core.router import router

DOCS_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "documents"))
os.makedirs(DOCS_DIR, exist_ok=True)
ALLOWED_EXTENSIONS = {".md", ".txt"}

class DocumentsManager:
    @staticmethod
    def _safe_path(name: str) -> str:
        # Prevent directory traversal attacks
        safe_name = os.path.basename(name)
        _, ext = os.path.splitext(safe_name)
        if ext.lower() not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Documents must end with .md or .txt.")
        return os.path.join(DOCS_DIR, safe_name)

    @staticmethod
    def list_documents():
        docs = []
        if not os.path.exists(DOCS_DIR):
            return []
        for filename in os.listdir(DOCS_DIR):
            if os.path.splitext(filename)[1].lower() not in ALLOWED_EXTENSIONS:
                continue
            path = os.path.join(DOCS_DIR, filename)
            if os.path.isfile(path):
                stat = os.stat(path)
                docs.append({
                    "name": filename,
                    "size": stat.st_size,
                    "updated_at": stat.st_mtime
                })
        # Sort by last updated
        docs.sort(key=lambda x: x["updated_at"], reverse=True)
        return docs

    @staticmethod
    def get_document(name: str) -> str:
        path = DocumentsManager._safe_path(name)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Document {name} not found.")
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def save_document(name: str, content: str):
        path = DocumentsManager._safe_path(name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return {"name": name, "status": "saved"}

    @staticmethod
    def delete_document(name: str):
        path = DocumentsManager._safe_path(name)
        if os.path.exists(path):
            os.remove(path)
            return {"name": name, "status": "deleted"}
        raise FileNotFoundError(f"Document {name} not found.")

    @staticmethod
    async def ai_edit(content: str, instruction: str, model_id: str = "nvidia/llama-3.1-8b") -> str:
        """Sends the document content and edit instruction to the LLM to get a revised version."""
        prompt = f"""You are a professional editor and writer. 
Modify the following document according to the instruction. 
Maintain the original format (e.g. markdown structure) if present.

Instruction: {instruction}

Original Document Content:
---
{content}
---

Output ONLY the modified document text. Do not include introductory notes, conversational filler, or triple backticks unless they are part of the document itself."""

        revised_content = await router.call_model(prompt, model_id=model_id)
        return revised_content.strip()

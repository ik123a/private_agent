import os
import json
import uuid
from datetime import datetime
from fastapi import HTTPException

NOTES_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "notes.json")
TASKS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "tasks.json")
ALLOWED_PRIORITIES = {"low", "medium", "high"}
ALLOWED_COLORS = {"#fef08a", "#fbcfe8", "#bfdbfe", "#bbf7d0"}

class NotesTasksManager:
    @staticmethod
    def get_notes():
        if not os.path.exists(NOTES_FILE):
            return []
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    @staticmethod
    def save_note(note_id: str, title: str, content: str, color: str = "#fef08a"):
        if color not in ALLOWED_COLORS:
            raise HTTPException(status_code=400, detail="Unsupported note color.")
        if not title.strip() and not content.strip():
            raise HTTPException(status_code=400, detail="Note title or content is required.")
        notes = NotesTasksManager.get_notes()
        
        # Check if updating
        updated = False
        for note in notes:
            if note["id"] == note_id:
                note["title"] = title
                note["content"] = content
                note["color"] = color
                note["updated_at"] = datetime.now().isoformat()
                updated = True
                break
                
        if not updated:
            new_note = {
                "id": note_id or str(uuid.uuid4()),
                "title": title,
                "content": content,
                "color": color,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
            notes.append(new_note)
            
        os.makedirs(os.path.dirname(NOTES_FILE), exist_ok=True)
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            json.dump(notes, f, indent=4)
        return {"status": "saved"}

    @staticmethod
    def delete_note(note_id: str):
        notes = NotesTasksManager.get_notes()
        notes = [note for note in notes if note["id"] != note_id]
        
        os.makedirs(os.path.dirname(NOTES_FILE), exist_ok=True)
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            json.dump(notes, f, indent=4)
        return {"status": "deleted"}

    @staticmethod
    def get_tasks():
        if not os.path.exists(TASKS_FILE):
            return []
        try:
            with open(TASKS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    @staticmethod
    def save_task(task_id: str, text: str, completed: bool = False, priority: str = "medium"):
        if priority not in ALLOWED_PRIORITIES:
            raise HTTPException(status_code=400, detail="Task priority must be low, medium, or high.")
        if not text.strip():
            raise HTTPException(status_code=400, detail="Task text is required.")
        tasks = NotesTasksManager.get_tasks()
        
        updated = False
        for task in tasks:
            if task["id"] == task_id:
                task["text"] = text
                task["completed"] = completed
                task["priority"] = priority
                task["updated_at"] = datetime.now().isoformat()
                updated = True
                break
                
        if not updated:
            new_task = {
                "id": task_id or str(uuid.uuid4()),
                "text": text,
                "completed": completed,
                "priority": priority,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
            tasks.append(new_task)
            
        os.makedirs(os.path.dirname(TASKS_FILE), exist_ok=True)
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=4)
        return {"status": "saved"}

    @staticmethod
    def delete_task(task_id: str):
        tasks = NotesTasksManager.get_tasks()
        tasks = [task for task in tasks if task["id"] != task_id]
        
        os.makedirs(os.path.dirname(TASKS_FILE), exist_ok=True)
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=4)
        return {"status": "deleted"}

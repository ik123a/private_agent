import chromadb
import os
import uuid
from datetime import datetime
from backend.core.paths import DATA_DIR

class LocalMemoryStore:
    """
    Manages local, embedded vector database using ChromaDB to store 
    lessons for the self-improvement loop.
    """
    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.getenv('PRIVATE_AGENT_MEMORY_DIR') or str(DATA_DIR.parent / 'chroma_db')
        self.db_path = os.path.abspath(db_path)
        os.makedirs(self.db_path, exist_ok=True)
        # Initialize an embedded ChromaDB client
        self.client = chromadb.PersistentClient(path=self.db_path)
        
        # Get or create a collection for 'lessons'
        self.collection = self.client.get_or_create_collection(name="agent_lessons")
        self.lesson_count = self.collection.count()

    def add_lesson(self, lesson_text: str, source: str = "user_correction", tags=None) -> str:
        lesson_id = f"lesson_{uuid.uuid4().hex}"
        self.collection.add(
            documents=[lesson_text],
            metadatas=[{
                "source": source,
                "tags": ",".join(tags or []),
                "created_at": datetime.now().isoformat(),
            }],
            ids=[lesson_id]
        )
        self.lesson_count += 1
        return lesson_id

    def retrieve_relevant_lessons(self, query: str, n_results: int = 2):
        count = self.collection.count()
        if count == 0:
            return []

        results = self.collection.query(
            query_texts=[query],
            n_results=min(n_results, count)
        )

        if results and results.get("documents"):
            return results["documents"][0]
        return []


memory_store = LocalMemoryStore()

import json
import os
import re
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path
from backend.core.paths import DATA_DIR


class _SQLiteLessonCollection:
    """Lightweight SQLite fallback matching the Chroma collection methods used by the app."""

    def __init__(self, db_dir: str):
        self.db_path = Path(db_dir) / "fallback_lessons.sqlite3"
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS lessons (
                    id TEXT PRIMARY KEY,
                    document TEXT NOT NULL,
                    metadata TEXT NOT NULL
                )
                """
            )
        self._seed_from_chroma_sqlite(Path(db_dir) / "chroma.sqlite3")

    def _seed_from_chroma_sqlite(self, chroma_sqlite: Path) -> None:
        if not chroma_sqlite.is_file() or self.count() > 0:
            return
        try:
            with closing(sqlite3.connect(chroma_sqlite)) as src:
                rows = src.execute(
                    """
                    SELECT e.embedding_id, m.key, m.string_value
                    FROM embeddings e
                    JOIN embedding_metadata m ON e.id = m.id
                    """
                ).fetchall()
        except sqlite3.Error:
            return
        grouped: dict[str, dict] = {}
        for emb_id, key, val in rows:
            entry = grouped.setdefault(str(emb_id), {"document": "", "metadata": {}})
            if key == "chroma:document":
                entry["document"] = val or ""
            elif val is not None:
                entry["metadata"][key] = val
        docs = [(eid, item["document"], item["metadata"]) for eid, item in grouped.items() if item["document"]]
        if not docs:
            return
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            for eid, doc, meta in docs:
                conn.execute(
                    "INSERT OR IGNORE INTO lessons (id, document, metadata) VALUES (?, ?, ?)",
                    (eid, doc, json.dumps(meta)),
                )

    def count(self) -> int:
        with closing(sqlite3.connect(self.db_path)) as conn:
            return int(conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0])

    def add(self, documents, metadatas, ids) -> None:
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            for doc_id, doc, meta in zip(ids, documents, metadatas):
                conn.execute(
                    "INSERT OR REPLACE INTO lessons (id, document, metadata) VALUES (?, ?, ?)",
                    (str(doc_id), str(doc), json.dumps(meta or {})),
                )

    def get(self) -> dict:
        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute("SELECT id, document, metadata FROM lessons ORDER BY rowid").fetchall()
        return {
            "ids": [r[0] for r in rows],
            "documents": [r[1] for r in rows],
            "metadatas": [json.loads(r[2]) if r[2] else {} for r in rows],
        }

    def update(self, ids, documents, metadatas) -> None:
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            for doc_id, doc, meta in zip(ids, documents, metadatas):
                existing = conn.execute("SELECT metadata FROM lessons WHERE id=?", (str(doc_id),)).fetchone()
                merged = json.loads(existing[0]) if existing and existing[0] else {}
                if meta:
                    merged.update(meta)
                conn.execute(
                    "UPDATE lessons SET document=?, metadata=? WHERE id=?",
                    (str(doc), json.dumps(merged), str(doc_id)),
                )

    def delete(self, ids) -> None:
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.executemany("DELETE FROM lessons WHERE id=?", [(str(i),) for i in ids])

    def query(self, query_texts, n_results: int = 2) -> dict:
        data = self.get()
        query = (query_texts[0] if query_texts else "").lower()
        q_tokens = set(re.findall(r"\w+", query))
        scored = []
        for idx, (doc_id, doc) in enumerate(zip(data["ids"], data["documents"])):
            d_lower = doc.lower()
            d_tokens = set(re.findall(r"\w+", d_lower))
            overlap = len(q_tokens & d_tokens)
            substring_bonus = 1 if query and query in d_lower else 0
            score = overlap + substring_bonus
            distance = round(1.0 / (1.0 + score), 4)
            scored.append((distance, -idx, doc_id, doc))
        scored.sort(key=lambda item: (item[0], item[1]))
        top = scored[: max(0, n_results)]
        return {
            "ids": [[item[2] for item in top]],
            "documents": [[item[3] for item in top]],
            "distances": [[item[0] for item in top]],
        }


class LocalMemoryStore:
    """
    Manages local, embedded vector database using ChromaDB (with a SQLite
    fallback when native Chroma/gRPC DLLs are blocked by OS policy).
    """
    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.getenv('PRIVATE_AGENT_MEMORY_DIR') or str(DATA_DIR.parent / 'chroma_db')
        self.db_path = os.path.abspath(db_path)
        os.makedirs(self.db_path, exist_ok=True)
        self.client = None
        try:
            import chromadb  # Lazy import so blocked native gRPC DLLs do not break startup.
            self.client = chromadb.PersistentClient(path=self.db_path)
            self.collection = self.client.get_or_create_collection(name="agent_lessons")
        except (ImportError, OSError):
            self.collection = _SQLiteLessonCollection(self.db_path)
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

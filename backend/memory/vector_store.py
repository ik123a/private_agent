from backend.memory.local_store import memory_store


class VectorStore:
    """Compatibility wrapper around the Chroma-backed local memory store."""

    def add_memory(self, text: str):
        return memory_store.add_lesson(text, source="manual")

    def query(self, query_text: str, n_results: int = 2) -> list:
        return memory_store.retrieve_relevant_lessons(query_text, n_results=n_results)

from typing import Dict, Any

class BaseAgent:
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    async def run(self, goal: str, context: Dict[str, Any]) -> str:
        raise NotImplementedError("Subclasses must implement run()")

class ResearchAgent(BaseAgent):
    def __init__(self):
        super().__init__("ResearchAgent", "Uses tools to find information.")

    async def run(self, goal: str, context: Dict[str, Any]) -> str:
        return f"[ResearchAgent] Researched: {goal}"

class MemoryAgent(BaseAgent):
    def __init__(self):
        super().__init__("MemoryAgent", "Retrieves context from ChromaDB-backed LocalMemoryStore.")
        
    async def run(self, goal: str, context: Dict[str, Any]) -> str:
        from backend.memory.vector_store import memory_store
        memories = memory_store.retrieve_relevant_lessons(goal, n_results=4)
        if not memories:
            return "[MemoryAgent] No relevant memories found."
        formatted = "\n".join(f"- {memory}" for memory in memories)
        return f"[MemoryAgent] Retrieved {len(memories)} relevant memories:\n{formatted}"

class CodingAgent(BaseAgent):
    """Agent capable of accessing the local computer system."""
    def __init__(self):
        super().__init__("CodingAgent", "Reads/writes local files and runs terminal commands.")

    async def run(self, goal: str, context: Dict[str, Any]) -> str:
        from backend.core.command_manager import CommandManager
        result = await CommandManager.execute(goal)
        output = result.get("stdout") or result.get("stderr") or ""
        return f"Exit code: {result.get('exit_code')}\nTerminal Output:\n{output}"

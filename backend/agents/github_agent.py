from typing import Dict, Any
from backend.agents.base import BaseAgent

class GitHubAgent(BaseAgent):
    """Explicit unavailable adapter until permissioned GitHub operations exist."""
    def __init__(self):
        super().__init__("GitHubAgent", "GitHub integration unavailable.")

    async def run(self, goal: str, context: Dict[str, Any]) -> str:
        return '[GitHubAgent] Unavailable: remote clone/PR integration is not implemented. No GitHub action was performed.'

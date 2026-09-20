import os
import json
import uuid
import time
import asyncio
from typing import Dict, Any, List, Optional
from backend.core.router import router

SUBAGENTS_STORE = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "subagents.json"))

class SubagentInstance:
    def __init__(self, role: str, prompt: str, model_id: str = "nvidia/deepseek-ai/deepseek-r1", parent_id: Optional[str] = None):
        self.id = str(uuid.uuid4())[:8]
        self.role = role
        self.prompt = prompt
        self.model_id = model_id
        self.parent_id = parent_id
        self.status = "running" # running, completed, failed, paused
        self.created_at = time.strftime("%Y-%m-%d %H:%M:%S")
        self.logs: List[str] = [f"Subagent '{role}' spawned with task."]
        self.messages: List[Dict[str, str]] = [{"role": "system", "content": f"You are a specialized subagent acting as '{role}'. Focus exclusively on executing your delegated task: {prompt}"}]
        self.result: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role,
            "prompt": self.prompt,
            "model_id": self.model_id,
            "status": self.status,
            "created_at": self.created_at,
            "logs": self.logs,
            "result": self.result
        }

    async def execute(self):
        try:
            self.logs.append(f"Sending task prompt to {self.model_id}...")
            response = await router.call_model(
                prompt=self.prompt,
                model_id=self.model_id,
                system_instruction=f"You are an autonomous subagent specialized in '{self.role}'. Complete the following task thoroughly and provide a structured, complete report."
            )
            self.result = response
            self.status = "completed"
            self.logs.append("Subagent completed task successfully.")
        except Exception as e:
            self.status = "failed"
            self.result = f"Subagent execution failed: {e}"
            self.logs.append(f"Error: {e}")

class SubagentManager:
    """
    Manages isolated subagent lifecycle, parallel task dispatching, and supervisor aggregation.
    """
    _agents: Dict[str, SubagentInstance] = {}

    @classmethod
    def spawn(cls, role: str, prompt: str, model_id: str = "nvidia/deepseek-ai/deepseek-r1", parent_id: Optional[str] = None) -> SubagentInstance:
        agent = SubagentInstance(role=role, prompt=prompt, model_id=model_id, parent_id=parent_id)
        cls._agents[agent.id] = agent
        # Launch asynchronous execution task
        asyncio.create_task(agent.execute())
        cls._persist()
        return agent

    @classmethod
    def get(cls, agent_id: str) -> Optional[SubagentInstance]:
        return cls._agents.get(agent_id)

    @classmethod
    def list_all(cls) -> List[Dict[str, Any]]:
        return [a.to_dict() for a in cls._agents.values()]

    @classmethod
    def kill(cls, agent_id: str) -> bool:
        if agent_id in cls._agents:
            cls._agents[agent_id].status = "killed"
            cls._agents[agent_id].logs.append("Subagent terminated by user/system.")
            cls._persist()
            return True
        return False

    @classmethod
    async def send_message(cls, agent_id: str, message: str) -> Dict[str, Any]:
        agent = cls._agents.get(agent_id)
        if not agent:
            raise ValueError(f"Subagent {agent_id} not found.")
        agent.logs.append(f"Received instruction: {message}")
        
        prompt = f"Previous Task Context: {agent.prompt}\\n\\nNew Instruction: {message}"
        response = await router.call_model(prompt=prompt, model_id=agent.model_id)
        agent.logs.append("Generated follow-up response.")
        return {"agent_id": agent_id, "response": response}

    @classmethod
    def _persist(cls):
        try:
            with open(SUBAGENTS_STORE, "w", encoding="utf-8") as f:
                json.dump([a.to_dict() for a in cls._agents.values()], f, indent=2)
        except Exception:
            pass

subagent_manager = SubagentManager()

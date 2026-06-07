import os
import httpx
from dotenv import load_dotenv

load_dotenv()

class RateLimitError(Exception):
    """Raised when API returns HTTP 429 Too Many Requests."""
    def __init__(self, message="Rate limit exceeded", retry_after=None):
        self.message = message
        self.retry_after = retry_after
        super().__init__(self.message)

class ModelRouter:
    """
    Routes LLM requests to different providers based on availability and cost.
    Supports fallback mechanisms if the primary model fails.
    """
    def __init__(self):
        self.nvidia_key = os.getenv("NVIDIA_API_KEY")
        self.openai_key = os.getenv("OPENAI_API_KEY")

    async def get_available_models(self):
        models = []
        if self.nvidia_key:
            try:
                url = "https://integrate.api.nvidia.com/v1/models"
                headers = {"Authorization": f"Bearer {self.nvidia_key}"}
                async with httpx.AsyncClient() as client:
                    response = await client.get(url, headers=headers, timeout=10.0)
                    if response.status_code == 200:
                        data = response.json()
                        for m in data.get("data", []):
                            model_id = m.get("id")
                            owned_by = m.get("owned_by") or (model_id.split("/")[0] if "/" in model_id else "nvidia")
                            models.append({
                                "id": f"nvidia/{model_id}",
                                "provider": owned_by,
                                "cost": "medium"
                            })
            except Exception as e:
                print(f"Error fetching NVIDIA models: {e}")
                
        if not models:
            models = [
                {"id": "nvidia/meta/llama-3.1-8b-instruct", "provider": "meta", "cost": "low"},
                {"id": "nvidia/openai/gpt-oss-120b", "provider": "openai", "cost": "high"}
            ]
            
        if self.openai_key:
            models.append({"id": "openai/gpt-4o-mini", "provider": "openai", "cost": "low"})
            models.append({"id": "openai/gpt-4o", "provider": "openai", "cost": "high"})
            
        return models
 
    async def call_model(self, prompt: str, model_id: str = "nvidia/llama-3.1-8b", is_repair: bool = False) -> str:
        if model_id.startswith("nvidia/"):
            api_model_name = model_id[7:]
            return await self._call_nvidia(prompt, api_model_name)
        elif model_id.startswith("openai/"):
            api_model_name = model_id[7:]
            return await self._call_openai(prompt, api_model_name)
        else:
            raise ValueError(f"Unknown model routing prefix: {model_id}")
 
    async def _call_nvidia(self, prompt: str, model_name: str) -> str:
        if not self.nvidia_key:
            raise ValueError("NVIDIA_API_KEY not configured.")
        
        url = "https://integrate.api.nvidia.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.nvidia_key}",
            "Content-Type": "application/json"
        }
        # Correctly map back to the actual model name used by NVIDIA API
        if model_name in ["llama-3.1-8b", "meta/llama-3.1-8b-instruct"]:
            api_model_name = "meta/llama-3.1-8b-instruct"
        elif model_name in ["gpt-oss-120b", "nvidia/gpt-oss-120b", "openai/gpt-oss-120b"]:
            api_model_name = "openai/gpt-oss-120b"
        else:
            api_model_name = model_name
        
        payload = {
            "model": api_model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 1024
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=30.0)
            
            # Handle HTTP 429 Rate Limit specifically
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", None)
                raise RateLimitError(
                    message=f"NVIDIA API Rate Limit (429): {response.text}",
                    retry_after=int(retry_after) if retry_after else None
                )
            
            if response.status_code != 200:
                raise ValueError(f"NVIDIA API Error {response.status_code}: {response.text}")
            
            data = response.json()
            return data['choices'][0]['message']['content']

    async def _call_openai(self, prompt: str, model_name: str) -> str:
        if not self.openai_key:
            raise ValueError("OPENAI_API_KEY not configured. Routing to fallback.")
        
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 1024
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=30.0)
            
            # Handle HTTP 429 Rate Limit specifically
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", None)
                raise RateLimitError(
                    message=f"OpenAI API Rate Limit (429): {response.text}",
                    retry_after=int(retry_after) if retry_after else None
                )
            
            if response.status_code != 200:
                raise ValueError(f"OpenAI API Error {response.status_code}: {response.text}")
            
            data = response.json()
            return data['choices'][0]['message']['content']

router = ModelRouter()

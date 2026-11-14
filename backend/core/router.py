import os
import httpx
import math
import ipaddress
from urllib.parse import urlsplit
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from backend.core.credentials import load_settings

load_dotenv()

class RateLimitError(Exception):
    """Raised when API returns HTTP 429 Too Many Requests."""
    def __init__(self, message="Rate limit exceeded", retry_after=None):
        self.message = message
        self.retry_after = retry_after
        super().__init__(self.message)


def _check_provider_response(response, provider):
    """Keep provider response bodies out of exceptions and recovery logs."""
    if response.status_code == 429:
        try:
            delay = float(response.headers.get("Retry-After"))
            delay = min(max(delay, 0.0), 30.0) if math.isfinite(delay) else None
        except (TypeError, ValueError, OverflowError):
            delay = None
        raise RateLimitError(f"{provider} rate limit exceeded (429)", delay)
    if response.status_code != 200:
        raise ValueError(f"{provider} request failed (HTTP {response.status_code})")

# Standard catalog of top-tier 2026 NVIDIA NIMs models
NVIDIA_NIMS_DEFAULT_CATALOG = [
    # Frontier Reasoning & Thinking
    {"id": "nvidia/deepseek-ai/deepseek-r1", "name": "DeepSeek R1 (Reasoning)", "provider": "deepseek", "type": "reasoning", "cost": "medium", "context": "64k"},
    {"id": "nvidia/deepseek-ai/deepseek-v3", "name": "DeepSeek V3", "provider": "deepseek", "type": "general", "cost": "low", "context": "64k"},
    {"id": "nvidia/deepseek-ai/deepseek-r1-distill-llama-70b", "name": "DeepSeek R1 Distill Llama 70B", "provider": "deepseek", "type": "reasoning", "cost": "medium", "context": "128k"},
    {"id": "nvidia/deepseek-ai/deepseek-r1-distill-qwen-32b", "name": "DeepSeek R1 Distill Qwen 32B", "provider": "deepseek", "type": "reasoning", "cost": "low", "context": "128k"},

    # Meta Llama Family
    {"id": "nvidia/meta/llama-3.3-70b-instruct", "name": "Llama 3.3 70B Instruct", "provider": "meta", "type": "general", "cost": "medium", "context": "128k"},
    {"id": "nvidia/meta/llama-3.1-405b-instruct", "name": "Llama 3.1 405B Instruct", "provider": "meta", "type": "general", "cost": "high", "context": "128k"},
    {"id": "nvidia/meta/llama-3.1-70b-instruct", "name": "Llama 3.1 70B Instruct", "provider": "meta", "type": "general", "cost": "medium", "context": "128k"},
    {"id": "nvidia/meta/llama-3.1-8b-instruct", "name": "Llama 3.1 8B Instruct", "provider": "meta", "type": "fast", "cost": "low", "context": "128k"},

    # Coding Specialists
    {"id": "nvidia/qwen/qwen2.5-coder-32b-instruct", "name": "Qwen 2.5 Coder 32B", "provider": "qwen", "type": "code", "cost": "low", "context": "128k"},
    {"id": "nvidia/qwen/qwen2.5-72b-instruct", "name": "Qwen 2.5 72B Instruct", "provider": "qwen", "type": "general", "cost": "medium", "context": "128k"},

    # NVIDIA Nemotron & Agentic Models
    {"id": "nvidia/nvidia/llama-3.1-nemotron-70b-instruct", "name": "Llama 3.1 Nemotron 70B", "provider": "nvidia", "type": "agent", "cost": "medium", "context": "128k"},
    {"id": "nvidia/nvidia/nemotron-4-340b-instruct", "name": "Nemotron 4 340B Instruct", "provider": "nvidia", "type": "agent", "cost": "high", "context": "128k"},

    # Multimodal & Vision
    {"id": "nvidia/nvidia/nvlm-d-72b", "name": "NVLM-D 72B (Vision & Text)", "provider": "nvidia", "type": "vision", "cost": "medium", "context": "128k"},
    {"id": "nvidia/meta/llama-3.2-90b-vision-instruct", "name": "Llama 3.2 90B Vision", "provider": "meta", "type": "vision", "cost": "high", "context": "128k"},
    {"id": "nvidia/mistralai/pixtral-12b", "name": "Pixtral 12B (Vision)", "provider": "mistralai", "type": "vision", "cost": "low", "context": "128k"},

    # Mistral, Gemma, Phi
    {"id": "nvidia/mistralai/mistral-large-2-instruct", "name": "Mistral Large 2", "provider": "mistralai", "type": "general", "cost": "medium", "context": "128k"},
    {"id": "nvidia/mistralai/mistral-nemo-12b-instruct", "name": "Mistral NeMo 12B", "provider": "mistralai", "type": "fast", "cost": "low", "context": "128k"},
    {"id": "nvidia/google/gemma-2-27b-it", "name": "Gemma 2 27B IT", "provider": "google", "type": "general", "cost": "low", "context": "8k"},
    {"id": "nvidia/microsoft/phi-3.5-vision-instruct", "name": "Phi 3.5 Vision", "provider": "microsoft", "type": "vision", "cost": "low", "context": "128k"},
]

class ModelRouter:
    """
    Advanced Model Router supporting NVIDIA NIMs, OpenAI, Anthropic, Ollama, and Custom endpoints.
    Handles multimodal vision inputs, NeMo Retriever embeddings/reranking, and automated fallback.
    """
    def __init__(self):
        self.nvidia_key = os.getenv("NVIDIA_API_KEY")
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY")

    def _get_config(self) -> Dict[str, Any]:
        return load_settings()

    async def get_available_models(self) -> List[Dict[str, Any]]:
        config = self._get_config()
        external_allowed = config.get('settingRoutingPolicy', 'local_only') in {'balanced','nvidia_only','selected_model','custom_chain'}
        nvidia_key = os.getenv('NVIDIA_API_KEY') or config.get('settingKeyNvidia') or self.nvidia_key
        openai_key = config.get("settingKeyOpenai") or self.openai_key or os.getenv("OPENAI_API_KEY")
        anthropic_key = config.get("settingKeyAnthropic") or self.anthropic_key or os.getenv("ANTHROPIC_API_KEY")
        custom_key = config.get("settingKeyCustom")

        models = []

        # 1. Fetch Dynamic NVIDIA Models from /models endpoint or use default catalog
        if nvidia_key and external_allowed:
            dynamic_fetched = []
            try:
                nvidia_base = config.get("settingBaseNvidia") or "https://integrate.api.nvidia.com/v1"
                url = f"{nvidia_base.rstrip('/')}/models"
                headers = {"Authorization": f"Bearer {nvidia_key}"}
                async with httpx.AsyncClient() as client:
                    response = await client.get(url, headers=headers, timeout=5.0)
                    if response.status_code == 200:
                        data = response.json()
                        for m in data.get("data", []):
                            model_id = m.get("id")
                            if model_id:
                                owned_by = m.get("owned_by") or (model_id.split("/")[0] if "/" in model_id else "nvidia")
                                dynamic_fetched.append({
                                    "id": f"nvidia/{model_id}",
                                    "name": model_id.split("/")[-1].replace("-", " ").title(),
                                    "provider": owned_by,
                                    "cost": "medium"
                                })
            except Exception as e:
                print(f"Notice: Dynamic NVIDIA model query failed, using built-in catalog ({e})")

            # Merge dynamic and catalog (prioritizing catalog metadata)
            seen_ids = set()
            for cat_model in NVIDIA_NIMS_DEFAULT_CATALOG:
                models.append(cat_model)
                seen_ids.add(cat_model["id"])
            for dyn_model in dynamic_fetched:
                if dyn_model["id"] not in seen_ids:
                    models.append(dyn_model)
                    seen_ids.add(dyn_model["id"])
        else:
            models.extend(NVIDIA_NIMS_DEFAULT_CATALOG)

        if config.get('settingRoutingPolicy') == 'nvidia_only':
            return models

        # 2. OpenAI Models
        if openai_key or config.get("settingBaseOpenai"):
            models.extend([
                {"id": "openai/gpt-4o", "name": "GPT-4o (Omni)", "provider": "openai", "type": "general", "cost": "high", "context": "128k"},
                {"id": "openai/gpt-4o-mini", "name": "GPT-4o Mini", "provider": "openai", "type": "fast", "cost": "low", "context": "128k"},
                {"id": "openai/o1", "name": "OpenAI o1 Reasoning", "provider": "openai", "type": "reasoning", "cost": "high", "context": "128k"},
                {"id": "openai/o3-mini", "name": "OpenAI o3-mini", "provider": "openai", "type": "reasoning", "cost": "medium", "context": "128k"},
            ])

        # 3. Anthropic Models
        if anthropic_key or config.get("settingBaseAnthropic"):
            models.extend([
                {"id": "anthropic/claude-3-7-sonnet-20250219", "name": "Claude 3.7 Sonnet (Hybrid)", "provider": "anthropic", "type": "reasoning", "cost": "high", "context": "200k"},
                {"id": "anthropic/claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet v2", "provider": "anthropic", "type": "general", "cost": "high", "context": "200k"},
                {"id": "anthropic/claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku", "provider": "anthropic", "type": "fast", "cost": "low", "context": "200k"},
            ])

        # 4. Ollama Local Models
        ollama_base = config.get("settingBaseOllama") or "http://localhost:11434"
        parsed_local = urlsplit(ollama_base)
        if not external_allowed and parsed_local.hostname not in ('localhost', '127.0.0.1', '::1'):
            return []
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(f"{ollama_base.rstrip('/')}/api/tags", timeout=3.0)
                if resp.status_code == 200:
                    for model in resp.json().get("models", []):
                        m_name = model.get("name")
                        models.append({
                            "id": f"ollama/{m_name}",
                            "name": f"Local: {m_name}",
                            "provider": "ollama",
                            "type": "local",
                            "cost": "free",
                            "context": "32k"
                        })
        except Exception:
            pass

        # 5. Custom Model
        if custom_key or config.get("settingBaseCustom"):
            models.append({"id": "custom/default-custom-model", "name": "Custom OpenAI-Compatible", "provider": "custom", "type": "custom", "cost": "unknown", "context": "128k"})

        return models if external_allowed else [model for model in models if model['id'].startswith('ollama/')]

    async def call_model(
        self,
        prompt: str,
        model_id: str = "nvidia/deepseek-ai/deepseek-r1",
        images: Optional[List[str]] = None,
        system_instruction: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2,
        routing_policy: Optional[str] = None
    ) -> str:
        """
        Unified model dispatcher with multimodal support and provider parsing.
        """
        config = self._get_config()
        policy = routing_policy if routing_policy is not None else config.get("settingRoutingPolicy", "local_only")
        if policy not in ('local_only','balanced','nvidia_only','selected_model','custom_chain'):
            raise ValueError("Unsupported routing policy")
        if policy == 'nvidia_only' and not model_id.startswith('nvidia/'):
            raise PermissionError('NVIDIA Only denies another provider.')
        if policy == "local_only":
            provider, separator, model_name = model_id.partition("/")
            if not separator or not model_name:
                raise PermissionError("Routing policy denied provider request")
            if provider == "ollama":
                base = config.get("settingBaseOllama") or "http://localhost:11434"
            else:
                base = config.get("settingBaseCustom") or ""
            parsed = urlsplit(base)
            host = parsed.hostname or ""
            try:
                loopback = ipaddress.ip_address(host).is_loopback
            except ValueError:
                loopback = host.lower() == "localhost"
            trusted = config.get("settingTrustedLocalEndpoints", [])
            trusted = isinstance(trusted, list) and base.rstrip("/") in [url.rstrip("/") for url in trusted if isinstance(url, str)]
            valid_url = parsed.scheme in ("http", "https") and bool(host) and not parsed.username and not parsed.password
            if not valid_url or not ((provider == "ollama" and (loopback or trusted)) or (provider == "custom" and trusted)):
                raise PermissionError("Routing policy denied provider request")
        if model_id.startswith("nvidia/"):
            api_model_name = model_id[7:]
            return await self._call_nvidia(
                prompt=prompt,
                model_name=api_model_name,
                images=images,
                system_instruction=system_instruction,
                max_tokens=max_tokens,
                temperature=temperature
            )
        elif model_id.startswith("openai/"):
            api_model_name = model_id[7:]
            return await self._call_openai(
                prompt=prompt,
                model_name=api_model_name,
                images=images,
                system_instruction=system_instruction,
                max_tokens=max_tokens,
                temperature=temperature
            )
        elif model_id.startswith("anthropic/"):
            api_model_name = model_id[10:]
            return await self._call_anthropic(
                prompt=prompt,
                model_name=api_model_name,
                system_instruction=system_instruction,
                max_tokens=max_tokens,
                temperature=temperature
            )
        elif model_id.startswith("ollama/"):
            api_model_name = model_id[7:]
            return await self._call_ollama(
                prompt=prompt,
                model_name=api_model_name,
                images=images,
                system_instruction=system_instruction,
                max_tokens=max_tokens,
                temperature=temperature
            )
        elif model_id.startswith("custom/"):
            api_model_name = model_id[7:]
            return await self._call_custom(
                prompt=prompt,
                model_name=api_model_name,
                system_instruction=system_instruction,
                max_tokens=max_tokens,
                temperature=temperature
            )
        else:
            return await self._call_nvidia(prompt=prompt, model_name=model_id, images=images, system_instruction=system_instruction)

    async def _call_nvidia(
        self,
        prompt: str,
        model_name: str,
        images: Optional[List[str]] = None,
        system_instruction: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2
    ) -> str:
        config = self._get_config()
        nvidia_key = os.getenv('NVIDIA_API_KEY') or config.get('settingKeyNvidia') or self.nvidia_key
        if not nvidia_key:
            raise ValueError("NVIDIA_API_KEY not configured. Please add your key in Settings or .env file.")

        nvidia_base = config.get("settingBaseNvidia") or "https://integrate.api.nvidia.com/v1"
        url = f"{nvidia_base.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {nvidia_key}",
            "Content-Type": "application/json"
        }

        # Normalize model identifier
        api_model = model_name
        if model_name in ["llama-3.1-8b", "meta/llama-3.1-8b"]:
            api_model = "meta/llama-3.1-8b-instruct"
        elif model_name in ["llama-3.3-70b", "meta/llama-3.3-70b"]:
            api_model = "meta/llama-3.3-70b-instruct"
        elif model_name in ["deepseek-r1"]:
            api_model = "deepseek-ai/deepseek-r1"
        elif model_name in ["deepseek-v3"]:
            api_model = "deepseek-ai/deepseek-v3"
        elif model_name in ["qwen2.5-coder-32b", "qwen-coder-32b"]:
            api_model = "qwen/qwen2.5-coder-32b-instruct"

        # Build messages payload
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})

        # Multimodal Vision content formatting
        if images and len(images) > 0:
            user_content = [{"type": "text", "text": prompt}]
            for img in images:
                if img.startswith("http") or img.startswith("data:image"):
                    user_content.append({"type": "image_url", "image_url": {"url": img}})
                else:
                    user_content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}})
            messages.append({"role": "user", "content": user_content})
        else:
            messages.append({"role": "user", "content": prompt})

        payload = {
            "model": api_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=60.0)

            _check_provider_response(response, "NVIDIA")
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def _call_openai(
        self,
        prompt: str,
        model_name: str,
        images: Optional[List[str]] = None,
        system_instruction: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2
    ) -> str:
        config = self._get_config()
        openai_key = config.get("settingKeyOpenai") or self.openai_key or os.getenv("OPENAI_API_KEY")
        if not openai_key:
            raise ValueError("OPENAI_API_KEY not configured.")

        openai_base = config.get("settingBaseOpenai") or "https://api.openai.com/v1"
        url = f"{openai_base.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {openai_key}",
            "Content-Type": "application/json"
        }

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})

        if images and len(images) > 0:
            user_content = [{"type": "text", "text": prompt}]
            for img in images:
                user_content.append({"type": "image_url", "image_url": {"url": img if img.startswith("http") or img.startswith("data:") else f"data:image/png;base64,{img}"}})
            messages.append({"role": "user", "content": user_content})
        else:
            messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=60.0)
            _check_provider_response(response, "OpenAI")
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def _call_anthropic(
        self,
        prompt: str,
        model_name: str,
        system_instruction: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2
    ) -> str:
        config = self._get_config()
        anthropic_key = config.get("settingKeyAnthropic") or self.anthropic_key or os.getenv("ANTHROPIC_API_KEY")
        if not anthropic_key:
            raise ValueError("ANTHROPIC_API_KEY not configured.")

        anthropic_base = config.get("settingBaseAnthropic") or "https://api.anthropic.com"
        url = f"{anthropic_base.rstrip('/')}/v1/messages"
        headers = {
            "x-api-key": anthropic_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens
        }
        if system_instruction:
            payload["system"] = system_instruction

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=60.0)
            _check_provider_response(response, "Anthropic")
            data = response.json()
            return data["content"][0]["text"]

    async def _call_ollama(
        self,
        prompt: str,
        model_name: str,
        images: Optional[List[str]] = None,
        system_instruction: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2
    ) -> str:
        config = self._get_config()
        ollama_base = config.get("settingBaseOllama") or "http://localhost:11434"
        url = f"{ollama_base.rstrip('/')}/v1/chat/completions"
        headers = {"Content-Type": "application/json"}
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=90.0)
            _check_provider_response(response, "Ollama")
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def _call_custom(
        self,
        prompt: str,
        model_name: str,
        system_instruction: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2
    ) -> str:
        config = self._get_config()
        custom_key = config.get("settingKeyCustom") or ""
        custom_base = config.get("settingBaseCustom") or ""
        if not custom_base:
            raise ValueError("Custom Provider Base URL not configured.")

        url = f"{custom_base.rstrip('/')}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if custom_key:
            headers["Authorization"] = f"Bearer {custom_key}"

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=60.0)
            _check_provider_response(response, "Custom")
            data = response.json()
            return data["choices"][0]["message"]["content"]

router = ModelRouter()

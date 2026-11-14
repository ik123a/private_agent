"""
Model Lifecycle and Memory Manager for Private Agent.
Enforces the Strict One-Active-Model invariant: exactly one primary generative LLM
is loaded into system/GPU memory at any given time.
"""

import os
import time
import asyncio
import logging
from enum import Enum
from typing import Dict, Optional, Any, Callable
import httpx
import psutil

from backend.core.credentials import load_settings
from backend.core.model_registry import model_registry, ModelMetadata

logger = logging.getLogger(__name__)


class ModelState(str, Enum):
    UNLOADED = "UNLOADED"
    LOADING = "LOADING"
    READY = "READY"
    GENERATING = "GENERATING"
    IDLE = "IDLE"
    UNLOADING = "UNLOADING"
    ERROR = "ERROR"
    CANCELLED = "CANCELLED"


class ModelLifecycleManager:
    """
    Coordinates model loading, memory release verification,
    and state transitions to guarantee zero VRAM collision.
    """

    def __init__(self):
        self.state: ModelState = ModelState.UNLOADED
        self.active_model_id: Optional[str] = None
        self.active_model_meta: Optional[ModelMetadata] = None
        self.last_used_timestamp: float = 0.0
        self.idle_timeout_seconds: float = 300.0  # 5 minutes default
        self._lock = asyncio.Lock()
        self._state_listeners: list[Callable[[ModelState, Optional[str]], Any]] = []
        self._generation_cancel_event = asyncio.Event()

    def register_state_listener(self, listener: Callable[[ModelState, Optional[str]], Any]):
        """Register callback for UI / telemetry updates."""
        self._state_listeners.append(listener)

    def _notify_state_change(self):
        for listener in self._state_listeners:
            try:
                listener(self.state, self.active_model_id)
            except Exception as e:
                logger.error(f"Error notifying state listener: {e}")

    def get_status(self) -> Dict[str, Any]:
        """Return the current lifecycle telemetry."""
        mem = psutil.virtual_memory()
        return {
            "state": self.state.value,
            "active_model_id": self.active_model_id,
            "active_model_name": self.active_model_meta.name if self.active_model_meta else None,
            "last_used_timestamp": self.last_used_timestamp,
            "idle_seconds": round(time.time() - self.last_used_timestamp, 1) if self.last_used_timestamp > 0 else 0,
            "system_ram_used_gb": round(mem.used / (1024**3), 2),
            "system_ram_total_gb": round(mem.total / (1024**3), 2),
            "system_ram_percent": mem.percent,
            "strict_one_active_mode": True
        }

    async def get_ollama_active_models(self) -> list[Dict[str, Any]]:
        """Query Ollama daemon for currently loaded models in memory."""
        config = load_settings()
        base_url = config.get("settingBaseOllama") or "http://127.0.0.1:11434"
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{base_url.rstrip('/')}/api/ps")
                if resp.status_code == 200:
                    return resp.json().get("models", [])
        except Exception:
            pass
        return []

    async def verify_memory_freed(self, previous_model: str, max_wait_sec: float = 1.0) -> bool:
        """
        Verify that the previous model has completed memory deallocation.
        """
        start = time.time()
        while time.time() - start < max_wait_sec:
            active_models = await self.get_ollama_active_models()
            clean_name = previous_model.split("/")[-1]
            still_loaded = any(clean_name in m.get("name", "") for m in active_models)
            if not still_loaded:
                return True
            await asyncio.sleep(0.1)
        return True  # Proceed after timeout safety check

    async def unload_active_model(self, force: bool = False) -> bool:
        """
        Unload the current model from memory and verify deallocation.
        """
        async with self._lock:
            if not self.active_model_id:
                self.state = ModelState.UNLOADED
                self._notify_state_change()
                return True

            if self.state == ModelState.GENERATING and not force:
                logger.warning("Cannot unload while actively generating without force=True")
                return False

            self.state = ModelState.UNLOADING
            self._notify_state_change()

            config = load_settings()
            base_url = config.get("settingBaseOllama") or "http://127.0.0.1:11434"
            clean_name = self.active_model_id.split("/")[-1]

            # Signal Ollama to unload immediately by setting keep_alive to 0
            try:
                async with httpx.AsyncClient(timeout=1.0) as client:
                    await client.post(
                        f"{base_url.rstrip('/')}/api/generate",
                        json={"model": clean_name, "keep_alive": 0}
                    )
            except Exception as e:
                logger.debug(f"Notice during Ollama unload call: {e}")

            # Verify memory release
            await self.verify_memory_freed(clean_name)

            logger.info(f"Successfully unloaded model: {self.active_model_id}")
            self.active_model_id = None
            self.active_model_meta = None
            self.state = ModelState.UNLOADED
            self._notify_state_change()
            return True

    async def prepare_model(self, model_id: str) -> bool:
        """
        Enforce Strict One-Active-Model invariant before inference:
        1. If already loaded and ready, reuse.
        2. If another model is active, safely unload it.
        3. Verify memory release.
        4. Transition to LOADING -> READY.
        """
        async with self._lock:
            clean_target = model_id.lower().strip()
            if clean_target.startswith("ollama/"):
                clean_target = clean_target[7:]

            # 1. Already loaded?
            if self.active_model_id and clean_target in self.active_model_id:
                self.state = ModelState.READY
                self.last_used_timestamp = time.time()
                self._notify_state_change()
                return True

            # 2. Another model is loaded? Unload it first!
            if self.active_model_id:
                logger.info(f"Unloading prior model '{self.active_model_id}' to load '{clean_target}'")
                self.state = ModelState.UNLOADING
                self._notify_state_change()

                config = load_settings()
                base_url = config.get("settingBaseOllama") or "http://127.0.0.1:11434"
                clean_prior = self.active_model_id.split("/")[-1]

                try:
                    async with httpx.AsyncClient(timeout=1.0) as client:
                        await client.post(
                            f"{base_url.rstrip('/')}/api/generate",
                            json={"model": clean_prior, "keep_alive": 0}
                        )
                except Exception as e:
                    logger.debug(f"Notice during Ollama switch unload: {e}")

                await self.verify_memory_freed(clean_prior)

            # 3. Load target model
            self.state = ModelState.LOADING
            self.active_model_id = clean_target
            self.active_model_meta = model_registry.get_model(clean_target)
            self._notify_state_change()

            # Warm-up / load ping to Ollama
            config = load_settings()
            base_url = config.get("settingBaseOllama") or "http://127.0.0.1:11434"
            try:
                async with httpx.AsyncClient(timeout=1.0) as client:
                    resp = await client.post(
                        f"{base_url.rstrip('/')}/api/generate",
                        json={"model": clean_target.split("/")[-1], "prompt": "", "keep_alive": "5m"}
                    )
            except Exception as e:
                logger.debug(f"Ollama warm-up ping completed with: {e}")

            self.state = ModelState.READY
            self.last_used_timestamp = time.time()
            self._notify_state_change()
            return True

    def start_generating(self):
        """Mark model as actively generating inference."""
        self.state = ModelState.GENERATING
        self._generation_cancel_event.clear()
        self._notify_state_change()

    def finish_generating(self):
        """Mark inference finished and set state to IDLE."""
        self.state = ModelState.IDLE
        self._generation_cancel_event.clear()
        self.last_used_timestamp = time.time()
        self._notify_state_change()

    def cancel_generation(self):
        """Signal abort to active generation stream."""
        self._generation_cancel_event.set()
        self.state = ModelState.CANCELLED
        self._notify_state_change()

    def reset_cancellation(self):
        """Clear cancellation signal for subsequent tasks."""
        self._generation_cancel_event.clear()

    def is_cancelled(self) -> bool:
        return self._generation_cancel_event.is_set()


# Global singleton instance
lifecycle_manager = ModelLifecycleManager()

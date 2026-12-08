import asyncio
import math
from typing import List, Optional

from backend.core.router import router, RateLimitError
from backend.core.opencode import OpenCodeRequestError
try:
    from backend.core.router import NvidiaAuthorizationError
except ImportError:
    class NvidiaAuthorizationError(ValueError):
        pass
from backend.core.provider_policy import check_provider_chain


class HealingModule:
    @staticmethod
    async def invoke_with_healing(
        prompt: str,
        max_retries: int = 3,
        model_id: str = "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b",
        images: Optional[List[str]] = None,
        fallback_models: Optional[List[str]] = None,
        routing_policy: Optional[str] = None,
        before_attempt=None,
        allow_cross_provider_fallback=False,
        **kwargs
    ) -> str:
        """Use at most three retries per model and three explicit fallbacks."""
        if not isinstance(max_retries, int) or max_retries < 0:
            raise ValueError("max_retries must be a nonnegative integer")
        if fallback_models is not None and (
            not isinstance(fallback_models, (list, tuple))
            or any(not isinstance(model, str) or not model for model in fallback_models)
        ):
            raise ValueError("fallback_models must be a list of model identifiers")
        retries = min(max_retries, 3)
        models = list(dict.fromkeys([model_id, *(fallback_models or [])]))[:4]
        # The dispatcher still enforces the configured default policy. This check
        # adds fallback authorization without changing legacy default dispatch.
        check_provider_chain(model_id, fallback_models, routing_policy or 'balanced', allow_cross_provider_fallback)
        for current_model in models:
            for attempt in range(retries + 1):
                if before_attempt is not None:
                    await before_attempt(current_model)
                try:
                    return await router.call_model(
                        prompt=prompt, model_id=current_model, images=images,
                        routing_policy=routing_policy, **kwargs
                    )
                except asyncio.CancelledError:
                    raise
                except PermissionError:
                    raise PermissionError("Routing policy denied provider request") from None
                except NvidiaAuthorizationError:
                    if current_model == models[-1]:
                        raise
                    break
                except OpenCodeRequestError:
                    raise
                except ValueError:
                    break
                except Exception as error:
                    if attempt == retries:
                        break
                    delay = float(2 ** attempt)
                    if isinstance(error, RateLimitError):
                        try:
                            retry_after = float(error.retry_after)
                            if math.isfinite(retry_after) and retry_after >= 0:
                                delay = retry_after
                        except (TypeError, ValueError, OverflowError):
                            pass
                    await asyncio.sleep(min(delay, 30.0))
        raise RuntimeError("Provider request failed after bounded recovery") from None

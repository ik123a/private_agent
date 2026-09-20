from backend.core.router import router, RateLimitError
import asyncio
from typing import Optional, List, Any

class HealingModule:
    @staticmethod
    async def invoke_with_healing(
        prompt: str,
        max_retries: int = 3,
        model_id: str = "nvidia/llama-3.1-8b",
        images: Optional[List[str]] = None,
        **kwargs
    ) -> str:
        """
        Wrapper that catches errors from the LLM call, diagnoses them,
        and applies a healing strategy (rate limit, fallback model, exponential backoff).
        """
        attempts = 0
        fallback_model = "openai/gpt-4o-mini"
        current_model = model_id
        rate_limit_delays = [5, 15, 30]
        last_successful_response = None
        
        while attempts <= max_retries:
            try:
                print(f"Attempt {attempts + 1}/{max_retries + 1}: Calling {current_model}...")
                response_content = await router.call_model(
                    prompt=prompt,
                    model_id=current_model,
                    images=images,
                    **kwargs
                )
                
                last_successful_response = response_content
                print(f"[OK] Model responded successfully.")
                return response_content
                
            except RateLimitError as rle:
                print(f"[RATE LIMIT] {rle.message}")
                delay = rle.retry_after if rle.retry_after else rate_limit_delays[min(attempts, len(rate_limit_delays)-1)]
                print(f"  -> Rate limited. Waiting {delay}s before retry...")
                await asyncio.sleep(delay)
                attempts += 1
                continue
                
            except ValueError as ve:
                error_str = str(ve)
                if "429" in error_str:
                    print(f"[RATE LIMIT] HTTP 429 - Too Many Requests")
                    if attempts < len(rate_limit_delays):
                        delay = rate_limit_delays[attempts]
                        print(f"  -> Waiting {delay}s before retry...")
                        await asyncio.sleep(delay)
                        attempts += 1
                        continue
                    else:
                        if current_model != fallback_model and fallback_model:
                            print(f"[FALLBACK] Switching to {fallback_model}...")
                            current_model = fallback_model
                            attempts = 0
                            continue
                        else:
                            return f"[RATE LIMIT EXHAUSTED] Could not complete request after {max_retries + 1} attempts.\n\nContext preserved from last successful step:\n{last_successful_response or 'No previous response available.'}"
                
                print(f"[HEALING] Diagnosis: Bad Output / Config Error - {ve}")
                repair_prompt = f"The following prompt resulted in an error. Please fix it. Original prompt: {prompt}"
                try:
                    repair_response = await router.call_model(repair_prompt, model_id=current_model, is_repair=True)
                    print("[OK] Repair successful.")
                    last_successful_response = repair_response
                    return repair_response
                except Exception as repair_error:
                    print(f"[HEALING] Repair failed: {repair_error}")
                    attempts += 1
                    
            except Exception as e:
                error_str = str(e)
                print(f"[HEALING] Diagnosis: Connection/General Error - {e}")
                if "429" in error_str:
                    print(f"[RATE LIMIT] Detected in exception, applying backoff...")
                    if attempts < len(rate_limit_delays):
                        delay = rate_limit_delays[attempts]
                        await asyncio.sleep(delay)
                        attempts += 1
                        continue
                    elif current_model != fallback_model and fallback_model:
                        current_model = fallback_model
                        attempts = 0
                        continue
                
                backoff_delay = 2 ** attempts
                print(f"  -> Backing off {backoff_delay}s before retry...")
                await asyncio.sleep(backoff_delay)
                attempts += 1
                
                if attempts > max_retries and current_model != fallback_model and fallback_model:
                    print(f"[FALLBACK] All retries exhausted on {current_model}, switching to {fallback_model}...")
                    current_model = fallback_model
                    attempts = 0
                    continue

        final_message = f"Error: Could not complete request after {max_retries + 1} attempts."
        if last_successful_response:
            final_message += f"\n\nContext preserved:\n{last_successful_response}"
        return final_message

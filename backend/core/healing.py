from backend.core.router import router, RateLimitError
import asyncio

class HealingModule:
    @staticmethod
    async def invoke_with_healing(prompt: str, max_retries: int = 3, model_id: str = "nvidia/llama-3.1-8b"):
        """
        Wrapper that catches errors from the LLM call, diagnoses them,
        and applies a healing strategy (rate limit, fallback model, exponential backoff).
        
        Rate Limit Handling (HTTP 429):
        1. Retry with exponential backoff (5s, 15s, 30s).
        2. If retries fail, switch to fallback model (OpenAI) automatically.
        3. Preserve task context and continue from last successful step.
        """
        attempts = 0
        fallback_model = "openai/gpt-4o-mini"  # Automatic fallback
        current_model = model_id
        rate_limit_delays = [5, 15, 30]  # Exponential backoff for 429 errors
        last_successful_response = None
        
        while attempts <= max_retries:
            try:
                print(f"Attempt {attempts + 1}/{max_retries + 1}: Calling {current_model}...")
                response_content = await router.call_model(prompt, model_id=current_model)
                
                # Success - store response for context preservation
                last_successful_response = response_content
                print(f"[OK] Model responded successfully.")
                return response_content
                
            except RateLimitError as rle:
                # Dedicated rate limit handling
                print(f"[RATE LIMIT] {rle.message}")
                delay = rle.retry_after if rle.retry_after else rate_limit_delays[attempts]
                print(f"  -> Rate limited. Waiting {delay}s before retry...")
                await asyncio.sleep(delay)
                attempts += 1
                continue
                
            except ValueError as ve:
                error_str = str(ve)
                
                # Check for rate limit (429)
                if "429" in error_str:
                    print(f"[RATE LIMIT] HTTP 429 - Too Many Requests")
                    
                    if attempts < len(rate_limit_delays):
                        delay = rate_limit_delays[attempts]
                        print(f"  -> Waiting {delay}s before retry...")
                        await asyncio.sleep(delay)
                        attempts += 1
                        continue
                    else:
                        # Max rate limit retries reached - switch to fallback
                        if current_model != fallback_model and fallback_model:
                            print(f"[FALLBACK] Switching to {fallback_model}...")
                            current_model = fallback_model
                            attempts = 0  # Reset attempts for new model
                            continue
                        else:
                            return f"[RATE LIMIT EXHAUSTED] Could not complete request after {max_retries + 1} attempts.\n\nContext preserved from last successful step:\n{last_successful_response or 'No previous response available.'}"
                
                # Other ValueError (bad output format / config error)
                print(f"[HEALING] Diagnosis: Bad Output / Config Error - {ve}")
                repair_prompt = f"The following prompt resulted in an error. Please fix it. Original prompt: {prompt}"
                try:
                    repair_response = await router.call_model(repair_prompt, model_id=current_model, is_repair=True)
                    print("[OK] Repair successful.")
                    last_successful_response = repair_response
                    return repair_response
                except RateLimitError as rle:
                    print(f"[RATE LIMIT] During repair attempt: {rle.message}")
                    await asyncio.sleep(rle.retry_after if rle.retry_after else 5)
                    attempts += 1
                except Exception as repair_error:
                    print(f"[HEALING] Repair failed: {repair_error}")
                    attempts += 1
                    
            except Exception as e:
                # TimeoutError or general Exception
                error_str = str(e)
                print(f"[HEALING] Diagnosis: Timeout/Connection Error - {e}")
                
                # Check for rate limit in general exceptions
                if "429" in error_str:
                    print(f"[RATE LIMIT] Detected in exception, applying backoff...")
                    if attempts < len(rate_limit_delays):
                        delay = rate_limit_delays[attempts]
                        print(f"  -> Waiting {delay}s before retry...")
                        await asyncio.sleep(delay)
                        attempts += 1
                        continue
                    elif current_model != fallback_model and fallback_model:
                        print(f"[FALLBACK] Switching to {fallback_model}...")
                        current_model = fallback_model
                        attempts = 0
                        continue
                
                # Exponential backoff for other errors
                backoff_delay = 2 ** attempts
                print(f"  -> Backing off {backoff_delay}s before retry...")
                await asyncio.sleep(backoff_delay)
                attempts += 1
                
                # If all retries exhausted and still failing, try fallback
                if attempts > max_retries and current_model != fallback_model and fallback_model:
                    print(f"[FALLBACK] All retries exhausted on {current_model}, switching to {fallback_model}...")
                    current_model = fallback_model
                    attempts = 0
                    last_successful_response = f"[Partial completion before {current_model} failure]\n{last_successful_response or ''}"
                    continue

        # Final failure - preserve context
        final_message = "Error: Could not heal the conversation after multiple attempts.\n"
        if last_successful_response:
            final_message += f"\nContext preserved from last successful step:\n{last_successful_response}"
        return final_message

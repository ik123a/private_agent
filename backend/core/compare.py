import os
import json
import uuid
import asyncio
from datetime import datetime
from backend.core.router import router

HISTORY_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "compare_history.json")

class ModelCompareManager:
    @staticmethod
    async def compare(prompt: str, model_a: str, model_b: str):
        """Runs the prompt concurrently on both models and returns their responses."""
        results = await asyncio.gather(
            router.call_model(prompt, model_id=model_a),
            router.call_model(prompt, model_id=model_b),
            return_exceptions=True,
        )
        response_a = f"Error calling {model_a}: {results[0]}" if isinstance(results[0], Exception) else results[0]
        response_b = f"Error calling {model_b}: {results[1]}" if isinstance(results[1], Exception) else results[1]
            
        comp_id = str(uuid.uuid4())
        
        return {
            "id": comp_id,
            "prompt": prompt,
            "model_a": model_a,
            "model_b": model_b,
            "response_a": response_a,
            "response_b": response_b
        }

    @staticmethod
    def record_vote(comp_id: str, prompt: str, model_a: str, model_b: str, winner: str):
        """Records a vote in the compare history file."""
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        
        history = []
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    history = json.load(f)
            except Exception:
                history = []
                
        vote_record = {
            "id": comp_id,
            "prompt": prompt,
            "model_a": model_a,
            "model_b": model_b,
            "winner": winner, # "model_a", "model_b", or "tie"
            "voted_at": datetime.now().isoformat()
        }
        
        history.append(vote_record)
        
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=4)
            
        return vote_record

    @staticmethod
    def get_history():
        """Returns the list of comparison votes."""
        if not os.path.exists(HISTORY_FILE):
            return []
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

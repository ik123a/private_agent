"""
Tiered Task Router for Private Agent Multi-Model Orchestration.
Evaluates user tasks across 4 tiers:
  Tier 1: Deterministic rule-based matching (0 latency, 0 tokens)
  Tier 2: Lightweight semantic classification (Phi-4-mini / Qwen 7B)
  Tier 3: Capability-aware escalation (Qwen 14B / DeepSeek R1 14B)
  Tier 4: Gated external cloud escalation (requires explicit user consent)
"""

import re
import json
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass

from backend.core.credentials import load_settings
from backend.core.model_registry import model_registry

logger = logging.getLogger(__name__)


@dataclass
class RoutingDecision:
    tier: str  # "TIER_1_DETERMINISTIC" | "TIER_2_SEMANTIC" | "TIER_3_ESCALATION" | "TIER_4_CLOUD"
    specialist_role: str
    target_model_id: str
    rationale: str
    requires_llm_routing: bool
    estimated_memory_gb: float
    confidence: float


class TaskRouter:
    """
    Tiered routing system to assign tasks to the optimal specialist
    while minimizing compute overhead and adhering to hardware constraints.
    """

    # Deterministic pattern matching rules (Tier 1)
    CODE_PATTERNS = [
        r'\bdef\s+[a-zA-Z_]', r'\bclass\s+[a-zA-Z_]', r'\bimport\s+[a-zA-Z_]',
        r'```[a-zA-Z]*\n', r'\.py\b', r'\.js\b', r'\.ts\b', r'\.cpp\b', r'\.html\b',
        r'\bwrite a (?:script|function|program|class|algorithm|test)\b',
        r'\brefactor\b', r'\bdebug\b', r'\b(?:fix|solve|resolve)\s+.*?\bbug\b',
        r'\balgorithm\b', r'\bunit test\b', r'\bcode\b'
    ]

    REASONING_PATTERNS = [
        r'\bprove that\b', r'\bstep-by-step logic\b', r'\bmathematical proof\b',
        r'\bsolve this puzzle\b', r'\briddle\b', r'\bgame theory\b', r'\bcalculate the probability\b',
        r'\bformal logic\b', r'\bAIME\b', r'\bMATH benchmark\b'
    ]

    WRITING_PATTERNS = [
        r'\bwrite a (?:story|poem|essay|novel|dialogue|scene|narrative)\b',
        r'\bcreative writing\b', r'\broleplay\b', r'\buncensored story\b',
        r'\bcharacter description\b', r'\bworld-building\b'
    ]

    RESEARCH_PATTERNS = [
        r'\bresearch on\b', r'\bfind information about\b', r'\bsynthesize sources\b',
        r'\bliterature review\b', r'\bcomprehensive report\b', r'\bwhat is the history of\b'
    ]

    IMAGE_PATTERNS = [
        r'\bgenerate (?:an? )?image\b', r'\bdraw\b', r'\bpaint\b', r'<generate_image'
    ]

    TERMINAL_PATTERNS = [
        r'<execute_command>', r'^ls\b', r'^dir\b', r'^git status\b', r'^pytest\b'
    ]

    def __init__(self):
        pass

    def evaluate_task(
        self,
        prompt: str,
        history: Optional[list] = None,
        retry_count: int = 0,
        previous_failure: Optional[str] = None,
        current_model_id: Optional[str] = None
    ) -> RoutingDecision:
        """
        Evaluate a task through the 4-tier routing strategy with model stickiness.
        """
        prompt_lower = prompt.lower().strip()

        # -------------------------------------------------------------
        # Tier 3: Capability-Aware Escalation (Triggered by verification failures or retry count)
        # -------------------------------------------------------------
        if retry_count >= 1 or previous_failure:
            logger.info(f"Escalating task to Tier 3 Specialist due to retry_count={retry_count}")
            # Escalate code failures to 14B code/reasoning specialist
            if any(re.search(p, prompt_lower, re.I) for p in self.CODE_PATTERNS):
                return RoutingDecision(
                    tier="TIER_3_ESCALATION",
                    specialist_role="Deep Coding Specialist",
                    target_model_id="bartowski/qwen2.5-14b_uncensored_instruct",
                    rationale=f"Escalated to 14B model due to previous execution difficulty: {previous_failure or 'Test failure'}",
                    requires_llm_routing=False,
                    estimated_memory_gb=9.5,
                    confidence=0.95
                )
            else:
                return RoutingDecision(
                    tier="TIER_3_ESCALATION",
                    specialist_role="Deep Reasoning Specialist",
                    target_model_id="roleplaiapp/deepseek-r1-distill-qwen-14b-uncensored",
                    rationale="Escalated to DeepSeek R1 14B chain-of-thought model for complex verification recovery",
                    requires_llm_routing=False,
                    estimated_memory_gb=9.6,
                    confidence=0.92
                )

        # -------------------------------------------------------------
        # Non-LLM Execution Intercepts (Image & Terminal)
        # -------------------------------------------------------------
        if any(re.search(p, prompt_lower, re.I) for p in self.IMAGE_PATTERNS):
            return RoutingDecision(
                tier="TIER_1_DETERMINISTIC",
                specialist_role="Media Generation Engine",
                target_model_id="flux.1-dev",
                rationale="Deterministic keyword match: Image synthesis request",
                requires_llm_routing=False,
                estimated_memory_gb=0.0,
                confidence=1.0
            )

        if any(re.search(p, prompt_lower, re.I) for p in self.TERMINAL_PATTERNS):
            return RoutingDecision(
                tier="TIER_1_DETERMINISTIC",
                specialist_role="Terminal Command Executor",
                target_model_id="host_system",
                rationale="Deterministic match: Native terminal shell command detected",
                requires_llm_routing=False,
                estimated_memory_gb=0.0,
                confidence=1.0
            )

        # -------------------------------------------------------------
        # Model Stickiness / Affinity Optimization
        # Re-use currently loaded model if it is already capable of handling the request
        # to eliminate unnecessary 5s-23s disk load overhead.
        # -------------------------------------------------------------
        if current_model_id and self._is_model_capable(current_model_id, prompt_lower):
            return RoutingDecision(
                tier="TIER_1_STICKINESS",
                specialist_role=f"Active Model Reuse ({current_model_id})",
                target_model_id=current_model_id,
                rationale=f"Model stickiness active: retaining currently loaded '{current_model_id}' to eliminate model switching latency.",
                requires_llm_routing=False,
                estimated_memory_gb=0.0,
                confidence=0.92
            )

        # 3. Creative Writing & Narrative
        if any(re.search(p, prompt_lower, re.I) for p in self.WRITING_PATTERNS):
            return RoutingDecision(
                tier="TIER_1_DETERMINISTIC",
                specialist_role="Creative Writing Specialist",
                target_model_id="davidau/qwen3.5-9b-the-defiant-fable-heretic",
                rationale="Deterministic match: Creative writing / narrative vocabulary detected",
                requires_llm_routing=False,
                estimated_memory_gb=5.2,
                confidence=0.92
            )

        # 4. Deep Mathematical / Logic Reasoning
        if any(re.search(p, prompt_lower, re.I) for p in self.REASONING_PATTERNS):
            return RoutingDecision(
                tier="TIER_1_DETERMINISTIC",
                specialist_role="Reasoning Specialist",
                target_model_id="roleplaiapp/deepseek-r1-distill-qwen-14b-uncensored",
                rationale="Deterministic match: Formal logic / mathematical theorem proving detected",
                requires_llm_routing=False,
                estimated_memory_gb=9.6,
                confidence=0.90
            )

        # 5. Programming & Coding
        if any(re.search(p, prompt_lower, re.I) for p in self.CODE_PATTERNS):
            return RoutingDecision(
                tier="TIER_1_DETERMINISTIC",
                specialist_role="Fast Code Specialist",
                target_model_id="qwen/qwen2.5-coder-7b-instruct",
                rationale="Deterministic match: Programming language keywords and code blocks detected",
                requires_llm_routing=False,
                estimated_memory_gb=4.9,
                confidence=0.94
            )

        # 6. Deep Research Synthesis
        if any(re.search(p, prompt_lower, re.I) for p in self.RESEARCH_PATTERNS):
            return RoutingDecision(
                tier="TIER_1_DETERMINISTIC",
                specialist_role="Research Synthesis Specialist",
                target_model_id="wsdw/qwen2.5-7b-instruct-uncensored",
                rationale="Deterministic match: Multi-source research synthesis requested",
                requires_llm_routing=False,
                estimated_memory_gb=4.9,
                confidence=0.88
            )

        # -------------------------------------------------------------
        # Tier 2: General Assistant Default (Qwen 2.5 7B Uncensored)
        # -------------------------------------------------------------
        return RoutingDecision(
            tier="TIER_2_SEMANTIC",
            specialist_role="General Assistant",
            target_model_id="wsdw/qwen2.5-7b-instruct-uncensored",
            rationale="Standard conversational, planning, or multi-tool assistance handled by primary 7B model",
            requires_llm_routing=False,
            estimated_memory_gb=4.9,
            confidence=0.85
        )

    def _is_model_capable(self, model_id: str, prompt_lower: str) -> bool:
        """
        Determine if the active model has sufficient capability overlap
        to service the prompt without loading a different specialist.
        """
        mid = model_id.lower()
        # Ultralight / smoke models (<1B) cannot handle complex code or deep reasoning
        if "smoke" in mid or "0.8b" in mid or "494m" in mid:
            return False

        # Deep mathematical/formal proof requires dedicated reasoning models
        if any(re.search(p, prompt_lower, re.I) for p in self.REASONING_PATTERNS):
            return "deepseek" in mid or "r1" in mid

        # General 7B-14B models (Qwen 2.5, Llama 3.1, Hermes 3) handle general chat, research, narrative, and light code
        general_capable = any(k in mid for k in ["qwen", "llama", "hermes", "dolphin", "mistral"])
        if general_capable:
            # If the user is asking for general assistance, writing, or light code, retain the active model
            return True

        return False

    def check_cloud_escalation_eligibility(self) -> Dict[str, Any]:
        """
        Tier 4: Check if external cloud escalation is permitted by configuration.
        Cloud calls must NEVER occur silently.
        """
        config = load_settings()
        policy = config.get("settingRoutingPolicy", "local_only")
        cloud_allowed = policy in ("balanced", "nvidia_only", "selected_model", "custom_chain")
        return {
            "policy": policy,
            "cloud_allowed": cloud_allowed,
            "requires_user_approval": True,
            "message": "Cloud escalation requires explicit user permission per request."
        }


# Global singleton instance
task_router = TaskRouter()

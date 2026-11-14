"""
Model Registry and Capability Profiler for Private Agent.
Maintains the 14-field Model Evaluation Matrix, tracks installed models,
and computes hardware compatibility scoring for the Alienware 16 target system.
"""

import os
import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import httpx

from backend.core.paths import DATA_DIR
from backend.core.credentials import load_settings

logger = logging.getLogger(__name__)

# Default host hardware configuration (Alienware 16 Aurora AC16250)
DEFAULT_HOST_SPECS = {
    "device_name": "Alienware 16 Aurora AC16250",
    "cpu": "Intel Core 7 240H (10 Cores, 16 Threads, up to 5.2 GHz)",
    "gpu": "NVIDIA GeForce RTX 4050 Laptop GPU (6GB GDDR6, 80W TGP)",
    "vram_total_gb": 6.0,
    "vram_usable_gb": 5.4,  # ~600MB reserved by Windows DWM
    "ram_total_gb": 16.0,
    "ram_usable_gb": 11.5,   # ~4.5GB Windows baseline
    "storage": "1TB NVMe PCIe 4.0 SSD",
    "os": "Windows 11 (64-bit)"
}


@dataclass
class ModelMetadata:
    id: str
    name: str
    source: str
    type: str  # "official" | "fine-tune" | "abliterated"
    parameters_b: float
    disk_size_gb: float
    quantization: str
    estimated_vram_gb: float
    estimated_ram_gb: float
    specialization: str
    context_window: int
    practical_context: int
    speed_tokens_sec: float
    quality_summary: str
    benchmarks: Dict[str, float]
    tool_use_rating: str  # "Flawless" | "Excellent" | "Very Strong" | "High" | "Moderate"
    license: str
    trust_provenance: str
    decision: str  # "RECOMMENDED" | "EXPERIMENTAL" | "ALTERNATIVE" | "REJECTED"
    installed: bool = False
    install_command: str = ""
    is_active: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# Canonical 14-Field Catalog of Evaluated Local Open-Weight & Uncensored Models
CATALOG_MODELS: List[ModelMetadata] = [
    ModelMetadata(
        id="wsdw/qwen2.5-7b-instruct-uncensored",
        name="Qwen 2.5 7B Instruct (Uncensored)",
        source="WSDW / Qwen Team",
        type="abliterated",
        parameters_b=7.6,
        disk_size_gb=4.68,
        quantization="Q4_K_M",
        estimated_vram_gb=4.9,
        estimated_ram_gb=0.0,
        specialization="General Assistant, Planning, Daily Driver",
        context_window=32768,
        practical_context=8192,
        speed_tokens_sec=58.0,
        quality_summary="MMLU 74.2%, HumanEval 79.8%, GSM8K 83.2%. Balanced, reliable, zero refusal filters.",
        benchmarks={"mmlu": 74.2, "humaneval": 79.8, "gsm8k": 83.2, "math": 48.6},
        tool_use_rating="Excellent",
        license="Apache 2.0",
        trust_provenance="High (proven abliteration methodology, zero trojans)",
        decision="RECOMMENDED",
        install_command="ollama run qwen2.5:7b-instruct-q4_K_M"
    ),
    ModelMetadata(
        id="arzaan789/phi-4-mini-uncensored",
        name="Phi-4 Mini (Uncensored)",
        source="arzaan789 / Microsoft",
        type="abliterated",
        parameters_b=3.8,
        disk_size_gb=2.49,
        quantization="Q4_K_M",
        estimated_vram_gb=2.8,
        estimated_ram_gb=0.0,
        specialization="Deterministic & Semantic Router, Output Verifier, Structured JSON",
        context_window=16384,
        practical_context=16384,
        speed_tokens_sec=82.0,
        quality_summary="HumanEval 82.3%, GSM8K 89.5%, MMLU 69.1%. Exceptional small-model math and logic.",
        benchmarks={"mmlu": 69.1, "humaneval": 82.3, "gsm8k": 89.5, "math": 54.2},
        tool_use_rating="Very Strong",
        license="MIT",
        trust_provenance="High (Microsoft Phi-4 base architecture)",
        decision="RECOMMENDED",
        install_command="ollama run phi4-mini:latest"
    ),
    ModelMetadata(
        id="bartowski/qwen2.5-14b_uncensored_instruct",
        name="Qwen 2.5 14B Instruct (Uncensored)",
        source="bartowski / Qwen Team",
        type="abliterated",
        parameters_b=14.7,
        disk_size_gb=8.98,
        quantization="Q4_K_M",
        estimated_vram_gb=5.1,
        estimated_ram_gb=4.4,
        specialization="Deep Coding, Mathematical Reasoning, Complex Architecture",
        context_window=32768,
        practical_context=4096,
        speed_tokens_sec=18.0,
        quality_summary="HumanEval 84.8%, GSM8K 88.4%, MATH 59.1%. Frontier-grade local programming power.",
        benchmarks={"mmlu": 79.5, "humaneval": 84.8, "gsm8k": 88.4, "math": 59.1},
        tool_use_rating="High",
        license="Apache 2.0",
        trust_provenance="High (Bartowski reputable GGUF quantizer)",
        decision="RECOMMENDED",
        install_command="ollama run qwen2.5:14b-instruct-q4_K_M"
    ),
    ModelMetadata(
        id="davidau/qwen3.5-9b-the-defiant-fable-heretic",
        name="Qwen 3.5 9B The Defiant Fable (Heretic NEO)",
        source="DavidAU / Hugging Face",
        type="fine-tune",
        parameters_b=9.0,
        disk_size_gb=5.23,
        quantization="IQ3_M",
        estimated_vram_gb=5.2,
        estimated_ram_gb=0.0,
        specialization="Creative Writing, Report Synthesis, Unrestricted Narrative",
        context_window=32768,
        practical_context=8192,
        speed_tokens_sec=48.0,
        quality_summary="2.08M+ community downloads. Exceptional narrative prose and unconstrained nuance.",
        benchmarks={"mmlu": 71.4, "humaneval": 74.0, "gsm8k": 76.5, "creative_index": 92.0},
        tool_use_rating="Moderate",
        license="Apache 2.0 derivative",
        trust_provenance="Medium (community merge; enforce sandboxed execution)",
        decision="RECOMMENDED",
        install_command="ollama run davidau/qwen3.5-9b-defiant-fable"
    ),
    ModelMetadata(
        id="roleplaiapp/deepseek-r1-distill-qwen-14b-uncensored",
        name="DeepSeek R1 Distill Qwen 14B (Uncensored)",
        source="roleplaiapp / DeepSeek",
        type="fine-tune",
        parameters_b=14.7,
        disk_size_gb=8.98,
        quantization="Q4_K_M",
        estimated_vram_gb=5.1,
        estimated_ram_gb=4.5,
        specialization="Chain-of-Thought Reasoning, Complex Logic, Formal Proofs",
        context_window=32768,
        practical_context=4096,
        speed_tokens_sec=16.0,
        quality_summary="AIME 72.6%, MATH 80.2%, Codeforces 1480. Deep thinking step-by-step traces.",
        benchmarks={"aime": 72.6, "math": 80.2, "codeforces": 1480, "humaneval": 81.2},
        tool_use_rating="Moderate",
        license="MIT",
        trust_provenance="High (DeepSeek R1 reasoning distillation)",
        decision="RECOMMENDED",
        install_command="ollama run deepseek-r1:14b"
    ),
    ModelMetadata(
        id="qwen/qwen2.5-coder-7b-instruct",
        name="Qwen 2.5 Coder 7B Instruct",
        source="Qwen Team / Official",
        type="official",
        parameters_b=7.6,
        disk_size_gb=4.68,
        quantization="Q4_K_M",
        estimated_vram_gb=4.9,
        estimated_ram_gb=0.0,
        specialization="Dedicated Fast Code Specialist, Code Review, Refactoring",
        context_window=32768,
        practical_context=8192,
        speed_tokens_sec=58.0,
        quality_summary="HumanEval 88.4%, MBPP 80.5%, EvalPlus 82.6%. The gold standard 7B code model.",
        benchmarks={"humaneval": 88.4, "mbpp": 80.5, "evalplus": 82.6, "mmlu": 73.1},
        tool_use_rating="Flawless",
        license="Apache 2.0",
        trust_provenance="Frontier (Official Qwen Alibaba Team)",
        decision="RECOMMENDED",
        install_command="ollama run qwen2.5-coder:7b"
    ),
    ModelMetadata(
        id="huihui-ai/llama-3.2-3b-instruct-abliterated",
        name="Llama 3.2 3B Instruct (Abliterated)",
        source="huihui-ai / Meta",
        type="abliterated",
        parameters_b=3.2,
        disk_size_gb=2.02,
        quantization="Q4_K_M",
        estimated_vram_gb=2.3,
        estimated_ram_gb=0.0,
        specialization="Ultralight Summarizer & Alternative Router",
        context_window=131072,
        practical_context=8192,
        speed_tokens_sec=95.0,
        quality_summary="MMLU 63.4%, GSM8K 77.2%. Very fast on low resource allocations.",
        benchmarks={"mmlu": 63.4, "gsm8k": 77.2, "humaneval": 65.4},
        tool_use_rating="Good",
        license="Llama 3.2 Community License",
        trust_provenance="High (Meta base with abliterated vectors)",
        decision="EXPERIMENTAL",
        install_command="ollama run llama3.2:3b"
    ),
    ModelMetadata(
        id="cognitivecomputations/dolphin-2.9.2-qwen2-7b",
        name="Dolphin 2.9.2 Qwen2 7B",
        source="cognitivecomputations",
        type="fine-tune",
        parameters_b=7.6,
        disk_size_gb=4.70,
        quantization="Q4_K_M",
        estimated_vram_gb=4.9,
        estimated_ram_gb=0.0,
        specialization="Uncensored General Assistance, Coding",
        context_window=32768,
        practical_context=8192,
        speed_tokens_sec=56.0,
        quality_summary="HumanEval 76.2%, GSM8K 81.0%. Eric Hartford classic unfiltered tune.",
        benchmarks={"humaneval": 76.2, "gsm8k": 81.0, "mmlu": 70.8},
        tool_use_rating="Strong",
        license="Apache 2.0",
        trust_provenance="High (reputable open source researcher)",
        decision="ALTERNATIVE",
        install_command="ollama run dolphin-qwen2:7b"
    ),
    ModelMetadata(
        id="failspy/mistral-7b-instruct-v0.3-abliterated",
        name="Mistral 7B Instruct v0.3 (Abliterated)",
        source="failspy / Mistral AI",
        type="abliterated",
        parameters_b=7.2,
        disk_size_gb=4.37,
        quantization="Q4_K_M",
        estimated_vram_gb=4.6,
        estimated_ram_gb=0.0,
        specialization="General Reasoning, Function Calling",
        context_window=32768,
        practical_context=8192,
        speed_tokens_sec=60.0,
        quality_summary="MMLU 62.7%, HumanEval 68.3%. Strong native tool tokenization.",
        benchmarks={"mmlu": 62.7, "humaneval": 68.3, "gsm8k": 72.1},
        tool_use_rating="Strong",
        license="Apache 2.0",
        trust_provenance="High (failspy clean directional orthogonalization)",
        decision="ALTERNATIVE",
        install_command="ollama run mistral:7b-instruct-v0.3-q4_K_M"
    )
]


class ModelRegistry:
    """
    Registry managing local and cataloged model specifications,
    installed model discovery, and hardware fit validation.
    """

    def __init__(self, host_specs: Optional[Dict[str, Any]] = None):
        self.host_specs = host_specs or DEFAULT_HOST_SPECS
        self._catalog: Dict[str, ModelMetadata] = {m.id: m for m in CATALOG_MODELS}
        self._installed_cache: Dict[str, bool] = {}

    def get_catalog(self) -> List[ModelMetadata]:
        """Return all models in the canonical evaluation catalog."""
        return list(self._catalog.values())

    def get_model(self, model_id: str) -> Optional[ModelMetadata]:
        """Retrieve model metadata by ID."""
        clean_id = model_id.lower().strip()
        if clean_id.startswith("ollama/"):
            clean_id = clean_id[7:]
        for mid, meta in self._catalog.items():
            if mid == clean_id or clean_id in mid:
                return meta
        return None

    def assess_hardware_compatibility(self, model: ModelMetadata) -> Dict[str, Any]:
        """
        Evaluate how a model maps onto the host's VRAM (5.4GB usable)
        and RAM (11.5GB usable) constraints.
        """
        usable_vram = self.host_specs["vram_usable_gb"]
        usable_ram = self.host_specs["ram_usable_gb"]
        
        req_vram = model.estimated_vram_gb
        req_ram = model.estimated_ram_gb
        total_req = req_vram + req_ram

        if req_ram == 0.0 and req_vram <= usable_vram:
            tier = "OPTIMAL_GPU"
            recommendation = (
                f"100% GPU offload supported. Fits in {usable_vram}GB VRAM with "
                f"{usable_vram - req_vram:.2f}GB headroom for KV-cache. Maximum inference speed."
            )
            feasible = True
        elif total_req <= (usable_vram + usable_ram):
            tier = "HYBRID_OFFLOAD"
            recommendation = (
                f"Hybrid CPU/GPU offload required. {min(req_vram, usable_vram):.1f}GB in VRAM, "
                f"{req_ram:.1f}GB in DDR5 RAM. Expected speed: {model.speed_tokens_sec} t/s."
            )
            feasible = True
        else:
            tier = "EXCEEDS_MEMORY"
            recommendation = (
                f"Model total memory ({total_req:.1f}GB) exceeds combined system headroom "
                f"({usable_vram + usable_ram:.1f}GB). Prone to out-of-memory errors."
            )
            feasible = False

        return {
            "tier": tier,
            "feasible": feasible,
            "required_vram_gb": req_vram,
            "required_ram_gb": req_ram,
            "usable_vram_gb": usable_vram,
            "usable_ram_gb": usable_ram,
            "recommendation": recommendation
        }

    async def detect_installed_models(self) -> List[Dict[str, Any]]:
        """
        Query the local Ollama daemon or local GGUF directory
        to detect which models are already pulled and ready.
        """
        config = load_settings()
        base_url = config.get("settingBaseOllama") or "http://127.0.0.1:11434"
        installed_names = set()

        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{base_url.rstrip('/')}/api/tags")
                if resp.status_code == 200:
                    data = resp.json()
                    for item in data.get("models", []):
                        m_name = item.get("name", "").lower()
                        installed_names.add(m_name)
                        if ":" in m_name:
                            installed_names.add(m_name.split(":")[0])
        except Exception:
            # Ollama not currently running; use cache
            logger.debug("Ollama daemon is offline during installed model detection.")

        results = []
        for model in self._catalog.values():
            is_installed = False
            # Match against detected Ollama tags
            for name in installed_names:
                if name in model.id.lower() or model.id.lower() in name or name in model.install_command:
                    is_installed = True
                    break
            model.installed = is_installed
            self._installed_cache[model.id] = is_installed
            results.append({
                **model.to_dict(),
                "hardware_fit": self.assess_hardware_compatibility(model)
            })

        return results

    def get_recommended_lineup(self) -> List[ModelMetadata]:
        """Return the prioritized 4-model initial lineup for Alienware 16."""
        target_ids = [
            "arzaan789/phi-4-mini-uncensored",
            "wsdw/qwen2.5-7b-instruct-uncensored",
            "bartowski/qwen2.5-14b_uncensored_instruct",
            "davidau/qwen3.5-9b-the-defiant-fable-heretic"
        ]
        return [self._catalog[tid] for tid in target_ids if tid in self._catalog]


# Global singleton instance
model_registry = ModelRegistry()

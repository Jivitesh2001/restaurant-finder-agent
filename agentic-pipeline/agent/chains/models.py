"""Model factory: routes ModelType to the correct LLM (all via Ollama OpenAI-compatible API)."""

from enum import Enum

from langchain_openai import ChatOpenAI

from agent.config import settings


class ModelType(str, Enum):
    ROUTER = "router"
    ORCHESTRATOR = "orchestrator"
    EXTRACTION = "extraction"
    SIMPLE = "simple"


# Mapping: ModelType → (base_url, model_name, temperature)
_MODEL_CONFIG: dict[ModelType, tuple[str, str, float]] = {
    ModelType.ROUTER: (settings.vllm_cpu_base_url, settings.vllm_cpu_model, 0.0),
    ModelType.ORCHESTRATOR: (settings.vllm_gpu_base_url, settings.vllm_gpu_model, 0.7),
    ModelType.EXTRACTION: (settings.vllm_cpu_base_url, settings.vllm_cpu_model, 0.1),
    ModelType.SIMPLE: (settings.vllm_cpu_base_url, settings.vllm_cpu_model, 0.5),
}


def get_model(model_type: ModelType) -> ChatOpenAI:
    """Return a ChatOpenAI pointed at the correct LLM endpoint."""
    base_url, model_name, temperature = _MODEL_CONFIG[model_type]
    return ChatOpenAI(
        base_url=base_url,
        model=model_name,
        api_key=settings.vllm_api_key,
        temperature=temperature,
        timeout=120,
        max_retries=2,
    )

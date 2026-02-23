"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration — all values come from env vars or .env file."""

    # ── Ollama (Orchestrator — GPU accelerated) ──
    vllm_gpu_base_url: str = "http://ollama:11434/v1"
    vllm_gpu_model: str = "qwen2.5:3b"
    vllm_gpu_port: int = 11434

    # ── Ollama (Router / Extraction / Simple — CPU) ──
    vllm_cpu_base_url: str = "http://ollama:11434/v1"
    vllm_cpu_model: str = "qwen2.5:0.5b"
    vllm_cpu_port: int = 11434

    # ── API key (ollama placeholder) ──
    vllm_api_key: str = "ollama"

    # ── PostgreSQL ──
    postgres_user: str = "agent"
    postgres_password: str = "agent-secret"
    postgres_db: str = "agent"
    postgres_port: int = 5432
    database_url: str = "postgresql://agent:agent-secret@postgres:5432/agent"

    # ── QdrantDB ──
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333

    # ── Langfuse ──
    langfuse_host: str = "http://langfuse:3000"
    langfuse_public_key: str = "pk-lf-local"
    langfuse_secret_key: str = "sk-lf-local"
    langfuse_enabled: bool = True

    # ── Agent ──
    agent_host: str = "0.0.0.0"
    agent_port: int = 8080
    log_level: str = "INFO"
    max_tool_calls: int = 8
    environment: str = "development"

    # ── Browser Service ──
    browser_service_url: str = "http://browser:8000"
    browser_timeout: int = 30

    # ── Embedding ──
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    @property
    def async_database_url(self) -> str:
        """Async connection string for AsyncPostgresSaver."""
        return self.database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    @property
    def sync_database_url(self) -> str:
        """Sync connection string (psycopg)."""
        url = self.database_url
        if "+asyncpg" in url:
            url = url.replace("+asyncpg", "")
        return url

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

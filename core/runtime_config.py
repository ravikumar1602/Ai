from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


@dataclass(slots=True)
class DatabaseSettings:
    postgres_dsn: str = os.getenv("JARVIS_POSTGRES_DSN", "postgresql+psycopg://jarvis:jarvis@localhost:5432/jarvis")
    redis_url: str = os.getenv("JARVIS_REDIS_URL", "redis://localhost:6379/0")
    qdrant_url: str = os.getenv("JARVIS_QDRANT_URL", "http://localhost:6333")
    qdrant_api_key: str | None = os.getenv("JARVIS_QDRANT_API_KEY")
    neo4j_uri: str = os.getenv("JARVIS_NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("JARVIS_NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("JARVIS_NEO4J_PASSWORD", "jarvis")
    kafka_bootstrap: str = os.getenv("JARVIS_KAFKA_BOOTSTRAP", "localhost:9092")


@dataclass(slots=True)
class ModelSettings:
    default_provider: str = os.getenv("JARVIS_MODEL_PROVIDER", "ollama")
    default_model: str = os.getenv("JARVIS_MODEL_NAME", "llama3.2")
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY")
    google_api_key: str | None = os.getenv("GOOGLE_API_KEY")
    deepseek_api_key: str | None = os.getenv("DEEPSEEK_API_KEY")
    qwen_api_key: str | None = os.getenv("QWEN_API_KEY")
    enabled_providers: List[str] = field(
        default_factory=lambda: [
            provider.strip()
            for provider in os.getenv(
                "JARVIS_ENABLED_MODELS",
                "ollama,gpt,claude,gemini,llama,deepseek,qwen",
            ).split(",")
            if provider.strip()
        ]
    )


@dataclass(slots=True)
class StreamingSettings:
    command_ws_port: int = int(os.getenv("JARVIS_COMMAND_WS_PORT", "8765"))
    thinking_ws_port: int = int(os.getenv("JARVIS_THINKING_WS_PORT", "8770"))
    token_stream_rate_hz: int = int(os.getenv("JARVIS_TOKEN_STREAM_RATE_HZ", "24"))


@dataclass(slots=True)
class RuntimeSettings:
    base_dir: Path = Path(os.getenv("JARVIS_BASE_DIR", "C:/JARVIS"))
    environment: str = os.getenv("JARVIS_ENV", "development")
    debug: bool = os.getenv("JARVIS_DEBUG", "true").lower() == "true"
    owner_name: str = os.getenv("OWNER_NAME", "Sir")
    wake_words: List[str] = field(
        default_factory=lambda: [
            phrase.strip().lower()
            for phrase in os.getenv("JARVIS_WAKE_WORDS", "hey jarvis,hey friday").split(",")
            if phrase.strip()
        ]
    )
    db: DatabaseSettings = field(default_factory=DatabaseSettings)
    models: ModelSettings = field(default_factory=ModelSettings)
    streaming: StreamingSettings = field(default_factory=StreamingSettings)

    @property
    def folders(self) -> Dict[str, Path]:
        return {
            "logs": self.base_dir / "logs",
            "memory": self.base_dir / "memory",
            "documents": self.base_dir / "documents",
            "knowledge": self.base_dir / "knowledge",
            "surveillance": self.base_dir / "surveillance",
        }


def load_runtime_settings() -> RuntimeSettings:
    settings = RuntimeSettings()
    for path in settings.folders.values():
        path.mkdir(parents=True, exist_ok=True)
    return settings

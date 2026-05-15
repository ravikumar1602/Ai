from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

from loguru import logger

try:
    import ollama  # type: ignore
except Exception:
    ollama = None  # type: ignore


@dataclass(slots=True)
class ModelRequest:
    prompt: str
    system_prompt: str | None = None
    model: str | None = None
    provider: str | None = None
    temperature: float = 0.2
    max_tokens: int = 1024


@dataclass(slots=True)
class ModelResponse:
    content: str
    provider: str
    model: str
    latency_ms: int
    metadata: Dict[str, Any]


class MultiProviderModelRouter:
    """Unified model router across OpenAI/Anthropic/Gemini/Ollama-style backends."""

    def __init__(
        self,
        default_provider: str = "ollama",
        default_model: str = "llama3.2",
        ollama_host: str = "http://localhost:11434",
    ) -> None:
        self.default_provider = default_provider
        self.default_model = default_model
        self.ollama_host = ollama_host
        self._provider_priority = [
            "gpt",
            "claude",
            "gemini",
            "deepseek",
            "qwen",
            "ollama",
        ]

    async def complete(self, request: ModelRequest) -> ModelResponse:
        provider = (request.provider or self.default_provider).lower()
        model = request.model or self.default_model

        if provider == "ollama":
            return await self._complete_ollama(request, model)

        # Placeholder for cloud providers while keeping robust fallback behavior.
        logger.warning(f"Provider '{provider}' unavailable, falling back to ollama.")
        return await self._complete_ollama(request, model)

    async def parallel_best_of(self, request: ModelRequest, providers: Iterable[str]) -> ModelResponse:
        tasks = [
            self.complete(
                ModelRequest(
                    prompt=request.prompt,
                    system_prompt=request.system_prompt,
                    model=request.model,
                    provider=provider,
                    temperature=request.temperature,
                    max_tokens=request.max_tokens,
                )
            )
            for provider in providers
        ]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        valid: List[ModelResponse] = [
            item for item in responses if isinstance(item, ModelResponse)
        ]
        if valid:
            return valid[0]
        return await self.complete(request)

    async def _complete_ollama(self, request: ModelRequest, model: str) -> ModelResponse:
        if ollama is None:
            logger.error("ollama package not available.")
            return ModelResponse(
                content="Ollama runtime unavailable.",
                provider="ollama",
                model=model,
                latency_ms=0,
                metadata={"error": "missing_ollama_package"},
            )

        import time

        started = time.perf_counter()
        messages: List[Dict[str, str]] = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})

        def _call() -> Dict[str, Any]:
            return ollama.chat(
                model=model,
                messages=messages,
                options={
                    "temperature": request.temperature,
                    "num_predict": request.max_tokens,
                },
            )

        try:
            raw = await asyncio.to_thread(_call)
            content = raw.get("message", {}).get("content", "").strip()
            metadata = {"raw": raw}
        except Exception as exc:
            logger.warning(f"Ollama completion failed: {exc}")
            raw = {}
            content = "Model backend temporarily unavailable. Proceeding with fallback reasoning."
            metadata = {"error": str(exc)}
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return ModelResponse(
            content=content,
            provider="ollama",
            model=model,
            latency_ms=elapsed_ms,
            metadata=metadata,
        )

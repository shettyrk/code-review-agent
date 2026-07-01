from __future__ import annotations

from app.core.settings import Settings
from app.providers.base import LlmProvider
from app.providers.heuristic_provider import HeuristicProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.openai_provider import OpenAIProvider


def build_provider(settings: Settings) -> LlmProvider:
    provider = settings.llm_provider.strip().lower()
    if provider in {"", "auto"}:
        if settings.openai_api_key:
            return OpenAIProvider(settings)
        return HeuristicProvider()
    if provider == "openai":
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when AI_REVIEW_LLM_PROVIDER=openai")
        return OpenAIProvider(settings)
    if provider == "ollama":
        return OllamaProvider(settings)
    if provider == "heuristic":
        return HeuristicProvider()
    raise ValueError(f"Unsupported AI_REVIEW_LLM_PROVIDER: {settings.llm_provider}")

import pytest

from app.core.settings import Settings
from app.providers.factory import build_provider
from app.providers.heuristic_provider import HeuristicProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.openai_provider import OpenAIProvider


def test_auto_provider_uses_heuristic_without_openai_key() -> None:
    provider = build_provider(Settings(_env_file=None, OPENAI_API_KEY=""))

    assert isinstance(provider, HeuristicProvider)


def test_auto_provider_uses_openai_when_key_exists() -> None:
    provider = build_provider(Settings(_env_file=None, OPENAI_API_KEY="test-key"))

    assert isinstance(provider, OpenAIProvider)


def test_explicit_ollama_provider() -> None:
    provider = build_provider(
        Settings(
            _env_file=None,
            AI_REVIEW_LLM_PROVIDER="ollama",
            OLLAMA_MODEL="llama3.1",
        )
    )

    assert isinstance(provider, OllamaProvider)


def test_explicit_openai_requires_key() -> None:
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        build_provider(Settings(_env_file=None, AI_REVIEW_LLM_PROVIDER="openai", OPENAI_API_KEY=""))


def test_unknown_provider_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        build_provider(Settings(_env_file=None, AI_REVIEW_LLM_PROVIDER="unknown"))

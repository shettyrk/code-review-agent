import pytest

from app.core.models import ReviewJob
from app.core.settings import Settings
from app.providers.ollama_provider import OllamaProvider


@pytest.mark.asyncio
async def test_ollama_provider_sends_json_chat_request(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    class MockResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"message": {"content": '{"summaryMarkdown":"Looks good.","riskLevel":"low"}'}}

    class MockClient:
        def __init__(self, timeout: float) -> None:
            calls["timeout"] = timeout

        async def __aenter__(self) -> "MockClient":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, json: dict) -> MockResponse:
            calls["url"] = url
            calls["json"] = json
            return MockResponse()

    monkeypatch.setattr("app.providers.ollama_provider.httpx.AsyncClient", MockClient)
    provider = OllamaProvider(
        Settings(
            _env_file=None,
            AI_REVIEW_LLM_PROVIDER="ollama",
            OLLAMA_BASE_URL="http://localhost:11434/",
            OLLAMA_MODEL="llama3.1",
            AI_REVIEW_LLM_MAX_OUTPUT_TOKENS=256,
            OLLAMA_TIMEOUT_SECONDS=30,
        )
    )
    job = ReviewJob(
        reviewRunId="run-1",
        repositoryId=1,
        repositoryFullName="owner/repo",
        installationId=1,
        pullRequestNumber=42,
        headSha="head",
        baseSha="base",
    )

    summary, risk = await provider.summarize(job, [], [], [], [])

    assert summary == "Looks good."
    assert risk == "low"
    assert calls["timeout"] == 30
    assert calls["url"] == "http://localhost:11434/api/chat"
    assert calls["json"]["model"] == "llama3.1"
    assert calls["json"]["format"] == "json"
    assert calls["json"]["stream"] is False
    assert calls["json"]["options"]["num_predict"] == 256

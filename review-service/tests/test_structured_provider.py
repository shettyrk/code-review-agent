from __future__ import annotations

from typing import Any

import pytest

from app.core.models import ChangedFile, ChangedHunk, ReviewJob
from app.core.settings import Settings
from app.providers.structured import StructuredJsonProvider


class FakeStructuredProvider(StructuredJsonProvider):
    def __init__(self, settings: Settings, responses: list[str]) -> None:
        super().__init__(settings)
        self.responses = responses
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def _complete_json(self, instructions: str, payload: dict[str, Any]) -> str:
        self.calls.append((instructions, payload))
        return self.responses.pop(0)


@pytest.mark.asyncio
async def test_analyze_file_builds_bounded_payload_and_validates_comments() -> None:
    provider = FakeStructuredProvider(
        Settings(
            _env_file=None,
            AI_REVIEW_LLM_INPUT_CHARS=8,
            AI_REVIEW_MAX_HUNKS_PER_FILE=1,
        ),
        [
            """
            {
              "comments": [
                {"path":"src/app.py","line":4,"body":"Check null handling.","severity":"high","category":"bug"},
                {"path":"src/app.py"},
                "not an object"
              ]
            }
            """,
        ],
    )
    file = ChangedFile(
        path="src/app.py",
        added_lines=[4],
        hunks=[
            ChangedHunk(source_start=1, source_length=1, target_start=4, target_length=1, added_lines=[4], raw="a"),
            ChangedHunk(source_start=5, source_length=1, target_start=8, target_length=1, added_lines=[8], raw="b"),
        ],
    )

    comments = await provider.analyze_file(_job(), file, "0123456789", {"issues": []})

    assert len(comments) == 1
    assert comments[0].body == "Check null handling."
    payload = provider.calls[0][1]
    assert payload["repository"] == "owner/repo"
    assert payload["pull_request"] == 7
    assert len(payload["changed_hunks"]) == 1
    assert payload["file_excerpt"] == "01234567\n\n/* truncated for review context */"


@pytest.mark.asyncio
async def test_summarize_defaults_invalid_risk_to_medium() -> None:
    provider = FakeStructuredProvider(
        Settings(_env_file=None),
        ['{"summaryMarkdown":"Reviewed.","riskLevel":"critical"}'],
    )

    summary, risk = await provider.summarize(_job(), [], [], [], [])

    assert summary == "Reviewed."
    assert risk == "medium"


@pytest.mark.asyncio
async def test_generate_test_suggestion_requires_body() -> None:
    provider = FakeStructuredProvider(Settings(_env_file=None), ['{"path":"src/app.py"}'])

    suggestion = await provider.generate_test_suggestion(_job(), ChangedFile(path="src/app.py"), "content")

    assert suggestion is None


def _job() -> ReviewJob:
    return ReviewJob(
        reviewRunId="run-1",
        repositoryId=1,
        repositoryFullName="owner/repo",
        installationId=1,
        pullRequestNumber=7,
        headSha="head",
        baseSha="base",
    )

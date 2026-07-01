from __future__ import annotations

from abc import abstractmethod
from typing import Any

from app.core.models import ChangedFile, ComplexityDelta, InlineComment, ReviewJob, TestSuggestion
from app.core.settings import Settings
from app.providers.base import LlmProvider
from app.providers.json_helpers import bounded_content, load_json_object

ANALYZE_FILE_INSTRUCTIONS = (
    "Find concrete review issues only in the changed lines. "
    "Return JSON with key comments: [{path,line,body,severity,category}]. "
    "Every comment must be actionable, specific, and attached to an added line."
)
TEST_SUGGESTION_INSTRUCTIONS = (
    "Generate one concise unit test suggestion for this changed production file. "
    "Return JSON with keys path, suggestedTestPath, body. "
    "The body must be a diff-style fenced code block and must not claim it was committed."
)
SUMMARY_INSTRUCTIONS = (
    "Write a concise PR-level review summary in plain English. "
    "Return JSON with keys summaryMarkdown and riskLevel. "
    "riskLevel must be low, medium, or high. Include TL;DR, risk, complexity, and tests."
)

VALID_RISK_LEVELS = {"low", "medium", "high"}


class StructuredJsonProvider(LlmProvider):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def analyze_file(
        self,
        job: ReviewJob,
        file: ChangedFile,
        file_content: str,
        static_analysis: dict[str, Any],
    ) -> list[InlineComment]:
        text = await self._complete_json(
            ANALYZE_FILE_INSTRUCTIONS,
            {
                "repository": job.repositoryFullName,
                "pull_request": job.pullRequestNumber,
                "file": file.model_dump(),
                "changed_hunks": _changed_hunks(file, self.settings.max_hunks_per_file),
                "static_analysis": static_analysis,
                "file_excerpt": bounded_content(file_content, self.settings.llm_input_char_limit),
            },
        )
        comments = load_json_object(text).get("comments", [])
        if not isinstance(comments, list):
            return []

        result: list[InlineComment] = []
        for item in comments:
            if not isinstance(item, dict):
                continue
            try:
                result.append(InlineComment(**item))
            except Exception:
                continue
        return result[:8]

    async def generate_test_suggestion(
        self,
        job: ReviewJob,
        file: ChangedFile,
        file_content: str,
    ) -> TestSuggestion | None:
        text = await self._complete_json(
            TEST_SUGGESTION_INSTRUCTIONS,
            {
                "repository": job.repositoryFullName,
                "file": file.model_dump(),
                "changed_hunks": _changed_hunks(file, self.settings.max_hunks_per_file),
                "file_excerpt": bounded_content(file_content, self.settings.llm_input_char_limit),
            },
        )
        data = load_json_object(text)
        if not data.get("body"):
            return None
        try:
            return TestSuggestion(**data)
        except Exception:
            return None

    async def summarize(
        self,
        job: ReviewJob,
        triaged_files: list[ChangedFile],
        comments: list[InlineComment],
        complexity_deltas: list[ComplexityDelta],
        test_suggestions: list[TestSuggestion],
    ) -> tuple[str, str]:
        text = await self._complete_json(
            SUMMARY_INSTRUCTIONS,
            {
                "repository": job.repositoryFullName,
                "pull_request": job.pullRequestNumber,
                "triage": [file.model_dump(exclude={"hunks"}) for file in triaged_files],
                "comments": [comment.model_dump() for comment in comments],
                "complexity_deltas": [delta.model_dump() for delta in complexity_deltas],
                "test_suggestions": [suggestion.model_dump() for suggestion in test_suggestions],
            },
        )
        data = load_json_object(text)
        summary = data.get("summaryMarkdown") or "No summary generated."
        risk = data.get("riskLevel") or "medium"
        if risk not in VALID_RISK_LEVELS:
            risk = "medium"
        return summary, risk

    @abstractmethod
    async def _complete_json(self, instructions: str, payload: dict[str, Any]) -> str:
        raise NotImplementedError


def _changed_hunks(file: ChangedFile, limit: int) -> list[dict[str, Any]]:
    return [hunk.model_dump() for hunk in file.hunks[:limit]]

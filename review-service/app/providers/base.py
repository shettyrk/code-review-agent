from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.core.models import ChangedFile, ComplexityDelta, InlineComment, ReviewJob, TestSuggestion


class LlmProvider(ABC):
    @abstractmethod
    async def analyze_file(
        self,
        job: ReviewJob,
        file: ChangedFile,
        file_content: str,
        static_analysis: dict[str, Any],
    ) -> list[InlineComment]:
        raise NotImplementedError

    @abstractmethod
    async def generate_test_suggestion(
        self,
        job: ReviewJob,
        file: ChangedFile,
        file_content: str,
    ) -> TestSuggestion | None:
        raise NotImplementedError

    @abstractmethod
    async def summarize(
        self,
        job: ReviewJob,
        triaged_files: list[ChangedFile],
        comments: list[InlineComment],
        complexity_deltas: list[ComplexityDelta],
        test_suggestions: list[TestSuggestion],
    ) -> tuple[str, str]:
        raise NotImplementedError


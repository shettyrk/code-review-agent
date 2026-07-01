from __future__ import annotations

from typing import Any

from app.core.models import ChangedFile, ComplexityDelta, InlineComment, ReviewJob, TestSuggestion
from app.providers.base import LlmProvider


class HeuristicProvider(LlmProvider):
    async def analyze_file(
        self,
        job: ReviewJob,
        file: ChangedFile,
        file_content: str,
        static_analysis: dict[str, Any],
    ) -> list[InlineComment]:
        comments: list[InlineComment] = []
        for issue in _flatten_static_issues(static_analysis):
            line = _issue_line(issue) or (file.added_lines[0] if file.added_lines else 1)
            if line not in file.added_lines and file.added_lines:
                line = min(file.added_lines, key=lambda item: abs(item - line))
            message = issue.get("message") or issue.get("text") or "Static analysis reported an issue."
            comments.append(
                InlineComment(
                    path=file.path,
                    line=line,
                    body=f"Static analysis flagged this changed line: {message}",
                    severity="medium",
                    category="static-analysis",
                )
            )
        return comments[:5]

    async def generate_test_suggestion(
        self,
        job: ReviewJob,
        file: ChangedFile,
        file_content: str,
    ) -> TestSuggestion | None:
        if not file.added_lines:
            return None
        return TestSuggestion(
            path=file.path,
            suggestedTestPath=_suggest_test_path(file.path),
            body=(
                "```diff\n"
                f"+ Add a focused unit test for the changed behavior in {file.path}.\n"
                "+ Cover the new branch and one failure/null input case.\n"
                "```"
            ),
        )

    async def summarize(
        self,
        job: ReviewJob,
        triaged_files: list[ChangedFile],
        comments: list[InlineComment],
        complexity_deltas: list[ComplexityDelta],
        test_suggestions: list[TestSuggestion],
    ) -> tuple[str, str]:
        deep = [file for file in triaged_files if file.review_depth == "deep"]
        skipped = [file for file in triaged_files if file.review_depth == "skip"]
        risk = "high" if comments or any(delta.delta >= 5 for delta in complexity_deltas) else "medium" if deep else "low"
        summary = [
            f"Risk level: **{risk.upper()}**",
            "",
            f"- Deep-reviewed files: {len(deep)}",
            f"- Skipped/generated/excluded files: {len(skipped)}",
            f"- Inline findings: {len(comments)}",
            f"- Complexity deltas: {len(complexity_deltas)}",
            f"- Test suggestions: {len(test_suggestions)}",
        ]
        if not comments:
            summary.append("- No blocking issue was found in changed lines by the configured checks.")
        return "\n".join(summary), risk


def _flatten_static_issues(static_analysis: dict[str, Any]) -> list[dict[str, Any]]:
    issues = static_analysis.get("issues") or []
    if not isinstance(issues, list):
        return []
    flattened: list[dict[str, Any]] = []
    for item in issues:
        if isinstance(item, dict) and isinstance(item.get("messages"), list):
            flattened.extend(msg for msg in item["messages"] if isinstance(msg, dict))
        elif isinstance(item, dict):
            flattened.append(item)
    return flattened


def _issue_line(issue: dict[str, Any]) -> int | None:
    for key in ("line", "row"):
        value = issue.get(key)
        if isinstance(value, int):
            return value
    location = issue.get("location")
    if isinstance(location, dict) and isinstance(location.get("row"), int):
        return location["row"]
    return None


def _suggest_test_path(path: str) -> str:
    if path.endswith(".py"):
        return "tests/test_" + path.rsplit("/", 1)[-1]
    if path.endswith(".java"):
        return path.replace("src/main/java", "src/test/java").replace(".java", "Test.java")
    if path.endswith((".ts", ".tsx", ".js", ".jsx")):
        stem, ext = path.rsplit(".", 1)
        return f"{stem}.test.{ext}"
    return path + ".test"


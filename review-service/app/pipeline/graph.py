from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.core.models import (
    ChangedFile,
    ComplexityDelta,
    InlineComment,
    RepoConfig,
    ReviewJob,
    ReviewResult,
    TestSuggestion,
)
from app.core.settings import Settings
from app.mcp_tools.tools import ReviewToolClient
from app.pipeline.complexity import compute_complexity_deltas
from app.pipeline.diff_parser import parse_unified_diff
from app.pipeline.file_policy import (
    deep_files,
    has_matching_test_change,
    is_test_file,
    normalize_comments,
    supports_complexity_analysis,
)
from app.pipeline.repo_config import parse_repo_config
from app.pipeline.triage import triage_files
from app.providers.base import LlmProvider


class ReviewState(TypedDict, total=False):
    job: ReviewJob
    diff: str
    files_metadata: list[dict[str, Any]]
    files: list[ChangedFile]
    config: RepoConfig
    comments: list[InlineComment]
    complexity_deltas: list[ComplexityDelta]
    test_suggestions: list[TestSuggestion]
    result: ReviewResult


class ReviewPipeline:
    def __init__(self, tools: ReviewToolClient, provider: LlmProvider, settings: Settings) -> None:
        self.tools = tools
        self.provider = provider
        self.settings = settings
        self.graph = self._build_graph()

    async def run(self, job: ReviewJob) -> ReviewResult:
        state = await self.graph.ainvoke({"job": job})
        return state["result"]

    def _build_graph(self):
        graph = StateGraph(ReviewState)
        graph.add_node("load_context", self._load_context)
        graph.add_node("triage", self._triage)
        graph.add_node("analysis", self._analysis)
        graph.add_node("complexity", self._complexity)
        graph.add_node("test_gen", self._test_gen)
        graph.add_node("summarize", self._summarize)
        graph.set_entry_point("load_context")
        graph.add_edge("load_context", "triage")
        graph.add_edge("triage", "analysis")
        graph.add_edge("analysis", "complexity")
        graph.add_edge("complexity", "test_gen")
        graph.add_edge("test_gen", "summarize")
        graph.add_edge("summarize", END)
        return graph.compile()

    async def _load_context(self, state: ReviewState) -> ReviewState:
        job = state["job"]
        diff = await self.tools.get_diff(job.reviewRunId)
        files_metadata = await self.tools.get_files(job.reviewRunId)
        config_content = await self.tools.get_repo_config(job.reviewRunId)
        config = parse_repo_config(config_content, self.settings)
        return {"diff": diff, "files_metadata": files_metadata, "config": config}

    async def _triage(self, state: ReviewState) -> ReviewState:
        files = parse_unified_diff(state["diff"], state.get("files_metadata"))
        triaged = triage_files(files, state["config"])
        return {"files": triaged}

    async def _analysis(self, state: ReviewState) -> ReviewState:
        job = state["job"]
        comments: list[InlineComment] = []
        for file in deep_files(state.get("files", [])):
            head_content = await self.tools.get_file_content(job.reviewRunId, file.path, "head")
            static_analysis = await self.tools.run_static_analysis(file.path, head_content)
            file_comments = await self.provider.analyze_file(job, file, head_content, static_analysis)
            comments.extend(normalize_comments(file, file_comments))
        return {"comments": comments}

    async def _complexity(self, state: ReviewState) -> ReviewState:
        job = state["job"]
        config = state["config"]
        deltas: list[ComplexityDelta] = []
        complexity_comments: list[InlineComment] = []
        for file in deep_files(state.get("files", [])):
            if not supports_complexity_analysis(file.path):
                continue
            try:
                base_content = await self.tools.get_file_content(job.reviewRunId, file.path, "base")
            except Exception:
                base_content = ""
            head_content = await self.tools.get_file_content(job.reviewRunId, file.path, "head")
            file_deltas = compute_complexity_deltas(file.path, base_content, head_content, file, config)
            deltas.extend(file_deltas)
            for delta in file_deltas:
                if delta.delta > 0:
                    complexity_comments.append(
                        InlineComment(
                            path=delta.path,
                            line=delta.line,
                            severity="medium" if delta.newComplexity < config.complexity_threshold + 5 else "high",
                            category="complexity",
                            body=(
                                f"`{delta.functionName}` now has cyclomatic complexity "
                                f"{delta.newComplexity} (was {delta.oldComplexity}). Consider extracting branches "
                                "or adding focused tests around the new paths."
                            ),
                        )
                    )
        return {
            "complexity_deltas": deltas,
            "comments": state.get("comments", []) + complexity_comments,
        }

    async def _test_gen(self, state: ReviewState) -> ReviewState:
        config = state["config"]
        if not config.enable_test_generation:
            return {"test_suggestions": []}

        changed_test_paths = {file.path for file in state["files"] if is_test_file(file.path)}
        suggestions: list[TestSuggestion] = []
        for file in deep_files(state.get("files", [])):
            if is_test_file(file.path) or has_matching_test_change(file.path, changed_test_paths):
                continue
            head_content = await self.tools.get_file_content(state["job"].reviewRunId, file.path, "head")
            suggestion = await self.provider.generate_test_suggestion(state["job"], file, head_content)
            if suggestion:
                suggestions.append(suggestion)
        return {"test_suggestions": suggestions[:10]}

    async def _summarize(self, state: ReviewState) -> ReviewState:
        summary, risk = await self.provider.summarize(
            state["job"],
            state["files"],
            state.get("comments", []),
            state.get("complexity_deltas", []),
            state.get("test_suggestions", []),
        )
        result = ReviewResult(
            summaryMarkdown=summary,
            riskLevel=risk,
            inlineComments=state.get("comments", []),
            complexityDeltas=state.get("complexity_deltas", []),
            testSuggestions=state.get("test_suggestions", []),
        )
        return {"result": result}

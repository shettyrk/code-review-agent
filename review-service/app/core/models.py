from __future__ import annotations

from pydantic import BaseModel, Field


class ReviewJob(BaseModel):
    reviewRunId: str
    repositoryId: int
    repositoryFullName: str
    installationId: int
    pullRequestNumber: int
    headSha: str
    baseSha: str


class ChangedHunk(BaseModel):
    source_start: int
    source_length: int
    target_start: int
    target_length: int
    added_lines: list[int]
    raw: str


class ChangedFile(BaseModel):
    path: str
    status: str = "modified"
    additions: int = 0
    deletions: int = 0
    hunks: list[ChangedHunk] = Field(default_factory=list)
    added_lines: list[int] = Field(default_factory=list)
    risk_score: int = 0
    risk_reason: str = ""
    review_depth: str = "skip"


class RepoConfig(BaseModel):
    exclude_paths: list[str] = Field(default_factory=list)
    complexity_threshold: int = 10
    max_deep_files: int = 30
    max_hunks_per_file: int = 20
    enable_test_generation: bool = True


class InlineComment(BaseModel):
    path: str
    line: int
    body: str
    severity: str = "medium"
    category: str = "bug"


class ComplexityDelta(BaseModel):
    path: str
    functionName: str
    oldComplexity: int
    newComplexity: int
    delta: int
    line: int


class TestSuggestion(BaseModel):
    path: str
    body: str
    suggestedTestPath: str | None = None


class ReviewResult(BaseModel):
    summaryMarkdown: str
    riskLevel: str
    inlineComments: list[InlineComment] = Field(default_factory=list)
    complexityDeltas: list[ComplexityDelta] = Field(default_factory=list)
    testSuggestions: list[TestSuggestion] = Field(default_factory=list)


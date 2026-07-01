from __future__ import annotations

from fnmatch import fnmatch
from pathlib import PurePosixPath

from app.core.models import ChangedFile, RepoConfig

GENERATED_PATTERNS = [
    "**/*.lock",
    "**/package-lock.json",
    "**/pnpm-lock.yaml",
    "**/yarn.lock",
    "**/dist/**",
    "**/build/**",
    "**/generated/**",
    "**/vendor/**",
]

CONFIG_EXTENSIONS = {".yml", ".yaml", ".json", ".toml", ".ini", ".properties", ".xml"}
TEST_HINTS = {"/test/", "/tests/", ".spec.", ".test.", "_test.", "Test.java"}
CORE_HINTS = {"/src/", "/app/", "/lib/", "/server/", "/backend/", "/service/"}
CODE_EXTENSIONS = {".py", ".java", ".js", ".jsx", ".ts", ".tsx", ".go", ".rb", ".php", ".cs", ".kt"}


def triage_files(files: list[ChangedFile], config: RepoConfig) -> list[ChangedFile]:
    triaged: list[ChangedFile] = []
    for file in files:
        score, depth, reason = score_file(file, config)
        triaged.append(file.model_copy(update={"risk_score": score, "review_depth": depth, "risk_reason": reason}))

    deep = [file for file in triaged if file.review_depth == "deep"]
    deep.sort(key=lambda item: item.risk_score, reverse=True)
    allowed = {file.path for file in deep[: config.max_deep_files]}

    limited: list[ChangedFile] = []
    for file in triaged:
        if file.review_depth == "deep" and file.path not in allowed:
            limited.append(
                file.model_copy(update={"review_depth": "shallow", "risk_reason": "beyond max_deep_files limit"})
            )
        else:
            limited.append(file)
    return limited


def score_file(file: ChangedFile, config: RepoConfig) -> tuple[int, str, str]:
    path = file.path
    if path == "/dev/null" or _matches_any(path, config.exclude_paths + GENERATED_PATTERNS):
        return 0, "skip", "excluded or generated"

    suffix = PurePosixPath(path).suffix
    changed_lines = file.additions + file.deletions
    is_test = any(hint in path for hint in TEST_HINTS)
    is_config = suffix in CONFIG_EXTENSIONS
    is_code = suffix in CODE_EXTENSIONS

    score = min(40, changed_lines // 5)
    reasons: list[str] = []

    if file.status in {"removed", "renamed"}:
        score += 10
        reasons.append(file.status)
    if any(hint in path for hint in CORE_HINTS):
        score += 20
        reasons.append("core path")
    if is_code:
        score += 25
        reasons.append("code")
    if is_test:
        score -= 20
        reasons.append("test-only")
    if is_config:
        score += 5
        reasons.append("config")
    if changed_lines > 200:
        score += 20
        reasons.append("large change")

    if not file.added_lines:
        return max(score, 0), "shallow", "no added lines"
    if is_test and score < 30:
        return max(score, 0), "shallow", ", ".join(reasons)
    if not is_code and score < 35:
        return max(score, 0), "shallow", ", ".join(reasons or ["low risk"])

    return max(score, 0), "deep", ", ".join(reasons or ["changed code"])


def _matches_any(path: str, patterns: list[str]) -> bool:
    return any(fnmatch(path, pattern) or fnmatch("/" + path, pattern) for pattern in patterns)


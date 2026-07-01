from __future__ import annotations

from collections.abc import Iterable

from app.core.models import ChangedFile, InlineComment
from app.pipeline.line_map import nearest_changed_line

COMPLEXITY_EXTENSIONS = (".py", ".java", ".js", ".jsx", ".ts", ".tsx", ".go", ".rb", ".php", ".cs", ".kt")
TEST_PATH_MARKERS = ("/test/", "/tests/", ".test.", ".spec.", "_test.")


def deep_files(files: Iterable[ChangedFile]) -> list[ChangedFile]:
    return [file for file in files if file.review_depth == "deep"]


def normalize_comments(file: ChangedFile, comments: Iterable[InlineComment]) -> list[InlineComment]:
    normalized: list[InlineComment] = []
    for comment in comments:
        if comment.path != file.path:
            continue
        line = nearest_changed_line(file, comment.line)
        if line is None:
            continue
        normalized.append(comment.model_copy(update={"line": line}))
    return normalized


def supports_complexity_analysis(path: str) -> bool:
    return path.endswith(COMPLEXITY_EXTENSIONS)


def is_test_file(path: str) -> bool:
    lowered = "/" + path.lower().lstrip("/")
    return any(marker in lowered for marker in TEST_PATH_MARKERS)


def has_matching_test_change(path: str, changed_test_paths: set[str]) -> bool:
    stem = path.rsplit(".", 1)[0].rsplit("/", 1)[-1].lower()
    return any(stem in test_path.lower() for test_path in changed_test_paths)

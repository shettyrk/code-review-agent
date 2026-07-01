from app.core.models import ChangedFile, InlineComment
from app.pipeline.file_policy import (
    deep_files,
    has_matching_test_change,
    is_test_file,
    normalize_comments,
    supports_complexity_analysis,
)


def test_deep_files_returns_only_deep_review_targets() -> None:
    files = [
        ChangedFile(path="src/app.py", review_depth="deep"),
        ChangedFile(path="README.md", review_depth="shallow"),
        ChangedFile(path="dist/app.js", review_depth="skip"),
    ]

    assert [file.path for file in deep_files(files)] == ["src/app.py"]


def test_normalize_comments_filters_paths_and_moves_to_changed_line() -> None:
    file = ChangedFile(path="src/app.py", added_lines=[10, 15])
    comments = [
        InlineComment(path="src/app.py", line=13, body="Attach to changed line."),
        InlineComment(path="src/other.py", line=13, body="Wrong file."),
    ]

    normalized = normalize_comments(file, comments)

    assert len(normalized) == 1
    assert normalized[0].line == 15
    assert normalized[0].body == "Attach to changed line."


def test_normalize_comments_drops_comments_without_changed_lines() -> None:
    file = ChangedFile(path="src/app.py", added_lines=[])

    assert normalize_comments(file, [InlineComment(path="src/app.py", line=1, body="No anchor.")]) == []


def test_path_policy_helpers() -> None:
    assert supports_complexity_analysis("src/app.tsx")
    assert not supports_complexity_analysis("docs/notes.md")
    assert is_test_file("src/app.test.ts")
    assert is_test_file("tests/test_app.py")
    assert has_matching_test_change("src/payment/service.py", {"tests/test_service.py"})
    assert not has_matching_test_change("src/payment/service.py", {"tests/test_controller.py"})

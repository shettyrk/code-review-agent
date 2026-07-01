from app.core.models import ChangedFile, RepoConfig
from app.pipeline.triage import triage_files


def test_triage_skips_generated_and_deep_reviews_core_code() -> None:
    files = [
        ChangedFile(path="vendor/generated/client.ts", additions=100, deletions=1, added_lines=[1]),
        ChangedFile(path="src/payment/service.py", additions=20, deletions=5, added_lines=[10, 11]),
    ]

    triaged = triage_files(files, RepoConfig(exclude_paths=["vendor/**"]))

    assert triaged[0].review_depth == "skip"
    assert triaged[1].review_depth == "deep"


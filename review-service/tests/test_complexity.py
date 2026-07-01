from app.core.models import ChangedFile, RepoConfig
from app.pipeline.complexity import compute_complexity_deltas


def test_complexity_delta_uses_static_analysis() -> None:
    base = """def decide(value):
    if value:
        return 1
    return 0
"""
    head = """def decide(value):
    if value is None:
        return 0
    if value > 10:
        return 10
    if value > 0:
        return 1
    return 0
"""

    deltas = compute_complexity_deltas(
        "service.py",
        base,
        head,
        ChangedFile(path="service.py", added_lines=[2, 4, 6]),
        RepoConfig(complexity_threshold=2),
    )

    assert deltas
    assert deltas[0].newComplexity > deltas[0].oldComplexity


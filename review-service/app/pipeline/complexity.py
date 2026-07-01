from __future__ import annotations

import lizard

from app.core.models import ChangedFile, ComplexityDelta, RepoConfig


def compute_complexity_deltas(
    path: str,
    base_content: str,
    head_content: str,
    file: ChangedFile,
    config: RepoConfig,
) -> list[ComplexityDelta]:
    base = _analyze(path, base_content)
    head = _analyze(path, head_content)
    deltas: list[ComplexityDelta] = []

    for name, new_fn in head.items():
        old_fn = base.get(name)
        old_complexity = old_fn["complexity"] if old_fn else 0
        new_complexity = new_fn["complexity"]
        delta = new_complexity - old_complexity
        if new_complexity < config.complexity_threshold and delta <= 2:
            continue
        line = _nearest_line(file.added_lines, new_fn["line"])
        if line is None:
            continue
        deltas.append(
            ComplexityDelta(
                path=path,
                functionName=name,
                oldComplexity=old_complexity,
                newComplexity=new_complexity,
                delta=delta,
                line=line,
            )
        )
    return deltas


def _analyze(path: str, content: str) -> dict[str, dict[str, int]]:
    try:
        result = lizard.analyze_file.analyze_source_code(path, content)
    except Exception:
        return {}
    functions: dict[str, dict[str, int]] = {}
    for fn in result.function_list:
        functions[fn.long_name] = {
            "complexity": int(fn.cyclomatic_complexity),
            "line": int(fn.start_line),
        }
    return functions


def _nearest_line(added_lines: list[int], requested: int) -> int | None:
    if not added_lines:
        return None
    if requested in added_lines:
        return requested
    return min(added_lines, key=lambda line: abs(line - requested))


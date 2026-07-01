from __future__ import annotations

from app.core.models import ChangedFile


def nearest_changed_line(file: ChangedFile, requested_line: int | None) -> int | None:
    if not file.added_lines:
        return None
    if requested_line in file.added_lines:
        return requested_line
    if requested_line is None:
        return file.added_lines[0]
    return min(file.added_lines, key=lambda line: abs(line - requested_line))


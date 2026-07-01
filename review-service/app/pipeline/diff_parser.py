from __future__ import annotations

from unidiff import PatchSet

from app.core.models import ChangedFile, ChangedHunk


def parse_unified_diff(diff_text: str, files_metadata: list[dict] | None = None) -> list[ChangedFile]:
    metadata = {item.get("filename"): item for item in files_metadata or []}
    patch = PatchSet(diff_text.splitlines(keepends=True))
    changed_files: list[ChangedFile] = []

    for patched_file in patch:
        path = _clean_path(patched_file.target_file)
        meta = metadata.get(path, {})
        hunks: list[ChangedHunk] = []
        added_lines: list[int] = []
        for hunk in patched_file:
            hunk_added: list[int] = []
            for line in hunk:
                if line.is_added:
                    hunk_added.append(line.target_line_no)
                    added_lines.append(line.target_line_no)
            hunks.append(
                ChangedHunk(
                    source_start=hunk.source_start,
                    source_length=hunk.source_length,
                    target_start=hunk.target_start,
                    target_length=hunk.target_length,
                    added_lines=hunk_added,
                    raw=str(hunk),
                )
            )

        changed_files.append(
            ChangedFile(
                path=path,
                status=meta.get("status", "modified"),
                additions=int(meta.get("additions", len(added_lines)) or 0),
                deletions=int(meta.get("deletions", 0) or 0),
                hunks=hunks,
                added_lines=sorted(set(added_lines)),
            )
        )
    return changed_files


def _clean_path(path: str) -> str:
    if path.startswith("a/") or path.startswith("b/"):
        return path[2:]
    if path == "/dev/null":
        return path
    return path


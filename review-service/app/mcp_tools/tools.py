from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from app.core.backend_client import BackendClient
from app.core.settings import get_settings


class ReviewToolClient:
    def __init__(self, backend: BackendClient | None = None) -> None:
        self.backend = backend or BackendClient()

    async def get_diff(self, review_run_id: str) -> str:
        return await self.backend.get_text(f"/internal/review-runs/{review_run_id}/context/diff")

    async def get_files(self, review_run_id: str) -> list[dict[str, Any]]:
        value = await self.backend.get_json(f"/internal/review-runs/{review_run_id}/context/files")
        return list(value) if isinstance(value, list) else []

    async def get_repo_config(self, review_run_id: str) -> str:
        value = await self.backend.get_json(f"/internal/review-runs/{review_run_id}/context/repo-config")
        if isinstance(value, dict):
            return str(value.get("content", ""))
        return ""

    async def get_file_content(self, review_run_id: str, path: str, ref: str = "head") -> str:
        return await self.backend.get_text(
            f"/internal/review-runs/{review_run_id}/context/file",
            params={"path": path, "ref": ref},
        )

    async def get_file_history(self, review_run_id: str, path: str) -> Any:
        return await self.backend.get_json(
            f"/internal/review-runs/{review_run_id}/context/history",
            params={"path": path},
        )

    async def search_repo_symbol(self, review_run_id: str, symbol: str) -> Any:
        return await self.backend.get_json(
            f"/internal/review-runs/{review_run_id}/context/search",
            params={"symbol": symbol},
        )

    async def run_static_analysis(self, path: str, content: str) -> dict[str, Any]:
        return await asyncio.to_thread(_run_static_analysis_sync, path, content)


def _run_static_analysis_sync(path: str, content: str) -> dict[str, Any]:
    suffix = Path(path).suffix
    with tempfile.TemporaryDirectory(prefix="ai-review-lint-") as tmp:
        workdir = Path(tmp)
        target = workdir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        if suffix == ".py":
            return _run_ruff(workdir, target)
        if suffix in {".js", ".jsx", ".ts", ".tsx"}:
            return _run_eslint(workdir, target)
        if suffix == ".java":
            return _run_checkstyle_or_javac(workdir, target)
        return {"status": "not_applicable", "tool": None, "issues": []}


def _run_ruff(workdir: Path, target: Path) -> dict[str, Any]:
    if not shutil.which("ruff"):
        return {"status": "not_available", "tool": "ruff", "issues": []}
    result = subprocess.run(
        ["ruff", "check", "--output-format=json", str(target)],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    issues = json.loads(result.stdout or "[]")
    return {"status": "ok" if result.returncode in {0, 1} else "error", "tool": "ruff", "issues": issues}


def _run_eslint(workdir: Path, target: Path) -> dict[str, Any]:
    eslint = shutil.which("eslint")
    if not eslint:
        return {"status": "not_available", "tool": "eslint", "issues": []}
    result = subprocess.run(
        [eslint, "--format", "json", str(target)],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    try:
        issues = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        issues = [{"message": result.stderr.strip()}]
    return {"status": "ok" if result.returncode in {0, 1} else "error", "tool": "eslint", "issues": issues}


def _run_checkstyle_or_javac(workdir: Path, target: Path) -> dict[str, Any]:
    settings = get_settings()
    checkstyle = shutil.which("checkstyle")
    if checkstyle and settings.checkstyle_config:
        result = subprocess.run(
            [checkstyle, "-c", settings.checkstyle_config, str(target)],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
        return {
            "status": "ok" if result.returncode in {0, 1} else "error",
            "tool": "checkstyle",
            "issues": _parse_checkstyle_text(result.stdout + result.stderr),
        }

    javac = shutil.which("javac")
    if not javac:
        return {"status": "not_available", "tool": "checkstyle_or_javac", "issues": []}
    result = subprocess.run(
        [javac, "-Xlint", str(target)],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=45,
        check=False,
    )
    return {
        "status": "ok" if result.returncode == 0 else "error",
        "tool": "javac",
        "issues": [{"message": line} for line in (result.stderr + result.stdout).splitlines() if line.strip()],
    }


def _parse_checkstyle_text(output: str) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    for line in output.splitlines():
        if line.strip():
            issues.append({"message": line.strip()})
    return issues


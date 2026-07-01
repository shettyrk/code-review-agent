from __future__ import annotations

from fastapi import APIRouter

from app.core.models import ReviewJob
from app.core.settings import get_settings
from app.mcp_tools.tools import ReviewToolClient
from app.pipeline.graph import ReviewPipeline
from app.providers.factory import build_provider

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/api/review")
async def review(job: ReviewJob) -> dict:
    settings = get_settings()
    pipeline = ReviewPipeline(
        tools=ReviewToolClient(),
        provider=build_provider(settings),
        settings=settings,
    )
    result = await pipeline.run(job)
    return result.model_dump(mode="json")


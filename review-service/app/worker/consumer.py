from __future__ import annotations

import asyncio
import logging

import redis.asyncio as redis

from app.core.backend_client import BackendClient
from app.core.models import ReviewJob
from app.core.settings import Settings, get_settings
from app.mcp_tools.tools import ReviewToolClient
from app.pipeline.graph import ReviewPipeline
from app.providers.factory import build_provider

log = logging.getLogger(__name__)


class ReviewWorker:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.redis = redis.from_url(self.settings.redis_url, decode_responses=True)
        self.backend = BackendClient()
        self.pipeline = ReviewPipeline(
            tools=ReviewToolClient(self.backend),
            provider=build_provider(self.settings),
            settings=self.settings,
        )
        self._stopping = asyncio.Event()

    async def run_forever(self) -> None:
        log.info("Review worker consuming queue %s", self.settings.queue_name)
        while not self._stopping.is_set():
            item = await self.redis.blpop(self.settings.queue_name, timeout=5)
            if item is None:
                continue
            _, payload = item
            await self.handle_payload(payload)

    async def stop(self) -> None:
        self._stopping.set()
        await self.redis.aclose()

    async def handle_payload(self, payload: str) -> None:
        job = ReviewJob.model_validate_json(payload)
        log.info("Starting review run %s for %s#%s", job.reviewRunId, job.repositoryFullName, job.pullRequestNumber)
        try:
            result = await self.pipeline.run(job)
            await self.backend.post_json(
                f"/internal/review-runs/{job.reviewRunId}/results",
                result.model_dump(mode="json"),
            )
            log.info("Completed review run %s", job.reviewRunId)
        except Exception as exc:
            log.exception("Review run %s failed", job.reviewRunId)
            await self.backend.post_json(
                f"/internal/review-runs/{job.reviewRunId}/failure",
                {"reason": str(exc)[:4000]},
            )


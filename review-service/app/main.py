from __future__ import annotations

import asyncio
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.settings import get_settings
from app.worker.consumer import ReviewWorker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(title="AI Review Service", version="0.1.0")
app.include_router(router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

worker: ReviewWorker | None = None
worker_task: asyncio.Task | None = None


@app.on_event("startup")
async def startup() -> None:
    global worker, worker_task
    settings = get_settings()
    if settings.worker_enabled:
        worker = ReviewWorker(settings)
        worker_task = asyncio.create_task(worker.run_forever())


@app.on_event("shutdown")
async def shutdown() -> None:
    if worker:
        await worker.stop()
    if worker_task:
        worker_task.cancel()


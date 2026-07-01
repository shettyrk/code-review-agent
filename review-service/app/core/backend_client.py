from __future__ import annotations

import httpx

from app.core.settings import get_settings


class BackendClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _headers(self) -> dict[str, str]:
        return {"X-Internal-Token": self.settings.internal_token}

    async def get_text(self, path: str, params: dict[str, str] | None = None) -> str:
        async with httpx.AsyncClient(base_url=self.settings.backend_url, timeout=60.0) as client:
            response = await client.get(path, params=params, headers=self._headers())
            response.raise_for_status()
            return response.text

    async def get_json(self, path: str, params: dict[str, str] | None = None) -> object:
        async with httpx.AsyncClient(base_url=self.settings.backend_url, timeout=60.0) as client:
            response = await client.get(path, params=params, headers=self._headers())
            response.raise_for_status()
            return response.json()

    async def post_json(self, path: str, payload: object) -> object:
        async with httpx.AsyncClient(base_url=self.settings.backend_url, timeout=60.0) as client:
            response = await client.post(path, json=payload, headers=self._headers())
            response.raise_for_status()
            return response.json()


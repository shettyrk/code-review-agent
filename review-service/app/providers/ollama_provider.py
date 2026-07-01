from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.settings import Settings
from app.providers.structured import StructuredJsonProvider


class OllamaProvider(StructuredJsonProvider):
    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.base_url = settings.ollama_base_url.rstrip("/")

    async def _complete_json(self, instructions: str, payload: dict[str, Any]) -> str:
        request = {
            "model": self.settings.ollama_model,
            "messages": [
                {
                    "role": "system",
                    "content": instructions + " Return only valid JSON without markdown fences.",
                },
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.2,
                "num_predict": self.settings.llm_max_output_tokens,
            },
        }
        async with httpx.AsyncClient(timeout=self.settings.ollama_timeout_seconds) as client:
            response = await client.post(f"{self.base_url}/api/chat", json=request)
            response.raise_for_status()
        data = response.json()
        message = data.get("message")
        if isinstance(message, dict) and isinstance(message.get("content"), str):
            return message["content"]
        if isinstance(data.get("response"), str):
            return data["response"]
        return "{}"

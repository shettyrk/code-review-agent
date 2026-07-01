from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.core.settings import Settings
from app.providers.structured import StructuredJsonProvider


class OpenAIProvider(StructuredJsonProvider):
    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def _complete_json(self, instructions: str, payload: dict[str, Any]) -> str:
        response = await self.client.responses.create(
            model=self.settings.openai_model,
            instructions=instructions,
            input=json.dumps(payload, ensure_ascii=False),
            max_output_tokens=self.settings.llm_max_output_tokens,
            temperature=0.2,
            store=False,
            truncation="auto",
        )
        return getattr(response, "output_text", "") or "{}"

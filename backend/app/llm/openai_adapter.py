"""OpenAI adapter for LLM enrichment."""

import json
import logging
from typing import Optional

from app.config import settings
from app.llm.base import ENRICHMENT_PROMPT, FileEnrichment, LLMProvider

logger = logging.getLogger(__name__)


class OpenAIAdapter(LLMProvider):
    """Uses the OpenAI Python SDK (chat completions) for enrichment."""

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        from openai import AsyncOpenAI

        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY must be set to use OpenAI provider")
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = model

    async def enrich_file(
        self, file_path: str, source_code: str,
    ) -> Optional[FileEnrichment]:
        prompt = ENRICHMENT_PROMPT.format(
            file_path=file_path,
            source_code=source_code[:8000],
        )
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.1,
            )
            text = response.choices[0].message.content.strip()
            data = json.loads(text)
            return FileEnrichment(**data)
        except Exception as exc:
            logger.warning("OpenAI enrichment failed for %s: %s", file_path, exc)
            return None

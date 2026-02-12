"""Gemini (Google Generative AI) adapter for LLM enrichment."""

import json
import logging
from typing import Optional

from app.config import settings
from app.llm.base import ENRICHMENT_PROMPT, FileEnrichment, LLMProvider

logger = logging.getLogger(__name__)


class GeminiAdapter(LLMProvider):
    """Uses google-generativeai SDK to call Gemini models."""

    def __init__(self) -> None:
        import google.generativeai as genai

        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY must be set to use Gemini provider")
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self._model = genai.GenerativeModel("gemini-1.5-flash")

    async def enrich_file(
        self, file_path: str, source_code: str,
    ) -> Optional[FileEnrichment]:
        prompt = ENRICHMENT_PROMPT.format(
            file_path=file_path,
            source_code=source_code[:8000],  # truncate to avoid token limits
        )
        try:
            response = await self._model.generate_content_async(prompt)
            text = response.text.strip()
            # Strip markdown code fences if present
            if text.startswith("```"):
                text = text.split("\n", 1)[1]
                text = text.rsplit("```", 1)[0]
            data = json.loads(text)
            return FileEnrichment(**data)
        except Exception as exc:
            logger.warning("Gemini enrichment failed for %s: %s", file_path, exc)
            return None

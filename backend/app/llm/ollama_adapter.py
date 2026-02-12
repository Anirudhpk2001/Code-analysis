"""Ollama (local LLM) adapter for enrichment."""

import json
import logging
from typing import Optional

import httpx

from app.config import settings
from app.llm.base import ENRICHMENT_PROMPT, FileEnrichment, LLMProvider

logger = logging.getLogger(__name__)


class OllamaAdapter(LLMProvider):
    """Calls a locally running Ollama instance for LLM enrichment."""

    def __init__(self, model: str | None = None) -> None:
        self._base_url = settings.OLLAMA_BASE_URL
        self._model = model or settings.OLLAMA_MODEL

    async def enrich_file(
        self, file_path: str, source_code: str,
    ) -> Optional[FileEnrichment]:
        prompt = ENRICHMENT_PROMPT.format(
            file_path=file_path,
            source_code=source_code[:8000],
        )
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(
                    f"{self._base_url}/api/generate", json=payload,
                )
                resp.raise_for_status()
                text = resp.json().get("response", "").strip()
                data = json.loads(text)
                return FileEnrichment(**data)
        except Exception as exc:
            logger.warning("Ollama enrichment failed for %s: %s", file_path, exc)
            return None

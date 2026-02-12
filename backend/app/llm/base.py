"""Abstract base and Pydantic schema for LLM enrichment."""

from abc import ABC, abstractmethod
from pydantic import BaseModel
from typing import Optional


class FileEnrichment(BaseModel):
    """Validated LLM output for a single file."""
    summary: str = ""
    function_descriptions: dict[str, str] = {}   # function_name -> description
    architectural_role: str = ""


class LLMProvider(ABC):
    """Interface for LLM enrichment adapters."""

    @abstractmethod
    async def enrich_file(
        self, file_path: str, source_code: str,
    ) -> Optional[FileEnrichment]:
        """
        Analyse a source file and return structured enrichment.
        Returns None if the LLM response is invalid or cannot be parsed.
        """
        ...


# ── Shared prompt template ──────────────────────────────────────────────────

ENRICHMENT_PROMPT = """You are a code analysis assistant. Analyse the following source file and return a JSON object with exactly these keys:

- "summary": A 1-3 sentence description of what this file does.
- "function_descriptions": An object mapping each function/method name to a 1-sentence description.
- "architectural_role": One of: "entrypoint", "model", "service", "utility", "config", "test", "interface", "controller", "data_access", "other".

Respond ONLY with valid JSON. No markdown, no explanation.

File path: {file_path}

```
{source_code}
```
"""

"""Analysis orchestrator — ties together providers, parsers, LLM, and DB."""

import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.crud import create_analysis, create_file
from app.db.models import FunctionCall, Import, Function, Class, Instance
from app.llm.base import LLMProvider
from app.parsers.base import CodeParser
from app.parsers.python_parser import PythonParser
from app.parsers.js_ts_parser import JsTsParser
from app.providers.base import RepoProvider
from app.providers.github_provider import GitHubProvider
from app.providers.local_provider import LocalProvider

logger = logging.getLogger(__name__)

# Registry of parsers by file extension
_js_ts = JsTsParser()
_PARSERS: dict[str, CodeParser] = {
    ".py": PythonParser(),
    ".js": _js_ts,
    ".jsx": _js_ts,
    ".ts": _js_ts,
    ".tsx": _js_ts,
}


def _get_llm_provider(provider_name: str | None) -> Optional[LLMProvider]:
    """Factory for LLM adapters."""
    if not provider_name:
        return None
    name = provider_name.lower()
    if name == "gemini":
        from app.llm.gemini_adapter import GeminiAdapter
        return GeminiAdapter()
    elif name == "ollama":
        from app.llm.ollama_adapter import OllamaAdapter
        return OllamaAdapter()
    elif name == "openai":
        from app.llm.openai_adapter import OpenAIAdapter
        return OpenAIAdapter()
    else:
        raise ValueError(f"Unknown LLM provider: {provider_name}")


def _detect_source(source: str) -> tuple[str, RepoProvider]:
    """Determine if source is a GitHub URL or local path and return the provider."""
    stripped = source.strip()
    if "github.com" in stripped:
        return "github", GitHubProvider(stripped)
    else:
        return "local", LocalProvider(stripped)


class AnalysisOrchestrator:
    """Coordinates the full analysis pipeline."""

    async def analyze(
        self,
        session: AsyncSession,
        source: str,
        use_llm: bool = False,
        llm_provider_name: str | None = None,
    ) -> int:
        """
        Run a full analysis and persist results.
        Returns the analysis ID.
        """
        source_type, provider = _detect_source(source)
        llm: Optional[LLMProvider] = None

        if use_llm:
            llm = _get_llm_provider(llm_provider_name or settings.LLM_PROVIDER)

        # Create the analysis record
        analysis = await create_analysis(session, source_type, source)
        file_count = 0

        async for file_content in provider.get_files():
            ext = "." + file_content.name.rsplit(".", 1)[-1] if "." in file_content.name else ""
            parser = _PARSERS.get(ext.lower())

            # Determine language
            language = {
                ".py": "python", ".js": "javascript", ".jsx": "javascript",
                ".ts": "typescript", ".tsx": "typescript",
                ".java": "java", ".go": "go", ".rs": "rust", ".rb": "ruby",
                ".c": "c", ".cpp": "cpp", ".h": "c", ".hpp": "cpp",
                ".cs": "csharp", ".kt": "kotlin", ".swift": "swift",
                ".scala": "scala", ".html": "html", ".css": "css",
                ".scss": "scss", ".json": "json", ".yaml": "yaml",
                ".yml": "yaml", ".toml": "toml", ".md": "markdown",
                ".sql": "sql", ".sh": "shell", ".bat": "batch",
            }.get(ext.lower())

            # Create file record
            file_record = await create_file(
                session,
                analysis_id=analysis.id,
                file_name=file_content.name,
                file_path=file_content.path,
                language=language,
            )

            # Parse if we have a parser for this extension
            if parser:
                result = parser.parse(file_content.content, file_content.path)

                # Persist imports
                for imp in result.imports:
                    session.add(Import(
                        file_id=file_record.id,
                        module_name=imp.module_name,
                        alias=imp.alias,
                        line_number=imp.line_number,
                    ))

                # Persist functions
                for func in result.functions:
                    session.add(Function(
                        file_id=file_record.id,
                        name=func.name,
                        line_number=func.line_number,
                        arguments=func.arguments,
                        is_method=func.is_method,
                    ))

                # Persist classes
                for cls in result.classes:
                    session.add(Class(
                        file_id=file_record.id,
                        name=cls.name,
                        line_number=cls.line_number,
                        methods=cls.methods,
                    ))

                # Persist instances
                for inst in result.instances:
                    session.add(Instance(
                        file_id=file_record.id,
                        class_name=inst.class_name,
                        variable_name=inst.variable_name,
                        line_number=inst.line_number,
                    ))

                # Persist function calls
                for call in result.function_calls:
                    session.add(FunctionCall(
                        file_id=file_record.id,
                        function_name=call.function_name,
                        line_number=call.line_number,
                    ))

            # LLM enrichment (optional)
            if llm and language:
                enrichment = await llm.enrich_file(file_content.path, file_content.content)
                if enrichment:
                    file_record.summary = enrichment.summary
                    file_record.architectural_role = enrichment.architectural_role
                    # Update function descriptions
                    if enrichment.function_descriptions:
                        for func_model in await session.run_sync(
                            lambda s: list(file_record.functions)
                        ):
                            desc = enrichment.function_descriptions.get(func_model.name)
                            if desc:
                                func_model.description = desc

            file_count += 1

        await session.commit()
        logger.info("Analysis %d complete: %d files processed", analysis.id, file_count)
        return analysis.id

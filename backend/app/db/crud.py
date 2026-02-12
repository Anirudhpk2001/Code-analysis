"""CRUD helpers for async database operations."""

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Analysis, File, Function, Class

logger = logging.getLogger(__name__)


# ── Analysis ────────────────────────────────────────────────────────────────

async def create_analysis(session: AsyncSession, source_type: str, source_url: str) -> Analysis:
    analysis = Analysis(source_type=source_type, source_url=source_url)
    session.add(analysis)
    await session.flush()
    logger.info("Created analysis #%d (type=%s, source=%s)", analysis.id, source_type, source_url)
    return analysis


# ── File ────────────────────────────────────────────────────────────────────

async def create_file(session: AsyncSession, **kwargs) -> File:
    file = File(**kwargs)
    session.add(file)
    await session.flush()
    logger.debug("Created file record #%d: %s", file.id, kwargs.get('file_path', '?'))
    return file


async def get_files_by_analysis(session: AsyncSession, analysis_id: int) -> list[File]:
    logger.debug("Querying files for analysis #%d", analysis_id)
    result = await session.execute(
        select(File).where(File.analysis_id == analysis_id).order_by(File.file_path)
    )
    files = list(result.scalars().all())
    logger.debug("Found %d files for analysis #%d", len(files), analysis_id)
    return files


async def get_file_by_id(session: AsyncSession, file_id: int) -> File | None:
    result = await session.execute(
        select(File)
        .options(
            selectinload(File.imports),
            selectinload(File.functions),
            selectinload(File.classes),
            selectinload(File.instances),
            selectinload(File.function_calls),
        )
        .where(File.id == file_id)
    )
    return result.scalar_one_or_none()


async def get_functions_by_file(session: AsyncSession, file_id: int) -> list[Function]:
    result = await session.execute(
        select(Function).where(Function.file_id == file_id).order_by(Function.line_number)
    )
    return list(result.scalars().all())


async def get_classes_by_file(session: AsyncSession, file_id: int) -> list[Class]:
    result = await session.execute(
        select(Class).where(Class.file_id == file_id).order_by(Class.line_number)
    )
    return list(result.scalars().all())

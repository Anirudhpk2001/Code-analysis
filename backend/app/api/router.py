"""FastAPI route definitions."""

import logging
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.database import get_session
from app.db.crud import (
    get_classes_by_file,
    get_file_by_id,
    get_files_by_analysis,
    get_functions_by_file,
)
from app.db.models import Analysis
from app.api.schemas import (
    AnalyzeRequest, AnalyzeResponse,
    ClassOut, FileDetail, FileListItem, FunctionOut,
    AnalysisOut,
)
from app.services.orchestrator import AnalysisOrchestrator

logger = logging.getLogger(__name__)

router = APIRouter()


# ── GET /browse ─────────────────────────────────────────────────────────────

@router.get("/browse")
async def browse_folders(path: Optional[str] = Query(None)):
    """Browse local directories for the folder picker."""
    if path:
        base = Path(path).resolve()
    else:
        base = Path.home()

    if not base.exists():
        raise HTTPException(status_code=404, detail=f"Path not found: {base}")
    if not base.is_dir():
        raise HTTPException(status_code=400, detail=f"Not a directory: {base}")

    folders = []
    try:
        for entry in sorted(base.iterdir()):
            # Skip hidden directories and files
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                folders.append({"name": entry.name, "path": str(entry)})
    except PermissionError:
        raise HTTPException(status_code=403, detail=f"Permission denied: {base}")

    parent = str(base.parent) if base.parent != base else None

    return {
        "current": str(base),
        "parent": parent,
        "folders": folders,
    }


# ── POST /analyze ───────────────────────────────────────────────────────────

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_repo(
    body: AnalyzeRequest,
    session: AsyncSession = Depends(get_session),
):
    """Trigger a new repository analysis."""
    logger.info("POST /analyze — source=%s, use_llm=%s, provider=%s", body.source, body.use_llm, body.llm_provider)
    orchestrator = AnalysisOrchestrator()
    try:
        analysis_id = await orchestrator.analyze(
            session=session,
            source=body.source,
            use_llm=body.use_llm,
            llm_provider_name=body.llm_provider,
        )
    except ValueError as exc:
        logger.error("Analysis validation error: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("Analysis failed with unexpected error")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")
    logger.info("Analysis complete — analysis_id=%d", analysis_id)
    return AnalyzeResponse(analysis_id=analysis_id)


# ── GET /analyses ───────────────────────────────────────────────────────────

@router.get("/analyses", response_model=list[AnalysisOut])
async def list_analyses(session: AsyncSession = Depends(get_session)):
    """List all analyses."""
    logger.debug("GET /analyses")
    result = await session.execute(
        select(Analysis).order_by(Analysis.created_at.desc())
    )
    return [AnalysisOut.model_validate(a) for a in result.scalars().all()]


# ── GET /files ──────────────────────────────────────────────────────────────

@router.get("/files", response_model=list[FileListItem])
async def list_files(
    analysis_id: int,
    session: AsyncSession = Depends(get_session),
):
    """List files for a given analysis."""
    logger.debug("GET /files — analysis_id=%d", analysis_id)
    files = await get_files_by_analysis(session, analysis_id)
    return [FileListItem.model_validate(f) for f in files]


# ── GET /files/{id} ────────────────────────────────────────────────────────

@router.get("/files/{file_id}", response_model=FileDetail)
async def get_file_detail(
    file_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Get full details for a single file."""
    logger.debug("GET /files/%d", file_id)
    file = await get_file_by_id(session, file_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return FileDetail.model_validate(file)


# ── GET /files/{id}/functions ───────────────────────────────────────────────

@router.get("/files/{file_id}/functions", response_model=list[FunctionOut])
async def get_file_functions(
    file_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Get functions for a file."""
    logger.debug("GET /files/%d/functions", file_id)
    functions = await get_functions_by_file(session, file_id)
    if not functions:
        # Check if file exists at all
        file = await get_file_by_id(session, file_id)
        if not file:
            raise HTTPException(status_code=404, detail="File not found")
    return [FunctionOut.model_validate(f) for f in functions]


# ── GET /files/{id}/classes ─────────────────────────────────────────────────

@router.get("/files/{file_id}/classes", response_model=list[ClassOut])
async def get_file_classes(
    file_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Get classes for a file."""
    logger.debug("GET /files/%d/classes", file_id)
    classes = await get_classes_by_file(session, file_id)
    if not classes:
        file = await get_file_by_id(session, file_id)
        if not file:
            raise HTTPException(status_code=404, detail="File not found")
    return [ClassOut.model_validate(c) for c in classes]

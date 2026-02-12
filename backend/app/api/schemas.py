"""Pydantic request/response schemas for the API."""

from datetime import datetime
from pydantic import BaseModel
from typing import Optional


# ── Requests ────────────────────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    source: str                         # GitHub URL or local folder path
    use_llm: bool = False
    llm_provider: Optional[str] = None  # "gemini" | "ollama" | "openai"


# ── Responses ───────────────────────────────────────────────────────────────

class AnalyzeResponse(BaseModel):
    analysis_id: int
    message: str = "Analysis complete"


class ImportOut(BaseModel):
    id: int
    module_name: str
    alias: Optional[str] = None
    line_number: int

    class Config:
        from_attributes = True


class FunctionOut(BaseModel):
    id: int
    name: str
    line_number: int
    arguments: Optional[list[str]] = None
    description: Optional[str] = None
    is_method: bool = False

    class Config:
        from_attributes = True


class ClassOut(BaseModel):
    id: int
    name: str
    line_number: int
    methods: Optional[list[str]] = None

    class Config:
        from_attributes = True


class InstanceOut(BaseModel):
    id: int
    class_name: str
    variable_name: str
    line_number: int

    class Config:
        from_attributes = True


class FunctionCallOut(BaseModel):
    id: int
    function_name: str
    line_number: int

    class Config:
        from_attributes = True


class FileListItem(BaseModel):
    id: int
    file_name: str
    file_path: str
    language: Optional[str] = None
    summary: Optional[str] = None

    class Config:
        from_attributes = True


class FileDetail(BaseModel):
    id: int
    file_name: str
    file_path: str
    language: Optional[str] = None
    summary: Optional[str] = None
    architectural_role: Optional[str] = None
    imports: list[ImportOut] = []
    functions: list[FunctionOut] = []
    classes: list[ClassOut] = []
    instances: list[InstanceOut] = []
    function_calls: list[FunctionCallOut] = []

    class Config:
        from_attributes = True


class AnalysisOut(BaseModel):
    id: int
    source_type: str
    source_url: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

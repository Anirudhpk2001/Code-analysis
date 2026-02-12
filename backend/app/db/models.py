"""SQLAlchemy ORM models — normalized schema for code intelligence data."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


class Analysis(Base):
    """Top-level analysis run."""

    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_type = Column(String(20), nullable=False)       # "github" | "local"
    source_url = Column(Text, nullable=False)               # repo URL or folder path
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    files = relationship("File", back_populates="analysis", cascade="all, delete-orphan")


class File(Base):
    """Analysed source file."""

    __tablename__ = "files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=False)
    language = Column(String(30), nullable=True)
    summary = Column(Text, nullable=True)                   # LLM-enriched
    architectural_role = Column(String(100), nullable=True)  # LLM-enriched

    analysis = relationship("Analysis", back_populates="files")
    imports = relationship("Import", back_populates="file", cascade="all, delete-orphan")
    functions = relationship("Function", back_populates="file", cascade="all, delete-orphan")
    classes = relationship("Class", back_populates="file", cascade="all, delete-orphan")
    instances = relationship("Instance", back_populates="file", cascade="all, delete-orphan")
    function_calls = relationship("FunctionCall", back_populates="file", cascade="all, delete-orphan")


class Import(Base):
    __tablename__ = "imports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(Integer, ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    module_name = Column(String(255), nullable=False)
    alias = Column(String(255), nullable=True)
    line_number = Column(Integer, nullable=False)

    file = relationship("File", back_populates="imports")


class Function(Base):
    __tablename__ = "functions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(Integer, ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    line_number = Column(Integer, nullable=False)
    arguments = Column(JSON, nullable=True)                 # ["self", "x", "y"]
    description = Column(Text, nullable=True)               # LLM-enriched
    is_method = Column(Boolean, default=False)

    file = relationship("File", back_populates="functions")


class Class(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(Integer, ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    line_number = Column(Integer, nullable=False)
    methods = Column(JSON, nullable=True)                   # ["__init__", "run"]

    file = relationship("File", back_populates="classes")


class Instance(Base):
    __tablename__ = "instances"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(Integer, ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    class_name = Column(String(255), nullable=False)
    variable_name = Column(String(255), nullable=False)
    line_number = Column(Integer, nullable=False)

    file = relationship("File", back_populates="instances")


class FunctionCall(Base):
    __tablename__ = "function_calls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(Integer, ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    function_name = Column(String(255), nullable=False)
    line_number = Column(Integer, nullable=False)

    file = relationship("File", back_populates="function_calls")

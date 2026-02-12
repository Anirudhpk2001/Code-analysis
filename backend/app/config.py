"""Application configuration via pydantic-settings."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Central configuration — reads from env vars / .env file."""

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./code_intel.db"

    # GitHub
    GITHUB_TOKEN: Optional[str] = None
    GITHUB_API_BASE: str = "https://api.github.com"

    # LLM
    LLM_PROVIDER: Optional[str] = None  # "gemini" | "ollama" | "openai" | None
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral"

    # Analysis
    MAX_FILE_SIZE_KB: int = 500  # Skip files larger than this
    SKIP_DIRS: list[str] = [
        ".git", "node_modules", "__pycache__", "venv", ".venv",
        "dist", "build", ".tox", ".eggs", "*.egg-info",
    ]
    SUPPORTED_EXTENSIONS: list[str] = [".py"]

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()

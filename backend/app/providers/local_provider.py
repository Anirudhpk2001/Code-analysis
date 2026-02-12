"""Local filesystem repository provider."""

import logging
import os
from pathlib import Path
from typing import AsyncIterator

from app.config import settings
from app.providers.base import FileContent, RepoProvider

logger = logging.getLogger(__name__)


class LocalProvider(RepoProvider):
    """Walks a local directory and yields source file contents."""

    def __init__(self, folder_path: str):
        self.root = Path(folder_path).resolve()
        if not self.root.is_dir():
            raise ValueError(f"Not a valid directory: {folder_path}")
        logger.info("LocalProvider initialised for: %s", self.root)

    async def get_files(self) -> AsyncIterator[FileContent]:
        for dirpath, dirnames, filenames in os.walk(self.root):
            # Filter out ignored directories in-place so os.walk skips them
            dirnames[:] = [
                d for d in dirnames
                if d not in settings.SKIP_DIRS
            ]

            for fname in filenames:
                full = Path(dirpath) / fname
                relative = full.relative_to(self.root).as_posix()

                # Size guard
                try:
                    size = full.stat().st_size
                except OSError:
                    continue
                if size > settings.MAX_FILE_SIZE_KB * 1024:
                    logger.debug("Skipping large file (%d KB): %s", size // 1024, relative)
                    continue

                # Extension filter
                if full.suffix.lower() not in settings.SUPPORTED_EXTENSIONS:
                    logger.debug("Skipping unsupported extension: %s", relative)
                    continue

                # Read text, skip binary
                try:
                    content = full.read_text(encoding="utf-8", errors="replace")
                    logger.debug("Read file: %s (%d bytes)", relative, size)
                except Exception as exc:
                    logger.warning("Failed to read file %s: %s", relative, exc)
                    continue

                yield FileContent(
                    path=relative,
                    name=fname,
                    content=content,
                    size_bytes=size,
                )

"""Abstract base class for repository providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator


@dataclass
class FileContent:
    """A single file fetched from a repository."""
    path: str        # relative path inside the repo
    name: str        # basename
    content: str     # decoded text content
    size_bytes: int


class RepoProvider(ABC):
    """Interface that all repo providers must implement."""

    @abstractmethod
    async def get_files(self) -> AsyncIterator[FileContent]:
        """Yield FileContent objects for every relevant source file."""
        ...

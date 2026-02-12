"""GitHub repository provider — fetches files via GitHub REST API (no cloning)."""

import base64
import logging
import re
from typing import AsyncIterator

import httpx

from app.config import settings
from app.providers.base import FileContent, RepoProvider

logger = logging.getLogger(__name__)


_GITHUB_URL_PATTERN = re.compile(
    r"(?:https?://)?github\.com/(?P<owner>[^/]+)/(?P<repo>[^/\s]+?)(?:\.git)?/?$"
)

# Extensions we can safely decode as text
_TEXT_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs", ".rb",
    ".c", ".cpp", ".h", ".hpp", ".cs", ".kt", ".swift", ".scala",
    ".html", ".css", ".scss", ".json", ".yaml", ".yml", ".toml",
    ".md", ".txt", ".cfg", ".ini", ".sh", ".bat", ".ps1",
    ".xml", ".sql", ".graphql", ".proto", ".dockerfile", ".env",
}


def parse_github_url(url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub URL. Raises ValueError on mismatch."""
    match = _GITHUB_URL_PATTERN.match(url.strip())
    if not match:
        raise ValueError(f"Invalid GitHub repo URL: {url}")
    return match.group("owner"), match.group("repo")


class GitHubProvider(RepoProvider):
    """Fetches source files from a public (or token-authed) GitHub repo."""

    def __init__(self, repo_url: str, branch: str = "main"):
        self.owner, self.repo = parse_github_url(repo_url)
        self.branch = branch
        logger.info("GitHubProvider initialised for %s/%s (branch=%s)", self.owner, self.repo, self.branch)
        self._headers: dict[str, str] = {"Accept": "application/vnd.github.v3+json"}
        if settings.GITHUB_TOKEN:
            self._headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"

    async def get_files(self) -> AsyncIterator[FileContent]:
        async with httpx.AsyncClient(
            base_url=settings.GITHUB_API_BASE,
            headers=self._headers,
            timeout=30.0,
        ) as client:
            # 0. Detect the repo's actual default branch
            if self.branch == "main":
                repo_resp = await client.get(f"/repos/{self.owner}/{self.repo}")
                if repo_resp.status_code == 200:
                    detected = repo_resp.json().get("default_branch")
                    if detected:
                        logger.info("Detected default branch: %s", detected)
                        self.branch = detected

            # 1. Get recursive tree
            tree_url = f"/repos/{self.owner}/{self.repo}/git/trees/{self.branch}?recursive=1"
            logger.debug("Fetching tree: %s", tree_url)
            resp = await client.get(tree_url)

            # If branch fails, try common alternatives
            if resp.status_code == 404:
                for fallback in ("main", "master"):
                    if fallback == self.branch:
                        continue
                    logger.warning("Branch '%s' not found, trying '%s'", self.branch, fallback)
                    self.branch = fallback
                    tree_url = f"/repos/{self.owner}/{self.repo}/git/trees/{self.branch}?recursive=1"
                    resp = await client.get(tree_url)
                    if resp.status_code == 200:
                        break

            resp.raise_for_status()
            tree = resp.json().get("tree", [])
            logger.info("Tree fetched: %d items found", len(tree))

            for item in tree:
                if item.get("type") != "blob":
                    continue

                path: str = item["path"]
                size: int = item.get("size", 0)

                # Skip large files
                if size > settings.MAX_FILE_SIZE_KB * 1024:
                    logger.debug("Skipping large file (%d KB): %s", size // 1024, path)
                    continue

                # Skip directories in the ignore list
                parts = path.split("/")
                if any(part in settings.SKIP_DIRS for part in parts[:-1]):
                    logger.debug("Skipping ignored directory: %s", path)
                    continue

                # Only text files
                ext = "." + path.rsplit(".", 1)[-1] if "." in path else ""
                if ext.lower() not in _TEXT_EXTENSIONS:
                    logger.debug("Skipping non-text file: %s", path)
                    continue

                # 2. Fetch file content
                logger.debug("Fetching content: %s", path)
                content_resp = await client.get(
                    f"/repos/{self.owner}/{self.repo}/contents/{path}",
                    params={"ref": self.branch},
                )
                if content_resp.status_code != 200:
                    continue

                data = content_resp.json()
                encoding = data.get("encoding", "")
                raw_content = data.get("content", "")

                if encoding == "base64":
                    try:
                        decoded = base64.b64decode(raw_content).decode("utf-8", errors="replace")
                    except Exception:
                        continue
                else:
                    decoded = raw_content

                yield FileContent(
                    path=path,
                    name=path.rsplit("/", 1)[-1],
                    content=decoded,
                    size_bytes=size,
                )

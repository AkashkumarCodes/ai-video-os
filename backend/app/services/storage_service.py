"""Storage service — local filesystem asset management."""

import os
from pathlib import Path

from loguru import logger


class StorageService:
    """Manages file storage under a configurable root directory.

    All paths returned are relative to the storage root.  Path traversal
    attempts raise ValueError before any filesystem operation occurs.

    Args:
        storage_root: Absolute path to the root storage directory.
    """

    def __init__(self, storage_root: Path) -> None:
        self._root = storage_root.resolve()

    # ── Public API ─────────────────────────────────────────────────────────────

    def get_project_path(self, project_id: str) -> Path:
        """Return the uploads directory for a project (does not create it).

        Args:
            project_id: Project UUID.

        Returns:
            Absolute path to the project's upload directory.
        """
        return self._root / "uploads" / project_id

    def save_file(self, project_id: str, filename: str, data: bytes) -> str:
        """Write bytes to the project's upload directory.

        The filename is sanitized — any directory components are stripped to
        prevent path traversal.  Raises ValueError for empty or hidden names.

        Args:
            project_id: Parent project UUID; used as the sub-directory name.
            filename: Desired filename (no directory separators honoured).
            data: Raw bytes to write.

        Returns:
            Relative path from storage root (use with read_file / delete_file).

        Raises:
            ValueError: If filename is empty or starts with a dot.
        """
        safe_name = Path(filename).name
        if not safe_name or safe_name.startswith("."):
            raise ValueError(f"Invalid filename: {filename!r}")

        project_dir = self.get_project_path(project_id)
        project_dir.mkdir(parents=True, exist_ok=True)

        dest = project_dir / safe_name
        dest.write_bytes(data)

        rel = str(dest.relative_to(self._root))
        logger.debug("Saved file project={} path={} bytes={}", project_id, rel, len(data))
        return rel

    def read_file(self, path: str) -> bytes:
        """Read a file by its relative path.

        Args:
            path: Relative path returned by save_file.

        Returns:
            Raw bytes of the file.

        Raises:
            ValueError: If path escapes the storage root.
            FileNotFoundError: If the file does not exist.
        """
        return self._resolve(path).read_bytes()

    def delete_file(self, path: str) -> bool:
        """Delete a file by its relative path.

        Args:
            path: Relative path returned by save_file.

        Returns:
            True if the file was deleted, False if it did not exist.

        Raises:
            ValueError: If path escapes the storage root.
        """
        full = self._resolve(path)
        if full.exists():
            full.unlink()
            logger.debug("Deleted file path={}", path)
            return True
        return False

    def file_exists(self, path: str) -> bool:
        """Check whether a file exists at the given relative path.

        Args:
            path: Relative path returned by save_file.

        Returns:
            True if the file exists on disk.

        Raises:
            ValueError: If path escapes the storage root.
        """
        return self._resolve(path).exists()

    def list_files(self, project_id: str) -> list[str]:
        """List all files in a project's upload directory.

        Args:
            project_id: Project UUID.

        Returns:
            List of relative paths (relative to storage root), sorted.
        """
        project_dir = self.get_project_path(project_id)
        if not project_dir.exists():
            return []
        return sorted(
            str(p.relative_to(self._root))
            for p in project_dir.iterdir()
            if p.is_file()
        )

    # ── Private ────────────────────────────────────────────────────────────────

    def _resolve(self, path: str) -> Path:
        """Resolve a relative path and assert it stays within the root.

        Raises:
            ValueError: If the resolved path escapes the storage root.
        """
        resolved = (self._root / path).resolve()
        if not str(resolved).startswith(str(self._root) + os.sep) and resolved != self._root:
            raise ValueError(f"Path traversal detected: {path!r}")
        return resolved

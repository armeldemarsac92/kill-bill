"""Filesystem adapters for Linux and tests."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class FileSystem(Protocol):
    def exists(self, path: Path) -> bool:
        """Return whether a path exists."""

    def read_text(self, path: Path) -> str:
        """Read a text file."""

    def write_text(self, path: Path, contents: str) -> None:
        """Write a text file."""

    def glob(self, pattern: str) -> list[Path]:
        """Return paths matching a glob pattern."""

    def mkdir(self, path: Path) -> None:
        """Create a directory and any parents."""


class LocalFileSystem:
    def exists(self, path: Path) -> bool:
        return path.exists()

    def read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def write_text(self, path: Path, contents: str) -> None:
        path.write_text(contents, encoding="utf-8")

    def glob(self, pattern: str) -> list[Path]:
        return sorted(Path("/").glob(pattern.removeprefix("/")))

    def mkdir(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)


class MemoryFileSystem:
    def __init__(self, files: dict[str, str]) -> None:
        self._files = {str(Path(path)): contents for path, contents in files.items()}

    def exists(self, path: Path) -> bool:
        return str(path) in self._files

    def read_text(self, path: Path) -> str:
        key = str(path)
        if key not in self._files:
            raise FileNotFoundError(key)
        return self._files[key]

    def write_text(self, path: Path, contents: str) -> None:
        self._files[str(path)] = contents

    def glob(self, pattern: str) -> list[Path]:
        from fnmatch import fnmatch

        return sorted(Path(path) for path in self._files if fnmatch(path, pattern))

    def mkdir(self, path: Path) -> None:
        return None

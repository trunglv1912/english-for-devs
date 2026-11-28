"""File discovery shared by the repo lint scripts."""

from __future__ import annotations

import subprocess
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN_ROOTS = ("apps", "tests/e2e")
SKIP_DIRS = frozenset({"node_modules", ".next", "out", ".venv", "__pycache__", ".git"})


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def skipped(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in relative(path).split("/"))


def repo_files(roots: Iterable[str] = SCAN_ROOTS) -> list[Path]:
    listing = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *roots],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
    paths = [ROOT / name for name in listing.split("\0") if name]
    return [path for path in paths if path.is_file() and not skipped(path)]

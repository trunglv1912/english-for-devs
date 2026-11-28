"""Fail when the working product name appears outside its config files."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from repo_files import relative, repo_files, skipped

NAME = re.compile("clearline", re.IGNORECASE)
ALLOWED = frozenset(
    {
        "apps/api/app/core/settings.py",
        "apps/api/.env.example",
        "apps/web/src/platform/product.ts",
    }
)


def matching_lines(data: bytes) -> list[int]:
    if b"\0" in data:
        return []
    text = data.decode("utf-8", "replace")
    return [number for number, line in enumerate(text.splitlines(), 1) if NAME.search(line)]


def main(argv: list[str]) -> int:
    paths = [Path(arg) for arg in argv] if argv else repo_files()
    problems = [
        f"{relative(path)}:{line}: product name literal; use PRODUCT_NAME or src/platform/product.ts"
        for path in paths
        if path.is_file() and not skipped(path) and relative(path) not in ALLOWED
        for line in matching_lines(path.read_bytes())
    ]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

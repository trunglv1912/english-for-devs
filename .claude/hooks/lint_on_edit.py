#!/usr/bin/env python3
"""PostToolUse hook: run the fast checks on the file Claude just edited. Exit 2 feeds the output back."""

from __future__ import annotations

import json
import os
import subprocess
import sys

ROOT = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())


def run(cmd: list[str], cwd: str) -> str:
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return "" if done.returncode == 0 else (done.stdout + done.stderr).strip()


def checks(path: str) -> list[str]:
    rel = os.path.relpath(path, ROOT)
    out = []
    if rel.startswith(("apps/", "tests/e2e/", "scripts/")):
        script = os.path.join(ROOT, "scripts", "lint", "no_comments.py")
        if os.path.exists(script):
            out.append(run([sys.executable, script, path], ROOT))
    if rel.startswith("apps/api/") and rel.endswith(".py"):
        out.append(run(["uv", "run", "ruff", "check", "--quiet", path], os.path.join(ROOT, "apps", "api")))
    if rel.startswith("apps/web/") and rel.endswith((".ts", ".tsx")):
        out.append(run(["pnpm", "exec", "eslint", "--quiet", path], os.path.join(ROOT, "apps", "web")))
    if rel.startswith("apps/web/") and rel.endswith(".css"):
        out.append(run(["pnpm", "exec", "stylelint", "--quiet", path], os.path.join(ROOT, "apps", "web")))
    return [text for text in out if text]


def main() -> int:
    try:
        path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
    except (ValueError, AttributeError):
        return 0
    if not path or not os.path.isfile(path):
        return 0
    problems = checks(os.path.abspath(path))
    if not problems:
        return 0
    print("\n\n".join(problems)[:4000], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

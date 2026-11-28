"""Validate Conventional Commit headers, PR titles and branch names."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

TYPES = ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert")
MAX_LENGTH = 72
SUBJECT = re.compile(r"(?:{})(?:\([a-z0-9][a-z0-9-]*\))?!?: [^\sA-Z].*".format("|".join(TYPES)))
BRANCH = re.compile(r"(?:{})/[a-z0-9][a-z0-9-]*|p[0-4]-[a-z0-9-]+".format("|".join(TYPES)))
BRANCH_EXEMPT = re.compile(r"main|dependabot/.+|claude/.+|release-please--.+")
GIT_GENERATED = ("Merge ",)


def subject_problem(subject: str) -> str | None:
    if subject.startswith(GIT_GENERATED):
        return None
    if not SUBJECT.fullmatch(subject):
        return "expected 'type(scope)?: subject', lower-case scope and first letter, type one of " + "|".join(TYPES)
    if subject.endswith("."):
        return "no trailing period"
    if len(subject) > MAX_LENGTH:
        return f"header is {len(subject)} chars, max {MAX_LENGTH}"
    return None


def branch_problem(name: str) -> str | None:
    if BRANCH_EXEMPT.fullmatch(name) or BRANCH.fullmatch(name):
        return None
    return "expected '<type>/<slug>' or 'p<0-4>-<slug>' in lower case"


def subject_of(message: str) -> str:
    for line in message.splitlines():
        if line.strip() and not line.startswith("#"):
            return line.rstrip()
    return ""


def range_subjects(revisions: str) -> list[str]:
    done = subprocess.run(
        ["git", "log", "--no-merges", "--format=%s", revisions], check=True, capture_output=True, text=True
    )
    return done.stdout.splitlines()


def parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message_file", nargs="?", help="commit message file (commit-msg hook)")
    parser.add_argument("--range", dest="revisions", help="check every non-merge commit in <base>..<head>")
    parser.add_argument("--title", help="check a PR title")
    parser.add_argument("--branch", help="check a branch name")
    args = parser.parse_args(argv)
    if not (args.message_file or args.revisions or args.title is not None or args.branch is not None):
        parser.error("nothing to check")
    return args


def main(argv: list[str]) -> int:
    args = parse(argv)
    checks: list[tuple[str, str | None]] = []
    if args.message_file:
        subject = subject_of(Path(args.message_file).read_text(encoding="utf-8"))
        checks.append((f"commit {subject!r}", subject_problem(subject)))
    if args.revisions:
        checks += [(f"commit {subject!r}", subject_problem(subject)) for subject in range_subjects(args.revisions)]
    if args.title is not None:
        checks.append((f"PR title {args.title!r}", subject_problem(args.title)))
    if args.branch is not None:
        checks.append((f"branch {args.branch!r}", branch_problem(args.branch)))
    failures = [(what, problem) for what, problem in checks if problem]
    for what, problem in failures:
        print(f"bad {what}: {problem}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

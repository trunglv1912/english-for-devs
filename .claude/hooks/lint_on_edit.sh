#!/bin/bash
# PostToolUse hook (Edit|Write): format, auto-fix and type-check the file Claude just touched.
# Runs the same tools as `make lint` and `make typecheck`, so it only reports what CI would.
set -u

INPUT=$(cat)
FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // .tool_response.filePath // empty')
[[ -f "$FILE" ]] || exit 0

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
[[ "$FILE" == "$ROOT"/* ]] || exit 0
REL="${FILE#"$ROOT"/}"

fail() {
    echo "$1 in $REL - fix before finishing this task:" >&2
    echo "$2" >&2
    exit 2
}

case "$REL" in
    apps/*|tests/e2e/*)
        OUT=$(python3 "$ROOT/scripts/lint/no_comments.py" "$FILE" 2>&1) || fail "comments found" "$OUT"
        ;;
esac

case "$REL" in
    apps/api/*.py)
        cd "$ROOT/apps/api" || exit 0
        uv run ruff format "$FILE" >/dev/null 2>&1
        uv run ruff check --fix "$FILE" >/dev/null 2>&1
        OUT=$(uv run ruff check "$FILE" 2>&1) || fail "ruff found problems" "$OUT"
        OUT=$(uv run mypy "$FILE" 2>&1) || fail "mypy found type errors" "$OUT"
        ;;
    apps/web/*.ts|apps/web/*.tsx|tests/e2e/*.ts)
        cd "$ROOT/apps/web" || exit 0
        pnpm exec eslint --fix "$FILE" >/dev/null 2>&1
        OUT=$(pnpm exec eslint "$FILE" 2>&1) || fail "eslint found problems" "$OUT"
        OUT=$(pnpm exec tsc --noEmit 2>&1) || fail "tsc found type errors" "$OUT"
        ;;
    apps/web/*.css)
        cd "$ROOT/apps/web" || exit 0
        pnpm exec stylelint --fix "$FILE" >/dev/null 2>&1
        OUT=$(pnpm exec stylelint "$FILE" 2>&1) || fail "stylelint found problems" "$OUT"
        ;;
esac

exit 0

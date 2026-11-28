#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

if [ -z "${1:-}" ]; then
  echo 'usage: make migration m="add x"' >&2
  exit 2
fi
cd "$API_DIR"
uv run alembic revision --autogenerate -m "$1"

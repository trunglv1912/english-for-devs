#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

cd "$API_DIR"
exec uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

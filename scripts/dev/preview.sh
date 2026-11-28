#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

(cd "$WEB_DIR" && pnpm build)
cd "$API_DIR"
WEB_DIST=../web/out APP_ORIGIN=http://127.0.0.1:8000 exec uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

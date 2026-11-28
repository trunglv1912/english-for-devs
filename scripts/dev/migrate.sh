#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

require_dir "$API_DIR"
cd "$API_DIR"
uv run alembic upgrade head

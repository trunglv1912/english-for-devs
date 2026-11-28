#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

python3 "$ROOT/content/src/validate.py"
require_dir "$API_DIR"
cd "$API_DIR"
uv run python -m app.cli seed

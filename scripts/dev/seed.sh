#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

python3 "$ROOT/content/tools/validate.py"
cd "$API_DIR"
uv run python -m app.cli seed

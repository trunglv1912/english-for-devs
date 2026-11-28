#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

cd "$WEB_DIR"
exec pnpm dev

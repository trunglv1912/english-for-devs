#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"

"$DIR/api.sh" &
api=$!
"$DIR/web.sh" &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true' EXIT INT TERM
wait "$api" "$web"

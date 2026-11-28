#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

if has_docker; then
  docker compose -f "$ROOT/compose.yaml" down
else
  echo "skip: Docker is not available, nothing to stop"
fi

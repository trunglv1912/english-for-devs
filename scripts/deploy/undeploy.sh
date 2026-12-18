#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"
require_target "${1:-}"

stop_edge
if [ "${CLEAN:-}" = "1" ]; then
  local_compose down --volumes --remove-orphans
  rm -rf "$STATE" "$EDGE_DIR/.dev.vars" "$EDGE_DIR/.wrangler"
  echo "local target removed: containers, volumes, secrets, certificates and history"
else
  local_compose down --remove-orphans
  echo "local target stopped; data, secrets and history kept (CLEAN=1 removes them)"
fi

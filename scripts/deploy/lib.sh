#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DEPLOY_DIR="$(dirname "${BASH_SOURCE[0]}")"
ARTIFACTS="$ROOT/.deploy/artifacts"
STATE="$ROOT/.deploy/local"
TLS="$STATE/tls"
CA="$TLS/ca.crt"
SECRETS="$STATE/secrets.env"
HISTORY="$STATE/history"
EDGE_DIR="$ROOT/infra/edge"
EDGE_PID="$STATE/edge.pid"
EDGE_LOG="$STATE/edge.log"
EDGE_URL="https://localhost:8443"
API_URL="http://127.0.0.1:18080"
export ROOT DEPLOY_DIR ARTIFACTS STATE TLS CA SECRETS HISTORY EDGE_DIR EDGE_PID EDGE_LOG EDGE_URL API_URL

require_target() {
  if [ "${1:-}" != "local" ]; then
    echo "usage: $(basename "$0") local ...: only the local target exists until the cloud spec lands" >&2
    exit 2
  fi
}

current_sha() {
  tail -n 1 "$HISTORY" 2>/dev/null || true
}

local_compose() {
  local sha="${SHA:-$(current_sha)}"
  SHA="${sha:-none}" \
    PRODUCT_NAME="$(sed -n 's/^PRODUCT_NAME=//p' "$ROOT/apps/api/.env.example")" \
    docker compose -f "$ROOT/infra/local/compose.yaml" "$@"
}

edge_curl() {
  curl -fsS --cacert "$CA" "$@"
}

stop_edge() {
  [ -f "$EDGE_PID" ] || return 0
  local group
  group="-$(cat "$EDGE_PID")"
  kill -- "$group" 2>/dev/null || true
  while kill -0 -- "$group" 2>/dev/null; do
    sleep 0.2
  done
  rm -f "$EDGE_PID"
}

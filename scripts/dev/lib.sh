#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
API_DIR="$ROOT/apps/api"
WEB_DIR="$ROOT/apps/web"
export ROOT API_DIR WEB_DIR

require_dir() {
  if [ ! -d "$1" ]; then
    echo "skip: ${1#"$ROOT"/} not found" >&2
    exit 0
  fi
}

reachable() {
  (exec 3<>"/dev/tcp/$1/$2") 2>/dev/null
}

has_docker() {
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1
}

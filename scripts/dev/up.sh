#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

PG_HOST="${PG_HOST:-127.0.0.1}"
PG_PORT="${PG_PORT:-5432}"
SMTP_HOST="${SMTP_HOST:-127.0.0.1}"
SMTP_PORT="${SMTP_PORT:-1025}"

if reachable "$PG_HOST" "$PG_PORT" && reachable "$SMTP_HOST" "$SMTP_PORT"; then
  echo "Postgres $PG_HOST:$PG_PORT and Mailpit $SMTP_HOST:$SMTP_PORT already reachable: compose skipped"
elif has_docker; then
  docker compose -f "$ROOT/compose.yaml" up -d --wait
else
  echo "Docker is not available and Postgres $PG_HOST:$PG_PORT or Mailpit $SMTP_HOST:$SMTP_PORT is not reachable" >&2
  exit 1
fi

#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"

HEALTH_URL="http://127.0.0.1:8000/api/health"
export APP_ENV="${APP_ENV:-local}"
export TRUST_PROXY_SECRET="${TRUST_PROXY_SECRET:-e2e-only-proxy-secret}"
if [ "$APP_ENV" = "local" ] && [ -z "${REMINDER_LINK_KEY:-}" ] && ! grep -qs '^REMINDER_LINK_KEY=.' "$API_DIR/.env"; then
  REMINDER_LINK_KEY="$(sed -n 's/^REMINDER_LINK_KEY=//p' "$API_DIR/.env.example")"
  export REMINDER_LINK_KEY
fi

"$ROOT/scripts/dev/preview.sh" &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT INT TERM

attempts=0
until curl -fsS -o /dev/null "$HEALTH_URL" 2>/dev/null; do
  attempts=$((attempts + 1))
  if ! kill -0 "$server" 2>/dev/null || [ "$attempts" -ge 180 ]; then
    echo "preview did not answer on $HEALTH_URL" >&2
    exit 1
  fi
  sleep 1
done

cd "$WEB_DIR"
pnpm e2e

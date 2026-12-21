#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"
require_target "${1:-}"

CLIENT_IP_CHECK='
import sys
from sqlalchemy import delete
from app.core.config import Settings
from app.core.container import build_container
from app.core.security import keyed_hash
from app.modules.auth.models import AuthAttempt
settings = Settings()
key = settings.auth_hash_key.get_secret_value()
email, spoofed = sys.argv[1:3]
with build_container(settings).engine.begin() as db:
    removed = delete(AuthAttempt).where(AuthAttempt.email_hash == keyed_hash(key, email))
    ip_hashes = db.execute(removed.returning(AuthAttempt.ip_hash)).scalars().all()
sys.exit(0 if len(ip_hashes) == 1 and ip_hashes[0] != keyed_hash(key, spoofed) else 1)
'

failures=0

check() {
  if "${@:2}"; then
    echo "ok   $1"
  else
    echo "FAIL $1" >&2
    failures=$((failures + 1))
  fi
}

status_is_200() {
  [ "$(curl -sS --cacert "$CA" -o /dev/null -w '%{http_code}' "$1")" = "200" ]
}

has_header() {
  local headers
  headers="$(edge_curl -o /dev/null -D - "$1" | tr -d '\r')"
  grep -qi "^$2" <<<"$headers"
}

origin_ignores_client_ip() {
  local email="smoke-$RANDOM$RANDOM@example.com" spoofed="203.0.113.$((RANDOM % 254 + 1))"
  curl -fsS -o /dev/null -X POST "$API_URL/api/auth/link" -H "origin: $EDGE_URL" \
    -H 'content-type: application/json' -H "x-client-ip: $spoofed" -H 'x-origin-auth: forged' \
    --data "{\"email\":\"$email\"}" \
    && local_compose exec -T api python -c "$CLIENT_IP_CHECK" "$email" "$spoofed"
}

check "edge /api/health is 200" status_is_200 "$EDGE_URL/api/health"
check "edge / is 200" status_is_200 "$EDGE_URL/"
check "/auth/confirm/ sends Referrer-Policy: no-referrer" has_header "$EDGE_URL/auth/confirm/" "referrer-policy: no-referrer"
check "/auth/confirm/ sends Strict-Transport-Security" has_header "$EDGE_URL/auth/confirm/" "strict-transport-security: max-age="
check "origin without the edge ignores X-Client-IP" origin_ignores_client_ip

if [ "$failures" -gt 0 ]; then
  echo "smoke: $failures check(s) failed" >&2
  exit 1
fi
echo "smoke: all green"

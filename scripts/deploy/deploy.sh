#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"
require_target "${1:-}"

SHA="${2:-$(git -C "$ROOT" rev-parse --short HEAD)}"
export SHA
artifact="$ARTIFACTS/$SHA"

preflight() {
  if [ ! -f "$artifact/manifest.json" ] || [ ! -f "$artifact/web.tar.gz" ] \
    || ! docker image inspect "efd-api:$SHA" >/dev/null 2>&1; then
    echo "no release for $SHA: run make release on that commit first" >&2
    exit 1
  fi
}

ensure_secrets() {
  [ -f "$SECRETS" ] && return
  (
    umask 077
    {
      printf 'AUTH_HASH_KEY=%s\n' "$(openssl rand -hex 32)"
      printf 'REMINDER_LINK_KEY=%s\n' "$(openssl rand -hex 32)"
      printf 'TRUST_PROXY_SECRET=%s\n' "$(openssl rand -hex 32)"
    } >"$SECRETS"
  )
  chmod 600 "$SECRETS"
}

ensure_tls() {
  [ -f "$TLS/localhost.crt" ] && return
  mkdir -p "$TLS"
  printf '%s\n' '[req]' 'distinguished_name = dn' 'prompt = no' '[dn]' 'CN = efd local CA' \
    '[ca]' 'basicConstraints = critical, CA:TRUE' 'keyUsage = critical, keyCertSign, cRLSign' \
    'subjectKeyIdentifier = hash' >"$TLS/ca.cnf"
  printf '%s\n' 'basicConstraints = critical, CA:FALSE' 'keyUsage = critical, digitalSignature, keyEncipherment' \
    'extendedKeyUsage = serverAuth' 'subjectAltName = DNS:localhost, IP:127.0.0.1, DNS:mailpit' \
    'subjectKeyIdentifier = hash' 'authorityKeyIdentifier = keyid' >"$TLS/localhost.ext"
  (
    umask 077
    openssl req -x509 -new -nodes -newkey rsa:2048 -sha256 -days 825 -config "$TLS/ca.cnf" -extensions ca \
      -keyout "$TLS/ca.key" -out "$TLS/ca.crt" 2>/dev/null
    openssl req -new -nodes -newkey rsa:2048 -subj /CN=localhost \
      -keyout "$TLS/localhost.key" -out "$TLS/localhost.csr" 2>/dev/null
  )
  openssl x509 -req -sha256 -days 397 -in "$TLS/localhost.csr" -CA "$TLS/ca.crt" -CAkey "$TLS/ca.key" \
    -CAcreateserial -CAserial "$TLS/ca.srl" -extfile "$TLS/localhost.ext" -out "$TLS/localhost.crt" 2>/dev/null
  chmod 644 "$TLS/ca.crt" "$TLS/localhost.crt"
  rm -f "$TLS/ca.cnf" "$TLS/localhost.ext" "$TLS/localhost.csr"
}

start_edge() {
  (
    umask 077
    sed -n 's/^TRUST_PROXY_SECRET=/ORIGIN_AUTH=/p' "$SECRETS" >"$EDGE_DIR/.dev.vars"
  )
  rm -rf "$STATE/web"
  mkdir -p "$STATE/web"
  tar -xzf "$artifact/web.tar.gz" -C "$STATE/web"
  (cd "$EDGE_DIR" && pnpm install --frozen-lockfile --silent)
  stop_edge
  set -m
  (
    cd "$EDGE_DIR"
    export WRANGLER_SEND_METRICS=false CLOUDFLARE_CF_FETCH_ENABLED=false
    exec nohup ./node_modules/.bin/wrangler dev --ip 127.0.0.1 --port 8443 \
      --local-protocol https --https-key-path "$TLS/localhost.key" --https-cert-path "$TLS/localhost.crt" \
      --show-interactive-dev-session=false
  ) </dev/null >"$EDGE_LOG" 2>&1 &
  echo "$!" >"$EDGE_PID"
  set +m
  wait_for_edge
}

wait_for_edge() {
  local attempts=0
  until edge_curl -o /dev/null "$EDGE_URL/api/health" 2>/dev/null; do
    attempts=$((attempts + 1))
    if [ "$attempts" -ge 60 ]; then
      echo "edge did not answer on $EDGE_URL; see $EDGE_LOG" >&2
      exit 1
    fi
    sleep 1
  done
}

preflight
mkdir -p "$STATE"
chmod 700 "$STATE"
ensure_secrets
ensure_tls
local_compose up -d --wait postgres mailpit
local_compose run --rm --no-deps api alembic upgrade head
local_compose run --rm --no-deps api python -m app.cli seed --dir /srv/content
local_compose up -d --wait api scheduler
start_edge
"$DEPLOY_DIR/smoke.sh" local
echo "$SHA" >>"$HISTORY"
echo "deployed $SHA to local: $EDGE_URL"

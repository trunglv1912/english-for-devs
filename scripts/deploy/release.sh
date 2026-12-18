#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"
require_target "${1:-}"

if [ -n "$(git -C "$ROOT" status --porcelain)" ]; then
  echo "release needs a clean tree: commit or stash first" >&2
  exit 1
fi

sha="$(git -C "$ROOT" rev-parse --short HEAD)"
out="$ARTIFACTS/$sha"
mkdir -p "$out"

docker build ${PLATFORM:+--platform "$PLATFORM"} -f "$ROOT/infra/api/Dockerfile" -t "efd-api:$sha" "$ROOT"

(cd "$ROOT/apps/web" && pnpm install --frozen-lockfile && pnpm build)
node -e '
  const headers = require(process.argv[1]);
  const lines = Object.entries(headers).map(([name, value]) => "  " + name + ": " + value);
  const immutable = ["/_next/static/*", "  ! Cache-Control", "  Cache-Control: public, max-age=31536000, immutable"];
  process.stdout.write(["/*", ...lines, ...immutable, ""].join("\n"));
' "$EDGE_DIR/src/headers.json" >"$out/_headers"
tar -czf "$out/web.tar.gz" -C "$ROOT/apps/web/out" . -C "$out" _headers
rm "$out/_headers"

image_id="$(docker image inspect --format '{{.Id}}' "efd-api:$sha")"
platform="$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "efd-api:$sha")"
web_sha256="$(openssl dgst -sha256 "$out/web.tar.gz" | awk '{print $NF}')"
printf '{\n  "sha": "%s",\n  "image": "efd-api:%s",\n  "image_id": "%s",\n  "platform": "%s",\n  "web_sha256": "%s",\n  "built_at": "%s"\n}\n' \
  "$sha" "$sha" "$image_id" "$platform" "$web_sha256" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$out/manifest.json"
echo "released $sha: efd-api:$sha ($platform), $out"

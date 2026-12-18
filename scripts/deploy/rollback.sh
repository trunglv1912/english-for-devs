#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/lib.sh"
require_target "${1:-}"

if [ ! -f "$HISTORY" ] || [ "$(wc -l <"$HISTORY")" -lt 2 ]; then
  echo "nothing to roll back to: fewer than two deploys in $HISTORY" >&2
  exit 1
fi
previous="$(tail -n 2 "$HISTORY" | head -n 1)"
"$DEPLOY_DIR/deploy.sh" local "$previous"
sed -e '$d' "$HISTORY" | sed -e '$d' | sed -e '$d' >"$HISTORY.tmp"
echo "$previous" >>"$HISTORY.tmp"
mv "$HISTORY.tmp" "$HISTORY"
echo "rolled back to $previous"

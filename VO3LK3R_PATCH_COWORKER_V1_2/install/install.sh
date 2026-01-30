#!/usr/bin/env bash
set -euo pipefail
TARGET="${1:-}"
if [[ -z "$TARGET" ]]; then
  echo "Usage: install.sh <TARGET_DIR>"
  exit 1
fi
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/payload/01_SYSTEM/CO_WORKER"
DST="$TARGET/01_SYSTEM/CO_WORKER"
echo "Installing to: $DST"
mkdir -p "$DST"
cp -R "$SRC/"* "$DST/"
echo "Done."

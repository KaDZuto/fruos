#!/bin/bash
set -euo pipefail
SOCK="${1:-/home/alexius/Projects/fruos/work/qemu-test/mon.sock}"
OUT="${2:-/home/alexius/Projects/fruos/SCREENSHOTS/shot-$(date +%H%M%S).ppm}"
mkdir -p "$(dirname "$OUT")"
echo "screendump $OUT" | socat - unix-connect:"$SOCK"
echo "$OUT"

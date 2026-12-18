#!/bin/bash
set -euo pipefail
ROOT=/home/alexius/Projects/fruos
SRC="$ROOT/fruitiger-os"
WORK="$ROOT/work/lb-fruitiger"
LOG="$ROOT/logs/build-$(date +%Y%m%d-%H%M%S).log"
mkdir -p "$ROOT/logs" "$ROOT/release"

# sync config
rm -rf "$WORK/config" "$WORK/auto"
mkdir -p "$WORK"
cp -a "$SRC/auto" "$WORK/auto"
cp -a "$SRC/config" "$WORK/config"
chmod +x "$WORK/auto/config"
find "$WORK/config/hooks" -type f -name '*.hook.*' -exec chmod +x {} \;

echo "== syncing done ==" | tee -a "$LOG"
echo "== starting lb build in podman ==" | tee -a "$LOG"

podman run --rm --privileged --security-opt seccomp=unconfined \
  -v "$ROOT:/work" -w /work/work/lb-fruitiger fruos-builder:13 bash -lc '
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
printf "Types: deb\nURIs: http://mirror.yandex.ru/debian\nSuites: trixie\nComponents: main contrib non-free non-free-firmware\nEnabled: yes\n" > /etc/apt/sources.list.d/all.sources
rm -f /etc/apt/sources.list.d/debian.sources
apt-get update
apt-get install -y --no-install-recommends live-build ca-certificates
cd /work/work/lb-fruitiger
lb clean --purge || true
rm -rf config .build || true
cp -a /work/fruitiger-os/auto auto
cp -a /work/fruitiger-os/config config
chmod +x auto/config
find config/hooks -type f -exec chmod +x {} \;
lb config
lb build
' 2>&1 | tee -a "$LOG"

echo "== build exit $? ==" | tee -a "$LOG"
ls -lh "$WORK"/*.iso "$WORK"/*.hybrid.iso 2>/dev/null | tee -a "$LOG" || true

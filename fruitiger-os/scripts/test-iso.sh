#!/bin/bash
set -euo pipefail
ISO="${1:-/home/alexius/Projects/fruos/release/Fruitiger-OS-1.0-Aero-amd64.iso}"
OUT="${2:-/home/alexius/Projects/fruos/SCREENSHOTS}"
mkdir -p "$OUT"
WORK=/home/alexius/Projects/fruos/work/qemu-test
mkdir -p "$WORK"
cp /usr/share/edk2/x64/OVMF_VARS.4m.fd "$WORK/OVMF_VARS.fd"

qemu-system-x86_64 \
  -enable-kvm -m 4096 -smp 2 \
  -machine q35 \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/edk2/x64/OVMF_CODE.4m.fd \
  -drive if=pflash,format=raw,file="$WORK/OVMF_VARS.fd" \
  -cdrom "$ISO" -boot d \
  -device virtio-vga-gl -display gtk,gl=on \
  -audiodev pipewire,id=a0 -device intel-hda -device hda-duplex,audiodev=a0 \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -monitor unix:"$WORK/mon.sock",server,nowait \
  -name "FruitigerOS-test" &
QEMU_PID=$!
echo "QEMU PID $QEMU_PID"
echo "Monitor: socat - unix-connect:$WORK/mon.sock"
echo "To screenshot: echo screendump $OUT/shot.ppm | socat - unix-connect:$WORK/mon.sock"
wait $QEMU_PID

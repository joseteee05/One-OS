#!/bin/bash
set -Eeuo pipefail
ISO=$(realpath "$1")
OUT=$(dirname "$ISO")
TMP=$(mktemp -d)
PID=''
cleanup(){ if [[ -n "$PID" ]]; then kill "$PID" 2>/dev/null || true; wait "$PID" 2>/dev/null || true; fi; rm -rf "$TMP"; }
trap cleanup EXIT
xorriso -indev "$ISO" -osirrox on -extract /live "$TMP/live" >/dev/null 2>&1
KERNEL=$(find "$TMP/live" -maxdepth 1 -name 'vmlinuz*' -type f | head -1)
INITRD=$(find "$TMP/live" -maxdepth 1 -name 'initrd*' -type f | head -1)
[[ -n "$KERNEL" && -n "$INITRD" ]]
ACCEL=tcg
[[ -r /dev/kvm && -w /dev/kvm ]] && ACCEL=kvm
qemu-system-x86_64 -accel "$ACCEL" -m 6144 -smp 4 -display none -vga std \
  -no-reboot -serial "file:$OUT/boot-smoke.log" -cdrom "$ISO" \
  -kernel "$KERNEL" -initrd "$INITRD" \
  -append 'boot=live components console=tty0 console=ttyS0,115200 oneos-ci nomodeset' \
  -nic none > "$OUT/qemu.log" 2>&1 &
PID=$!
for i in $(seq 1 300); do
  if grep -q '^ONEOS_SHELL_READY' "$OUT/boot-smoke.log" 2>/dev/null; then
    echo 'PASS: Live One Shell session and window manager reported ready.' | tee "$OUT/boot-smoke-result.txt"
    exit 0
  fi
  if ! kill -0 "$PID" 2>/dev/null; then break; fi
  if grep -q '^ONEOS_SHELL_TIMEOUT' "$OUT/boot-smoke.log" 2>/dev/null; then break; fi
  sleep 2
done
echo 'FAIL: Live desktop readiness was not confirmed.' | tee "$OUT/boot-smoke-result.txt"
exit 1

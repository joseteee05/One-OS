#!/bin/bash
set -Eeuo pipefail
ISO=$(realpath "$1")
browser_arg=''
ready='^ONEOS_SHELL_READY'
if [[ ${2:-} == --one-browser ]]; then
 browser_arg=' oneos-ci-browser'
 ready='^ONEOS_BROWSER_READY'
fi
OUT=$(dirname "$ISO")
TMP=$(mktemp -d)
PID=''
cleanup(){ if [[ -n "$PID" ]]; then kill "$PID" 2>/dev/null || true; wait "$PID" 2>/dev/null || true; fi; rm -rf "$TMP"; }
trap cleanup EXIT
# Use verified live-media extraction approach from earlier builds.
xorriso -indev "$ISO" -osirrox on -extract /live "$TMP/live" >/dev/null 2>&1
KERNEL=$(find "$TMP/live" -maxdepth 1 -name 'vmlinuz*' -type f | head -1)
INITRD=$(find "$TMP/live" -maxdepth 1 -name 'initrd*' -type f | head -1)
[[ -n "$KERNEL" && -n "$INITRD" ]]
ACCEL=tcg
[[ -r /dev/kvm && -w /dev/kvm ]] && ACCEL=kvm
: > "$OUT/session-smoke.log"
truncate -s 32G "$TMP/install-test.raw"
qemu-system-x86_64 -accel "$ACCEL" -m 6144 -smp 4 -display none -vga virtio \
 -no-reboot -serial "file:$OUT/boot-smoke.log" -cdrom "$ISO" \
 -drive "file=$TMP/install-test.raw,format=raw,if=virtio" \
 -device virtio-serial-pci -chardev "file,id=diag,path=$OUT/session-smoke.log" \
 -device virtserialport,chardev=diag,name=org.ione.diagnostics \
 -monitor "unix:$TMP/monitor,server=on,wait=off" \
 -kernel "$KERNEL" -initrd "$INITRD" \
 -append "boot=live components console=tty0 console=ttyS0,115200 oneos-ci systemd.mask=serial-getty@ttyS0.service$browser_arg" \
 -nic none > "$OUT/qemu.log" 2>&1 &
PID=$!
capture(){
 python3 - "$TMP/monitor" "$OUT/live-desktop.ppm" <<'PY'
import socket,sys,time
try:
 s=socket.socket(socket.AF_UNIX);s.settimeout(3);s.connect(sys.argv[1]);s.recv(65536)
 s.sendall(('screendump '+sys.argv[2]+'\n').encode());time.sleep(2);s.close()
except OSError as e: print('Screenshot capture failed:',e)
PY
}
for i in $(seq 1 300); do
 if grep -aq "$ready" "$OUT/session-smoke.log"; then
  capture
  echo 'PASS: Live desktop, first-run Welcome, Settings, disposable disk and Calamares window confirmed.' | tee "$OUT/boot-smoke-result.txt"
  if [[ -n "$browser_arg" ]]; then
   echo 'PASS: One Browser opened and loaded the local verification page in the Live session.' | tee -a "$OUT/boot-smoke-result.txt"
  fi
  exit 0
 fi
 if ! kill -0 "$PID" 2>/dev/null; then break; fi
 if grep -aqE '^ONEOS_SHELL_TIMEOUT|^ONEOS_BROWSER_FAILED' "$OUT/session-smoke.log"; then break; fi
 if (( i % 30 == 0 )); then tail -20 "$OUT/session-smoke.log" || true; fi
 sleep 2
done
capture
tail -80 "$OUT/session-smoke.log" || true
echo 'FAIL: Live desktop or installer readiness was not confirmed.' | tee "$OUT/boot-smoke-result.txt"
exit 1

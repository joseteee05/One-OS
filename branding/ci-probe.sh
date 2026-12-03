#!/bin/bash
set -u
# Dedicated virtio diagnostics channel; never open the login console as a writer.
modprobe virtio_console 2>/dev/null || true
PORT=/dev/virtio-ports/org.ione.diagnostics
for i in $(seq 1 45); do [[ -e "$PORT" ]] && break; sleep 1; done
if [[ ! -e "$PORT" ]]; then echo 'ONEOS_CI_PORT_MISSING' | systemd-cat -t oneos-ci; exit 1; fi
exec >"$PORT" 2>&1
echo 'ONEOS_PROBE_STARTED'
for attempt in $(seq 1 240); do
 for f in /home/*/.oneos-shell-ready; do
  if [[ -f "$f" ]] && pgrep -x openbox >/dev/null && pgrep -f '^/usr/bin/python3 /usr/lib/oneos/one-shell' >/dev/null; then
   printf '\nONEOS_SHELL_READY\n'
   if grep -qw oneos-ci-browser /proc/cmdline; then
    account=$(stat -c '%U' "$f")
    if ! /usr/local/sbin/oneos-ci-browser "$account"; then
     echo 'ONEOS_BROWSER_FAILED'
     exit 1
    fi
   fi
   exit 0
  fi
 done
 if (( attempt % 10 == 1 )); then
  echo "ONEOS_DIAGNOSTIC attempt=$attempt"
  loginctl list-sessions --no-legend || true
  ps -eo user,pid,comm,args | grep -E 'sddm|Xorg|openbox|one-shell' | head -15 || true
  journalctl -b -u oneos-live-session.service -u sddm.service --no-pager -n 25 || true
  for log in /home/*/.local/state/oneos/session.log /home/*/.local/share/sddm/xorg-session.log /var/log/Xorg.0.log; do
   if [[ -f "$log" ]]; then echo "--- $log"; tail -30 "$log"; fi
  done
 fi
 sleep 2
done
printf '\nONEOS_SHELL_TIMEOUT\n'
exit 1

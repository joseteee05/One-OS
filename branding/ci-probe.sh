#!/bin/bash
set -u
exec >/dev/ttyS0 2>&1
for attempt in $(seq 1 240); do
  for f in /home/*/.oneos-shell-ready; do
    if [[ -f "$f" ]] && pgrep -x openbox >/dev/null && pgrep -f '^/usr/bin/python3 /usr/local/bin/one-shell' >/dev/null; then
      printf '\nONEOS_SHELL_READY\n'
      exit 0
    fi
  done
  if (( attempt % 15 == 0 )); then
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

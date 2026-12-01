#!/bin/bash
set -u
for attempt in $(seq 1 150); do
  for f in /home/*/.oneos-shell-ready; do
    if [[ -f "$f" ]] && pgrep -x openbox >/dev/null; then
      printf '\nONEOS_SHELL_READY\n' > /dev/ttyS0
      exit 0
    fi
  done
  sleep 2
done
printf '\nONEOS_SHELL_TIMEOUT\n' > /dev/ttyS0
exit 1

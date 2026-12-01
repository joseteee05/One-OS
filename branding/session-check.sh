#!/bin/bash
# Non-invasive session health probe. Never change panel configuration.
set -u
for attempt in $(seq 1 90); do
  if command -v qdbus6 >/dev/null; then Q=qdbus6
  elif command -v qdbus >/dev/null; then Q=qdbus
  elif [[ -x /usr/lib/qt6/bin/qdbus ]]; then Q=/usr/lib/qt6/bin/qdbus
  else exit 0; fi
  if pgrep -u "$(id -u)" -x plasmashell >/dev/null && "$Q" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'print("oneos-ready");' >/dev/null 2>&1; then
    if grep -qw 'oneos-ci' /proc/cmdline; then
      printf 'ONEOS_PLASMA_READY\n' | systemd-cat -t oneos-ci
      # Signal the isolated CI guest through its serial console (permissions may vary).
      if [[ -w /dev/ttyS0 ]]; then printf 'ONEOS_PLASMA_READY\n' > /dev/ttyS0; fi
      touch "$HOME/.oneos-plasma-ready"
    fi
    exit 0
  fi
  sleep 2
done
exit 0

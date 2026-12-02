#!/bin/bash
set -u
mkdir -p "$HOME/.local/state/oneos"
exec >>"$HOME/.local/state/oneos/session.log" 2>&1
echo "One OS session start $(date -Is) DISPLAY=$DISPLAY"
export XDG_CURRENT_DESKTOP=OneOS
export XDG_SESSION_DESKTOP=oneos
export QT_QPA_PLATFORM=xcb
if [[ -z "$DISPLAY" ]]; then echo 'Missing X11 display'; exit 1; fi
if command -v dbus-update-activation-environment >/dev/null; then dbus-update-activation-environment --systemd DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP 2>/dev/null || true; fi
openbox --config-file /usr/share/oneos/openbox.xml &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
for i in $(seq 1 50); do
  if wmctrl -m; then break; fi
  if ! kill -0 "$wm" 2>/dev/null; then echo 'Openbox exited'; exit 1; fi
  sleep .2
done
if ! wmctrl -m; then echo 'Window manager not available'; exit 1; fi
if command -v nm-applet >/dev/null; then nm-applet & fi
/usr/local/bin/one-shell
status=$?
echo "One Shell exited: $status"
exit "$status"

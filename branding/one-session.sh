#!/bin/bash
set -u
mkdir -p "$HOME/.local/state/oneos"
exec >>"$HOME/.local/state/oneos/session.log" 2>&1
echo "One OS session start $(date -Is) DISPLAY=${DISPLAY:-unset}"
export XDG_CURRENT_DESKTOP=OneOS
export XDG_SESSION_DESKTOP=oneos
export XDG_SESSION_TYPE=x11
export QT_QPA_PLATFORM=xcb
export QT_QUICK_BACKEND=software
[[ -n "${DISPLAY:-}" ]] || { echo 'Missing X11 display'; exit 1; }
if command -v dbus-update-activation-environment >/dev/null; then dbus-update-activation-environment --systemd DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP 2>/dev/null || true; fi
if [[ "${ONEOS_PREFLIGHT:-0}" == 1 ]]; then
  wmconfig="$ONEOS_ASSET_DIR/openbox.xml"
  shell="$ONEOS_ASSET_DIR/one-shell.py"
  export ONEOS_WALLPAPER="$ONEOS_ASSET_DIR/oneos.svg"
else
  wmconfig=/usr/share/oneos/openbox.xml
  shell=/usr/local/bin/one-shell
fi
openbox --config-file "$wmconfig" &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
for i in $(seq 1 50); do
  if wmctrl -m >/dev/null 2>&1; then break; fi
  if ! kill -0 "$wm" 2>/dev/null; then echo 'Openbox exited'; exit 1; fi
  sleep .2
done
if ! wmctrl -m; then echo 'Window manager not available'; exit 1; fi
if [[ "${ONEOS_PREFLIGHT:-0}" != 1 ]] && command -v nm-applet >/dev/null; then nm-applet & fi
/usr/bin/python3 "$shell"
status=$?
echo "One Shell exited: $status"
exit "$status"

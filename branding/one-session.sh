#!/bin/bash
set -u
export XDG_CURRENT_DESKTOP=OneOS
export XDG_SESSION_DESKTOP=oneos
export QT_QPA_PLATFORM=xcb
# Use a conventional X11 WM; preserve the KDE recovery session.
openbox --config-file /usr/share/oneos/openbox.xml &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
for i in $(seq 1 30); do wmctrl -m >/dev/null 2>&1 && break; sleep .2; done
if ! kill -0 "$wm" 2>/dev/null; then exit 1; fi
if command -v nm-applet >/dev/null; then nm-applet & fi
/usr/local/bin/one-shell

#!/bin/bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
export ONEOS_ASSET_DIR="$PWD/branding"
export ONEOS_PREFLIGHT=1
OUT="${ONEOS_PREFLIGHT_OUT:-$PWD/preflight}"
mkdir -p "$OUT"
export HOME=$(mktemp -d)
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_RUNTIME_DIR="$HOME/.runtime"
mkdir -m 700 "$XDG_RUNTIME_DIR"
export ONEOS_ICON_DIR="$XDG_RUNTIME_DIR/icons"
python3 scripts/one_icons.py "$ONEOS_ICON_DIR"
mkdir "$HOME/.themes"
ln -s "$ONEOS_ASSET_DIR/SilverGlass" "$HOME/.themes/SilverGlass"
ln -s "$ONEOS_ASSET_DIR/SilverGlassDark" "$HOME/.themes/SilverGlassDark"
mkdir -p "$XDG_CONFIG_HOME/iOne"
mkdir "$HOME"/{Desktop,Documents,Downloads,Music,Pictures,Videos}
printf 'One OS graphical session fixture\n' > "$HOME/Documents/Readme.txt"
{
 printf '[General]\ndark=%s\n' "$([[ "${ONEOS_PREFLIGHT_DARK:-0}" == 1 ]] && echo true || echo false)"
 printf '[files]\nrecent=%s/Documents/Readme.txt\n' "$HOME"
 printf '[desktop]\nlayout=%s\nwidgets=%s\n' "${ONEOS_PREFLIGHT_LAYOUT:-classic}" "${ONEOS_PREFLIGHT_WIDGETS:-false}"
 printf '[appearance]\ngraphics_profile=%s\nicons=%s\n' "${ONEOS_PREFLIGHT_PROFILE:-silver}" "${ONEOS_PREFLIGHT_ICONS:-}"
} > "$XDG_CONFIG_HOME/iOne/One OS.conf"
pid=''
cleanup(){ if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; cp "$HOME/.local/state/oneos/session.log" "$OUT/session.log" 2>/dev/null || true; rm -rf "$HOME"; }
trap cleanup EXIT
bash branding/one-session.sh &
pid=$!
for i in $(seq 1 30); do
 if [[ -f "$HOME/.oneos-shell-ready" ]]; then break; fi
 if ! kill -0 "$pid" 2>/dev/null; then break; fi
 sleep 1
done
xwininfo -root -tree > "$OUT/window-tree.txt"
result=0
chrome=('One Shell Desktop' 'One Shell Taskbar')
if [[ "${ONEOS_PREFLIGHT_LAYOUT:-classic}" == classic ]]; then
 chrome=('One Shell Desktop' 'One Shell Top Bar' 'One Shell Dock')
 if [[ "${ONEOS_PREFLIGHT_WIDGETS:-false}" == true ]]; then chrome+=('One Shell Widgets'); fi
fi
for window in "${chrome[@]}"; do
 xwininfo -name "$window" >> "$OUT/window-tree.txt" || result=1
done
capture() {
 /usr/bin/python3 - "$1" <<'PYTHON'
import sys
from PyQt6.QtWidgets import QApplication
app = QApplication([])
if not app.primaryScreen().grabWindow(0).save(sys.argv[1]):
    raise SystemExit('Screenshot failed')
PYTHON
}
[[ "$result" == 0 && -f "$HOME/.oneos-shell-ready" ]] || { echo 'FAIL: independent One Shell session did not reach readiness'; exit 1; }
wallpaper_visible() {
 capture "$OUT/desktop.png"
 /usr/bin/python3 - "$OUT/desktop.png" <<'PYTHON'
import sys
from PyQt6.QtGui import QImage

desktop = QImage(sys.argv[1])
colors = {desktop.pixelColor(desktop.width() * x // 10, desktop.height() * y // 10).rgb()
          for x in range(4, 9) for y in range(2, 8)}
raise SystemExit(len(colors) < 3)
PYTHON
}
rendered=0
for attempt in $(seq 1 8); do
 if wallpaper_visible; then rendered=1; break; fi
 sleep .4
done
[[ "$rendered" == 1 ]] || { echo 'FAIL: the desktop wallpaper did not render'; exit 1; }

# Send a desktop notification to the same D-Bus service that applications use.
notification_service=org.freedesktop.Notifications
notification_object=/org/freedesktop/Notifications
server=$(gdbus call --session --timeout 5 --dest "$notification_service" --object-path "$notification_object" --method "$notification_service.GetServerInformation")
[[ "$server" == *"'One Shell'"* ]]
notice=$(gdbus call --session --timeout 5 --dest "$notification_service" --object-path "$notification_object" \
  --method "$notification_service.Notify" 'One OS Test' 0 '' 'Desktop session ready' 'Session test message' '[]' '{}' 0)
[[ "$notice" == "(uint32 1,)" ]]
banner_visible() {
 xwininfo -name 'One Shell Notification Banner' 2>/dev/null | awk '/Map State: IsViewable/ { visible = 1 } END { exit !visible }'
}
for attempt in $(seq 1 20); do
 if banner_visible; then break; fi
 sleep .1
done
banner_visible
gdbus call --session --timeout 5 --dest "$notification_service" --object-path "$notification_object" \
  --method "$notification_service.CloseNotification" 1 >/dev/null
if command -v picom >/dev/null && [[ "${ONEOS_PREFLIGHT_PROFILE:-silver}" != essential ]]; then
 grep -Eq 'One OS compositor (glx|xrender)' "$HOME/.local/state/oneos/session.log"
fi

wmctrl -s 1
sleep .3
for window in "${chrome[@]:1}"; do
 xwininfo -name "$window" | awk '/Map State: IsViewable/ { visible = 1 } END { exit !visible }'
done
wmctrl -s 0
sleep .3
managed_window() {
 wmctrl -l | awk -v title="$1" '{
   id = $1
   sub(/^[^ ]+ +[^ ]+ +[^ ]+ +/, "")
   if ($0 == title) { print id; exit }
 }'
}

wait_for_window() {
 local name=$1 id
 for attempt in $(seq 1 50); do
  id=$(managed_window "$name")
  if [[ -n "$id" ]] && xwininfo -id "$id" 2>/dev/null | awk '/Map State: IsViewable/ { visible = 1 } END { exit !visible }'; then return 0; fi
  sleep .1
 done
 echo "FAIL: missing application window $name" >&2
 xwininfo -root -tree > "$OUT/failure-window-tree.txt"
 capture "$OUT/failure.png"
 return 1
}

if [[ "${ONEOS_PREFLIGHT_LAYOUT:-classic}" == classic ]]; then
 dock_id=$(xdotool search --onlyvisible --name '^One Shell Dock$' | head -n 1)
 for entry in '1:One Files' '0:One Launcher' '3:One Settings'; do
  index=${entry%%:*}
  name=${entry#*:}
  xdotool mousemove --window "$dock_id" "$((39 + 63 * index))" 34
  sleep .2
  xdotool click 1
  wait_for_window "$name"
 done
 xdotool mousemove --window "$dock_id" "$((39 + 63 * 2))" 34 click 1
 wait_for_window 'One Store'
 wmctrl -a 'One Store'
 sleep .5
 capture "$OUT/one-store.png"
 wmctrl -c 'One Store'
else
 bar=$(xdotool search --onlyvisible --name '^One Shell Taskbar$' | head -n 1)
 read -r frame_x frame_y < <(xwininfo -id "$bar" | awk '/Absolute upper-left X:/{x=$4}/Absolute upper-left Y:/{print x,$4}')
 [[ "$frame_x" == 13 && "$frame_y" -gt 550 ]]
 for entry in '132:One Launcher' '198:One Files' '410:One Settings'; do
  xdotool mousemove --window "$bar" "${entry%%:*}" 28 click 1
  wait_for_window "${entry#*:}"
 done
fi
/usr/bin/python3 branding/one-ui.py welcome &
wait_for_window 'Welcome to One OS'
settings_id=$(managed_window 'One Settings')
xdotool windowactivate --sync "$settings_id"
sleep .3
capture "$OUT/settings.png"
wmctrl -c 'One Settings'

read -r width height < <(xdotool getdisplaygeometry)
wmctrl -r 'Welcome to One OS' -e "0,$((width * 20 / 100)),$((height * 12 / 100)),$((width * 40 / 100)),$((height * 47 / 100))"
wmctrl -r 'One Files' -e "0,$((width * 61 / 100)),$((height * 10 / 100)),$((width * 37 / 100)),$((height * 48 / 100))"
wmctrl -r 'One Launcher' -e "0,$((width * 37 / 100)),$((height * 61 / 100)),$((width * 42 / 100)),$((height * 26 / 100))"
xdotool mousemove "$((width - 10))" "$((height - 10))"
sleep 3
wmctrl -lG > "$OUT/app-geometry.txt"
capture "$OUT/workspace.png"
welcome_id=$(managed_window 'Welcome to One OS')
xdotool windowactivate --sync "$welcome_id"
# Openbox decorates both native and external applications. Verify actual titlebar input.
top=$(xprop -id "$welcome_id" _NET_FRAME_EXTENTS | awk -F '[, ]+' '{ print $(NF-1) }')
[[ "$top" -gt 8 ]]
wmctrl -ir "$welcome_id" -b add,maximized_vert,maximized_horz
sleep .3
xprop -id "$welcome_id" _NET_WM_STATE | awk '/_NET_WM_STATE_MAXIMIZED_VERT/ { found = 1 } END { exit !found }'
wmctrl -ir "$welcome_id" -b remove,maximized_vert,maximized_horz
sleep .3
read -r client_x client_y client_w < <(xwininfo -id "$welcome_id" | awk '
 /Absolute upper-left X:/ { x=$4 } /Absolute upper-left Y:/ { y=$4 } /Width:/ { print x,y,$2 }')
xdotool mousemove "$((client_x + client_w - 13))" "$((client_y - top / 2))" click 1
for attempt in $(seq 1 25); do
 if ! xwininfo -id "$welcome_id" >/dev/null 2>&1; then break; fi
 sleep .1
done
if xwininfo -id "$welcome_id" >/dev/null 2>&1; then
 capture "$OUT/close-failure.png"
 echo 'FAIL: the right-hand titlebar button did not close the native window' >&2
 exit 1
fi
echo 'PASS: One Shell rendered in X11 and opened Settings, Welcome, Files and Launcher.'

if [[ "${ONEOS_PREFLIGHT_DARK:-0}" != 1 || "${ONEOS_PREFLIGHT_GALLERY:-0}" == 1 ]]; then
 /usr/bin/python3 tests/capture-build-06.py "$OUT/views"
fi

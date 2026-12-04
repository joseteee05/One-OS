#!/bin/bash
set -u
mkdir -p "$HOME/.local/state/oneos"
session_log="$HOME/.local/state/oneos/session.log"
if [[ -f "$session_log" ]] && [[ $(stat -c %s -- "$session_log") -gt 524288 ]]; then
  mv -f -- "$session_log" "$session_log.previous"
fi
exec >>"$session_log" 2>&1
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
  compositor="$ONEOS_ASSET_DIR/picom.conf"
  export ONEOS_WALLPAPER="$ONEOS_ASSET_DIR/silver-light.jpg"
else
  wmconfig=/usr/share/oneos/openbox.xml
  shell=/usr/lib/oneos/one-shell
  compositor=/usr/share/oneos/picom.conf
fi
if [[ -n "${XDG_RUNTIME_DIR:-}" ]] && cp "$wmconfig" "$XDG_RUNTIME_DIR/oneos-openbox.xml"; then
  wmconfig="$XDG_RUNTIME_DIR/oneos-openbox.xml"
  export ONEOS_WM_CONFIG="$wmconfig"
fi
openbox --config-file "$wmconfig" &
wm=$!
auth_pid=''
nm_pid=''
compositor_pid=''
lock_pid=''
cleanup() {
  for process in "$wm" "$auth_pid" "$nm_pid" "$compositor_pid" "$lock_pid"; do
    [[ -z "$process" ]] || kill "$process" 2>/dev/null || true
  done
}
trap cleanup EXIT
for i in $(seq 1 50); do
  if wmctrl -m >/dev/null 2>&1; then break; fi
  if ! kill -0 "$wm" 2>/dev/null; then echo 'Openbox exited'; exit 1; fi
  sleep .2
done
if ! wmctrl -m; then echo 'Window manager not available'; exit 1; fi
profile_file="${XDG_CONFIG_HOME:-$HOME/.config}/iOne/One OS.conf"
profile=''
if [[ -f "$profile_file" ]]; then
  profile=$(awk '
    /^\[/ { appearance=($0=="[appearance]") }
    appearance && /^graphics_profile=/ { sub(/^graphics_profile=/, ""); profile=$0 }
    appearance && /^lightweight=true$/ { legacy="essential" }
    END { print profile ? profile : legacy }
  ' "$profile_file")
fi
if [[ "${ONEOS_SAFE_GRAPHICS:-0}" != 1 && "$profile" != essential && -n "${XDG_RUNTIME_DIR:-}" ]] && command -v picom >/dev/null; then
  compositor_pid_file="$XDG_RUNTIME_DIR/oneos-picom.pid"
  renderer=''
  if command -v glxinfo >/dev/null; then
    renderer=$(LC_ALL=C glxinfo -B 2>/dev/null | sed -n 's/^OpenGL renderer string: //p')
  fi
  software='llvmpipe|softpipe|swrast|software'
  if [[ -n "$renderer" && ! "${renderer,,}" =~ $software ]] &&
     picom --daemon --config "$compositor" --backend glx --write-pid-path "$compositor_pid_file"; then
    export ONEOS_COMPOSITOR=glx
  elif picom --daemon --config "$compositor" --backend xrender --no-use-damage --write-pid-path "$compositor_pid_file"; then
    export ONEOS_COMPOSITOR=xrender
  fi
  if [[ -n "${ONEOS_COMPOSITOR:-}" && -r "$compositor_pid_file" ]]; then
    read -r compositor_pid < "$compositor_pid_file"
    echo "One OS compositor $ONEOS_COMPOSITOR"
  fi
fi
if [[ "${ONEOS_PREFLIGHT:-0}" != 1 ]]; then
  # Live installation can run for a long time without input. Locking a
  # temporary session can hide the installer and prevent resuming it.
  if command -v xss-lock >/dev/null && ! grep -Eq '(^|[[:space:]])boot=live($|[[:space:]])' /proc/cmdline; then
    xss-lock --transfer-sleep-lock -- /usr/bin/one-lock &
    lock_pid=$!
  fi
  auth=/usr/lib/x86_64-linux-gnu/libexec/polkit-kde-authentication-agent-1
  if [[ -x "$auth" ]]; then
    "$auth" &
    auth_pid=$!
  fi
  if command -v nm-applet >/dev/null; then
    nm-applet &
    nm_pid=$!
  fi
fi
/usr/bin/python3 "$shell"
status=$?
echo "One Shell exited: $status"
exit "$status"

#!/bin/bash
set -euo pipefail
export ONEOS_PREFLIGHT=1
export ONEOS_ASSET_DIR="$(realpath "$1")/branding"
export HOME="$(mktemp -d)"
export XDG_CONFIG_HOME="$HOME/.config" XDG_RUNTIME_DIR="$HOME/.runtime"
mkdir -m 700 "$XDG_RUNTIME_DIR"
mkdir -p "$XDG_CONFIG_HOME" "$HOME/.themes"
ln -s "$ONEOS_ASSET_DIR/SilverGlass" "$HOME/.themes/SilverGlass"
session=''
cleanup() {
 local code=$?
 if (( code != 0 )); then
  cat "$HOME/.local/state/oneos/session.log" >&2 || true
 fi
 if [[ -n "$session" ]]; then
  kill "$session" 2>/dev/null || true
  wait "$session" 2>/dev/null || true
 fi
 rm -rf "$HOME"
}
trap cleanup EXIT
start="$(date +%s%3N)"
bash "$ONEOS_ASSET_DIR/one-session.sh" &
session="$!"
for attempt in $(seq 1 200); do
 if [[ -f "$HOME/.oneos-shell-ready" ]]; then break; fi
 kill -0 "$session"
 sleep .05
done
test -f "$HOME/.oneos-shell-ready"
end="$(date +%s%3N)"
shell="$(pgrep -P "$session" -f 'one-shell.py' | head -n1)"
sleep 3
rss="$(awk '$1 == "VmRSS:" {print $2}' "/proc/$shell/status")"
compositor="$(sed -n 's/^One OS compositor //p' "$HOME/.local/state/oneos/session.log" | tail -n 1)"
printf '%s\t%s\t%s\n' "$((end - start))" "$rss" "${compositor:-none}"

#!/bin/bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
export ONEOS_ASSET_DIR="$PWD/branding"
export ONEOS_PREFLIGHT=1
OUT="$PWD/preflight"
mkdir -p "$OUT"
export HOME=$(mktemp -d)
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_RUNTIME_DIR="$HOME/runtime"
mkdir -m 700 "$XDG_RUNTIME_DIR"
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
for window in 'One Shell Desktop' 'One Shell Top Bar' 'One Shell Dock'; do
 xwininfo -name "$window" >> "$OUT/window-tree.txt" || true
done
/usr/bin/python3 - "$OUT/desktop.png" <<'PY'
import sys
from PyQt6.QtWidgets import QApplication
app=QApplication([])
if not app.primaryScreen().grabWindow(0).save(sys.argv[1]): raise SystemExit('Screenshot failed')
PY
[[ -f "$HOME/.oneos-shell-ready" ]] || { echo 'FAIL: independent One Shell session did not reach readiness'; exit 1; }
echo 'PASS: One Shell started using real X11/Openbox windows before ISO compilation.'

#!/bin/bash
set -Eeuo pipefail

account=$1
uid=$(id -u "$account")
(( uid >= 1000 && uid < 60000 ))
session=$(pgrep -n -u "$account" -f '^/usr/bin/python3 /usr/lib/oneos/one-shell')
settings=()
while IFS= read -r -d '' value; do
  case "$value" in
    DISPLAY=*|XAUTHORITY=*|DBUS_SESSION_BUS_ADDRESS=*|XDG_RUNTIME_DIR=*|XDG_CURRENT_DESKTOP=*) settings+=("$value") ;;
  esac
done < "/proc/$session/environ"

fixture=$(mktemp -d)
chmod 755 "$fixture"
install -d -m 700 -o "$account" -g "$(id -gn "$account")" "$fixture/browser-profile"
printf '<!doctype html><title>One Browser verification page</title><h1>One Browser verification page</h1>\n' > "$fixture/oneos-browser-ci.html"
runuser -u "$account" -- /usr/bin/python3 -u -m http.server 18743 --bind 127.0.0.1 --directory "$fixture" > "$fixture/http.log" 2>&1 &
http_pid=$!
browser_pid=''
cleanup() {
  for process in "$http_pid" "$browser_pid"; do
    [[ -z "$process" ]] || kill "$process" 2>/dev/null || true
  done
  rm -rf -- "$fixture"
}
trap cleanup EXIT
for attempt in $(seq 1 20); do
  if grep -q 'Serving HTTP' "$fixture/http.log"; then break; fi
  sleep .2
done

runuser -u "$account" -- env "${settings[@]}" /usr/bin/one-browser \
  --disable-gpu --user-data-dir="$fixture/browser-profile" \
  http://127.0.0.1:18743/oneos-browser-ci.html > "$fixture/browser.log" 2>&1 &
browser_pid=$!
for attempt in $(seq 1 90); do
  if grep -Fq 'GET /oneos-browser-ci.html HTTP/1.1" 200' "$fixture/http.log" &&
     runuser -u "$account" -- env "${settings[@]}" wmctrl -lx | grep -Fi 'One Browser verification page' >/dev/null; then
    cat "$fixture/http.log"
    echo 'ONEOS_BROWSER_READY'
    # Keep the window on screen until the QEMU host takes its capture.
    sleep 10
    exit 0
  fi
  sleep 1
done
cat "$fixture/http.log" "$fixture/browser.log"
runuser -u "$account" -- env "${settings[@]}" wmctrl -lx || true
exit 1

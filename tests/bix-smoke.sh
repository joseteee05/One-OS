#!/usr/bin/env bash
set -Eeuo pipefail

output=$1
export XDG_RUNTIME_DIR
XDG_RUNTIME_DIR=$(mktemp -d)
export WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1
export GDK_BACKEND=wayland
trap 'jobs -pr | xargs -r kill; rm -rf -- "$XDG_RUNTIME_DIR"' EXIT

cat > "$XDG_RUNTIME_DIR/sway.conf" <<'EOF'
xwayland disable
output HEADLESS-1 mode 1280x720
output HEADLESS-1 bg /oneos/branding/oneos-12-wallpaper.jpg fill
EOF
sway -c "$XDG_RUNTIME_DIR/sway.conf" > "$output/sway.log" 2>&1 &
pipewire > "$output/pipewire.log" 2>&1 &
for _ in {1..100}; do
    if [[ -S "$XDG_RUNTIME_DIR/pipewire-0" ]] && pw-cli info 0 >/dev/null 2>&1; then
        break
    fi
    sleep .1
done
pw-cli info 0 >/dev/null
mkdir -m 700 -- "$XDG_RUNTIME_DIR/pulse"
pipewire-pulse > "$output/pipewire-pulse.log" 2>&1 &
wireplumber > "$output/wireplumber.log" 2>&1 &
for _ in {1..100}; do
    socket=$(find "$XDG_RUNTIME_DIR" -maxdepth 1 -type s -name 'wayland-*' -print -quit)
    if [[ -n "$socket" && -S "$XDG_RUNTIME_DIR/pulse/native" ]] && pactl info >/dev/null 2>&1; then
        export WAYLAND_DISPLAY
        WAYLAND_DISPLAY=$(basename -- "$socket")
        break
    fi
    sleep .1
done
: "${WAYLAND_DISPLAY:?Wayland and PipeWire did not start}"

pactl load-module module-null-sink sink_name=bix_test
pactl load-module module-remap-source master=bix_test.monitor source_name=bix_mic
for _ in {1..100}; do
    if pactl set-default-source bix_mic 2>/dev/null && pactl set-default-sink bix_test 2>/dev/null; then
        break
    fi
    sleep .1
done
[[ $(pactl get-default-source) == bix_mic ]]
[[ $(pactl get-default-sink) == bix_test ]]
espeak-ng -v es -s 140 -w "$XDG_RUNTIME_DIR/phrase.wav" 'Dime la hora.'

desktop-file-validate /usr/share/applications/oneos-bix.desktop
PYTHONPATH=/usr/lib/oneos/bix /usr/bin/python3 -B /oneos/tests/bix-smoke.py "$output"

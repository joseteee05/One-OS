#!/usr/bin/env bash
set -Eeuo pipefail

for render_node in /dev/dri/renderD*; do
    if [[ -c "$render_node" && -r "$render_node" && -w "$render_node" ]]; then
        exec /usr/bin/one-browser "$@"
    fi
done

export LIBGL_ALWAYS_SOFTWARE=1
if [[ -n ${DISPLAY:-} ]]; then
    exec /usr/bin/one-browser --ozone-platform=x11 --disable-gpu "$@"
fi

exec /usr/bin/one-browser --disable-gpu "$@"

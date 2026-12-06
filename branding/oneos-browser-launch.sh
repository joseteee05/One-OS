#!/usr/bin/env bash
set -Eeuo pipefail

for render_node in /dev/dri/renderD*; do
    if [[ -c "$render_node" && -r "$render_node" && -w "$render_node" ]]; then
        exec /usr/bin/one-browser "$@"
    fi
done

exec /usr/bin/one-browser --disable-gpu "$@"

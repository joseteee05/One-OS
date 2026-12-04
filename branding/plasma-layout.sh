#!/bin/sh
# Apply the preview layout once for a fresh profile in its own Plasma session.
set -eu
flag="${XDG_CONFIG_HOME:-$HOME/.config}/oneos-prepare-layout"
[ -f "$flag" ] || exit 0
layout=$(cat /usr/share/oneos/layout.js)
attempt=0
while [ "$attempt" -lt 30 ]; do
    if busctl --user call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s "$layout"; then
        rm -- "$flag"
        exit 0
    fi
    attempt=$((attempt + 1))
    sleep 1
done
exit 1

#!/usr/bin/env bash
set -Eeuo pipefail

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source_files="$repo/branding/bix"
out=$(realpath -m -- "${1:-oneos-bix_1.0.1_amd64.deb}")
mkdir -p "$(dirname -- "$out")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
root="$work/package"
assets="$root/usr/lib/oneos/bix"
doc="$root/usr/share/doc/oneos-bix"

download() {
    local url=$1 checksum=$2 destination=$3
    curl -fsSL --proto '=https' --retry 2 --max-time 180 --output "$destination" "$url"
    printf '%s  %s\n' "$checksum" "$destination" | sha256sum --check
}

download 'https://files.pythonhosted.org/packages/fc/ca/83398cfcd557360a3d7b2d732aee1c5f6999f68618d1645f38d53e14c9ff/vosk-0.3.45-py3-none-manylinux_2_12_x86_64.manylinux2010_x86_64.whl' \
    25e025093c4399d7278f543568ed8cc5460ac3a4bf48c23673ace1e25d26619f "$work/vosk.whl"
download 'https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip' \
    09b239888f633ef2f0b4e09736e3d9936acfd810bc65d53fad45261762c6511f "$work/es.zip"
download 'https://raw.githubusercontent.com/alphacep/vosk-api/v0.3.45/COPYING' \
    bb618af833c817ab01c1564bd3ec75ba4b4f9cf30910a4a2168e30a674ee8cc6 "$work/Apache-2.0"

install -d "$assets" "$doc" "$root/DEBIAN"
unzip -p "$work/vosk.whl" vosk/libvosk.so > "$assets/libvosk.so"
unzip -q "$work/es.zip" -d "$work"
mv -- "$work/vosk-model-small-es-0.42" "$assets/es"
chmod -R u+rwX,go+rX,go-w "$assets"
install -m 0644 "$source_files"/{app,speech}.py "$source_files"/{microphone,stop}.png "$assets/"
install -Dm755 "$source_files/oneos-bix" "$root/usr/bin/oneos-bix"
install -Dm644 "$source_files/oneos-bix.desktop" "$root/usr/share/applications/oneos-bix.desktop"
install -m 0644 "$source_files/copyright" "$work/Apache-2.0" "$doc/"
cat > "$root/DEBIAN/control" <<'EOF'
Package: oneos-bix
Version: 1.0.1
Section: utils
Priority: optional
Architecture: amd64
Maintainer: One OS Project
Depends: python3, python3-gi, gir1.2-gtk-4.0, gir1.2-gtk4layershell-1.0, libgtk4-layer-shell0, pipewire-bin, espeak-ng, libc6, libstdc++6, libgcc-s1
Description: BIX voice assistant for One OS
 Centered launcher for typed and spoken commands, with a bundled Spanish
 recognition model and speech synthesis on the device.
EOF
dpkg-deb --root-owner-group -Zxz --build "$root" "$out"
sha256sum "$out"

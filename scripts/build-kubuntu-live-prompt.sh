#!/usr/bin/env bash
set -Eeuo pipefail

# Rebuild the upstream live chooser with its network, language and installer logic intact.
source_url=https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/kubuntu-installer-prompt/26.04.3
source_sha=c66d1ace10a929992fd1d03824610f340e60eed1dac76dccfd872353eebc2c82
archive=kubuntu-installer-prompt_26.04.3.tar.xz

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
curl --fail --location --retry 4 --retry-all-errors --output "$archive" "$source_url/$archive"
printf '%s  %s\n' "$source_sha" "$archive" | sha256sum --check
tar -xJf "$archive"
cd kubuntu-installer-prompt
find src -type f \( -name '*.ui' -o -name '*.ts' \) -exec sed -i 's/\bKubuntu\b/ONE OS/g' {} +

assets=/oneos/branding
/usr/bin/python3 - "$assets/oneos-12-wallpaper.jpg" <<'PY'
import sys
from PIL import Image, ImageOps

with Image.open(sys.argv[1]) as source:
    ImageOps.fit(source, (1560, 960), Image.Resampling.LANCZOS).save('img/background.png')
PY
rsvg-convert --width=92 --height=92 --output "$work/mark.png" "$assets/oneos-icon.svg"
rsvg-convert --width=340 --height=94 --output "$work/wordmark.png" "$assets/oneos-wordmark.svg"
python3 - "$work" <<'PY'
from pathlib import Path
import sys

from PIL import Image

work = Path(sys.argv[1])
wordmark = Image.open(work / 'wordmark.png').convert('RGBA')
mark = Image.open(work / 'mark.png').convert('RGBA')
canvas = Image.new('RGBA', (468, 100))
canvas.alpha_composite(mark, (0, 4))
canvas.alpha_composite(wordmark, (118, 3))
canvas.save('img/kubuntu-logo.png')
PY

cmake -S . -B "$work/build" -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --parallel 4
install -m 755 "$work/build/kubuntu-installer-prompt" /out/kubuntu-installer-prompt

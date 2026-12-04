#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/pear-base.conf"
base=${1:?Destination for the pinned upstream ISO is required}

if [[ ! -f $base ]]; then
  mkdir -p "$(dirname -- "$base")"
  link_file=$(mktemp)
  trap 'rm -f -- "$link_file" "$base.part"' EXIT
  echo 'Downloading the pinned Pear Project Debian image through its free download endpoint.'
  curl -fsS --proto '=https' --max-time 30 --retry 3 --json "{\"file\":\"$base_name\"}" \
    https://iso.pearos.xyz/freepoint > "$link_file"
  python3 - "$link_file" "$base_name" <<'PY' | curl -fsS --proto '=https' --connect-timeout 30 --max-time 2700 --config - --output "$base.part"
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

url = json.loads(Path(sys.argv[1]).read_text())['url']
parts = urlsplit(url)
if parts.scheme != 'https' or parts.netloc != 'iso.pearos.xyz' or parts.path != '/iso/' + sys.argv[2] or '"' in url or '\n' in url:
    raise SystemExit('Unexpected Pear Project download URL')
print(f'url = "{url}"')
PY
  printf '%s  %s\n' "$base_sha" "$base.part" | sha256sum --check --status
  mv "$base.part" "$base"
fi
printf '%s  %s\n' "$base_sha" "$base" | sha256sum --check --status
echo 'Verified the pinned upstream ISO.'

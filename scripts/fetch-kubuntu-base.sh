#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/kubuntu-base.conf"
base=${1:?Destination for the pinned upstream ISO is required}
if [[ ! -f $base ]]; then
  mkdir -p "$(dirname -- "$base")"
  trap 'rm -f -- "$base.part"' EXIT
  curl -fsS --proto '=https' --retry 4 --connect-timeout 20 --max-time 2400 \
    "$base_origin/$base_name" --output "$base.part"
  printf '%s  %s\n' "$base_sha" "$base.part" | sha256sum --check --status
  mv "$base.part" "$base"
fi
printf '%s  %s\n' "$base_sha" "$base" | sha256sum --check --status
printf 'Verified %s against the pinned official SHA-256.\n' "$base_name"

#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo.' >&2; exit 1; }
apt-get update
apt-get install -y --no-install-recommends curl ca-certificates gnupg debian-keyring xorriso squashfs-tools initramfs-tools-core python3

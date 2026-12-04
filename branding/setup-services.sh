#!/bin/bash
# Install optional system services on systems upgraded from One OS 2.0.
set -Eeuo pipefail
[[ "$EUID" == 0 && -f /etc/oneos-release && "$#" == 1 ]] || exit 1
if grep -qw 'boot=live' /proc/cmdline; then
  echo 'Install One OS before changing system packages.' >&2
  exit 1
fi
source /usr/lib/oneos/service-packages.sh
case "$1" in
  printing) packages=("${oneos_printing_packages[@]}") ;;
  connectivity) packages=("${oneos_link_packages[@]}" "${oneos_airplay_packages[@]}") ;;
  *) exit 2 ;;
esac
exec 9>/run/lock/oneos-services.lock
flock -w 20 9
export DEBIAN_FRONTEND=noninteractive
/usr/bin/apt-get -o Acquire::Retries=2 -o APT::Update::Error-Mode=any update
/usr/bin/apt-get -y --no-install-recommends --no-remove -o DPkg::Lock::Timeout=30 install "${packages[@]}"
if [[ "$1" == connectivity ]]; then
  install -Dm644 /usr/share/oneos/pipewire-airplay.conf /etc/pipewire/pipewire.conf.d/60-oneos-airplay.conf
fi

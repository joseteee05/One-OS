#!/bin/bash
# Read verified backups created by the two-account maintenance fixture.
set -Eeuo pipefail
export LC_ALL=C.UTF-8
exec > >(tee /dev/virtio-ports/org.ione.maintenance) 2>&1
trap 'status=$?; printf "MAINTENANCE FAILED at line %s (status %s)\n" "$LINENO" "$status"; exit "$status"' ERR
[[ ${SUDO_USER:?} == oneosqa ]]
udevadm settle --timeout=10
disk=$(readlink -e /dev/disk/by-id/virtio-ONEOS_QA_BACKUP)
[[ -b "$disk" && "$(blkid -s LABEL -o value "$disk")" == ONEOS_QA_BACKUP ]]
backup=/mnt/oneos-qa-backup
mkdir -p "$backup"
mount -o ro,noload "$disk" "$backup"
trap 'umount "$backup"' EXIT
useradd --create-home --shell /bin/bash oneosqa-alt
recovery=/usr/lib/oneos/one_recovery.py
for user in oneosqa oneosqa-alt; do
  copy=$(find "$backup/$user" -maxdepth 1 -type d -name 'OneOS-*-Backup' -print -quit)
  runuser -u "$user" -- /usr/bin/python3 "$recovery" verify "$copy"
  restored=$(runuser -u "$user" -- /usr/bin/python3 "$recovery" restore "$copy")
  if [[ "$user" == oneosqa ]]; then
    cmp <(printf 'One OS personal file fixture\n') "$restored/Documents/keep-me.txt"
    cmp <(printf '[desktop]\nwidgets=false\n') "$restored/.config/iOne/QA.conf"
  else
    cmp <(printf 'Second account fixture\n') "$restored/Documents/second.txt"
    if [[ -f /etc/oneos-plasma-release ]]; then
      cmp <(printf '[desktop]\nwidgets=true\n') "$restored/.config/iOne/QA.conf"
    fi
  fi
done
printf 'one os recovery after reinstall verified\n'

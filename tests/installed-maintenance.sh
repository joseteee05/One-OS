#!/bin/bash
# Called in the disposable installed-systems VM, with its own backup disk.
set -Eeuo pipefail
export LC_ALL=C.UTF-8
exec > >(tee /dev/virtio-ports/org.ione.maintenance) 2>&1
trap 'status=$?; printf "MAINTENANCE FAILED at line %s (status %s)\n" "$LINENO" "$status"; exit "$status"' ERR
account=${SUDO_USER:?}
home_dir=$(getent passwd "$account" | cut -d: -f6)
[[ -d "$home_dir" && "$account" == oneosqa ]]
second_account=oneosqa-alt
useradd --create-home --shell /bin/bash "$second_account"
second_home=$(getent passwd "$second_account" | cut -d: -f6)
updates=/mnt/oneos-qa
backup=/mnt/oneos-qa-backup
udevadm settle --timeout=10
lsblk --output NAME,TYPE,SIZE,FSTYPE,SERIAL,MOUNTPOINTS
disk=$(readlink -e /dev/disk/by-id/virtio-ONEOS_QA_BACKUP || true)
if [[ -z "$disk" ]]; then
  mapfile -t disks < <(lsblk -dnpo PATH,TYPE,SERIAL | awk '$2 == "disk" && $3 == "ONEOS_QA_BACKUP" { print $1 }')
  [[ ${#disks[@]} -eq 1 ]]
  disk=${disks[0]}
fi
# Only allow the empty 1 GiB fixture, independently of PCI enumeration order.
[[ -b "$disk" && "$(lsblk -bdno SIZE "$disk")" == 1073741824 ]]
[[ "$(lsblk -nro TYPE "$disk")" == disk && -z "$(lsblk -nro FSTYPE,MOUNTPOINTS "$disk" | tr -d '[:space:]')" ]]
mountpoint -q "$updates"
package=oneos-desktop
[[ ! -f /etc/oneos-plasma-release ]] || package=oneos-desktop-plasma
before=$(dpkg-query -W -f='${Version}' "$package")
next=$(dpkg-deb -f "$updates/update.deb" Version)
dpkg --compare-versions "$next" gt "$before"

runuser -u "$account" -- mkdir -p "$home_dir/Documents" "$home_dir/.config/iOne"
runuser -u "$second_account" -- mkdir -p "$second_home/Documents" "$second_home/.config/iOne"
printf 'One OS personal file fixture\n' > "$home_dir/Documents/keep-me.txt"
printf '[desktop]\nwidgets=false\n' > "$home_dir/.config/iOne/QA.conf"
chown "$account" "$home_dir/Documents/keep-me.txt" "$home_dir/.config/iOne/QA.conf"
printf 'Second account fixture\n' > "$second_home/Documents/second.txt"
printf '[desktop]\nwidgets=true\n' > "$second_home/.config/iOne/QA.conf"
chown "$second_account" "$second_home/Documents/second.txt" "$second_home/.config/iOne/QA.conf"
files=("$home_dir/Documents/keep-me.txt" "$home_dir/.config/iOne/QA.conf"
       "$second_home/Documents/second.txt" "$second_home/.config/iOne/QA.conf")
original=$(sha256sum "${files[@]}")
accounts_before=$(getent passwd "$account" "$second_account")
# A preview certificate is trusted only by the disposable guest. The release
# binary continues to pin the canonical GitHub workflow.
if [[ -f "$updates/preview-identity.txt" ]]; then
  read -r identity < "$updates/preview-identity.txt"
  case "$identity" in
    https://github.com/joseteee05/One-OS/.github/workflows/pear-prototype.yml@refs/heads/one-os-bix-interface|    https://github.com/joseteee05/One-OS/.github/workflows/pear-prototype.yml@refs/heads/one-os-installer-12.0.9)
      ;;
    *)
      printf 'Unexpected workflow identity in the disposable update fixture: %s\n' "$identity" >&2
      exit 1
      ;;
  esac
  sed -i "s|^PLASMA_IDENTITY = .*|PLASMA_IDENTITY = '$identity'|" /usr/lib/oneos/one_updates.py
fi
cp "$updates/update.deb" /tmp/oneos-update-corrupted.deb
printf 'modified\n' >> /tmp/oneos-update-corrupted.deb
if /usr/lib/oneos/maintain install /tmp/oneos-update-corrupted.deb "$updates/update.deb.sigstore.json"; then
  echo 'ERROR: A modified update was accepted' >&2
  exit 1
fi
test "$(dpkg-query -W -f='${Version}' "$package")" = "$before"
/usr/lib/oneos/maintain install "$updates/update.deb" "$updates/update.deb.sigstore.json"
[[ "$(dpkg-query -W -f='${Version}' "$package")" == "$next" ]]
if [[ "$package" == oneos-desktop-plasma ]]; then
  grep -Fxq "VERSION_ID=\"$next\"" /etc/os-release
  # Stopping after unpack reproduces an interrupted transaction with configuration pending.
  dpkg --unpack "$updates/update.deb"
  [[ "$(dpkg-query -W -f='${db:Status-Status}' "$package")" == unpacked ]]
  /usr/lib/oneos/maintain repair
  [[ "$(dpkg-query -W -f='${db:Status-Status} ${Version}' "$package")" == "installed $next" ]]
fi
[[ "$(getent passwd "$account" "$second_account")" == "$accounts_before" ]]
[[ "$(sha256sum "${files[@]}")" == "$original" ]]

if [[ -f "$updates/test-rollback" ]]; then
  /usr/lib/oneos/maintain repair-boot-menu
  grep -Fq 'oneos.rollback' /boot/grub/grub.cfg
  /usr/lib/oneos/maintain rollback-once
  grep -Fq 'oneos-rollback' <(grub-editenv /boot/grub/grubenv list)
fi

if [[ -f /usr/lib/oneos/file_history.py ]]; then
  runuser -u "$account" -- /usr/bin/python3 /usr/lib/oneos/file_history.py track "$home_dir/Documents/keep-me.txt"
  runuser -u "$account" -- sh -c 'printf "%s\n" "Edited in the disposable test account" > "$1"' sh "$home_dir/Documents/keep-me.txt"
  runuser -u "$account" -- /usr/bin/python3 /usr/lib/oneos/file_history.py update
  copy=$(runuser -u "$account" -- /usr/bin/python3 /usr/lib/oneos/file_history.py restore "$home_dir/Documents/keep-me.txt" 2)
  grep -Fxq 'One OS personal file fixture' "$copy"
  runuser -u "$account" -- cp -- "$copy" "$home_dir/Documents/keep-me.txt"
  [[ "$(sha256sum "${files[@]}")" == "$original" ]]
  printf 'one os file history verified\n'
fi

mkdir -p "$backup"
mkfs.ext4 -F -L ONEOS_QA_BACKUP "$disk" >/dev/null
mount "$disk" "$backup"
trap 'umount "$backup"' EXIT
recovery=/usr/lib/oneos/one_recovery.py
for user in "$account" "$second_account"; do
  mkdir "$backup/$user"
  chown "$user" "$backup/$user"
  runuser -u "$user" -- /usr/bin/python3 "$recovery" backup "$backup/$user"
  copy=$(find "$backup/$user" -maxdepth 1 -type d -name 'OneOS-*-Backup' -print -quit)
  runuser -u "$user" -- /usr/bin/python3 "$recovery" verify "$copy"
done
copy=$(find "$backup/$account" -maxdepth 1 -type d -name 'OneOS-*-Backup' -print -quit)
restored=$(runuser -u "$account" -- /usr/bin/python3 "$recovery" restore "$copy")
cmp "$restored/Documents/keep-me.txt" "$home_dir/Documents/keep-me.txt"
cmp "$restored/.config/iOne/QA.conf" "$home_dir/.config/iOne/QA.conf"
if [[ -f "$updates/store-transaction.py" ]]; then
  apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=25 -o Acquire::https::Timeout=25 update
  QT_QPA_PLATFORM=offscreen ONEOS_TEST_DISPOSABLE_APT=1 ONEOS_STORE_MODULES=/usr/lib/oneos \
    /usr/bin/python3 "$updates/store-transaction.py"
  runuser -u "$account" -- dbus-run-session -- env QT_QPA_PLATFORM=offscreen \
    ONEOS_TEST_DISPOSABLE_APT=1 ONEOS_STORE_MODULES=/usr/lib/oneos \
    /usr/bin/python3 "$updates/store-transaction.py" --flatpak
fi
checkpoint=/var/tmp/oneos-qa-persistence
install -d -m 700 "$checkpoint"
printf '%s\n' "$original" > "$checkpoint/files.sha256"
printf '%s\n' "$accounts_before" > "$checkpoint/accounts"
printf '%s\n' "$next" > "$checkpoint/version"
if [[ -f "$updates/test-rollback" ]]; then
  printf '%s\n' "$before" > "$checkpoint/version"
  touch "$checkpoint/rollback"
fi
if [[ "$package" == oneos-desktop-plasma ]]; then
  cat > "$checkpoint/verify.sh" <<'CHECK'
#!/bin/bash
set -euo pipefail
checkpoint=/var/tmp/oneos-qa-persistence
exec > /dev/virtio-ports/org.ione.maintenance 2>&1
sha256sum --quiet --check "$checkpoint/files.sha256"
getent passwd oneosqa oneosqa-alt | cmp - "$checkpoint/accounts"
dpkg-query -W -f='${Version}\n' oneos-desktop-plasma | cmp - "$checkpoint/version"
grep -Fxq "VERSION_ID=\"$(cat "$checkpoint/version")\"" /etc/os-release
if [[ -f "$checkpoint/rollback" ]]; then
  grep -qw oneos.rollback /proc/cmdline
  systemctl is-active --quiet oneos-rollback.service
fi
printf 'one os data and accounts verified after reboot\n'
CHECK
  chmod 0700 "$checkpoint/verify.sh"
  umount "$backup"
  trap - EXIT
  systemd-run --quiet --unit=oneos-qa-reboot --on-active=20s /usr/bin/systemctl --check-inhibitors=no reboot
fi
printf 'one os update verified\n'

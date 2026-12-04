#!/usr/bin/env bash
set -Eeuo pipefail
umask 022

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
base_name=pearOS-Goldwing-Beta-2026.11-x86_64.iso
base_sha=42b11942216c57fe1ef096cd3bb9d52c378828800eb4fc09b4e6d2f20906a094
image=OneOS-2.2-Preview-x86_64.iso
out="$repo/dist"
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/oneos-pear.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$out"
base=${ONEOS_PEAR_BASE:-"$work/$base_name"}
browser=${ONEOS_BROWSER_DEB:?One Browser package is required}
vivid=${ONEOS_ICON_ART:?The supplied Vivid icon pack is required}
read -r browser_hash < "$repo/branding/one-browser.sha256"
printf '%s  %s\n' "$browser_hash" "$browser" | sha256sum --check --status
[[ $(find "$vivid" -maxdepth 1 -name '*.png' | wc -l) == 200 ]]

if [[ ! -f $base ]]; then
  echo 'Downloading the pinned Pear Project Debian image through its free download endpoint.'
  curl -fsS --proto '=https' --max-time 30 --retry 3 --json "{\"file\":\"$base_name\"}" \
    https://iso.pearos.xyz/freepoint > "$work/link.json"
  python3 - "$work/link.json" "$base_name" <<'PY' | curl -fsS --proto '=https' --connect-timeout 30 --max-time 2700 --config - --output "$base.part"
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
  mv "$base.part" "$base"
fi
printf '%s  %s\n' "$base_sha" "$base" | sha256sum --check --status

echo 'Extracting the boot layout and verified Live filesystem.'
xorriso -indev "$base" -osirrox on \
  -extract /live/filesystem.squashfs "$work/base.squashfs" \
  -extract /live/initrd "$work/initrd" \
  -extract /syslinux/isolinux.cfg "$work/isolinux.cfg" \
  -extract /boot/efi.img "$work/efi.img" \
  -extract /EFI/BOOT/ploader.conf "$work/ploader.conf"
unsquashfs -processors 4 -d "$work/root" "$work/base.squashfs"
rm "$work/base.squashfs"
root="$work/root"

echo 'Installing the One OS applications, artwork and desktop identity.'
cp "$work/isolinux.cfg" "$work/temporary-boot.cfg"
ONEOS_ICON_ART="$vivid" python3 "$repo/scripts/customize.py" "$root" "$repo/branding" \
  "$work/temporary-boot.cfg" "$work/native"
# Keep the Pear Project Plasma session and use One OS's native apps and greeter.
cp -a "$work/native/usr/." "$root/usr/"
install -Dm644 "$work/native/etc/oneos-release" "$root/etc/oneos-release"
install -Dm644 "$work/native/etc/grub.d/41_oneos_menu" "$root/etc/grub.d/41_oneos_menu"
chmod 755 "$root/etc/grub.d/41_oneos_menu"
rm -f "$root/usr/share/xsessions/oneos.desktop" "$root/usr/share/xsessions/oneos-diagnostic.desktop"
python3 "$repo/scripts/rebrand-pear.py" "$root"
printf 'One OS 2.2 Preview \\n \\l\n' > "$root/etc/issue"
printf 'One OS 2.2 Preview\n' > "$root/etc/issue.net"
install -Dm644 "$browser" "$root/tmp/one-browser.deb"

# Use the Debian suite and dependencies already present in the pinned Pear image.
unshare --mount --propagation private -- bash -s -- "$root" <<'CHROOT'
set -Eeuo pipefail
root=$1
mkdir -p "$root/dev/pts" "$root/proc" "$root/sys"
mount --bind /dev "$root/dev"
mount --bind /dev/pts "$root/dev/pts"
mount -t proc proc "$root/proc"
mount --bind /sys "$root/sys"
for path in etc/resolv.conf usr/sbin/policy-rc.d; do
  if [[ -e "$root/$path" || -L "$root/$path" ]]; then mv "$root/$path" "$root/$path.oneos-original"; fi
done
cp -L /etc/resolv.conf "$root/etc/resolv.conf"
printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d"
chmod 755 "$root/usr/sbin/policy-rc.d"
chroot "$root" env DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::Retries=3 update
chroot "$root" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends --no-remove \
  /tmp/one-browser.deb python3-pyqt6 python3-pyqt6.qtsvg python3-gi qt6-svg-plugins
chroot "$root" test -s /usr/share/pixmaps/com.ione.onebrowser.png
chroot "$root" update-alternatives --install /usr/bin/x-www-browser x-www-browser /usr/bin/one-browser 200
chroot "$root" test -e /usr/share/wayland-sessions/plasma.desktop
chroot "$root" env QT_QPA_PLATFORM=offscreen ONEOS_SMOKE_TEST=1 /usr/bin/one-ui settings
if [[ -d "$root/home/liveuser/.config" ]]; then chroot "$root" chown -hR liveuser:liveuser /home/liveuser/.config; fi
chroot "$root" plymouth-set-default-theme oneos
mapfile -t versions < <(find "$root/lib/modules" -mindepth 1 -maxdepth 1 -type d -printf '%f\n')
[[ ${#versions[@]} == 1 ]]
chroot "$root" mkinitramfs -o /tmp/oneos-live-initrd "${versions[0]}"
install -Dm644 "$root/tmp/oneos-live-initrd" "$root/boot/initrd.img-${versions[0]}"
rm -f "$root/tmp/one-browser.deb"
chroot "$root" apt-get clean
for path in etc/resolv.conf usr/sbin/policy-rc.d; do
  rm -f "$root/$path"
  if [[ -e "$root/$path.oneos-original" || -L "$root/$path.oneos-original" ]]; then mv "$root/$path.oneos-original" "$root/$path"; fi
done
CHROOT
mv "$root/tmp/oneos-live-initrd" "$work/initrd"
lsinitramfs "$work/initrd" > "$work/initrd.list"
grep -q 'themes/oneos/oneos.script$' "$work/initrd.list"
grep -q 'scripts/live$' "$work/initrd.list"

echo 'Branding the BIOS and UEFI Live menus.'
sed -Ei 's/pear[ ]?os Live/One OS Live/Ig; s/pear[ ]?os on BIOS/One OS on BIOS/Ig' "$work/isolinux.cfg"
sed -Ei 's/pear[ ]?os Live/One OS Live/Ig; s/^default_selection .*/default_selection "One OS Live (Normal)"/' "$work/ploader.conf"
sed -i '1i banner /EFI/BOOT/theme/oneos-banner.png' "$work/ploader.conf"
mcopy -o -i "$work/efi.img" "$work/ploader.conf" ::/EFI/BOOT/ploader.conf
mcopy -o -i "$work/efi.img" "$work/initrd" ::/EFI/BOOT/initrd
mcopy -o -i "$work/efi.img" "$repo/branding/installer/boot-menu.png" ::/EFI/BOOT/theme/oneos-banner.png
rsvg-convert --width=128 --height=128 --output "$work/oneos-boot-icon.png" "$repo/branding/oneos-icon.svg"
mcopy -o -i "$work/efi.img" "$work/oneos-boot-icon.png" ::/EFI/BOOT/theme/icons/os_pearos.png

mksquashfs "$root" "$work/filesystem.squashfs" -comp xz -noappend -one-file-system -processors "${ONEOS_JOBS:-4}"
xorriso -abort_on FAILURE -indev "$base" -outdev "$work/oneos.iso" -volid ONE_OS \
  -map "$work/filesystem.squashfs" /live/filesystem.squashfs \
  -map "$work/initrd" /live/initrd -map "$work/initrd" /EFI/BOOT/initrd \
  -map "$work/efi.img" /boot/efi.img \
  -map "$work/ploader.conf" /EFI/BOOT/ploader.conf \
  -map "$work/oneos-boot-icon.png" /EFI/BOOT/theme/icons/os_pearos.png \
  -map "$repo/branding/installer/boot-menu.png" /EFI/BOOT/theme/oneos-banner.png \
  -map "$repo/branding/installer/boot-menu.png" /syslinux/splash.png \
  -map "$work/isolinux.cfg" /syslinux/isolinux.cfg -boot_image any replay -commit -end
xorriso -indev "$work/oneos.iso" -report_el_torito plain -report_system_area plain > "$out/boot-layout.txt" 2>&1
grep -Eq 'El Torito boot img.*BIOS' "$out/boot-layout.txt"
grep -Eq 'El Torito boot img.*UEFI' "$out/boot-layout.txt"
mv "$work/oneos.iso" "$out/$image"
(cd "$out"; sha256sum "$image" > SHA256SUMS.txt)
printf 'One OS 2.2 Preview\nBase: %s\nSHA-256: %s\nUpstream source: https://github.com/Pear-Project/iso\n' \
  "$base_name" "$base_sha" > "$out/BUILD-REPORT.txt"

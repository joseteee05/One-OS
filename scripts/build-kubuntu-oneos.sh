#!/usr/bin/env bash
set -Eeuo pipefail
umask 022

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo/scripts/kubuntu-base.conf"
base=${ONEOS_KUBUNTU_BASE:?The verified Kubuntu ISO is required}
browser=${ONEOS_BROWSER_DEB:?The pinned One Browser package is required}
clock=${ONEOS_CLOCK_DEB:?The pinned KDE Clock package is required}
cosign=${ONEOS_COSIGN_DEB:?The pinned Cosign package is required}
vivid=${ONEOS_ICON_ART:?The supplied Vivid artwork is required}
prompt=${ONEOS_INSTALLER_PROMPT:?The branded upstream chooser is required}
settings=${ONEOS_SETTINGS_BINARY:?The native One OS Settings executable is required}
image=ONE-OS-12.0-x86_64.iso
out="$repo/dist"
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/oneos-lts.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$out"
read -r browser_hash < "$repo/branding/one-browser.sha256"
printf '%s  %s\n' "$browser_hash" "$browser" | sha256sum --check --status
[[ $(find "$vivid" -maxdepth 1 -name '*.png' | wc -l) == 200 ]]
bash "$repo/scripts/fetch-kubuntu-base.sh" "$base"

xorriso -abort_on FAILURE -indev "$base" -osirrox on \
    -extract /casper/filesystem.squashfs "$work/source.squashfs" \
    -extract /casper/initrd "$work/initrd" \
    -extract /boot/grub/grub.cfg "$work/grub.cfg" \
    -extract /boot/grub/loopback.cfg "$work/loopback.cfg" \
    -extract /md5sum.txt "$work/md5sum.txt"
unsquashfs -s "$work/source.squashfs" > "$work/compression.txt"
blocksize=$(sed -nE 's/^Block size[[:space:]]+([0-9]+)$/\1/p' "$work/compression.txt")
[[ -n $blocksize ]]
root="$work/root"
unsquashfs -processors 4 -d "$root" "$work/source.squashfs"
rm "$work/source.squashfs"

# Install the pinned browser. Preserve the package selection and versions from the verified base.
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' | sort > "$work/packages-before.txt"
install -Dm644 "$browser" "$root/tmp/one-browser.deb"
install -Dm644 "$clock" "$root/tmp/kclock.deb"
install -Dm644 "$cosign" "$root/tmp/cosign.deb"
chroot "$root" dpkg --install /tmp/one-browser.deb /tmp/kclock.deb /tmp/cosign.deb
rm "$root/tmp/one-browser.deb" "$root/tmp/kclock.deb" "$root/tmp/cosign.deb"
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' |
  sed -E '/^ii  (one-browser|kclock|cosign):amd64 /d' | sort > "$work/packages-after.txt"
cmp "$work/packages-before.txt" "$work/packages-after.txt"
chroot "$root" test -s /usr/share/pixmaps/com.ione.onebrowser.png
chroot "$root" ldd /usr/bin/one-browser > "$work/browser-libs.txt"
! grep -Fq 'not found' "$work/browser-libs.txt"
chroot "$root" test -x /usr/bin/kclock
grep -q -x 'CONFIG_SQUASHFS_ZSTD=y' "$root"/boot/config-*
install -m 755 "$prompt" "$root/usr/bin/kubuntu-installer-prompt"
install -Dm755 "$settings" "$root/usr/bin/oneos-settings"
chroot "$root" ldd /usr/bin/kubuntu-installer-prompt > "$work/prompt-libs.txt"
! grep -Fq 'not found' "$work/prompt-libs.txt"
chroot "$root" ldd /usr/bin/oneos-settings > "$work/settings-libs.txt"
! grep -Fq 'not found' "$work/settings-libs.txt"

rsvg-convert --width=144 --height=144 --output "$work/oneos-logo.png" "$repo/branding/oneos-icon.svg"
/usr/bin/python3 "$repo/scripts/rebrand-kubuntu.py" "$root" "$vivid" "$work/oneos-logo.png"
/usr/bin/python3 "$repo/scripts/package-oneos-plasma.py" "$root" "$root/tmp/oneos-desktop-plasma.deb"
chroot "$root" dpkg --install /tmp/oneos-desktop-plasma.deb
rm "$root/tmp/oneos-desktop-plasma.deb"
/usr/bin/python3 "$repo/scripts/package-oneos-plasma.py" "$root" "$out/oneos-plasma-qa-update.deb" --version 12.0.1
chroot "$root" gtk-update-icon-cache -f /usr/share/icons/hicolor
# The KDE catalogs are already in the base. Include the Spanish locale for offline selection.
sed -i -E 's/^#[[:space:]]*(es_ES\.UTF-8 UTF-8)$/\1/' "$root/etc/locale.gen"
if ! grep -Fxq 'es_ES.UTF-8 UTF-8' "$root/etc/locale.gen"; then
  printf 'es_ES.UTF-8 UTF-8\n' >> "$root/etc/locale.gen"
fi
chroot "$root" env LC_ALL=C locale-gen

# Preserve the stock kernel and initramfs. Append only the new Plymouth artwork.
plymouth=usr/share/plymouth/themes/kubuntu-logo
lsinitramfs "$work/initrd" > "$work/initrd.list"
if grep -Fxq "$plymouth/watermark.png" "$work/initrd.list"; then
  ( cd "$root"; printf '%s\0' "$plymouth/watermark.png" "$plymouth"/throbber-*.png |
    cpio --null -o -H newc --owner 0:0 --quiet | gzip -n ) > "$work/plymouth-logo.cpio.gz"
  cat "$work/plymouth-logo.cpio.gz" >> "$work/initrd"
fi
sed -i -e 's/Try or Install Kubuntu/Try or Install ONE OS/g' -e 's/Kubuntu (safe graphics)/ONE OS (safe graphics)/g' \
  "$work/grub.cfg" "$work/loopback.cfg"
sed -i -E '/^[[:space:]]*linux(efi)?[[:space:]]+.*\/casper\/vmlinuz/ {
  s/[[:space:]]+---([[:space:]]|$)/ hostname=oneos username=oneos ---\1/
  /hostname=oneos/! s/$/ hostname=oneos username=oneos/
}' "$work/grub.cfg" "$work/loopback.cfg"
mksquashfs "$root" "$work/filesystem.squashfs" -comp zstd -Xcompression-level 12 -b "$blocksize" -noappend -one-file-system \
  -processors "${ONEOS_JOBS:-4}"
python3 - "$work" <<'PY'
from pathlib import Path
import hashlib
import sys

work=Path(sys.argv[1])
paths=('casper/filesystem.squashfs','casper/initrd','boot/grub/grub.cfg','boot/grub/loopback.cfg')
sums={}
for path in paths:
    with (work / Path(path).name).open('rb') as file:
        sums[path]=hashlib.file_digest(file,'md5').hexdigest()
manifest=work/'md5sum.txt'
rows=[]
for row in manifest.read_text().splitlines():
    checksum, filename=row.split(maxsplit=1)
    normalized=filename.lstrip('*').removeprefix('./')
    rows.append(f'{sums.get(normalized, checksum)}  {filename}')
manifest.write_text('\n'.join(rows)+'\n')
PY

# Replay the official ISO's hybrid boot catalog and signed EFI image.
xorriso -abort_on FAILURE -indev "$base" -outdev "$work/oneos.iso" -volid ONE_OS \
  -map "$work/filesystem.squashfs" /casper/filesystem.squashfs \
  -map "$work/initrd" /casper/initrd \
  -map "$work/grub.cfg" /boot/grub/grub.cfg \
  -map "$work/loopback.cfg" /boot/grub/loopback.cfg \
  -map "$work/md5sum.txt" /md5sum.txt -boot_image any replay -commit -end
xorriso -indev "$work/oneos.iso" -report_el_torito plain -report_system_area plain > "$out/boot-layout.txt" 2>&1
grep -Eq 'El Torito boot img.*BIOS' "$out/boot-layout.txt"
grep -Eq 'El Torito boot img.*UEFI' "$out/boot-layout.txt"
mv "$work/oneos.iso" "$out/$image"
(cd "$out"; sha256sum "$image" > SHA256SUMS.txt)
printf 'ONE OS 12.0\nBase: %s\nBase checksum: %s\nUpstream: %s\n' \
  "$base_name" "$base_sha" "$base_origin/$base_name" > "$out/BUILD-REPORT.txt"

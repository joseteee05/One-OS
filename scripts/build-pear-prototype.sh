#!/usr/bin/env bash
set -Eeuo pipefail
umask 022

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo/scripts/pear-base.conf"
image=ONE-OS-12.0-x86_64.iso
out="$repo/dist"
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/oneos-pear.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$out"
base=${ONEOS_PEAR_BASE:-"$work/$base_name"}
browser=${ONEOS_BROWSER_DEB:?One Browser package is required}
vivid=${ONEOS_ICON_ART:?The supplied Vivid icon pack is required}
settings=${ONEOS_SETTINGS_BINARY:?The native One OS Settings executable is required}
cosign=${ONEOS_COSIGN_BINARY:?The verified Cosign executable is required}
read -r browser_hash < "$repo/branding/one-browser.sha256"
printf '%s  %s\n' "$browser_hash" "$browser" | sha256sum --check --status
[[ $(find "$vivid" -maxdepth 1 -name '*.png' | wc -l) == 200 ]]
bash "$repo/scripts/fetch-pear-base.sh" "$base"

media="$work/media"
root="$work/root"
xorriso -indev "$base" -osirrox on -extract / "$media"
unsquashfs -processors 4 -d "$root" "$media/live/filesystem.squashfs"
rm "$media/live/filesystem.squashfs"

# Install only the pinned browser. Its dependencies must already be in the base.
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' | sort > "$work/packages-before.txt"
install -Dm644 "$browser" "$root/tmp/one-browser.deb"
chroot "$root" dpkg --install /tmp/one-browser.deb
rm "$root/tmp/one-browser.deb"
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' |
  sed '/^ii  one-browser:amd64 /d' | sort > "$work/packages-after.txt"
cmp "$work/packages-before.txt" "$work/packages-after.txt"
chroot "$root" test -s /usr/share/pixmaps/com.ione.onebrowser.png
install -Dm755 "$settings" "$root/usr/bin/oneos-settings"
for executable in /usr/bin/one-browser /usr/bin/oneos-settings; do
  chroot "$root" ldd "$executable" > "$work/$(basename "$executable").ldd"
  ! grep -Fq 'not found' "$work/$(basename "$executable").ldd"
done
chroot "$root" test -x /usr/bin/nmcli
chroot "$root" test -x /usr/bin/kcmshell6
chroot "$root" test -x /usr/bin/plasma-apply-colorscheme

rsvg-convert --width=144 --height=144 --output "$work/oneos-logo.png" "$repo/branding/oneos-icon.svg"
python3 "$repo/scripts/rebrand-pear.py" "$root" "$media" "$vivid" "$work/oneos-logo.png"
install -Dm755 "$cosign" "$root/usr/lib/oneos/cosign"
/usr/bin/python3 "$repo/scripts/package-oneos-plasma.py" "$root" "$root/tmp/oneos-desktop-plasma.deb"
chroot "$root" dpkg --install /tmp/oneos-desktop-plasma.deb
rm "$root/tmp/oneos-desktop-plasma.deb"
/usr/bin/python3 "$repo/scripts/package-oneos-plasma.py" "$root" "$out/oneos-plasma-qa-update.deb" --version 12.0.1
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' |
  sed -E '/^ii  (one-browser|oneos-desktop-plasma):amd64 /d' | sort > "$work/packages-final.txt"
cmp "$work/packages-before.txt" "$work/packages-final.txt"
awk '$2 ~ /^(linux-image|firmware-|network-manager|iwd|wpasupplicant|bluez|bluedevil|plasma-nm|libinput|cups|print-manager|pipewire|wireplumber)/ { print }' \
  "$work/packages-final.txt" > "$out/HARDWARE-PACKAGES.txt"
chroot "$root" gtk-update-icon-cache -f /usr/share/icons/hicolor
if [[ -d "$root/home/liveuser/.config" ]]; then chroot "$root" chown -hR liveuser:liveuser /home/liveuser/.config; fi

# The kernel and original initramfs contents are kept. An appended cpio archive replaces one PNG.
plymouth=usr/share/plymouth/themes/pear-plymouth/boot.png
lsinitramfs "$media/live/initrd" > "$work/live-initrd.list"
grep -Fxq "$plymouth" "$work/live-initrd.list"
( cd "$root"; printf '%s\0' "$plymouth" | cpio --null -o -H newc --owner 0:0 --quiet | gzip -n ) > "$work/plymouth-logo.cpio.gz"
cat "$work/plymouth-logo.cpio.gz" >> "$media/live/initrd"
cp "$media/live/initrd" "$media/EFI/BOOT/initrd"
efi="$media/boot/efi.img"
for path in initrd ploader.conf theme/icons/os_pearos.png theme/oneos-banner.png; do
  mcopy -o -i "$efi" "$media/EFI/BOOT/$path" "::/EFI/BOOT/$path"
done

mksquashfs "$root" "$media/live/filesystem.squashfs" -comp xz -noappend -one-file-system -processors "${ONEOS_JOBS:-4}"
rm -f "$media/syslinux/boot.cat"
# Goldwing's hybrid media layout and boot options, with a One OS USB label.
xorriso -as mkisofs -o "$work/oneos.iso" -iso-level 3 -J -R -V ONE_OS \
  -isohybrid-mbr /usr/lib/ISOLINUX/isohdpfx.bin \
  -eltorito-boot syslinux/isolinux.bin -eltorito-catalog syslinux/boot.cat \
  -no-emul-boot -boot-load-size 4 -boot-info-table \
  -eltorito-alt-boot -e boot/efi.img -no-emul-boot -isohybrid-gpt-basdat "$media"
xorriso -indev "$work/oneos.iso" -report_el_torito plain -report_system_area plain > "$out/boot-layout.txt" 2>&1
grep -Eq 'El Torito boot img.*BIOS' "$out/boot-layout.txt"
grep -Eq 'El Torito boot img.*UEFI' "$out/boot-layout.txt"
mv "$work/oneos.iso" "$out/$image"
(cd "$out"; sha256sum "$image" > SHA256SUMS.txt)
printf 'ONE OS 12.0\nBase: %s\nSHA-256: %s\nUpstream source: https://github.com/Pear-Project/iso\n' \
  "$base_name" "$base_sha" > "$out/BUILD-REPORT.txt"
printf 'Commit: %s\n' "$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)" >> "$out/BUILD-REPORT.txt"

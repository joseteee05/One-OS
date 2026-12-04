#!/usr/bin/env bash
set -Eeuo pipefail
umask 022

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo/scripts/pear-base.conf"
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

bash "$repo/scripts/fetch-pear-base.sh" "$base"

echo 'Extracting the boot layout and verified Live filesystem.'
media="$work/media"
xorriso -indev "$base" -osirrox on -extract / "$media"
unsquashfs -processors 4 -d "$work/root" "$media/live/filesystem.squashfs"
rm "$media/live/filesystem.squashfs"
live_initrd="$media/live/initrd"
syslinux_config="$media/syslinux/syslinux.cfg"
efi_image="$media/boot/efi.img"
efi_config="$media/EFI/BOOT/ploader.conf"
root="$work/root"

echo 'Installing the One OS applications, artwork and desktop identity.'
cp "$syslinux_config" "$work/temporary-boot.cfg"
ONEOS_ICON_ART="$vivid" python3 "$repo/scripts/customize.py" "$root" "$repo/branding" \
  "$work/temporary-boot.cfg" "$work/native"
# Keep the Pear Project Plasma session and use One OS's native apps and greeter.
cp -a "$work/native/usr/." "$root/usr/"
install -Dm755 "$repo/branding/plasma-layout.sh" "$root/usr/lib/oneos/plasma-layout"
mkdir -p "$root/etc/xdg/autostart"
cat > "$root/etc/xdg/autostart/oneos-plasma-layout.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=One OS desktop layout
Exec=/usr/lib/oneos/plasma-layout
OnlyShowIn=KDE;
NoDisplay=true
DESKTOP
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
mv "$root/tmp/oneos-live-initrd" "$live_initrd"
lsinitramfs "$live_initrd" > "$work/initrd.list"
grep -q 'themes/oneos/oneos.script$' "$work/initrd.list"
grep -q 'scripts/live$' "$work/initrd.list"

echo 'Branding the BIOS and UEFI Live menus.'
sed -Ei 's/pear[ ]?os Live/One OS Live/Ig; s/pear[ ]?os on BIOS/One OS on BIOS/Ig' "$syslinux_config"
sed -Ei 's/pear[ ]?os Live/One OS Live/Ig; s/^default_selection .*/default_selection "One OS Live (Normal)"/' "$efi_config"
sed -i '1i banner /EFI/BOOT/theme/oneos-banner.png' "$efi_config"
install -m 644 "$repo/branding/installer/boot-menu.png" "$media/syslinux/splash.png"
install -m 644 "$repo/branding/installer/boot-menu.png" "$media/EFI/BOOT/theme/oneos-banner.png"
install -m 644 "$live_initrd" "$media/EFI/BOOT/initrd"
rsvg-convert --width=128 --height=128 --output "$media/EFI/BOOT/theme/icons/os_pearos.png" "$repo/branding/oneos-icon.svg"
mcopy -o -i "$efi_image" "$efi_config" ::/EFI/BOOT/ploader.conf
mcopy -o -i "$efi_image" "$media/EFI/BOOT/initrd" ::/EFI/BOOT/initrd
mcopy -o -i "$efi_image" "$media/EFI/BOOT/theme/oneos-banner.png" ::/EFI/BOOT/theme/oneos-banner.png
mcopy -o -i "$efi_image" "$media/EFI/BOOT/theme/icons/os_pearos.png" ::/EFI/BOOT/theme/icons/os_pearos.png

mksquashfs "$root" "$media/live/filesystem.squashfs" -comp xz -noappend -one-file-system -processors "${ONEOS_JOBS:-4}"
rm -f "$media/syslinux/boot.cat"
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
printf 'One OS 2.2 Preview\nBase: %s\nSHA-256: %s\nUpstream source: https://github.com/Pear-Project/iso\n' \
  "$base_name" "$base_sha" > "$out/BUILD-REPORT.txt"

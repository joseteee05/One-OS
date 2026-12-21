#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
trap 'printf "Goldwing image assembly failed at line %s\n" "$LINENO" >&2' ERR

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo/scripts/pear-base.conf"
version=$(<"$repo/branding/oneos-version")
image=ONE-OS-${version}-x86_64.iso
out="$repo/dist"
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/oneos-pear.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$out"
base=${ONEOS_PEAR_BASE:-"$work/$base_name"}
browser=${ONEOS_BROWSER_DEB:?One Browser package is required}
vivid=${ONEOS_ICON_ART:?The supplied Vivid icon pack is required}
settings=${ONEOS_SETTINGS_BINARY:?The native One OS Settings executable is required}
bix=${ONEOS_BIX_DEB:?The BIX package is required}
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
# Resolve the missing services against a signed snapshot matching Goldwing's Qt
# and CUPS ABI. The installed system continues to use its normal repositories.
(
  resolver="$root/etc/resolv.conf"
  mv "$resolver" "$work/resolv.conf"
  policy="$root/usr/sbin/policy-rc.d"
  if [[ -e "$policy" || -L "$policy" ]]; then mv "$policy" "$work/policy-rc.d"; fi
  trap 'rm -rf -- "$root/tmp/oneos-apt"; rm -f -- "$policy" "$resolver"; mv "$work/resolv.conf" "$resolver"; if [[ -e "$work/policy-rc.d" || -L "$work/policy-rc.d" ]]; then mv "$work/policy-rc.d" "$policy"; fi' EXIT
  cp -L /etc/resolv.conf "$resolver"
  printf '#!/bin/sh\nexit 101\n' > "$policy"
  chmod 755 "$policy"
  mkdir -p "$root/tmp/oneos-apt/lists"
  install -m 0644 "$bix" "$root/tmp/oneos-apt/oneos-bix.deb"
  cat > "$root/tmp/oneos-apt/forky.sources" <<'EOF'
Types: deb
URIs: https://snapshot.debian.org/archive/debian/20261101T000000Z/
Suites: forky
Components: main non-free-firmware
Targets: Packages
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg
Check-Valid-Until: no
EOF
  apt=(chroot "$root" env DEBIAN_FRONTEND=noninteractive apt-get
    -o Dir::Etc::sourcelist=/tmp/oneos-apt/forky.sources -o Dir::Etc::sourceparts=-
    -o Dir::State::lists=/tmp/oneos-apt/lists -o Acquire::Languages=none -o Acquire::Retries=3)
  "${apt[@]}" update
  "${apt[@]}" install --yes --no-install-recommends --no-upgrade --no-remove \
    wpasupplicant wireless-regdb iw cups avahi-daemon kclock plasma-discover \
    libkf6kcmutils-bin systemsettings kinfocenter kde-config-screenlocker plasma-firewall ufw \
    intel-microcode amd64-microcode openbox feh kdialog brightnessctl gamemode mangohud skanpage plasma-systemmonitor kdeconnect \
    /tmp/oneos-apt/oneos-bix.deb
  "${apt[@]}" clean
)
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' | sort > "$work/packages-with-services.txt"
comm -23 "$work/packages-before.txt" "$work/packages-with-services.txt" > "$work/changed-upstream-packages.txt"
if [[ -s "$work/changed-upstream-packages.txt" ]]; then
  cat "$work/changed-upstream-packages.txt" >&2
  exit 1
fi
comm -13 "$work/packages-before.txt" "$work/packages-with-services.txt" > "$out/ADDED-PACKAGES.txt"
for executable in /usr/bin/openbox /usr/bin/feh /usr/bin/xmessage /usr/bin/xsetroot /usr/sbin/wpa_supplicant /usr/sbin/cupsd /usr/bin/kclock /usr/bin/plasma-discover /usr/bin/oneos-bix /usr/bin/pw-record; do
  chroot "$root" test -x "$executable"
done
python3 - "$root" "$repo/branding/settings/sections.json" <<'PY'
import json
from pathlib import Path
import sys

root, sections = map(Path, sys.argv[1:])
required = {section[-1] for section in json.loads(sections.read_text())}
required.update(('kcm_wallpaper', 'kcm_soundtheme', 'kcm_screenlocker', 'kcm_firewall'))
plugins = root / 'usr/lib/x86_64-linux-gnu/qt6/plugins/plasma/kcms'
missing = required - {plugin.stem for plugin in plugins.rglob('*.so')}
if missing:
    raise SystemExit('Missing native Settings modules: ' + ', '.join(sorted(missing)))
print(f'Verified {len(required)} native Settings modules in the image.')
PY

install -Dm644 "$browser" "$root/tmp/one-browser.deb"
chroot "$root" dpkg --install /tmp/one-browser.deb
rm "$root/tmp/one-browser.deb"
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' |
  sed '/^ii  one-browser:amd64 /d' | sort > "$work/packages-after.txt"
cmp "$work/packages-with-services.txt" "$work/packages-after.txt"
chroot "$root" test -s /usr/share/pixmaps/com.ione.onebrowser.png
install -Dm755 "$settings" "$root/usr/bin/oneos-settings"
for executable in /usr/bin/one-browser /usr/bin/oneos-settings; do
  links="$work/$(basename "$executable").ldd"
  # Chromium resolves bundled libraries relative to the real ELF in /opt.
  binary=$(chroot "$root" readlink -f "$executable")
  if ! chroot "$root" ldd "$binary" > "$links" 2>&1 || grep -Fq 'not found' "$links"; then
    printf 'Unable to load %s in the Goldwing userspace\n' "$executable" >&2
    grep -F 'not found' "$links" >&2 || head -n 8 "$links" >&2
    exit 1
  fi
done
for executable in /usr/bin/nmcli /usr/bin/kcmshell6 /usr/bin/plasma-apply-colorscheme; do
  if ! chroot "$root" test -x "$executable"; then
    printf 'Goldwing is missing the required executable %s\n' "$executable" >&2
    exit 1
  fi
done

rsvg-convert --output "$work/oneos-logo.png" "$repo/branding/oneos-12-badge.svg"
rsvg-convert --width=304 --output "$work/oneos-wordmark.png" "$repo/branding/oneos-12-wordmark.svg"
# The installer has a light surface. Render the same mark with dark lettering.
printf 'g[fill="#fafafa"] { fill: #182139 !important; }\n' > "$work/installer-wordmark.css"
rsvg-convert --stylesheet "$work/installer-wordmark.css" --width=304 \
  --output "$work/oneos-installer-wordmark.png" "$repo/branding/oneos-12-wordmark.svg"
rsvg-convert --output "$work/oneos-boot.png" "$repo/branding/oneos-12-boot.svg"
python3 "$repo/scripts/rebrand-pear.py" "$root" "$media" "$vivid" "$work/oneos-logo.png"
chroot "$root" sha256sum /usr/bin/sudo /usr/bin/bash /usr/bin/sddm /usr/bin/kwin_wayland \
  > "$root/usr/share/oneos/installer/critical-files.sha256"
install -Dm755 "$cosign" "$root/usr/lib/oneos/cosign"
/usr/bin/python3 "$repo/scripts/package-oneos-plasma.py" "$root" "$root/tmp/oneos-desktop-plasma.deb" --version "$version"
chroot "$root" dpkg --install /tmp/oneos-desktop-plasma.deb
install -Dm644 "$root/tmp/oneos-desktop-plasma.deb" "$root/usr/share/oneos-release/initial-package.deb"
install -m 0644 "$root/tmp/oneos-desktop-plasma.deb" "$out/oneos-desktop-plasma_${version}_amd64.deb"
rm "$root/tmp/oneos-desktop-plasma.deb"
/usr/bin/python3 "$repo/scripts/package-oneos-plasma.py" "$root" "$out/oneos-plasma-qa-update.deb" --version 12.0.10
chroot "$root" dpkg-query -W -f='${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' |
  sed -E '/^ii  (one-browser|oneos-desktop-plasma):amd64 /d' | sort > "$work/packages-final.txt"
cmp "$work/packages-with-services.txt" "$work/packages-final.txt"
awk '$2 ~ /^(linux-image|firmware-|intel-microcode|amd64-microcode|network-manager|iwd|wpasupplicant|wireless-regdb|bluez|bluedevil|plasma-nm|libinput|cups|print-manager|pipewire|wireplumber)/ { print }' \
  "$work/packages-final.txt" > "$out/HARDWARE-PACKAGES.txt"
chroot "$root" gtk-update-icon-cache -f /usr/share/icons/hicolor
if [[ -d "$root/home/liveuser/.config" ]]; then chroot "$root" chown -hR liveuser:liveuser /home/liveuser/.config; fi

# Add the branded Plymouth logo and its immediate-display setting to the media initramfs.
plymouth=usr/share/plymouth/themes/pear-plymouth/boot.png
lsinitramfs "$media/live/initrd" > "$work/live-initrd.list"
grep -Fxq "$plymouth" "$work/live-initrd.list"
( cd "$root"; printf '%s\0' "$plymouth" etc/plymouth/plymouthd.conf | cpio --null -o -H newc --owner 0:0 --quiet | gzip -n ) > "$work/plymouth-logo.cpio.gz"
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
printf 'ONE OS %s\nBase: %s\nSHA-256: %s\nUpstream source: https://github.com/Pear-Project/iso\n' \
  "$version" "$base_name" "$base_sha" > "$out/BUILD-REPORT.txt"
printf 'Commit: %s\n' "$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)" >> "$out/BUILD-REPORT.txt"

#!/usr/bin/env bash
set -Eeuo pipefail
export LC_ALL=C
umask 022
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$HERE/branding/oneos-release"
browser_deb=${ONEOS_BROWSER_DEB:-}
variant=''
if [[ -n "$browser_deb" ]]; then
  browser_deb=$(realpath -e -- "$browser_deb")
  read -r browser_hash < "$HERE/branding/one-browser.sha256"
  printf '%s  %s\n' "$browser_hash" "$browser_deb" | sha256sum --check --status
  [[ $(dpkg-deb -f "$browser_deb" Package) == one-browser && $(dpkg-deb -f "$browser_deb" Architecture) == amd64 ]]
  variant=-OneBrowser
fi
ARTIFACT="OneOS-$ONEOS_VERSION-${ONEOS_ARTIFACT_TAG:-$ONEOS_CHANNEL$ONEOS_BUILD}$variant-x86_64"
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || { echo 'Use Linux x86-64.' >&2; exit 1; }
[[ $EUID == 0 ]] || { echo 'Run: sudo ./build.sh (SquashFS ownership preservation needs root).' >&2; exit 1; }
for c in curl gpgv xorriso unsquashfs mksquashfs python3 sha512sum sha256sum lsinitramfs; do command -v "$c" >/dev/null || { echo "Missing $c; run sudo ./scripts/dependencies.sh" >&2; exit 1; }; done
WORK=${ONEOS_WORK:-"$HERE/.work"}; OUT="$HERE/dist"
mkdir -p "$WORK" "$OUT"
WORK=$(realpath "$WORK"); OUT=$(realpath "$OUT")
[[ $(df -Pk "$WORK" | awk 'END{print $4}') -ge 31457280 ]] || { echo 'Need at least 30 GiB free in work directory.' >&2; exit 1; }
TMP=$(mktemp -d "$WORK/build.XXXXXXXX")
trap 'echo "Work files: $TMP"' EXIT
BASE=${DEBIAN_LIVE_URL:-https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid}
fetch(){ curl --fail --location --retry 4 --connect-timeout 30 --proto '=https' --proto-redir '=https' --output "$2" "$1"; }
echo '[1/6] Authenticating Debian Live KDE release'
fetch "$BASE/SHA512SUMS" "$TMP/SHA512SUMS"
fetch "$BASE/SHA512SUMS.sign" "$TMP/SHA512SUMS.sign"
KEYRING=''
for k in /usr/share/keyrings/debian-role-keys.pgp /usr/share/keyrings/debian-role-keys.gpg; do [[ ! -s $k ]] || KEYRING=$k; done
[[ -n $KEYRING ]] || { echo 'Debian role keyring not found; install debian-keyring.' >&2; exit 1; }
gpgv --keyring "$KEYRING" --status-fd 1 "$TMP/SHA512SUMS.sign" "$TMP/SHA512SUMS" > "$TMP/signature.status"
# Accept only Debian CD release signing keys documented by Debian.
awk '$2=="VALIDSIG" && ($3=="DF9B9C49EAA9298432589D76DA87E80D6294BE9B" || $NF=="DF9B9C49EAA9298432589D76DA87E80D6294BE9B" || $3=="10460DAD76165AD81FBC0CE9988021A964E6EA7D" || $NF=="10460DAD76165AD81FBC0CE9988021A964E6EA7D") {ok=1} END{exit !ok}' "$TMP/signature.status" || { echo 'Unexpected Debian signing key.' >&2; exit 1; }
ISO_NAME=$(python3 - "$TMP/SHA512SUMS" <<'PY'
import re,sys
matches=[]
for line in open(sys.argv[1]):
 m=re.fullmatch(r'([0-9a-fA-F]{128})\s+\*?(debian-live-13\.\d+\.\d+-amd64-kde\.iso)\s*',line)
 if m: matches.append(m.group(2))
if len(matches)!=1: raise SystemExit('Expected exactly one Debian 13 KDE image')
print(matches[0])
PY
)
ISO="$WORK/$ISO_NAME"
if [[ ! -f $ISO ]]; then fetch "$BASE/$ISO_NAME" "$ISO.part"; mv "$ISO.part" "$ISO"; fi
( cd "$WORK"; awk -v f="$ISO_NAME" '$2==f || $2=="*"f {print}' "$TMP/SHA512SUMS" | sha512sum --check --strict - )
echo '[2/6] Extracting Live filesystem and metadata'
xorriso -indev "$ISO" -osirrox on -extract /live/filesystem.squashfs "$TMP/original.squashfs" -extract /md5sum.txt "$TMP/md5sum.txt" -extract /boot/grub/grub.cfg "$TMP/grub.cfg"
unsquashfs -d "$TMP/rootfs" "$TMP/original.squashfs"
rm "$TMP/original.squashfs"
echo '[3/6] Applying One OS branding and desktop configuration'
python3 "$HERE/scripts/customize.py" "$TMP/rootfs" "$HERE/branding" "$TMP/grub.cfg" "$TMP/native"
# Install Qt in the extracted Debian root with temporary, signed network sources.
# Keep the original Live APT configuration and resolver unchanged in the output.
if [[ -n "$browser_deb" ]] || ! chroot "$TMP/rootfs" /bin/sh -c 'python3 -c "from PyQt6 import QtWidgets, QtPrintSupport; from gi.repository import Gio" && command -v openbox && command -v wmctrl && command -v xrandr && command -v wpctl && command -v pactl && command -v pkcon && command -v brightnessctl && command -v powerprofilesctl && command -v blueman-manager && command -v lpstat && command -v xinput && command -v lsusb && command -v lspci && command -v mokutil && command -v picom && command -v feh && command -v glxinfo && command -v flatpak && command -v xsecurelock && command -v mpv && command -v plymouth-set-default-theme && command -v plasma-discover && command -v cosign && command -v xss-lock && command -v rsync && command -v udisksctl && command -v curl && command -v nmcli && command -v setxkbmap && command -v kdeconnectd && command -v uxplay && command -v system-config-printer && dpkg-query -W python3-xlib gir1.2-glib-2.0 plymouth-themes kde-config-flatpak fonts-inter qt6-svg-plugins polkit-kde-agent-1 plasma-discover-backend-flatpak pipewire-pulse >/dev/null 2>&1 && dpkg --compare-versions "$(dpkg-query -W -f="\${Version}" pipewire)" ge 1.6.9~' ; then
  unshare --mount --propagation private -- bash -s -- "$TMP" "$browser_deb" "$HERE/branding/service-packages.sh" <<'PACKAGES'
    set -Eeuo pipefail
    work=$1
    browser=$2
    source "$3"
    ROOT="$work/rootfs"
    RESOLVER="$work/resolv.conf.upstream"
    POLICY="$work/policy-rc.d.upstream"
    [[ -e "$ROOT/etc/resolv.conf" || -L "$ROOT/etc/resolv.conf" ]] && cp -a "$ROOT/etc/resolv.conf" "$RESOLVER"
    [[ -e "$ROOT/usr/sbin/policy-rc.d" || -L "$ROOT/usr/sbin/policy-rc.d" ]] && cp -a "$ROOT/usr/sbin/policy-rc.d" "$POLICY"
    cleanup_apt() {
      rm -f "$ROOT/etc/resolv.conf" "$ROOT/usr/sbin/policy-rc.d" "$ROOT/etc/apt/oneos-build.list"
      if [[ -e "$RESOLVER" || -L "$RESOLVER" ]]; then cp -a "$RESOLVER" "$ROOT/etc/resolv.conf"; fi
      if [[ -e "$POLICY" || -L "$POLICY" ]]; then cp -a "$POLICY" "$ROOT/usr/sbin/policy-rc.d"; fi
    }
    trap cleanup_apt EXIT
    rm -f "$ROOT/etc/resolv.conf" "$ROOT/usr/sbin/policy-rc.d"
    cp -L /etc/resolv.conf "$ROOT/etc/resolv.conf"
    printf '#!/bin/sh\nexit 101\n' > "$ROOT/usr/sbin/policy-rc.d"
    chmod 755 "$ROOT/usr/sbin/policy-rc.d"
    mkdir -p "$ROOT/dev/pts" "$ROOT/proc" "$ROOT/sys"
    mount --bind /dev "$ROOT/dev"
    mount --bind /dev/pts "$ROOT/dev/pts"
    mount -t proc proc "$ROOT/proc"
    mount --bind /sys "$ROOT/sys"
    printf '%s\n' 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie main' 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian-security trixie-security main' 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie-backports main' > "$ROOT/etc/apt/oneos-build.list"
    apt_opts=(-o Dir::Etc::sourcelist=/etc/apt/oneos-build.list -o Dir::Etc::sourceparts=- -o Acquire::Retries=3 -o APT::Update::Error-Mode=any)
    chroot "$ROOT" /usr/bin/env DEBIAN_FRONTEND=noninteractive apt-get "${apt_opts[@]}" update
    chroot "$ROOT" /usr/bin/env DEBIAN_FRONTEND=noninteractive apt-get "${apt_opts[@]}" install -y --no-install-recommends python3-pyqt6 python3-gi python3-pyqt6.qtsvg qt6-svg-plugins openbox wmctrl x11-utils x11-xserver-utils x11-xkb-utils wireplumber network-manager network-manager-gnome breeze-icon-theme picom feh mesa-utils flatpak plasma-discover-backend-flatpak polkit-kde-agent-1 xsecurelock fonts-inter pulseaudio-utils packagekit-tools brightnessctl power-profiles-daemon bluez blueman xdotool kde-config-flatpak xinput usbutils pciutils mokutil plasma-discover plymouth plymouth-themes mpv cosign curl rsync xss-lock udisks2 gvfs gvfs-backends fwupd python3-xlib btrfs-progs \
      "${oneos_printing_packages[@]}" "${oneos_link_packages[@]}" "${oneos_airplay_packages[@]}"
    if [[ -n "$browser" ]]; then
      install -m 644 "$browser" "$ROOT/tmp/one-browser.deb"
      chroot "$ROOT" /usr/bin/env DEBIAN_FRONTEND=noninteractive apt-get "${apt_opts[@]}" install -y --no-install-recommends /tmp/one-browser.deb libglib2.0-bin
      rm "$ROOT/tmp/one-browser.deb"
      test -s "$ROOT/usr/share/pixmaps/com.ione.onebrowser.png"
      chroot "$ROOT" update-alternatives --install /usr/bin/x-www-browser x-www-browser /usr/bin/one-browser 200
      mkdir -p "$ROOT/etc/xdg"
      cat > "$ROOT/etc/xdg/oneos-mimeapps.list" <<'MIME'
[Default Applications]
text/html=com.ione.onebrowser.desktop;
application/xhtml+xml=com.ione.onebrowser.desktop;
x-scheme-handler/http=com.ione.onebrowser.desktop;
x-scheme-handler/https=com.ione.onebrowser.desktop;
MIME
    fi
    chroot "$ROOT" apt-get clean
PACKAGES
fi
install -Dm644 "$HERE/branding/pipewire-airplay.conf" "$TMP/rootfs/etc/pipewire/pipewire.conf.d/60-oneos-airplay.conf"
python3 "$HERE/scripts/package-oneos.py" "$TMP/native" "$TMP/oneos-desktop.deb"
install -D -m 644 "$TMP/oneos-desktop.deb" "$TMP/rootfs/tmp/oneos-desktop.deb"
chroot "$TMP/rootfs" dpkg -i /tmp/oneos-desktop.deb
rm "$TMP/rootfs/tmp/oneos-desktop.deb"
update_version=$(dpkg-deb -f "$TMP/oneos-desktop.deb" Version)
install -m 644 "$TMP/oneos-desktop.deb" "$OUT/oneos-desktop_${update_version#*~}_all.deb"
chroot "$TMP/rootfs" /bin/sh -c 'command -v calamares-install-debian && command -v pkexec && test -x /usr/lib/x86_64-linux-gnu/libexec/polkit-kde-authentication-agent-1'
chroot "$TMP/rootfs" /usr/bin/python3 -c 'from PyQt6 import QtWidgets; from gi.repository import Gio'
chroot "$TMP/rootfs" /usr/bin/python3 -m py_compile /usr/bin/one-ui
# Smoke test the actual Qt windows offscreen, not just Python syntax.
for mode in welcome files launcher search controls settings about dashboard store notes calculator monitor calendar tasks clock help text; do
  chroot "$TMP/rootfs" /usr/bin/env QT_QPA_PLATFORM=offscreen ONEOS_SMOKE_TEST=1 /usr/bin/python3 /usr/bin/one-ui "$mode"
done
chroot "$TMP/rootfs" /usr/bin/python3 -m py_compile /usr/lib/oneos/one-shell
chroot "$TMP/rootfs" dpkg-query -W -f='${binary:Package}\t${Version}\t${Architecture}\n' > "$OUT/PACKAGES.tsv"
chroot "$TMP/rootfs" apt-cache policy > "$OUT/APT-SOURCES.txt"

chroot "$TMP/rootfs" /usr/bin/env QT_QPA_PLATFORM=offscreen ONEOS_SMOKE_TEST=1 /usr/bin/python3 /usr/lib/oneos/one-shell
# CI-only serial health probe is inactive on normal boots.
put_ci="$TMP/rootfs/etc/systemd/system/oneos-ci-probe.service"
cat > "$put_ci" <<'UNIT'
[Unit]
Description=One OS CI graphical session probe
ConditionKernelCommandLine=oneos-ci
After=display-manager.service
[Service]
Type=simple
ExecStart=/usr/local/sbin/oneos-ci-probe
[Install]
WantedBy=graphical.target
UNIT
install -m 755 "$HERE/branding/ci-probe.sh" "$TMP/rootfs/usr/local/sbin/oneos-ci-probe"
if [[ -n "$browser_deb" ]]; then
  install -m 755 "$HERE/branding/ci-browser.sh" "$TMP/rootfs/usr/local/sbin/oneos-ci-browser"
fi
mkdir -p "$TMP/rootfs/etc/systemd/system/graphical.target.wants"
ln -sf ../oneos-ci-probe.service "$TMP/rootfs/etc/systemd/system/graphical.target.wants/oneos-ci-probe.service"
# Generate Plymouth into the same signed-kernel path the upstream Live medium uses.
mapfile -t initrd_names < <(xorriso -indev "$ISO" -find /live -type f -exec echo 2>/dev/null |
  sed -n "s|^'/live/\(initrd\.img\(-[^']*\)\?\)'$|\1|p")
versioned_initrd=()
for name in "${initrd_names[@]}"; do
  if [[ "$name" == initrd.img-* ]]; then versioned_initrd+=("$name"); fi
done
[[ ${#versioned_initrd[@]} == 1 ]] || { echo 'Expected one Debian Live kernel version' >&2; exit 1; }
KERNEL_VERSION=${versioned_initrd[0]#initrd.img-}
[[ -d "$TMP/rootfs/lib/modules/$KERNEL_VERSION" ]] || {
  echo "No module tree for $KERNEL_VERSION" >&2
  exit 1
}
chroot "$TMP/rootfs" plymouth-set-default-theme oneos
# Keep the initramfs hooks' mounts out of the builder and the SquashFS source.
unshare --mount --propagation private -- bash -s -- "$TMP/rootfs" "$KERNEL_VERSION" <<'INITRAMFS'
  set -Eeuo pipefail
  root=$1
  for source in /dev /proc /sys; do
    target="$root$source"
    mkdir -p "$target"
    mount --bind "$source" "$target"
  done
  mkdir -p "$root/tmp"
  chroot "$root" mkinitramfs -o /tmp/oneos-live-initrd "$2"
INITRAMFS
mv "$TMP/rootfs/tmp/oneos-live-initrd" "$TMP/live-initrd"
install -D -m 644 "$TMP/live-initrd" "$TMP/rootfs/boot/initrd.img-$KERNEL_VERSION"
lsinitramfs "$TMP/live-initrd" > "$TMP/live-initrd.paths"
grep -q 'themes/oneos/oneos.script$' "$TMP/live-initrd.paths" || { echo 'One OS theme is missing from the initrd' >&2; exit 1; }
grep -q 'scripts/live$' "$TMP/live-initrd.paths" || { echo 'Live boot hooks are missing from the initrd' >&2; exit 1; }
media_maps=()
manifest_maps=()
for name in "${initrd_names[@]}"; do
  media_maps+=(-map "$TMP/live-initrd" "/live/$name")
  manifest_maps+=("/live/$name" "$TMP/live-initrd")
done
if xorriso -indev "$ISO" -osirrox on -extract /isolinux "$TMP/isolinux" >/dev/null 2>&1; then
  while IFS= read -r -d '' cfg; do
    sed -E -i '/^[[:space:]]*menu (title|label)[[:space:]]/I s/Debian( GNU\/Linux)?( Live)?( [0-9.]+)?/One OS/g; /^[[:space:]]*append .*boot=live/ { /[[:space:]](no)?splash([[:space:]]|$)/! s/$/ splash/; }' "$cfg"
    iso_path="/isolinux/${cfg##*/}"
    media_maps+=(-map "$cfg" "$iso_path")
    manifest_maps+=("$iso_path" "$cfg")
  done < <(find "$TMP/isolinux" -maxdepth 1 -name '*.cfg' -type f -print0)
fi
for background in /isolinux/splash.png /boot/grub/splash.png; do
  if xorriso -indev "$ISO" -osirrox on -extract "$background" "$TMP/upstream-splash.png" >/dev/null 2>&1; then
    boot_art="$HERE/branding/installer/boot-menu.png"
    media_maps+=(-map "$boot_art" "$background")
    manifest_maps+=("$background" "$boot_art")
    rm "$TMP/upstream-splash.png"
  fi
done
# Compress preserving xattrs, permissions and filesystem owners.
for path in dev dev/pts proc sys; do
  if mountpoint -q "$TMP/rootfs/$path"; then
    echo "Refusing to package a mounted $path directory" >&2
    exit 1
  fi
done
mksquashfs "$TMP/rootfs" "$TMP/filesystem.squashfs" -comp xz -noappend -one-file-system -processors "${ONEOS_JOBS:-2}"
rm -rf -- "$TMP/rootfs"
# Update only modified entries in Debian's media-integrity manifest.
python3 "$HERE/scripts/manifest.py" "$TMP/md5sum.txt" "$TMP/filesystem.squashfs" "$TMP/grub.cfg" "${manifest_maps[@]}"
echo '[4/6] Repacking the official hybrid boot layout'
FINAL="$OUT/$ARTIFACT.iso"; PART="$OUT/.$ARTIFACT.iso.partial"
[[ ! -e $PART ]] || { echo "Remove old partial output: $PART" >&2; exit 1; }
xorriso -abort_on FAILURE -indev "$ISO" -outdev "$PART" \
 -map "$TMP/filesystem.squashfs" /live/filesystem.squashfs \
 -map "$TMP/grub.cfg" /boot/grub/grub.cfg \
 -map "$TMP/md5sum.txt" /md5sum.txt "${media_maps[@]}" \
 -boot_image any replay -commit -end
echo '[5/6] Inspecting boot records and ISO filesystem'
xorriso -indev "$PART" -report_el_torito plain -report_system_area plain > "$TMP/boot-layout.txt" 2>&1
cat "$TMP/boot-layout.txt"
grep -Eq 'El Torito boot img.*BIOS' "$TMP/boot-layout.txt"
grep -Eq 'El Torito boot img.*UEFI' "$TMP/boot-layout.txt"
xorriso -indev "$PART" -ls /live/filesystem.squashfs /boot/grub/grub.cfg
mv -f "$PART" "$FINAL"
echo '[6/6] Generating hashes and build provenance'
( cd "$OUT"; sha256sum "$ARTIFACT.iso" > SHA256SUMS.txt )
cp "$TMP/boot-layout.txt" "$OUT/boot-layout.txt"
cp "$TMP/SHA512SUMS" "$TMP/SHA512SUMS.sign" "$TMP/signature.status" "$OUT/"
printf 'One OS: %s Beta %s/%s\nBase: %s\nURL: %s\nBuild UTC: %s\nBoot records: inspected (BIOS and UEFI); boot and install not tested by this script.\n' "$ONEOS_VERSION" "$ONEOS_BUILD" "$ONEOS_BUILD_TOTAL" "$ISO_NAME" "$BASE" "$(date -u +%FT%TZ)" > "$OUT/BUILD-REPORT.txt"
if [[ -n "$browser_deb" ]]; then
  printf 'One Browser: %s\nOne Browser package SHA-256: %s\n' "$(dpkg-deb -f "$browser_deb" Version)" "$browser_hash" >> "$OUT/BUILD-REPORT.txt"
fi
rm -rf -- "$TMP"
echo "ISO created: $FINAL"
echo 'IMPORTANT: image still requires actual boot and installation tests before use on physical hardware.'

#!/usr/bin/env bash
# Associate two radios and transfer bytes over WPA2 on an isolated QEMU guest.
set -Eeuo pipefail
work=$(mktemp -d)
namespace=oneos-qa-ap
profile=oneos-qa-wpa
ssid=OneOS-QA-WPA
passphrase=OneosWifiTest4738

cleanup() {
    if [[ -s "$work/ap.pid" ]]; then kill "$(cat "$work/ap.pid")" || true; fi
    if [[ -n ${server:-} ]]; then kill "$server" || true; fi
    nmcli connection delete "$profile" >/dev/null 2>&1 || true
    ip netns del "$namespace" 2>/dev/null || true
    modprobe -r mac80211_hwsim 2>/dev/null || true
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'printf "Wi-Fi verification failed at line %s\n" "$LINENO" >&2' ERR

modprobe mac80211_hwsim radios=2
udevadm settle
radios=(/sys/class/net/*/phy80211)
[[ ${#radios[@]} -eq 2 && -L ${radios[0]} && -L ${radios[1]} ]]
station=$(basename "$(dirname "${radios[0]}")")
ap=$(basename "$(dirname "${radios[1]}")")
phy=$(basename "$(readlink "${radios[1]}")")

ip netns add "$namespace"
iw phy "$phy" set netns name "$namespace"
ip -n "$namespace" addr add 192.0.2.1/24 dev "$ap"
ip -n "$namespace" link set "$ap" up
cat > "$work/access-point.conf" <<EOF
ctrl_interface=$work
network={
    ssid="$ssid"
    mode=2
    frequency=2412
    proto=RSN
    key_mgmt=WPA-PSK
    pairwise=CCMP
    group=CCMP
    psk="$passphrase"
}
EOF
ip netns exec "$namespace" wpa_supplicant -B -P "$work/ap.pid" -i "$ap" -c "$work/access-point.conf"
printf 'One OS wireless transfer\n' > "$work/index.html"
ip netns exec "$namespace" python3 -m http.server 18743 --bind 192.0.2.1 --directory "$work" &
server=$!

nmcli radio wifi on
nmcli device set "$station" managed yes
nmcli connection add type wifi ifname "$station" con-name "$profile" ssid "$ssid" \
    connection.autoconnect no wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$passphrase" \
    ipv4.method manual ipv4.addresses 192.0.2.2/24 ipv4.never-default yes ipv6.method disabled
nmcli --wait 45 connection up "$profile" ifname "$station"
iw dev "$station" link | grep -Fxq $'\tSSID: '"$ssid"
python3 - <<'PY'
from urllib.request import ProxyHandler, build_opener

with build_opener(ProxyHandler({})).open('http://192.0.2.1:18743/', timeout=8) as response:
    assert response.read() == b'One OS wireless transfer\n'
PY
printf 'ONE OS WPA2 TRANSFER PASSED\n'

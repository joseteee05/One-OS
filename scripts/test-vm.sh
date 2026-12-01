#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
ISO=${1:-"$HERE/dist/OneOS-1.0-x86_64.iso"}
MODE=${2:-uefi}
[[ -f $ISO ]] || { echo 'ISO not found.' >&2; exit 1; }
command -v qemu-system-x86_64 >/dev/null
command -v qemu-img >/dev/null
TEMP=$(mktemp -d)
trap 'rm -rf -- "$TEMP"' EXIT
qemu-img create -f qcow2 "$TEMP/test.qcow2" 48G
args=(-m 4096 -smp 2 -machine q35 -drive "file=$TEMP/test.qcow2,if=virtio,format=qcow2" -cdrom "$ISO" -boot menu=on -nic user,model=virtio-net-pci -vga std)
if [[ -r /dev/kvm && -w /dev/kvm ]]; then args+=(-accel kvm -cpu host); else args+=(-accel tcg); fi
if [[ $MODE == uefi ]]; then
 CODE=''; VARS=''
 for pair in 'OVMF_CODE_4M.fd:OVMF_VARS_4M.fd' 'OVMF_CODE.fd:OVMF_VARS.fd'; do
  c=/usr/share/OVMF/${pair%:*}; v=/usr/share/OVMF/${pair#*:}
  if [[ -f $c && -f $v ]]; then CODE=$c; VARS=$v; break; fi
 done
 [[ -n $CODE ]] || { echo 'Install ovmf first.' >&2; exit 1; }
 cp "$VARS" "$TEMP/vars.fd"
 args+=(-drive "if=pflash,format=raw,readonly=on,file=$CODE" -drive "if=pflash,format=raw,file=$TEMP/vars.fd")
elif [[ $MODE != bios ]]; then echo 'Use uefi or bios.' >&2; exit 1; fi
# The only writable disk is the disposable QCOW2, never a physical host disk.
qemu-system-x86_64 "${args[@]}"

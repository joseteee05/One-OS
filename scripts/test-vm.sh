#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$HERE/branding/oneos-release"
ISO=${1:-"$HERE/dist/OneOS-$ONEOS_VERSION-${ONEOS_ARTIFACT_TAG:-$ONEOS_CHANNEL$ONEOS_BUILD}-x86_64.iso"}
MODE=${2:-uefi}
DISK=${3:-}
[[ $ISO == - || -f $ISO ]] || { echo 'ISO not found.' >&2; exit 1; }
if [[ $ISO == - && ! -f $DISK ]]; then
 echo 'Specify the installed QCOW2 disk when booting without an ISO.' >&2
 exit 1
fi
command -v qemu-system-x86_64 >/dev/null
command -v qemu-img >/dev/null
TEMP=$(mktemp -d)
trap 'rm -rf -- "$TEMP"' EXIT
DISK=${DISK:-"$TEMP/test.qcow2"}
if [[ ! -e $DISK ]]; then
 qemu-img create -f qcow2 "$DISK" 48G
fi
[[ -f $DISK ]] || { echo 'The drive must be a regular QCOW2 image.' >&2; exit 1; }
qemu-img info -f qcow2 "$DISK" >/dev/null
args=(-m 4096 -smp 2 -machine q35 -drive "file=${DISK//,/,,},if=virtio,format=qcow2" -nic user,model=virtio-net-pci -vga std)
if [[ $ISO != - ]]; then args+=(-cdrom "$ISO" -boot order=d,menu=on); else args+=(-boot order=c,menu=on); fi
if [[ -r /dev/kvm && -w /dev/kvm ]]; then args+=(-accel kvm -cpu host); else args+=(-accel tcg); fi
if [[ $MODE == uefi ]]; then
 CODE=''; VARS=''
 for pair in 'OVMF_CODE_4M.fd:OVMF_VARS_4M.fd' 'OVMF_CODE.fd:OVMF_VARS.fd'; do
  c=/usr/share/OVMF/${pair%:*}; v=/usr/share/OVMF/${pair#*:}
  if [[ -f $c && -f $v ]]; then CODE=$c; VARS=$v; break; fi
 done
 [[ -n $CODE ]] || { echo 'Install ovmf first.' >&2; exit 1; }
 vars_file="$DISK.ovmf-vars"
 [[ -e "$vars_file" ]] || cp "$VARS" "$vars_file"
 args+=(-drive "if=pflash,format=raw,readonly=on,file=$CODE" -drive "if=pflash,format=raw,file=${vars_file//,/,,}")
elif [[ $MODE != bios ]]; then echo 'Use uefi or bios.' >&2; exit 1; fi
# The only writable disk is the disposable QCOW2, never a physical host disk.
qemu-system-x86_64 "${args[@]}"

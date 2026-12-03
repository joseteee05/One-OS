#!/usr/bin/python3
"""Choose a conservative GRUB menu policy from the installation topology."""
import argparse
import json
from pathlib import Path
import subprocess


def one_system(devices, root, efi):
    """Allow a traditional root partition and the partitions it needs to boot."""
    boot_partition = '21686148-6449-6e6f-744e-656564454649'
    # Any additional physical disk or filesystem may carry another operating system.
    disks = [row for row in devices if row['type'] == 'disk']
    if len(disks) != 1:
        return False
    partitions = disks[0].get('children') or []
    roots = [row for row in partitions if row['path'] == root and row['type'] == 'part']
    if len(roots) != 1 or roots[0].get('children') or roots[0]['fstype'] not in ('ext4', 'btrfs', 'xfs'):
        return False
    for row in partitions:
        if row.get('children') or row['type'] != 'part':
            return False
        if row['path'] == root:
            continue
        if row['path'] == efi and row['fstype'] in ('vfat', 'fat'):
            continue
        if row['fstype'] == 'swap' or (row['parttype'] or '').lower() == boot_partition:
            continue
        return False
    return True


def output(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=8).strip()


def should_hide():
    try:
        # Keep a packaged recovery ISO or administrator override visibly selectable.
        override = Path('/etc/default/oneos-boot')
        if override.exists() and override.read_text().strip() != 'HIDE_MENU=1':
            return False
        if 'boot=live' in Path('/proc/cmdline').read_text().split() and not Path('/etc/fstab').exists():
            return False
        root = output('grub-probe', '--target=device', '/')
        efi = output('grub-probe', '--target=device', '/boot/efi') if Path('/boot/efi/EFI').is_dir() else ''
        if efi:
            known = {'boot', 'debian', 'oneos', 'one os'}
            if any(path.name.casefold() not in known for path in Path('/boot/efi/EFI').iterdir()):
                return False
        devices = json.loads(output('lsblk', '--json', '--paths', '--output', 'PATH,TYPE,FSTYPE,PARTTYPE'))
        return one_system(devices['blockdevices'], root, efi)
    except (OSError, ValueError, subprocess.SubprocessError, KeyError):
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    raise SystemExit(0 if should_hide() else 1)

#!/usr/bin/python3
"""Install GRUB and provide a safe UEFI disk boot path for One OS."""

import filecmp
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


EFI_FILES = {
    'x86_64-efi': ('x64', 'mmx64.efi'),
    'i386-efi': ('ia32', 'mmia32.efi'),
}
FIRMWARE_ERROR = re.compile(r'efibootmgr failed to register|EFI variables are not supported|'
                            r'could not (?:prepare|set) Boot variable', re.IGNORECASE)


def copy_efi(source, destination):
    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='oneos-', delete=False) as copy:
        temporary = Path(copy.name)
    try:
        shutil.copyfile(source, temporary)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def install_fallback(esp, efi_target):
    arch, mok_name = EFI_FILES[efi_target]
    vendor = esp / 'EFI' / 'OneOS'
    fallback = esp / 'EFI' / 'BOOT'
    boot = fallback / f'BOOT{arch.upper()}.EFI'
    if boot.is_file():
        print(f'One OS: preserving the existing UEFI fallback at {boot}', flush=True)
        return False

    grub = vendor / f'grub{arch}.efi'
    shim = vendor / f'shim{arch}.efi'
    if not grub.is_file():
        raise FileNotFoundError(f'GRUB was not installed at {grub}')
    companions = []
    primary = grub
    if shim.is_file():
        primary = shim
        companions.append(grub)
        if (vendor / mok_name).is_file():
            companions.append(vendor / mok_name)
    if (vendor / 'grub.cfg').is_file():
        companions.append(vendor / 'grub.cfg')

    fallback.mkdir(exist_ok=True)
    for source in companions:
        target = fallback / source.name
        if target.exists() and not filecmp.cmp(source, target, shallow=False):
            print(f'One OS: preserving the existing EFI file at {target}', flush=True)
            return False
    for source in companions:
        target = fallback / source.name
        if not target.exists():
            copy_efi(source, target)
    copy_efi(primary, boot)
    print(f'One OS: installed the UEFI fallback at {boot}', flush=True)
    return True


def main(arguments):
    command = ['/usr/sbin/grub-install', *arguments]
    options = dict(argument[2:].split('=', 1) for argument in arguments
                   if argument.startswith('--') and '=' in argument)
    efi_target = options.get('target')
    if efi_target not in EFI_FILES or options.get('bootloader-id') != 'OneOS':
        return subprocess.call(command)

    esp = Path(options['efi-directory'])
    subprocess.run(['mountpoint', '-q', str(esp)], check=True)
    environment = {**os.environ, 'LC_ALL': 'C'}
    result = subprocess.run(command, stderr=subprocess.PIPE, text=True, errors='replace', env=environment)
    sys.stderr.write(result.stderr)
    if result.returncode:
        if not FIRMWARE_ERROR.search(result.stderr):
            return result.returncode
        # Some systems allow reading EFI variables while refusing writes.
        # Accept the retry only if One OS has a usable fallback of its own.
        boot = esp / 'EFI' / 'BOOT' / f'BOOT{EFI_FILES[efi_target][0].upper()}.EFI'
        if boot.exists():
            return result.returncode
        subprocess.run([*command, '--no-nvram'], check=True)
        return 0 if install_fallback(esp, efi_target) else result.returncode

    install_fallback(esp, efi_target)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

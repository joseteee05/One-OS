#!/usr/bin/env python3
"""Boot the prototype ISO via UEFI and photograph its real Plasma session."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PIL import Image


def capture_desktop(vm, tools):
    ready = vm.wait_text([r'Welcome to One OS|Bienvenida a One OS', r'Install One OS|Instalar One OS',
                          r'UEFI Interactive Shell'],
                         timeout=170, stage='bienvenida-live', raw=True)
    text = ' '.join(word['text'] for word in ready).lower()
    if 'uefi interactive shell' in text:
        raise RuntimeError('The firmware returned to its shell before booting the Live system')
    vm.click_text(r'Appearance|Apariencia', 'acceso-ajustes', timeout=35, region=(.39, .66, .61, .81))
    vm.wait_text([r'One Settings|Icon style|Estilo de iconos'], timeout=75, stage='ajustes-live')
    vm.key('alt', 'f4')
    vm.wait_text([r'Welcome to One OS|Bienvenida a One OS', r'Install One OS|Instalar One OS'],
                 timeout=25, stage='cerrar-bienvenida')
    vm.key('alt', 'f4')
    time.sleep(25)
    vm.command('screendump', filename=str(vm.image))
    with Image.open(vm.image) as screen:
        screen.save(tools.EVIDENCE / 'escritorio-live.png')


def main():
    iso = Path(sys.argv[1]).resolve(strict=True)
    spec = importlib.util.spec_from_file_location('vm_tools', Path(__file__).with_name('install-in-qemu.py'))
    tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tools)
    tools.EVIDENCE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        disk = directory / 'blank.qcow2'
        subprocess.run(['qemu-img', 'create', '-f', 'qcow2', str(disk), '30G'], check=True)
        with tools.Qemu(directory, disk, '-cdrom', str(iso), '-boot', 'order=d', *tools.uefi_options(directory)) as vm:
            try:
                menu = vm.wait_text([r'One OS Live.*Normal|UEFI Interactive Shell'], timeout=35, stage='arranque-uefi')
            except RuntimeError:
                print('The UEFI menu was not captured before its timeout; checking the Live desktop.', flush=True)
            else:
                if 'one os live' in ' '.join(word['text'] for word in menu).lower():
                    vm.key('ret')
            capture_desktop(vm, tools)
            print('UEFI Live desktop and native Settings are running.', flush=True)


if __name__ == '__main__':
    main()

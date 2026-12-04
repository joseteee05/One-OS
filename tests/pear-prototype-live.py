#!/usr/bin/env python3
"""Boot the prototype ISO via UEFI and photograph its real Plasma session."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PIL import Image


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
                vm.wait_text([r'One OS Live.*Normal'], timeout=45, stage='arranque-uefi')
                vm.key('ret')
            except RuntimeError:
                print('The UEFI menu was not captured before its timeout; checking the Live desktop.', flush=True)
            try:
                ready = vm.wait_text([r'Install One OS|Welcome to One OS|Applications|Live User'], timeout=240,
                                     stage='bienvenida-live', raw=True)
                if 'welcome to one os' in ' '.join(word['text'] for word in ready).lower():
                    vm.key('alt', 'f4')
                    time.sleep(2)
            except RuntimeError:
                # Some Plasma layouts have no readable text other than the clock.
                # The subsequent launch of a branded native app is the required check.
                print('Checking Plasma through KRunner.', flush=True)
            vm.command('screendump', filename=str(vm.image))
            with Image.open(vm.image) as screen:
                screen.save(tools.EVIDENCE / 'escritorio-live.png')
            vm.key('esc')
            vm.key('alt', 'spc')
            time.sleep(2)
            vm.text('one-ui settings')
            vm.key('ret')
            vm.wait_text([r'Appearance|Personalization|Apariencia|Personaliza'], timeout=90, stage='ajustes-live')
            print('UEFI Live desktop and native Settings are running.', flush=True)


if __name__ == '__main__':
    main()

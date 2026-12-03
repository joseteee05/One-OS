"""Select the Live boot entry from the real SeaBIOS or OVMF boot path."""
import importlib.util
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

from PIL import Image


spec = importlib.util.spec_from_file_location('oneos_qemu', Path(__file__).with_name('install-in-qemu.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.EVIDENCE.mkdir(exist_ok=True)
iso = Path(sys.argv[1]).resolve(strict=True)
firmware = sys.argv[2]


def save(vm, name):
    vm.command('screendump', filename=str(vm.image))
    with Image.open(vm.image) as image:
        image.save(module.EVIDENCE / f'{firmware}-{name}.png')


with tempfile.TemporaryDirectory(prefix='oneos-firmware-') as scratch:
    path = Path(scratch)
    disk = path / 'test.qcow2'
    module.run('qemu-img', 'create', '-f', 'qcow2', str(disk), '16G')
    options = ['-cdrom', str(iso), '-boot', 'order=d,menu=off']
    if firmware == 'uefi':
        ovmf = Path('/usr/share/OVMF')
        vars_file = path / 'OVMF_VARS.fd'
        shutil.copyfile(ovmf / 'OVMF_VARS_4M.fd', vars_file)
        options.extend(('-machine', 'q35',
                        '-drive', f"if=pflash,format=raw,readonly=on,file={ovmf / 'OVMF_CODE_4M.fd'}",
                        '-drive', f'if=pflash,format=raw,file={vars_file}'))
    with module.Qemu(path, disk, *options) as vm:
        pending = time.monotonic() + 180
        selected = False
        observed = []
        while time.monotonic() < pending:
            lines = [' '.join(row['text'] for row in line) for line in vm.screen_text()]
            if lines != observed:
                observed = lines
                print(f'{firmware}: {lines}', flush=True)
            if any(re.search(r'Welcome to One OS|Explore One OS|One OS Installer', line, re.I) for line in lines):
                save(vm, 'desktop')
                print(f'PASS: booted the Live session from the ISO using {firmware.upper()}.')
                vm.command('quit')
                break
            if not selected and any(re.search(r'(GNU GRUB|live system|start One OS|GNU/linux Live)', line, re.I)
                                     for line in lines):
                save(vm, 'boot-menu')
                selected = True
                vm.key('ret')
            time.sleep(2)
        else:
            save(vm, 'timeout')
            raise RuntimeError(f'{firmware.upper()} did not reach One OS Live. Visible: {observed}')

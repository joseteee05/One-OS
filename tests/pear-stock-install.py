#!/usr/bin/env python3
"""Exercise the stock setup wizard and boot the installed UEFI disk without an ISO."""

import argparse
import importlib.util
from pathlib import Path
import re
import tempfile
import time

from PIL import Image


DESKTOP_SHORTCUT = r'(?:Install|Instalar)\W+(?:One\W+OS|pear\W*OS)'
LIVE_ENTRY = r'(?:One OS|pear\s*OS) Live'
FIRST_SETUP = r'(?:Select|Choose) Your (?:Country|Language)|Written and Spoken|Choose a language'
SETUP_BUTTON = (.40, .86, .61, .97)


def boot_to_desktop(vm):
    first = vm.wait_text([DESKTOP_SHORTCUT, LIVE_ENTRY + r' \((?:RAM|Normal)\)'],
                         timeout=210, stage='boot-menu-or-desktop', raw=True)
    title = ' '.join(word['text'] for word in first)
    if re.search(LIVE_ENTRY + r' \(RAM\)', title, re.I):
        vm.key('right')
        vm.wait_text([LIVE_ENTRY + r' \(Normal\)'], timeout=20, stage='boot-normal', raw=True)
        vm.key('ret')
    elif re.search(LIVE_ENTRY + r' \(Normal\)', title, re.I):
        vm.key('ret')
    return vm.wait_text([DESKTOP_SHORTCUT], timeout=270, stage='escritorio-live', raw=True)


def open_installer(vm, shortcut, stock):
    left = min(int(word['left']) for word in shortcut)
    right = max(int(word['left']) + int(word['width']) for word in shortcut)
    top = min(int(word['top']) for word in shortcut)
    for _ in range(2):
        vm.click((left + right) / 2, top - 26)
    installer = [r'Welcome to the .*installer', r'One OS Installer', r'Bienvenido.*instalad']
    try:
        vm.wait_text(installer, timeout=55, stage='calamares-open')
    except RuntimeError:
        # Goldwing assigns Alt+Space to its application launcher and Alt+F2 to KRunner.
        vm.key('alt', 'f2')
        time.sleep(2)
        launch = ('sudo -n /usr/bin/calamares-install-debian' if stock
                  else '/usr/bin/pkexec /usr/local/sbin/oneos-live-installer')
        vm.text('konsole --hold -e ' + launch)
        vm.key('ret')
        vm.wait_text(installer, timeout=70, stage='calamares-with-console')


def install(vm):
    for _ in range(3):
        vm.key('alt', 'n')
        time.sleep(2)
    vm.click_text(r'Erase disk', 'installer-disposable-disk', timeout=60)
    vm.key('alt', 'n')
    vm.wait_text([r'Erase disk.*vda', r'Installation Summary'], timeout=70, stage='installer-summary')
    vm.key('alt', 'i')
    confirmation = vm.wait_text([r'^Install Now$', r'Toggle log', r'Filling up filesystems',
                                 r'The rest of the installation is automated', r'All done'],
                                timeout=120, stage='installer-confirm')
    if ' '.join(row['text'] for row in confirmation).lower() == 'install now':
        vm.click_text(r'^Install Now$', 'installer-confirm-erase')
    vm.wait_text([r'All done', r'Installation is complete', r'Installation complete', r'Restart now'],
                 timeout=1180, stage='07-installation-completed', keep_awake=True)
    vm.command('quit')


def verify_first_disk_boot(vm, evidence):
    first = vm.wait_text([FIRST_SETUP, r'^Continue$'], timeout=250,
                         stage='installed-first-setup', alternate=SETUP_BUTTON)
    if not re.search(FIRST_SETUP, ' '.join(word['text'] for word in first), re.I):
        vm.click_text(r'^Continue$', 'installed-start-setup', timeout=35, region=SETUP_BUTTON)
        vm.wait_text([FIRST_SETUP], timeout=70, stage='installed-country-or-language')
    vm.command('screendump', filename=str(vm.image))
    with Image.open(vm.image) as screen:
        screen.save(evidence / 'arranque-desde-disco.png')
    vm.command('quit')


def open_from_launcher(vm, executable):
    vm.key('alt', 'f2')
    time.sleep(2)
    vm.text('/usr/bin/' + executable, interval=.06)
    time.sleep(1.2)
    vm.key('ret')


def verify_live_apps(vm):
    settings = [r'System storage|System information|Almacenamiento del sistema']
    open_from_launcher(vm, 'oneos-settings')
    vm.wait_text(settings, timeout=100, stage='ajustes-live')
    vm.key('alt', 'f4')
    open_from_launcher(vm, 'plasma-apply-colorscheme OneMidnight')
    time.sleep(4)
    open_from_launcher(vm, 'oneos-settings')
    vm.wait_text(settings, timeout=65, stage='ajustes-oscuro-live')
    vm.key('alt', 'f4')
    open_from_launcher(vm, 'konsole')
    vm.wait_text([r'Konsole'], timeout=60, stage='terminal-red-live')
    vm.text('nmcli -t -f RUNNING general status | grep -Fxq running && echo SKROWTEN SO ENO | rev')
    vm.key('ret')
    vm.wait_text([r'ONE OS NETWORKS'], timeout=35, stage='networkmanager-live')
    vm.command('quit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso', type=Path)
    parser.add_argument('--stock', action='store_true', help='exercise the untouched upstream image')
    parser.add_argument('--live-only', action='store_true', help='verify the desktop and networking in the Live session')
    parser.add_argument('--evidence', type=Path, default=Path('evidence'))
    args = parser.parse_args()
    iso = args.iso.resolve(strict=True)
    spec = importlib.util.spec_from_file_location('vm_tools', Path(__file__).with_name('install-in-qemu.py'))
    tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tools)
    tools.EVIDENCE = args.evidence.resolve()
    tools.EVIDENCE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        disk = directory / 'blank.qcow2'
        tools.run('qemu-img', 'create', '-f', 'qcow2', str(disk), '40G')
        firmware = tools.uefi_options(directory)
        with tools.Qemu(directory, disk, '-cdrom', str(iso), '-boot', 'order=d', *firmware, network=True) as vm:
            shortcut = boot_to_desktop(vm)
            if args.live_only:
                verify_live_apps(vm)
                return
            open_installer(vm, shortcut, args.stock)
            install(vm)
        with tools.Qemu(directory, disk, '-boot', 'order=c', *firmware) as vm:
            verify_first_disk_boot(vm, tools.EVIDENCE)
    print('PASS: The stock installer finished and the installed disk booted UEFI with no ISO attached.', flush=True)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Install the official base or a One OS ISO on a disposable disk, then boot it without media."""

import argparse
import importlib.util
from pathlib import Path
import re
import tempfile
import time

from PIL import Image


ACCOUNT = 'oneosqa'
PASSWORD = 'OneosLab4738'
NEXT = r'^Next$'
INSTALLER = r'Welcome to the .* installer|Welcome to (?:Kubuntu|One OS)|Select your language'


def screen_text(words):
    return ' '.join(word['text'] for word in words)


def run_command(vm, command):
    vm.key('alt', 'f2')
    time.sleep(2)
    vm.text(command)
    vm.key('ret')


def capture(vm, evidence, name):
    vm.command('screendump', filename=str(vm.image))
    with Image.open(vm.image) as image:
        image.save(evidence / (name + '.png'))


def reach_installer(vm):
    desktop = r'(?:Install|Instalar)\W+(?:Kubuntu|One\W+OS|System)|Kubuntu Live|Try Kubuntu'
    boot = r'Try or Install (?:Kubuntu|One\W+OS)'
    first = vm.wait_text([boot, INSTALLER, desktop], timeout=270, stage='boot-menu-or-desktop', raw=True)
    if re.search(boot, screen_text(first), re.I):
        vm.key('ret')
        first = vm.wait_text([INSTALLER, desktop], timeout=280, stage='live-desktop')
    if re.search(INSTALLER, screen_text(first), re.I):
        return
    run_command(vm, 'gio launch /usr/share/applications/calamares.desktop')
    vm.wait_text([INSTALLER, r'Calamares|System Installer'], timeout=100, stage='installer-welcome')


def install(vm):
    for _ in range(4):
        vm.click_text(NEXT, 'installer-next', timeout=60, region=(.48, .65, .99, .98))
        time.sleep(2)
    vm.click_text(r'Erase disk', 'installer-disposable-disk', timeout=65)
    vm.click_text(NEXT, 'installer-partition-next', region=(.48, .65, .99, .98))
    name = vm.wait_text([r'What is your name|Full name'], timeout=100, stage='installer-create-user')
    top = max(int(row['top']) + int(row['height']) for row in name) / 2
    right = max(int(row['left']) + int(row['width']) for row in name) / 2
    vm.click(right + 95, top - 4)
    vm.text(ACCOUNT)
    for _ in range(3):
        vm.key('tab')
    vm.text(PASSWORD)
    vm.key('tab')
    vm.text(PASSWORD)
    vm.click_text(NEXT, 'installer-user-next', region=(.48, .65, .99, .98))
    vm.wait_text([r'Erase disk.*vda', r'Installation Summary'], timeout=70, stage='installer-summary')
    vm.click_text(r'^Install$', 'installer-confirm', timeout=50, region=(.48, .65, .99, .98))
    prompt = vm.wait_text([r'Install Now', r'Filling up filesystems', r'Toggle log', r'All done'],
                          timeout=140, stage='installer-start')
    if re.search(r'Install Now', screen_text(prompt), re.I):
        vm.click_text(r'Install Now', 'installer-install-now')
    vm.wait_text([r'All done', r'Installation complete', r'Restart now'], timeout=1670,
                 stage='07-installation-completed', keep_awake=True)
    vm.command('quit')


def apps(vm, evidence, branded):
    run_command(vm, 'dolphin')
    vm.wait_text([r'Places', r'Documents', r'Downloads', r'Home.*Dolphin'], timeout=95,
                 stage='archivos-desde-disco', alternate=(.08, .11, .75, .88))
    vm.key('alt', 'f4')
    if branded:
        run_command(vm, 'systemsettings')
        vm.wait_text([r'System Settings|Quick Settings|Appearance.*Style|Ajustes'], timeout=100,
                     stage='ajustes-desde-disco')
        vm.key('alt', 'f4')
        run_command(vm, 'one-browser')
        vm.wait_text([r'One Browser|New Tab|Search the web|Search or enter'], timeout=120,
                     stage='navegador-desde-disco')
        vm.key('alt', 'f4')
    capture(vm, evidence, 'escritorio-desde-disco')


def boot_from_disk(vm, evidence, branded):
    arrived = vm.wait_text([r'Password|Log In|oneosqa', r'Welcome to (?:KDE|Plasma|Kubuntu|One OS)'],
                           timeout=270, stage='arranque-sin-iso', alternate=(.23, .36, .76, .86))
    if re.search(r'Password|Log In|oneosqa', screen_text(arrived), re.I):
        vm.key('spc')
        vm.key('backspace')
        vm.text(PASSWORD)
        vm.key('ret')
        time.sleep(12)
    apps(vm, evidence, branded)
    vm.command('quit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso', type=Path)
    parser.add_argument('--branded', action='store_true')
    parser.add_argument('--evidence', type=Path, default=Path('evidence'))
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    helper = importlib.util.spec_from_file_location('vm_tools', Path(__file__).with_name('install-in-qemu.py'))
    tools = importlib.util.module_from_spec(helper)
    helper.loader.exec_module(tools)
    tools.EVIDENCE = args.evidence.resolve()
    with tempfile.TemporaryDirectory(prefix='oneos-lts-') as name:
        folder = Path(name)
        disk = folder / 'disposable.qcow2'
        tools.run('qemu-img', 'create', '-f', 'qcow2', str(disk), '40G')
        firmware = tools.uefi_options(folder)
        with tools.Qemu(folder, disk, '-cdrom', str(args.iso.resolve(strict=True)), '-boot', 'order=d',
                        *firmware, network=True) as vm:
            reach_installer(vm)
            install(vm)
        with tools.Qemu(folder, disk, '-boot', 'order=c', *firmware) as vm:
            boot_from_disk(vm, tools.EVIDENCE, args.branded)
    print('PASS: The installer finished, UEFI started from the installed disk alone, and applications opened.', flush=True)


if __name__ == '__main__':
    main()

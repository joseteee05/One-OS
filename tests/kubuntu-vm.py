#!/usr/bin/env python3
"""Install the official base or a One OS ISO on a disposable disk, then boot it without media."""

import argparse
import importlib.util
from pathlib import Path
import re
import shutil
import tempfile
import time

from PIL import Image, ImageChops


ACCOUNT = 'oneosqa'
PASSWORD = 'Qv7p4Jx6m2W9'
INSTALLER = r'Welcome to the .* installer|Select your language|^Next$|^Release Notes$'


def screen_text(words):
    return ' '.join(word['text'] for word in words)


def control_position(vm, pattern, stage, *, timeout=60, region=None):
    line = vm.wait_text([pattern], timeout=timeout, stage=stage, region=region)
    match = re.search(pattern, screen_text(line), re.I)
    words = []
    start = 0
    for word in line:
        end = start + len(word['text'])
        if start < match.end() and end > match.start():
            words.append(word)
        start = end + 1
    left = min(int(word['left']) for word in words)
    right = max(int(word['left']) + int(word['width']) for word in words)
    top = min(int(word['top']) for word in words)
    bottom = max(int(word['top']) + int(word['height']) for word in words)
    return (left + right) / 4, (top + bottom) / 4


def click_control(vm, pattern, stage, *, timeout=60, region=None):
    vm.click(*control_position(vm, pattern, stage, timeout=timeout, region=region))


def run_command(vm, command):
    vm.key('alt', 'f2')
    time.sleep(2)
    vm.key('ctrl', 'a')
    vm.text('/usr/bin/' + command, interval=.065)
    time.sleep(1.25)
    vm.key('ret')
    time.sleep(1.0)


def capture(vm, evidence, name):
    vm.command('screendump', filename=str(vm.image))
    with Image.open(vm.image) as image:
        image.save(evidence / (name + '.png'))


def wait_desktop(vm, stage):
    # Alt+F2 switches console when KWin has not started yet.
    clock = [r'\b(?:[01]?\d|2[0-3])[:.\s]?[0-5]\d\b']
    vm.wait_text(clock, timeout=250, stage=stage, region=(.93, .0, .999, .052),
                 alternate=(.78, .93, .999, .999), keep_awake=True, magnification=4, psm=7)


def choose_live_action(vm, action):
    launcher = r'Try (?:Kubuntu|ONE OS)|Install (?:Kubuntu|ONE OS)'
    vm.wait_text([launcher], timeout=380, stage='selector-live', raw=True,
                 region=(.10, .70, .91, .90))
    if action == 'Try':
        # Both selectors place Try on the left. Its icon can obscure the label in OCR.
        width, height = vm.size
        vm.click(width * .278, height * .800)
    else:
        vm.click_text(r'Install (?:Kubuntu|ONE OS)', 'opcion-live', timeout=45,
                      region=(.55, .70, .91, .90))


def reach_installer(vm):
    choose_live_action(vm, 'Install')
    vm.wait_text([INSTALLER], timeout=130, stage='instalador-bienvenida',
                 alternate=(.48, .65, .99, .98))


def advance(vm, expected, stage):
    width, height = vm.size
    bounds = (int(.852 * width), int(.949 * height), int(.914 * width), int(.993 * height))

    def button():
        vm.command('screendump', filename=str(vm.image))
        with Image.open(vm.image) as image:
            return image.crop(bounds).convert('RGB')

    vm.click(.882 * width, .971 * height)
    try:
        vm.wait_text(expected, timeout=5, stage=stage, alternate=(.17, .01, .98, .93))
        return
    except RuntimeError as error:
        if 'screen did not show an expected control' not in str(error):
            raise

    # Move off the button before following the Qt focus outline with Tab.
    vm.command('input-send-event', events=[
        {'type': 'abs', 'data': {'axis': 'x', 'value': 16383}},
        {'type': 'abs', 'data': {'axis': 'y', 'value': 28000}},
    ])
    time.sleep(.25)
    previous = button()
    for index in range(24):
        vm.key('tab')
        time.sleep(.12)
        current = button()
        difference = ImageChops.difference(previous, current).convert('L')
        if sum(difference.histogram()[12:]) > 50:
            print(f'{stage}: wizard control changed after {index + 1} Tab presses', flush=True)
            vm.key('spc')
            break
        previous = current
    vm.wait_text(expected, timeout=45, stage=stage, alternate=(.17, .01, .98, .93))


def install(vm):
    advance(vm, [r'\bRegion\b', r'\bZone\b', r'System language'], 'installer-location')
    advance(vm, [r'Keyboard model', r'Type here to test your keyboard'], 'installer-keyboard')
    advance(vm, [r'Normal Installation', r'Minimal Installation', r'Full Installation',
                 r'What apps would you like', r'Additional software'], 'installer-customize')
    advance(vm, [r'Erase disk', r'Select storage device'], 'installer-partition')
    click_control(vm, r'Erase disk', 'installer-disposable-disk', timeout=65)
    advance(vm, [r'What is your name', r'Your Full Name'], 'installer-users')
    # The first input sits immediately below the visible name prompt. Its
    # placeholder is faint in the light palette and may be missed by OCR.
    width, height = vm.size
    vm.click(width * .23, height * .064)
    vm.text(ACCOUNT)
    for _ in range(3):
        vm.key('tab')
    vm.text(PASSWORD)
    vm.key('tab')
    vm.text(PASSWORD)
    advance(vm, [r'This is an overview of what will happen', r'Installation Summary'], 'installer-summary')
    click_control(vm, r'\bInstall\b', 'installer-confirm', timeout=50, region=(.76, .936, .999, .999))
    prompt = vm.wait_text([r'Install Now', r'Filling up filesystems', r'Toggle log', r'All done'],
                          timeout=140, stage='installer-start')
    if re.search(r'Install Now', screen_text(prompt), re.I):
        click_control(vm, r'Install Now', 'installer-install-now')
    vm.wait_text([r'All done', r'Installation complete', r'Restart now'], timeout=1670,
                 stage='07-installation-completed', keep_awake=True)
    vm.command('quit')


def check_app(vm, command, expected, stage):
    run_command(vm, command)
    vm.wait_text(expected, timeout=100, stage=stage, alternate=(.07, .17, .94, .94))
    vm.key('alt', 'f4')
    time.sleep(1.0)


def check_browser(vm, stage):
    run_command(vm, 'konsole')
    vm.wait_text([r'\bKonsole\b'], timeout=45, stage=stage + '-terminal')
    associations = ' && '.join(
        f'xdg-mime query default {kind} | grep -Fxq com.ione.onebrowser.desktop'
        for kind in ('x-scheme-handler/http', 'x-scheme-handler/https', 'text/html')
    )
    vm.text(associations + ' && echo YDAER RESWORB TLUAFED | rev')
    vm.key('ret')
    vm.wait_text([r'DEFAULT BROWSER READY'], timeout=20, stage=stage + '-predeterminado')
    # Serve a page inside the guest, independently of the runner's Internet access.
    vm.text('mkdir -p /tmp/oneos-browser-qa && echo egap noitacifirev resworB enO | rev > /tmp/oneos-browser-qa/index.html '
            '&& python3 -m http.server 18743 --bind 127.0.0.1 --directory /tmp/oneos-browser-qa '
            '& sleep 1 && xdg-open http://127.0.0.1:18743')
    vm.key('ret')
    ready = vm.wait_text([r'One Browser verification page', r'GET\s+/\s+HTTP\S+\s+200'],
                         timeout=90, stage=stage + '-respuesta')
    if not re.search(r'One Browser verification page', screen_text(ready), re.I):
        vm.key('alt', 'tab')
    vm.wait_text([r'One Browser verification page'], timeout=60, stage=stage)
    vm.key('alt', 'f4')
    vm.key('alt', 'f4')
    time.sleep(1.0)


def apps(vm, evidence, branded, mode):
    wait_desktop(vm, 'panel-' + mode)
    if any(re.search(r'Welcome Center|KDE mascot', screen_text(line), re.I) for line in vm.screen_text()):
        vm.key('alt', 'f4')
    time.sleep(4)
    capture(vm, evidence, 'escritorio-' + mode)
    checks = [('dolphin', [r'Home\W+Dolphin'], 'archivos')]
    if branded:
        checks.extend([
            ('oneos-settings', [r'System information|System storage'], 'ajustes'),
            ('plasma-discover', [r'Most Popular|Featured apps|Editor.s Choice|Highest\W+Rated Games'], 'tienda'),
            ('kclock', [r'Alarms|Timers|Stopwatch'], 'reloj'),
        ])
    failures = []
    for command, expected, stage in checks:
        try:
            check_app(vm, command, expected, stage + '-' + mode)
        except RuntimeError as error:
            if 'screen did not show an expected control' not in str(error):
                raise
            # Keep each application's evidence even when another check times out.
            failures.append(str(error))
            vm.key('esc')
    if branded:
        try:
            check_browser(vm, 'navegador-' + mode)
        except RuntimeError as error:
            if 'screen did not show an expected control' not in str(error):
                raise
            failures.append(str(error))
    return failures


def sign_in(vm, branded=False):
    arrived = vm.wait_text([r'Password|Log In|oneosqa', r'Welcome to (?:KDE|Plasma|Kubuntu|One OS)'],
                           timeout=270, stage='arranque-sin-iso', alternate=(.23, .36, .76, .86),
                           keep_awake=True)
    if re.search(r'Password|Log In|oneosqa', screen_text(arrived), re.I):
        if branded:
            # The branded greeter always places the editable username above the password.
            width, height = vm.size
            vm.click(width * .45, height * .526)
            vm.key('ctrl', 'a')
            vm.text(ACCOUNT)
            vm.key('ret')
        else:
            vm.key('spc')
            vm.key('backspace')
        vm.text(PASSWORD)
        vm.key('ret')
        time.sleep(12)


def boot_from_disk(vm, evidence, branded):
    sign_in(vm, branded)
    failures = apps(vm, evidence, branded, 'desde-disco')
    if branded:
        vm.key('meta_l', 'l')
        time.sleep(2)
        vm.key('shift')
        vm.wait_text([r'Password|Unlock|Switch User|Virtual Keyboard'], timeout=45, stage='pantalla-bloqueada', keep_awake=True)
        vm.text(PASSWORD)
        vm.key('ret')
        time.sleep(4)
        check_app(vm, 'dolphin', [r'Home\W+Dolphin'], 'sesion-desbloqueada')
    vm.command('quit')
    if failures:
        raise RuntimeError('\n'.join(failures))


def maintenance(tools, folder, disk, firmware, update):
    backup = folder / 'qa-backup.qcow2'
    report = tools.EVIDENCE / 'actualizacion-recuperacion.log'
    tools.run('qemu-img', 'create', '-f', 'qcow2', str(backup), '1G')
    options = ('-cdrom', str(update), *tools.backup_options(backup), *tools.report_port(report))
    with tools.Qemu(folder, disk, '-boot', 'order=c', *firmware, *options, network=True) as vm:
        sign_in(vm, branded=True)
        wait_desktop(vm, 'panel-actualizacion')
        run_command(vm, 'konsole')
        vm.wait_text([r'oneosqa.*Konsole|\bKonsole\b'], timeout=45, stage='terminal-actualizacion')
        vm.text('sudo -p ENTER-PASSWORD-NOW -v')
        vm.key('ret')
        vm.wait_text([r'enter.password.now'], timeout=30, stage='autenticacion-actualizacion')
        vm.text(PASSWORD)
        vm.key('ret')
        time.sleep(1)
        tools.run_guest_fixture(vm, 'installed-maintenance.sh')
        vm.wait_report(report, 'one os update verified', timeout=490, stage='actualizacion-firmada')
        vm.text('sudo reboot')
        vm.key('ret')
        vm.process.wait(timeout=110)
    persisted = tools.EVIDENCE / 'datos-despues-de-reiniciar.log'
    with tools.Qemu(folder, disk, '-boot', 'order=c', *firmware, *tools.report_port(persisted)) as vm:
        sign_in(vm, branded=True)
        wait_desktop(vm, 'panel-despues-de-actualizar')
        run_command(vm, 'konsole')
        vm.wait_text([r'oneosqa.*Konsole|\bKonsole\b'], timeout=45, stage='terminal-despues-de-actualizar')
        vm.text(f'cat Documents/keep-me.txt | sudo tee /dev/virtio-ports/{tools.MAINTENANCE_PORT}')
        vm.key('ret')
        vm.wait_text([r'password for oneosqa'], timeout=30, stage='autenticacion-despues-de-actualizar')
        vm.text(PASSWORD)
        vm.key('ret')
        vm.wait_report(persisted, 'One OS personal file fixture', stage='datos-personales-conservados')
        vm.command('quit')
    return backup


def reinstall(tools, folder, disk, iso, firmware, backup, update):
    report = tools.EVIDENCE / 'restauracion-tras-reinstalar.log'
    with tools.Qemu(folder, disk, '-cdrom', str(iso), '-boot', 'order=d', *firmware, network=True) as vm:
        reach_installer(vm)
        install(vm)
    options = ('-cdrom', str(update), *tools.backup_options(backup, read_only=True), *tools.report_port(report))
    with tools.Qemu(folder, disk, '-boot', 'order=c', *firmware, *options) as vm:
        sign_in(vm, branded=True)
        wait_desktop(vm, 'panel-para-restaurar')
        run_command(vm, 'konsole')
        vm.wait_text([r'oneosqa.*Konsole|\bKonsole\b'], timeout=45, stage='terminal-para-restaurar')
        vm.text('sudo -p ENTER-PASSWORD-NOW -v')
        vm.key('ret')
        vm.wait_text([r'enter.password.now'], timeout=30, stage='autenticacion-para-restaurar')
        vm.text(PASSWORD)
        vm.key('ret')
        time.sleep(1)
        tools.run_guest_fixture(vm, 'installed-recovery.sh')
        vm.wait_report(report, 'one os recovery after reinstall verified', timeout=120, stage='restauracion-tras-reinstalar')
        vm.command('quit')


def extra_firmware(tools, folder, disk, iso, evidence):
    optical = ('-cdrom', str(iso), '-boot', 'order=d')
    with tools.Qemu(folder, disk, *optical) as vm:
        choose_live_action(vm, 'Try')
        wait_desktop(vm, 'bios-panel')
        check_app(vm, 'dolphin', [r'Places|Devices|Downloads'], 'bios-escritorio')
        capture(vm, evidence, 'bios-live')
        vm.command('quit')

    ovmf = Path('/usr/share/OVMF')
    variables = folder / 'OVMF_VARS-secure.fd'
    shutil.copyfile(ovmf / 'OVMF_VARS_4M.ms.fd', variables)
    firmware = ('-machine', 'q35,smm=on', '-global', 'driver=cfi.pflash01,property=secure,value=on',
                '-drive', f'if=pflash,format=raw,readonly=on,file={ovmf / "OVMF_CODE_4M.secboot.fd"}',
                '-drive', f'if=pflash,format=raw,file={variables}')
    with tools.Qemu(folder, disk, *optical, *firmware) as vm:
        choose_live_action(vm, 'Try')
        wait_desktop(vm, 'secure-boot-panel')
        check_app(vm, 'dolphin', [r'Places|Devices|Downloads'], 'secure-boot-escritorio')
        run_command(vm, 'konsole')
        vm.wait_text([r'Konsole'], timeout=45, stage='secure-boot-terminal')
        vm.text('mokutil --sb-state')
        vm.key('ret')
        vm.wait_text([r'SecureBoot enabled'], timeout=35, stage='secure-boot-activo')
        vm.command('quit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso', type=Path)
    parser.add_argument('--branded', action='store_true')
    parser.add_argument('--live-only', action='store_true')
    parser.add_argument('--update', type=Path)
    parser.add_argument('--firmware-only', action='store_true')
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
        if args.firmware_only:
            extra_firmware(tools, folder, disk, args.iso.resolve(strict=True), tools.EVIDENCE)
            print('PASS: BIOS booted the live desktop and UEFI booted with Secure Boot enabled.', flush=True)
            return
        firmware = tools.uefi_options(folder)
        with tools.Qemu(folder, disk, '-cdrom', str(args.iso.resolve(strict=True)), '-boot', 'order=d',
                        *firmware, network=True) as vm:
            if args.live_only:
                choose_live_action(vm, 'Try')
                failures = apps(vm, tools.EVIDENCE, args.branded, 'live')
                vm.command('quit')
                if failures:
                    raise RuntimeError('\n'.join(failures))
                print('PASS: The live desktop and applications opened.', flush=True)
                return
            reach_installer(vm)
            install(vm)
        with tools.Qemu(folder, disk, '-boot', 'order=c', *firmware, network=True) as vm:
            boot_from_disk(vm, tools.EVIDENCE, args.branded)
        if args.update:
            update = args.update.resolve(strict=True)
            backup = maintenance(tools, folder, disk, firmware, update)
            fresh_firmware = tools.uefi_options(folder, 'OVMF_VARS-reinstallation.fd')
            reinstall(tools, folder, disk, args.iso.resolve(strict=True), fresh_firmware, backup, update)
    print('PASS: The installer finished, UEFI started from the installed disk alone, and applications opened.', flush=True)


if __name__ == '__main__':
    main()

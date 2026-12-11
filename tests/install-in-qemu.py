#!/usr/bin/env python3
"""Exercise the stock Calamares wizard on a disposable disk, then boot it without the ISO."""

import csv
import argparse
import io
import json
from pathlib import Path
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageOps


EVIDENCE = Path('evidence').resolve()
ACCOUNT = 'oneosqa'
PASSWORD = 'OneosLab4738'
MAINTENANCE_PORT = 'org.ione.maintenance'
LIVE_DESKTOP = r'Welcome to One OS|Explore (?:the )?desktop|Try the system from the Live session|One OS Installer'


def run(*command):
    return subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


class Qemu:
    def __init__(self, directory, disk, *boot, network=False):
        self.socket = directory / 'monitor.sock'
        self.socket.unlink(missing_ok=True)
        self.image = directory / 'screen.ppm'
        acceleration = 'kvm' if Path('/dev/kvm').exists() else 'tcg'
        self.process = subprocess.Popen((
            'qemu-system-x86_64', '-accel', acceleration, '-m', '6144', '-smp', '4',
            '-display', 'none', '-vga', 'std', '-device', 'qemu-xhci', '-device', 'usb-tablet',
            '-drive', f'file={disk},format=qcow2,if=virtio', '-nic',
            'user,model=virtio-net-pci' if network else 'none', '-no-reboot',
            '-qmp', f'unix:{self.socket},server=on,wait=off', *boot,
        ), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def __enter__(self):
        deadline = time.monotonic() + 20
        while not self.socket.exists() and self.process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.1)
        if self.process.poll() is not None:
            raise RuntimeError(self.process.stderr.read().decode(errors='replace'))
        self.connection = socket.socket(socket.AF_UNIX)
        self.connection.settimeout(8)
        self.connection.connect(str(self.socket))
        self.reader = self.connection.makefile('rb')
        self.reader.readline()
        self.command('qmp_capabilities')
        return self

    def __exit__(self, *_):
        self.reader.close()
        self.connection.close()
        if self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=25)
        if self.process.stderr:
            with (EVIDENCE / 'qemu.log').open('ab') as log:
                log.write(self.process.stderr.read())
            self.process.stderr.close()

    def command(self, name, **parameters):
        self.connection.sendall(json.dumps({'execute': name, 'arguments': parameters}).encode() + b'\n')
        while line := self.reader.readline():
            reply = json.loads(line)
            if 'error' in reply:
                raise RuntimeError(reply['error'])
            if 'return' in reply:
                return reply['return']
        raise RuntimeError('QEMU stopped responding')

    def key(self, *keys):
        self.command('send-key', keys=[{'type': 'qcode', 'data': key} for key in keys], **{'hold-time': 50})
        time.sleep(0.06)

    def text(self, value, *, interval=0):
        punctuation = {' ': ('spc',), '-': ('minus',), '/': ('slash',), '.': ('dot',),
                       '&': ('shift', '7'), '_': ('shift', 'minus'), '=': ('equal',),
                       '|': ('shift', 'backslash'), '>': ('shift', 'dot'), ':': ('shift', 'semicolon')}
        for character in value:
            if character in punctuation:
                keys = punctuation[character]
            else:
                keys = ('shift', character.lower()) if character.isupper() else (character,)
            self.key(*keys)
            if interval:
                time.sleep(interval)

    def move(self, x, y):
        width, height = self.size
        move = [{'type': 'abs', 'data': {'axis': axis, 'value': int(position * 32767 / dimension)}}
                for axis, position, dimension in (('x', x, width), ('y', y, height))]
        self.command('input-send-event', events=move)
        time.sleep(0.15)

    def click(self, x, y, *, count=1):
        press = {'type': 'btn', 'data': {'down': True, 'button': 'left'}}
        release = {'type': 'btn', 'data': {'down': False, 'button': 'left'}}
        self.move(x, y)
        for _ in range(count):
            self.command('input-send-event', events=[press])
            time.sleep(0.08)
            self.command('input-send-event', events=[release])
            time.sleep(0.08)

    def screen_text(self, *, raw=False, region=None, magnification=2, psm=None):
        self.command('screendump', filename=str(self.image))
        with Image.open(self.image) as screen:
            self.size = screen.size
            offset_x = offset_y = 0
            if region:
                left, top, right, bottom = region
                offset_x, offset_y = int(left * screen.width), int(top * screen.height)
                screen = screen.crop((offset_x, offset_y, int(right * screen.width), int(bottom * screen.height)))
            scale = 1 if raw else magnification
            bitmap = screen if raw else ImageOps.autocontrast(screen.convert('L').resize((screen.width * scale, screen.height * scale)))
            bitmap.save(self.image.with_suffix('.png'))
        mode = psm if psm is not None else (6 if region else 11)
        table = run('tesseract', str(self.image.with_suffix('.png')), 'stdout', '--psm', str(mode), 'tsv').decode()
        lines = {}
        # Tesseract writes literal quotes and tab-separated fields without CSV quoting.
        for row in csv.DictReader(io.StringIO(table), delimiter='\t', quoting=csv.QUOTE_NONE):
            if not row['text'].strip() or row['level'] != '5':
                continue
            row['left'] = int(row['left']) + offset_x * scale
            row['top'] = int(row['top']) + offset_y * scale
            key = row['block_num'], row['par_num'], row['line_num']
            lines.setdefault(key, []).append(row)
        return list(lines.values())

    def wait_text(self, patterns, timeout=100, *, stage, raw=False, region=None, alternate=None,
                  keep_awake=False, magnification=2, psm=None):
        deadline = time.monotonic() + timeout
        patterns = [re.compile(pattern, re.I) for pattern in patterns]
        matches = []
        next_wake = time.monotonic()
        while time.monotonic() < deadline:
            if keep_awake and time.monotonic() >= next_wake:
                self.key('shift')
                next_wake = time.monotonic() + 20
            for crop in (region,) if alternate is None else (region, alternate):
                lines = self.screen_text(raw=raw, region=crop, magnification=magnification, psm=psm)
                matches = [' '.join(row['text'] for row in line) for line in lines]
                for pattern in patterns:
                    for line, text in reversed(list(zip(lines, matches))):
                        if pattern.search(text):
                            with Image.open(self.image) as screen:
                                screen.save(EVIDENCE / f'{stage}.png')
                            print(f'{stage}: {text}', flush=True)
                            return line
            if stage == '07-installation-completed' and any(re.search(r'installation failed|error occurred', text, re.I) for text in matches):
                break
            time.sleep(1)
        with Image.open(self.image) as screen:
            screen.save(EVIDENCE / f'{stage}-timeout.png')
        raise RuntimeError(f'{stage}: screen did not show an expected control. Text: {matches}')

    def click_text(self, pattern, stage, timeout=100, *, region=None, psm=None):
        line = self.wait_text([pattern], timeout, stage=stage, region=region, psm=psm)
        left = min(int(row['left']) for row in line)
        right = max(int(row['left']) + int(row['width']) for row in line)
        top = min(int(row['top']) for row in line)
        bottom = max(int(row['top']) + int(row['height']) for row in line)
        self.click((left + right) / 4, (top + bottom) / 4)

    def wait_report(self, report, expected, *, stage, timeout=90):
        deadline = time.monotonic() + timeout
        output = ''
        while time.monotonic() < deadline:
            if report.exists():
                output = report.read_text(errors='replace')
                if expected in output.splitlines() or 'MAINTENANCE FAILED' in output:
                    break
            time.sleep(1)
        self.command('screendump', filename=str(self.image))
        with Image.open(self.image) as screen:
            screen.save(EVIDENCE / f'{stage}.png')
        print(f'{stage}:\n{output}', flush=True)
        if expected not in output.splitlines():
            raise RuntimeError(f'{stage}: no successful verification from the guest')


def extract_boot(iso, directory):
    entries = run('xorriso', '-indev', str(iso), '-find', '/live', '-type', 'f', '-exec', 'echo').decode().splitlines()
    extracted = []
    for prefix in ('vmlinuz', 'initrd'):
        names = [shlex.split(line)[0] for line in entries if Path(shlex.split(line)[0]).name.startswith(prefix)]
        if not names:
            raise RuntimeError(f'{prefix} is missing from the ISO')
        output = directory / prefix
        run('xorriso', '-indev', str(iso), '-osirrox', 'on', '-extract', names[0], str(output))
        extracted.append(output)
    return extracted


def uefi_options(directory, name='OVMF_VARS.fd'):
    ovmf = Path('/usr/share/OVMF')
    variables = directory / name
    shutil.copyfile(ovmf / 'OVMF_VARS_4M.fd', variables)
    return ('-machine', 'q35',
            '-drive', f"if=pflash,format=raw,readonly=on,file={ovmf / 'OVMF_CODE_4M.fd'}",
            '-drive', f'if=pflash,format=raw,file={variables}')


def install(iso, directory, disk, firmware=()):
    if firmware:
        boot = ('-cdrom', str(iso), '-boot', 'order=d,menu=off', *firmware)
    else:
        kernel, initrd = extract_boot(iso, directory)
        serial = EVIDENCE / 'live-diagnostics.log'
        boot = ('-cdrom', str(iso), '-kernel', str(kernel), '-initrd', str(initrd),
                '-append', 'boot=live components oneos-ci locales=en_US.UTF-8 keyboard-layouts=us',
                '-device', 'virtio-serial-pci', '-chardev', f'file,id=diag,path={serial}',
                '-device', 'virtserialport,chardev=diag,name=org.ione.diagnostics')
    with Qemu(directory, disk, *boot) as vm:
        if firmware:
            first = vm.wait_text([r'Live Boot Menu|Live system', r'Explore the desktop|Install One OS'],
                                 timeout=180, stage='installed-uefi-live-entry')
            if re.search(r'Live Boot Menu|Live system', ' '.join(word['text'] for word in first), re.I):
                vm.key('ret')
            # Restrict the second OCR pass to the two actions if the wallpaper obscures them.
            action = vm.wait_text([r'Install One OS', r'Explore (?:the )?desktop'], timeout=180,
                                  stage='installed-uefi-welcome', alternate=(.22, .45, .51, .57))
            left = min(int(row['left']) for row in action)
            right = max(int(row['left']) + int(row['width']) for row in action)
            top = min(int(row['top']) for row in action)
            bottom = max(int(row['top']) + int(row['height']) for row in action)
            offset = 36 if re.search(r'Explore', ' '.join(row['text'] for row in action), re.I) else 0
            vm.click((left + right) / 4, (top + bottom) / 4 - offset)
        vm.wait_text([r'Welcome to the .* installer', r'One OS Installer'], timeout=420, stage='01-installer')
        for _ in range(3):
            vm.key('alt', 'n')
            time.sleep(2)
        vm.click_text(r'Erase disk', '02-erase-disposable-disk')
        vm.key('alt', 'n')
        name = vm.wait_text([r'What is your name'], stage='03-create-user')
        vm.click(int(name[0]['left']) / 2 + 65, max(int(row['top']) + int(row['height']) for row in name) / 2 + 18)
        vm.text(ACCOUNT)
        for _ in range(3):
            vm.key('tab')
        vm.text(PASSWORD)
        vm.key('tab')
        vm.text(PASSWORD)
        vm.key('alt', 'n')
        vm.wait_text([r'Erase disk /dev/vda'], stage='04-install-summary')
        vm.key('alt', 'i')
        confirmation = vm.wait_text([r'^Install Now$', r'Toggle log', r'Filling up filesystems',
                                     r'The rest of the installation is automated', r'All done'],
                                    stage='05-confirmation')
        if ' '.join(row['text'] for row in confirmation).lower() == 'install now':
            vm.key('alt', 'i')
        vm.wait_text([r'All done', r'Installation complete', r'Restart now'], timeout=1800, stage='07-installation-completed')
        vm.command('quit')


def sign_in(vm, prefix=""):
    vm.wait_text([r'Sign in to your local account'], timeout=420, stage=f'{prefix}08-login-from-disk')
    vm.wait_text([r'One OS.*Silver Glass'], timeout=30, stage=f'{prefix}09-one-os-default-session')
    # The greeter can show a placeholder or the remembered user. Use the field
    # location rather than requiring OCR to recognize the account spelling.
    vm.click_text(r'\w+', f'{prefix}09-username', region=(.575, .493, .91, .571))
    vm.key('ctrl', 'a')
    vm.text(ACCOUNT)
    vm.key('tab')
    vm.text(PASSWORD)
    vm.key('ret')
    # Welcome only appears on a new account. Controls belongs to One Shell's panel.
    vm.wait_text([r'Welcome to One OS', r'\bControls\b'], timeout=180, stage=f'{prefix}10-installed-desktop')


def open_maintenance_terminal(vm, stage):
    vm.key('meta_l', 'ret')
    vm.wait_text([r'bash.*Konsole|\bKonsole\b'], timeout=35, stage=f'{stage}-terminal')
    vm.text('sudo -p ENTER-PASSWORD-NOW -v')
    vm.key('ret')
    vm.wait_text([r'\bsudo\b.*\bKonsole\b', r'^enter\W*password\W*now\W*$'],
                 timeout=25, stage=f'{stage}-authentication')
    vm.text(PASSWORD)
    vm.key('ret')


def report_port(report):
    return ('-device', 'virtio-serial-pci', '-chardev', f'file,id=report,path={report}',
            '-device', f'virtserialport,chardev=report,name={MAINTENANCE_PORT}')


def backup_options(backup, read_only=False):
    access = ',readonly=on' if read_only else ''
    return ('-drive', f'file={backup},format=qcow2,if=none,id=backup{access}',
            '-device', 'virtio-blk-pci,drive=backup,serial=ONEOS_QA_BACKUP')


def run_guest_fixture(vm, script):
    # Queue one shell command so input cannot be lost while the mount finishes.
    vm.text('sudo mkdir -p /mnt/oneos-qa && sudo mount -o ro /dev/sr0 /mnt/oneos-qa '
            f'&& sudo bash /mnt/oneos-qa/{script}')
    vm.key('ret')


def verify_browser(vm, stage):
    vm.key('meta_l', 'ret')
    vm.wait_text([r'\bbash\b.*\bKonsole\b'], timeout=40, stage=stage + '-terminal')
    vm.text('mkdir -p /tmp/oneos-browser-qa && echo egap noitacifirev resworB enO | rev > /tmp/oneos-browser-qa/index.html '
            '&& python3 -m http.server 18743 --bind 127.0.0.1 --directory /tmp/oneos-browser-qa '
            '& sleep 1 && gio launch /usr/share/applications/com.ione.onebrowser.desktop http://127.0.0.1:18743')
    vm.key('ret')
    vm.wait_text([r'One Browser verification page'], timeout=90, stage=stage)
    print(f'PASS: One Browser opened from its desktop launcher and rendered a local page ({stage}).', flush=True)


def boot_installed(directory, disk, update=None, firmware=(), browser=False):
    extra = ()
    if update:
        backup = directory / 'backup-disk.qcow2'
        report = EVIDENCE / 'installed-maintenance.log'
        run('qemu-img', 'create', '-f', 'qcow2', str(backup), '1G')
        extra = ('-cdrom', str(update), *backup_options(backup), *report_port(report))
    with Qemu(directory, disk, '-boot', 'order=c', *firmware, *extra, network=update is not None) as vm:
        sign_in(vm)
        vm.key('meta_l', 'l')
        vm.wait_text([r'Session locked'], timeout=40, stage='11-session-locked', raw=True)
        vm.key('spc')
        vm.wait_text([r'Password'], timeout=15, stage='12-lock-authentication')
        vm.text(PASSWORD)
        vm.key('ret')
        vm.wait_text([r'Welcome to One OS', r'One OS.*Search.*Controls'], timeout=35, stage='13-desktop-unlocked')
        if browser:
            verify_browser(vm, 'installed-one-browser')
        if update:
            open_maintenance_terminal(vm, '14-maintenance')
            vm.text('xset s off && xset -dpms')
            vm.key('ret')
            time.sleep(1)
            run_guest_fixture(vm, 'installed-maintenance.sh')
            vm.wait_report(report, 'one os update verified', timeout=1140, stage='16-update-and-recovery-verified')
            print('PASS: Rejected a modified update, installed the signed update and restored a verified backup.', flush=True)
            vm.text('sudo reboot')
            vm.key('ret')
            vm.process.wait(timeout=80)
        else:
            vm.command('quit')
    if update:
        report = EVIDENCE / 'installed-after-restart.log'
        with Qemu(directory, disk, '-boot', 'order=c', *firmware, *report_port(report)) as vm:
            sign_in(vm, 'post-update-')
            open_maintenance_terminal(vm, '17-restarted')
            vm.text(f'cat Documents/keep-me.txt | sudo tee /dev/virtio-ports/{MAINTENANCE_PORT}')
            vm.key('ret')
            vm.wait_report(report, 'One OS personal file fixture', stage='18-user-data-after-restart')
            vm.command('quit')
        return backup
    return None


def verify_uefi_fallback(directory, disk):
    firmware = uefi_options(directory, 'OVMF_VARS_fresh.fd')
    with Qemu(directory, disk, '-boot', 'order=c', *firmware) as vm:
        sign_in(vm, 'uefi-fallback-')
        vm.command('quit')
    print('PASS: The installed disk booted without ISO or any saved UEFI boot entry.', flush=True)


def restore_after_reinstall(iso, directory, backup, media):
    disk = directory / 'reinstalled.qcow2'
    run('qemu-img', 'create', '-f', 'qcow2', str(disk), '40G')
    firmware = uefi_options(directory)
    install(iso, directory, disk, firmware)
    report = EVIDENCE / 'after-reinstall.log'
    extra = ('-cdrom', str(media), *backup_options(backup, read_only=True), *report_port(report))
    with Qemu(directory, disk, '-boot', 'order=c', *firmware, *extra) as vm:
        sign_in(vm, 'reinstalled-')
        open_maintenance_terminal(vm, '19-reinstalled-terminal')
        run_guest_fixture(vm, 'installed-recovery.sh')
        vm.wait_report(report, 'one os recovery after reinstall verified', stage='20-restored-two-accounts')
        vm.command('quit')
    print('PASS: Reinstalled Beta 8 and verified both independent backups from the read-only disk.', flush=True)
def firmware_boot(iso, directory, disk):
    optical_media = ('-cdrom', str(iso), '-boot', 'order=d,menu=off')
    for name in ('BIOS', 'UEFI'):
        firmware = uefi_options(directory) if name == 'UEFI' else ()
        with Qemu(directory, disk, *optical_media, *firmware) as vm:
            stage = f'live-firmware-{name.lower()}'
            first = vm.wait_text([LIVE_DESKTOP, r'Boot menu|GNU GRUB|Press ENTER to boot|Live system'],
                                 timeout=120, stage=stage + '-menu-or-desktop')
            if not re.search(LIVE_DESKTOP, ' '.join(word['text'] for word in first), re.I):
                vm.key('ret')
                vm.wait_text([LIVE_DESKTOP], timeout=180, stage=stage, alternate=(.22, .30, .51, .57))
            vm.command('quit')
        print(f'PASS: {name} booted the Live desktop through the ISO bootloader.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--firmware', action='store_true')
    parser.add_argument('--uefi-install', action='store_true')
    parser.add_argument('--uefi-fallback', action='store_true')
    parser.add_argument('--update-media', type=Path)
    parser.add_argument('--reinstall-iso', type=Path)
    parser.add_argument('--one-browser', action='store_true')
    args = parser.parse_args()
    if args.uefi_fallback and (args.firmware or not args.uefi_install):
        parser.error('--uefi-fallback requires an installed UEFI system')
    if args.reinstall_iso and not (args.update_media and args.uefi_install):
        parser.error('--reinstall-iso requires --update-media and --uefi-install')
    EVIDENCE.mkdir(exist_ok=True)
    image = args.image.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='oneos-installed-') as name:
        directory = Path(name)
        disk = directory / 'disposable.qcow2'
        run('qemu-img', 'create', '-f', 'qcow2', str(disk), '40G')
        if args.firmware:
            firmware_boot(image, directory, disk)
        else:
            firmware = uefi_options(directory) if args.uefi_install else ()
            update = args.update_media.resolve(strict=True) if args.update_media else None
            install(image, directory, disk, firmware)
            backup = boot_installed(directory, disk, update, firmware, browser=args.one_browser)
            print('PASS: Installed, booted without ISO and verified One Shell sign-in and screen lock.', flush=True)
            if args.uefi_fallback:
                verify_uefi_fallback(directory, disk)
            if args.reinstall_iso:
                EVIDENCE = EVIDENCE / 'after-reinstall'
                EVIDENCE.mkdir()
                restore_after_reinstall(args.reinstall_iso.resolve(strict=True), directory, backup, update)

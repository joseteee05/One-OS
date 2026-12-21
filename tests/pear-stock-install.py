#!/usr/bin/env python3
"""Install One OS from USB and verify the installed UEFI disk without the medium."""

import argparse
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from PIL import Image


DESKTOP_SHORTCUT = r'(?:Install|Instalar)\W+(?:One\W+OS|pear\W*OS)'
LIVE_ENTRY = r'(?:One OS|pear\s*OS) Live'
FIRST_SETUP = r'(?:Select|Choose) Your (?:Country|Language)|Written and Spoken|Choose a language'
SETUP_BUTTON = (.23, .54, .77, .98)
WELCOME_BUTTON = (.445, .604, .555, .69)
SETUP_CONTINUE = r'^\W*Continue\W*$'
INSTALL_SHORTCUT_AREA = (.88, .105, 1, .205)


def boot_to_desktop(vm, *, stock=False, firmware=None):
    # Full-screen OCR splits the installer's label where the wallpaper turns
    # bright. The install shortcut is the only control in this desktop area.
    desktop_labels = [DESKTOP_SHORTCUT] if stock else [DESKTOP_SHORTCUT, r'^(?:Install|Instalar)\b']
    shortcut_area = None if stock else INSTALL_SHORTCUT_AREA
    boot_labels = [LIVE_ENTRY + r' \((?:RAM|Normal)\)']
    bios_menu = LIVE_ENTRY + r' \(No Plymouth'
    rejected = r'Access Denied|Security Violation'
    if firmware == 'bios':
        boot_labels.append(bios_menu)
    if firmware == 'secureboot':
        boot_labels.insert(0, rejected)
    first = vm.wait_text([*boot_labels, *desktop_labels],
                         timeout=210, stage='boot-menu-or-desktop', raw=True, alternate=shortcut_area, psm=11)
    title = ' '.join(word['text'] for word in first)
    if firmware == 'secureboot' and re.search(rejected, title, re.I):
        raise RuntimeError('UEFI Secure Boot rejected the upstream loader')
    if re.search(LIVE_ENTRY + r' \(RAM\)', title, re.I):
        vm.key('right')
        vm.wait_text([LIVE_ENTRY + r' \(Normal\)'], timeout=20, stage='boot-normal', raw=True)
        vm.key('ret')
    elif re.search(LIVE_ENTRY + r' \(Normal\)', title, re.I) or (firmware == 'bios' and re.search(bios_menu, title, re.I)):
        vm.key('ret')
    return vm.wait_text(desktop_labels, timeout=270, stage='escritorio-live', raw=True,
                        region=shortcut_area, alternate=None if stock else (0, 0, 1, 1), psm=11)


def open_installer(vm, shortcut, stock):
    installer = [r'Welcome to the .*installer', r'One OS Installer', r'bienvenid[oa].*instalad']
    left = min(int(word['left']) for word in shortcut)
    right = max(int(word['left']) + int(word['width']) for word in shortcut)
    top = min(int(word['top']) for word in shortcut)
    bottom = max(int(word['top']) + int(word['height']) for word in shortcut)
    if stock:
        vm.click((left + right) / 2, (top + bottom) / 2)
        vm.wait_text([r'^Romanian$'], timeout=60, stage='stock-installer-language')
        width, height = vm.size
        vm.click(width * .778, height * .728)
        vm.click_text(r'Install\s+pear\s*OS', 'stock-recovery-install', timeout=60)
        vm.click_text(r'^Continue$', 'stock-recovery-continue', timeout=35)
        vm.wait_text([r'To setup the installation'], timeout=35, stage='stock-installer-welcome')
        vm.click(width * .50, height * .681)
        vm.wait_text([r'Terms and Conditions'], timeout=40, stage='stock-installer-terms')
        vm.click(width * .767, height * .721)
        vm.wait_text(installer, timeout=100, stage='stock-calamares-open')
        return

    # Exercise the native installer shortcut from the desktop.
    width, height = vm.size
    time.sleep(3)
    # Exercise both the label and the image of the same desktop shortcut.
    points = [((left + right) / 2, (top + bottom) / 2), (width * .955, height * .089)]
    for index, (x, y) in enumerate(points):
        vm.click(x, y, count=2)
        try:
            vm.wait_text(installer, timeout=45, stage='calamares-doble-clic')
            break
        except RuntimeError:
            if index == len(points) - 1:
                raise
    # Focus the installer body and check the global label separately from its title bar.
    vm.click(width * .50, height * .32)
    vm.wait_text([r'One OS Installer'], timeout=35, stage='nombre-instalador-en-barra',
                 region=(.025, 0, .34, .058), psm=11)


def boot_to_installer(vm):
    controls = [r'Choose the language for setup', r'Selecciona el idioma de la instalaci[oó]n',
                r'Welcome to the One OS(?: [0-9.]+)?', r'bienvenid[oa].*instalad']
    boot_rejected = r'Access Denied|Security Violation'
    installer_failed = r'No se pudo abrir el instalador|The installer could not start'
    result = vm.wait_text([boot_rejected, installer_failed, *controls], timeout=270, stage='instalador-automatico')
    message = ' '.join(word['text'] for word in result)
    if re.search(boot_rejected, message, re.I):
        raise RuntimeError('UEFI rejected the USB loader')
    if re.search(installer_failed, message, re.I):
        raise RuntimeError(f'Calamares did not open: {message}')


def installer_primary_position(vm, stage, *, bounds=(.69, .74, .90, .97)):
    # The enabled action is blue in both installer revisions. The test only
    # clicks an enabled control, and does not rely on OCR of white-on-blue text.
    button_colors = {(36, 77, 167), (49, 94, 188), (40, 84, 162), (49, 94, 178)}
    deadline = time.monotonic() + 55
    vm.move(15, 35)
    while time.monotonic() < deadline:
        vm.command('screendump', filename=str(vm.image))
        with Image.open(vm.image) as screen:
            width, height = screen.size
            pixels = screen.convert('RGB')
            left, top, right, bottom = bounds
            columns = range(round(width * left), round(width * right), 3)
            # Some Calamares pages expand the window and move the footer down.
            for row in range(round(height * bottom), round(height * top), -4):
                matches = [x for x in columns if pixels.getpixel((x, row)) in button_colors]
                if len(matches) >= 8:
                    return (matches[0] + matches[-1]) / 2, row
        time.sleep(1)
    with Image.open(vm.image) as screen:
        screen.save(vm.image.with_name(f'{stage}-primary-timeout.png'))
    raise RuntimeError(f'{stage}: the installer action did not become available')


def click_installer_primary(vm, stage):
    vm.click(*installer_primary_position(vm, stage))
    vm.move(15, 35)


def next_installer_page(vm, marker, stage):
    click_installer_primary(vm, stage)
    vm.wait_text([marker], timeout=35, stage=stage)


def enter_installer_account(vm, account, password):
    question = vm.wait_text([r'What is your name'], timeout=40, stage='crear-cuenta-en-instalador')
    left = min(int(word['left']) for word in question) / 2
    bottom = max(int(word['top']) + int(word['height']) for word in question) / 2
    vm.click(left + 45, bottom + 21)
    for index, value in enumerate((account, account, 'oneos-qa', password, password)):
        if index:
            vm.key('tab')
        vm.key('ctrl', 'a')
        vm.text(value)


def install(vm, account, password, *, stock=False):
    if stock:
        # The unmodified vendor installer uses a different window layout.
        for _ in range(3):
            vm.key('alt', 'n')
            time.sleep(2)
    else:
        next_installer_page(vm, r'\b(?:Region|Zone)\b', 'installer-location')
        next_installer_page(vm, r'Keyboard model', 'installer-keyboard')
        next_installer_page(vm, r'Erase disk|Manual partitioning', 'installer-partitions')
    vm.click_text(r'Erase disk', 'installer-disposable-disk', timeout=60)
    if stock:
        vm.key('alt', 'n')
        vm.wait_text([r'Erase disk.*vda', r'Installation Summary'], timeout=70, stage='installer-summary')
    else:
        next_installer_page(vm, r'What is your name|What name do you want to use|Create your account', 'installer-account')
        enter_installer_account(vm, account, password)
        next_installer_page(vm, r'This is an overview of what will happen', 'installer-summary')
        vm.wait_text([r'Erase disk.*vda'], timeout=20, stage='installer-summary-disk')
    if stock:
        vm.key('alt', 'i')
    else:
        click_installer_primary(vm, 'installer-start-install')
    confirmation_warning = r'You will not be able to undo these changes'
    confirmation = vm.wait_text([confirmation_warning, r'^Install Now$', r'Toggle log', r'Filling up filesystems',
                                 r'The rest of the installation is automated', r'All done'],
                                timeout=120, stage='installer-confirm')
    confirmation_text = ' '.join(row['text'] for row in confirmation)
    if re.search(confirmation_warning, confirmation_text, re.I) or confirmation_text.lower() == 'install now':
        if stock:
            vm.key('alt', 'i')
        else:
            vm.click(*installer_primary_position(vm, 'installer-confirm-erase', bounds=(.45, .54, .69, .67)))
            vm.move(15, 35)
    if not stock:
        vm.wait_text([r'Toggle log|Show log|Filling up filesystems|The rest of the installation is automated'],
                     timeout=60, stage='installer-progress')
    failure = (r'Package Manager error|Installation Failed|Error del gestor de paquetes|'
               r'Error de instalaci[oó]n|La instalaci[oó]n ha fallado|Could not create new random file')
    result = vm.wait_text([failure, r'All done', r'Installation is complete', r'Installation complete', r'Restart now'],
                          timeout=1180, stage='07-installation-result', keep_awake=True)
    message = ' '.join(word['text'] for word in result)
    if re.search(failure, message, re.I):
        raise RuntimeError(f'Calamares reported: {message}')
    vm.command('quit')


def verify_first_disk_boot(vm, evidence, complete_setup=False, *, filename='arranque-desde-disco.png'):
    first = vm.wait_text([FIRST_SETUP, r'Welcome to One OS', SETUP_CONTINUE], timeout=250,
                         stage='installed-first-setup', alternate=SETUP_BUTTON)
    title = ' '.join(word['text'] for word in first)
    if not re.search(FIRST_SETUP, title, re.I):
        region, mode = (WELCOME_BUTTON, 7) if re.search(r'Welcome to One OS', title, re.I) else (SETUP_BUTTON, None)
        vm.click_text(SETUP_CONTINUE, 'installed-start-setup', timeout=35, region=region, psm=mode)
        vm.wait_text([FIRST_SETUP], timeout=70, stage='installed-country-or-language')
    vm.command('screendump', filename=str(vm.image))
    with Image.open(vm.image) as screen:
        screen.save(evidence / filename)
    if not complete_setup:
        vm.command('quit')


def finish_first_setup(vm, account, password):
    registered = False
    buttons = [r'^\W*(?:Not Now|Set Up Later(?: in Settings)?|Skip)\W*$', r'^\W*Agree\W*$',
               r'^\W*(?:Continue|Get Started|Use Defaults)\W*$']
    for step in range(28):
        if vm.process.poll() is not None:
            if registered and vm.process.returncode == 0:
                return
            raise RuntimeError('The installed system restarted before the local account was ready')
        current = ' '.join(word['text'] for line in vm.screen_text() for word in line)
        if step == 0 and re.search(r'Country or Region', current, re.I) and 'United States' in current:
            vm.click_text(r'^United States$', 'setup-country-selection', timeout=20)
        if not registered and re.search(r'Create a Computer Account|Full Name.*Account Name', current, re.I):
            # The field heights vary with font metrics. Focus the first input
            # and follow the setup form's keyboard order for the remaining fields.
            width, height = vm.size
            vm.click(width * .40, height * .415)
            for index, value in enumerate((account, account, password, password)):
                if index:
                    vm.key('tab')
                vm.key('ctrl', 'a')
                vm.text(value, interval=.18)
                time.sleep(.5)
            registered = True
        finished = registered and re.search(r'Welcome to (?:One\s*OS|pear\s*OS)', current, re.I)
        vm.move(15, 35)
        if finished and re.search(r'Welcome to One\s*OS', current, re.I):
            vm.click_text(SETUP_CONTINUE, 'finish-local-setup', timeout=35, region=WELCOME_BUTTON, psm=7)
            vm.process.wait(timeout=240)
            if vm.process.returncode != 0:
                raise RuntimeError('The installed system did not finish its setup reboot')
            return
        try:
            choice = vm.wait_text(buttons, timeout=70, stage=f'setup-{step + 1:02d}',
                                  region=(.72, .75, .90, .94), alternate=(.18, .46, .84, .99))
        except (OSError, RuntimeError):
            if registered and vm.process.poll() == 0:
                # The subsequent disk login still has to verify the new account.
                return
            raise
        center_x = (min(int(word['left']) for word in choice) +
                    max(int(word['left']) + int(word['width']) for word in choice)) / 4
        center_y = (min(int(word['top']) for word in choice) +
                    max(int(word['top']) + int(word['height']) for word in choice)) / 4
        vm.click(center_x, center_y)
        if finished:
            vm.process.wait(timeout=240)
            if vm.process.returncode != 0:
                raise RuntimeError('The installed system did not finish its setup reboot')
            return
        time.sleep(2)
    raise RuntimeError('The setup wizard did not reach the welcome after creating a local account')


def sign_in_to_installed_system(vm, account, password):
    heading = vm.wait_text([r'Sign in to ONE OS', r'^\W*Password\W*$'], timeout=250,
                           stage='installed-login', keep_awake=True, region=(.30, .28, .70, .72), psm=11)
    label = ' '.join(word['text'] for word in heading)
    bottom = max(int(word['top']) + int(word['height']) for word in heading) / 2
    top = min(int(word['top']) for word in heading) / 2
    # The login card moves vertically when the desktop session selector is visible.
    field_y = (top + bottom) / 2 - 50 if re.fullmatch(r'\W*Password\W*', label, re.I) else bottom + 30
    vm.click(vm.size[0] * .45, field_y)
    vm.key('ctrl', 'a')
    vm.text(account)
    vm.key('ret')
    vm.text(password)
    vm.key('ret')
    vm.wait_text([r'\b(?:[01]?\d|2[0-3])[:.\s]?[0-5]\d\b'], timeout=240, stage='installed-desktop',
                 region=(.86, .0, .999, .06), magnification=4, psm=7, keep_awake=True)


def open_from_launcher(vm, executable):
    vm.key('alt', 'f2')
    time.sleep(2)
    vm.text('/usr/bin/' + executable, interval=.06)
    time.sleep(1.2)
    vm.key('ret')


def verify_bix(vm):
    open_from_launcher(vm, 'oneos-bix')
    # BIX focuses its entry on launch. Confirm the visible title before
    # typing, since GTK renders the placeholder at a lower contrast.
    vm.wait_text([r'Asistente local'], timeout=70, stage='bix-barra-wayland',
                 region=(.35,.372,.58,.435), alternate=(.34,.40,.62,.466),
                 magnification=3, psm=7)
    vm.text('dime la hora', interval=.1)
    vm.key('ret')
    vm.wait_text([r'Son las'], timeout=25, stage='bix-respuesta-local',
                 region=(.32, .50, .69, .66), alternate=(.33,.51,.66,.587),
                 magnification=3, psm=11)
    vm.key('esc')


def verify_settings_sections(vm):
    pages = (
        ('appearance', r'Liquid Glass', 'apariencia-liquid-glass'),
        ('desktop', r'Desktop and Dock|Escritorio y Dock', 'escritorio-dock'),
        ('displays', r'Displays|Pantallas', 'pantallas'),
        ('energy', r'Power and Battery|Energ.a y bater.a', 'bateria'),
        ('touchpad', r'Test clicks and scrolling|Prueba de clics', 'panel-tactil'),
        ('notifications', r'Notifications|Notificaciones', 'notificaciones'),
        ('printers', r'Printers|Impresoras', 'impresoras'),
        ('privacy', r'Recent file history|Historial de archivos', 'privacidad'),
    )
    for section, heading, stage in pages:
        open_from_launcher(vm, f'oneos-settings {section}')
        vm.wait_text([heading], timeout=35, stage=stage, region=(.20, .07, .96, .91), psm=11)
        vm.key('alt', 'f4')


def verify_apps(vm, mode, switch_theme=False):
    settings = [r'System storage|System information|Almacenamiento del sistema']
    if switch_theme:
        open_from_launcher(vm, 'plasma-apply-colorscheme OneSilver')
        time.sleep(4)
    open_from_launcher(vm, 'oneos-settings')
    vm.wait_text(settings, timeout=100, stage='ajustes-' + mode)
    if mode == 'instalado':
        vm.click_text(r'Device tools|Herramientas del equipo', 'abrir-herramientas',
                      timeout=30, region=(.055, .185, .36, .58), psm=11)
        vm.wait_text([r'Hardware diagnostics|Diagnóstico de hardware'], timeout=25, stage='herramientas-del-equipo')
        vm.click_text(r'Hardware diagnostics|Diagnóstico de hardware', 'abrir-diagnostico', timeout=30)
        vm.wait_text([r'Detected storage devices|Unidades detectadas'], timeout=35, stage='diagnostico-del-equipo')
        vm.key('esc')
    vm.click_text(r'Wi\W*Fi (?:and Networks|y redes)', f'abrir-ajustes-wifi-{mode}', timeout=30)
    vm.wait_text([r'No Wi.Fi adapter detected|Other Networks|Available Networks'], timeout=30,
                 stage=f'ajustes-wifi-{mode}')
    vm.key('alt', 'f4')
    if switch_theme:
        open_from_launcher(vm, 'plasma-apply-colorscheme OneMidnight')
        time.sleep(4)
        open_from_launcher(vm, 'oneos-settings')
        vm.wait_text(settings, timeout=65, stage='ajustes-oscuro-' + mode)
        vm.key('alt', 'f4')
    open_from_launcher(vm, 'konsole')
    vm.wait_text([r'Konsole'], timeout=60, stage='terminal-red-' + mode)
    vm.text('nmcli -t -f RUNNING general status | grep -Fxq running && echo -n ONE-OS- && echo NETWORKS')
    vm.key('ret')
    vm.wait_text([r'ONE\W+OS\W+NETWORKS'], timeout=35, stage='networkmanager-' + mode)
    if mode == 'instalado':
        vm.text('lpstat -r >/dev/null && systemctl is-active --quiet cups && echo -n ONE-OS- && echo PRINTING-READY')
        vm.key('ret')
        vm.wait_text([r'ONE\W+OS\W+PRINTING\W+READY'], timeout=35, stage='impresion-instalado')
    associations = ' && '.join(
        f'xdg-mime query default {kind} | grep -Fxq com.ione.onebrowser.desktop'
        for kind in ('x-scheme-handler/http', 'x-scheme-handler/https', 'text/html')
    )
    vm.text(associations + ' && echo -n DEFAULT-BROWSER- && echo READY')
    vm.key('ret')
    vm.wait_text([r'DEFAULT\W+BROWSER\W+READY'], timeout=30, stage='navegador-predeterminado-' + mode)
    vm.text('mkdir -p /tmp/oneos-browser-qa && echo -n ONE-OS- > /tmp/oneos-browser-qa/index.html '
            '&& echo Browser-Verified >> /tmp/oneos-browser-qa/index.html '
            '&& python3 -m http.server 18743 --bind 127.0.0.1 --directory /tmp/oneos-browser-qa '
            '& sleep 1 && xdg-open http://127.0.0.1:18743')
    vm.key('ret')
    page = r'ONE\W+OS\W+Browser\W+Verified'
    ready = vm.wait_text([page, r'GET\s+/\s+HTTP\S+\s+200'],
                         timeout=90, stage='navegador-respuesta-' + mode)
    if not re.search(page, ' '.join(word['text'] for word in ready), re.I):
        vm.key('alt', 'tab')
    vm.wait_text([page], timeout=65, stage='navegador-' + mode)
    vm.key('alt', 'f4')
    vm.key('alt', 'f4')
    if mode == 'instalado':
        open_from_launcher(vm, 'nautilus')
        vm.wait_text([r'\bDocuments\b|\bDownloads\b'], timeout=70, stage='archivos-instalado')
        vm.key('alt', 'f4')
        open_from_launcher(vm, 'plasma-discover')
        vm.wait_text([r'\bDiscover\b|\bFeatured\b|Search for apps'], timeout=90, stage='tienda-instalado')
        vm.key('alt', 'f4')
        open_from_launcher(vm, 'kclock')
        vm.wait_text([r'\bAlarms\b|\bTimers\b'], timeout=60, stage='reloj-instalado')
        vm.key('alt', 'f4')


def authenticate_in_terminal(vm, password, stage):
    open_from_launcher(vm, 'konsole')
    vm.wait_text([r'Konsole'], timeout=60, stage='terminal-' + stage)
    vm.text('sudo -p ONEOS-AUTHENTICATION -v')
    vm.key('ret')
    vm.wait_text([r'^ONEOS\W+AUTHENTICATION'], timeout=55, stage='autenticacion-' + stage)
    vm.text(password)
    vm.key('ret')
    time.sleep(2)


def install_and_start_setup(tools, directory, disk, iso, firmware, *, stock=False, complete_setup=False,
                            offline_usb=False):
    if offline_usb:
        media = ('-drive', f'if=none,id=oneos-usb,format=raw,readonly=on,file={iso}',
                 '-device', 'usb-storage,drive=oneos-usb,bootindex=1')
    else:
        media = ('-cdrom', str(iso), '-boot', 'order=d')
    with tools.Qemu(directory, disk, *media, *firmware, network=not offline_usb) as vm:
        if stock:
            open_installer(vm, boot_to_desktop(vm, stock=True), True)
        else:
            boot_to_installer(vm)
        install(vm, tools.ACCOUNT, tools.PASSWORD, stock=stock)
    with tools.Qemu(directory, disk, '-boot', 'order=c', *firmware) as vm:
        if stock:
            verify_first_disk_boot(vm, tools.EVIDENCE, complete_setup)
            if complete_setup:
                finish_first_setup(vm, tools.ACCOUNT, tools.PASSWORD)
        else:
            sign_in_to_installed_system(vm, tools.ACCOUNT, tools.PASSWORD)
            vm.command('quit')


def verify_maintenance(tools, directory, disk, iso, firmware, update, *, wireless=True, reinstall=True):
    backup = directory / 'backup.qcow2'
    report = tools.EVIDENCE / 'actualizacion-recuperacion.log'
    tools.run('qemu-img', 'create', '-f', 'qcow2', str(backup), '1G')
    media = ('-cdrom', str(update))
    with tools.Qemu(directory, disk, '-boot', 'order=c', *firmware, *media,
                    *tools.backup_options(backup), *tools.report_port(report), network=True) as vm:
        sign_in_to_installed_system(vm, tools.ACCOUNT, tools.PASSWORD)
        authenticate_in_terminal(vm, tools.PASSWORD, 'actualizacion')
        if wireless:
            tools.run_guest_fixture(vm, 'installed-wireless.sh')
            vm.wait_text([r'ONE OS WPA2 TRANSFER PASSED'], timeout=100, stage='wifi-wpa2')
            vm.text('sudo umount /mnt/oneos-qa')
            vm.key('ret')
        tools.run_guest_fixture(vm, 'installed-maintenance.sh')
        vm.wait_report(report, 'one os update verified', timeout=490, stage='actualizacion-firmada')
        try:
            vm.process.wait(timeout=150)
        except subprocess.TimeoutExpired:
            vm.command('screendump', filename=str(vm.image))
            with Image.open(vm.image) as screen:
                screen.save(tools.EVIDENCE / 'reinicio-de-actualizacion-fallido.png')
            raise
    persisted = tools.EVIDENCE / 'datos-despues-de-reiniciar.log'
    with tools.Qemu(directory, disk, '-boot', 'order=c', *firmware, *tools.report_port(persisted)) as vm:
        sign_in_to_installed_system(vm, tools.ACCOUNT, tools.PASSWORD)
        authenticate_in_terminal(vm, tools.PASSWORD, 'reinicio')
        vm.text('sudo /bin/bash /var/tmp/oneos-qa-persistence/verify.sh')
        vm.key('ret')
        vm.wait_report(persisted, 'one os data and accounts verified after reboot', stage='datos-personales-conservados')
        vm.command('quit')
    if not reinstall:
        return
    fresh_firmware = tools.uefi_options(directory, 'OVMF_VARS-reinstallation.fd')
    install_and_start_setup(tools, directory, disk, iso, fresh_firmware, complete_setup=True)
    restored = tools.EVIDENCE / 'restauracion-tras-reinstalar.log'
    with tools.Qemu(directory, disk, '-boot', 'order=c', *fresh_firmware, *media,
                    *tools.backup_options(backup, read_only=True), *tools.report_port(restored)) as vm:
        sign_in_to_installed_system(vm, tools.ACCOUNT, tools.PASSWORD)
        authenticate_in_terminal(vm, tools.PASSWORD, 'restauracion')
        tools.run_guest_fixture(vm, 'installed-recovery.sh')
        vm.wait_report(restored, 'one os recovery after reinstall verified', timeout=120, stage='restauracion-tras-reinstalar')
        vm.command('quit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso', type=Path)
    parser.add_argument('--stock', action='store_true', help='exercise the untouched upstream image')
    parser.add_argument('--verify-bix', action='store_true', help='verify BIX in the installed session')
    parser.add_argument('--offline-usb', action='store_true', help='install from a USB image with no network adapter')
    parser.add_argument('--complete-setup', action='store_true', help='open apps and check graphics and authentication after installing')
    parser.add_argument('--update', type=Path, help='verify the signed update and personal-data restoration with this test medium')
    parser.add_argument('--update-only', action='store_true', help='boot from disk and focus on update, recovery and preserved data')
    parser.add_argument('--firmware', choices=('uefi', 'bios', 'secureboot'), help='verify the automatic installer for this firmware')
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
        if args.firmware:
            firmware = tools.uefi_options(directory) if args.firmware == 'uefi' else ()
            if args.firmware == 'secureboot':
                ovmf = Path('/usr/share/OVMF')
                variables = directory / 'OVMF_VARS-secure.fd'
                shutil.copyfile(ovmf / 'OVMF_VARS_4M.ms.fd', variables)
                firmware = ('-machine', 'q35,smm=on', '-global', 'driver=cfi.pflash01,property=secure,value=on',
                    '-drive', f'if=pflash,format=raw,readonly=on,file={ovmf / "OVMF_CODE_4M.secboot.fd"}',
                    '-drive', f'if=pflash,format=raw,file={variables}')
            with tools.Qemu(directory, disk, '-cdrom', str(iso), '-boot', 'order=d', *firmware) as vm:
                boot_to_installer(vm)
                vm.command('quit')
            return
        firmware = tools.uefi_options(directory)
        install_and_start_setup(tools, directory, disk, iso, firmware, stock=args.stock,
                                complete_setup=args.complete_setup, offline_usb=args.offline_usb)
        if args.offline_usb and not args.complete_setup:
            fallback_firmware = tools.uefi_options(directory, 'OVMF_VARS-fallback.fd')
            with tools.Qemu(directory, disk, '-boot', 'order=c', *fallback_firmware) as vm:
                sign_in_to_installed_system(vm, tools.ACCOUNT, tools.PASSWORD)
                vm.command('quit')
            print('PASS: The internal disk started with fresh UEFI variables and no keyboard input.', flush=True)
        if args.update_only:
            if not args.update:
                parser.error('--update-only requires --update')
            verify_maintenance(tools, directory, disk, iso, firmware, args.update.resolve(strict=True),
                               wireless=False, reinstall=False)
        elif args.complete_setup:
            # The first disk boot used the firmware that ran Calamares. Fresh
            # variables also exercise the fallback for firmware that loses boot entries.
            fallback_firmware = tools.uefi_options(directory, 'OVMF_VARS-fallback.fd')
            with tools.Qemu(directory, disk, '-boot', 'order=c', *fallback_firmware, network=True) as vm:
                sign_in_to_installed_system(vm, tools.ACCOUNT, tools.PASSWORD)
                authenticate_in_terminal(vm, tools.PASSWORD, 'instalado')
                vm.text('sudo -n /usr/bin/true && echo -n ONEOS-SUDO- && echo VERIFIED')
                vm.key('ret')
                vm.wait_text([r'^ONEOS\W+SUDO\W+VERIFIED$'], timeout=45, stage='sudo-instalado')
                vm.text('grep -qw nomodeset /proc/cmdline && echo -n ONEOS-GRAPHICS- && echo COMPATIBLE')
                vm.key('ret')
                vm.wait_text([r'^ONEOS\W+GRAPHICS\W+COMPATIBLE$'], timeout=45, stage='graficos-compatibles')
                vm.text('kreadconfig6 --file kwinrc --group Windows --key Placement')
                vm.key('ret')
                vm.wait_text([r'^Centered$'], timeout=60, stage='posicion-centrada')
                vm.key('alt', 'f4')
                if args.verify_bix:
                    verify_bix(vm)
                verify_apps(vm, 'instalado')
                if args.verify_bix:
                    verify_settings_sections(vm)
                vm.key('meta_l', 'l')
                time.sleep(2)
                vm.key('shift')
                vm.wait_text([r'Password|Unlock|Virtual Keyboard'], timeout=55, stage='pantalla-bloqueada', keep_awake=True)
                vm.text(tools.PASSWORD)
                vm.key('ret')
                time.sleep(4)
                open_from_launcher(vm, 'oneos-settings')
                vm.wait_text([r'System storage|System information'], timeout=90, stage='sesion-desbloqueada')
                vm.command('quit')
            if args.update:
                verify_maintenance(tools, directory, disk, iso, firmware, args.update.resolve(strict=True))
    media = 'from a USB image without a network adapter' if args.offline_usb else 'from the ISO'
    print(f'PASS: Calamares installed {media}, and UEFI booted from the internal disk alone.', flush=True)


if __name__ == '__main__':
    main()

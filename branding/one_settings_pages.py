"""Settings panels backed by local system services and device data."""
import getpass
import json
from pathlib import Path
import platform
import re
import shutil
import tempfile

from PyQt6 import QtCore as C, QtWidgets as W

from one_radios import BluetoothPanel
from one_link import LinkedDevicesPanel
from one_print import PrinterQueue, install_printing
from one_touchpad import TouchpadPanel
from one_daily_ui import default_apps, diagnostics, preferences_combo, store_sources
from silver_glass import build_label, feature_banner, label, one_icon, run_command, settings_text as tr


SECTIONS = (
    ('Home', 'Inicio', 'go-home', 'overview device equipo system'),
    ('Users', 'Usuarios', 'system-users', 'account profile password cuenta perfil contraseña'),
    ('Network', 'Wi-Fi', 'network-wireless', 'wireless wifi connection red inalámbrica internet'),
    ('Bluetooth', 'Bluetooth', 'bluetooth', 'pairing devices auriculares dispositivos'),
    ('Linked devices', 'Dispositivos vinculados', 'devices', 'mobile phone iPhone Android AirPlay mirror enviar recibir archivos vinculación compartir altavoces notificaciones'),
    ('Internet', 'Red e Internet', 'network-wired', 'routing red vpn ethernet internet dns direcciones'),
    ('Display', 'Pantallas', 'video-display', 'display monitor resolución escala brillo brightness'),
    ('Personalization', 'Apariencia', 'preferences-desktop-theme', 'personalización personalization theme color tema'),
    ('Desktop', 'Escritorio y Dock', 'preferences-desktop', 'dock panel escritorio barra'),
    ('Wallpaper', 'Fondo de pantalla', 'preferences-desktop-wallpaper', 'background wallpaper imagen fondo'),
    ('Sound', 'Sonido', 'audio-volume-high', 'audio micrófono volumen volume sound input output'),
    ('Notifications', 'Notificaciones', 'notifications', 'banner avisos alerts'),
    ('Focus', 'Concentración', 'alarm-symbolic', 'quiet focus do not disturb no molestar'),
    ('Power', 'Energía y batería', 'battery', 'power profile battery energía batería rendimiento'),
    ('Storage', 'Almacenamiento', 'drive-harddisk', 'disco disk espacio disk space'),
    ('Applications', 'Aplicaciones', 'applications-other', 'default apps tienda store aplicaciones predeterminadas'),
    ('Startup', 'Inicio automático', 'system-reboot', 'startup autostart sesión inicio'),
    ('Gaming', 'Juegos', 'applications-games', 'gaming steam proton wine mandos juegos'),
    ('Privacy', 'Privacidad', 'preferences-desktop-privacy', 'permissions permisos flatpak overrides'),
    ('Security', 'Seguridad', 'security-high', 'secure boot firewall apparmor boot cortafuegos'),
    ('Keyboard', 'Teclado', 'input-keyboard', 'language idioma keyboard distribución keymap'),
    ('Pointer', 'Ratón y panel táctil', 'input-mouse', 'mouse touchpad cursor raton trackpad'),
    ('Accessibility', 'Accesibilidad', 'preferences-desktop-accessibility', 'motion transparency contrast accesibilidad'),
    ('Language', 'Idioma y región', 'preferences-desktop-locale', 'language locale idioma región'),
    ('Date and time', 'Fecha y hora', 'preferences-system-time', 'timezone ntp reloj time'),
    ('Printers', 'Impresoras y escáneres', 'printer', 'print cups ipp scan imprimir impresión escanear trabajos cola predeterminada papel'),
    ('Devices', 'Dispositivos', 'computer', 'hardware usb pci dispositivos'),
    ('Updates', 'Actualizaciones', 'system-software-update', 'upgrade actualización packages debian'),
    ('Recovery', 'Restablecimiento', 'system-reboot', 'recovery reset reinstall restablecer reinstalar recuperar'),
    ('Backup', 'Copias de seguridad', 'document-save', 'backup snapshot copia respaldo'),
    ('About', 'Información del sistema', 'help-about', 'acerca de about kernel cpu ram versión'),
)


def battery_status():
    batteries = []
    for supply in Path('/sys/class/power_supply').glob('*'):
        try:
            if (supply / 'type').read_text().strip() == 'Battery':
                capacity = (supply / 'capacity').read_text().strip()
                status = (supply / 'status').read_text().strip()
                translated = {
                    'Charging': tr('Charging', 'Cargando'),
                    'Discharging': tr('Discharging', 'Descargando'),
                    'Full': tr('Full', 'Carga completa'),
                    'Not charging': tr('Not charging', 'Sin cargar'),
                    'Unknown': tr('Unknown state', 'Estado desconocido'),
                }.get(status, status)
                health = ''
                for measure in ('energy', 'charge'):
                    try:
                        full = int((supply / f'{measure}_full').read_text())
                        design = int((supply / f'{measure}_full_design').read_text())
                    except (OSError, ValueError):
                        continue
                    if full > 0 and design > 0:
                        percent = round(100 * full / design)
                        health = tr(f' · Health {percent}%', f' · Salud {percent}%')
                        break
                batteries.append(f'{supply.name} · {capacity}% · {translated}{health}')
        except OSError:
            continue
    return '\n'.join(batteries) or tr('No battery detected', 'No se detectó batería')


def system_output(layout, title, command, empty=None, timeout=5000):
    body = W.QPlainTextEdit(readOnly=True)
    body.setAccessibleName(title)
    body.setMinimumHeight(145)
    body.setPlainText(tr('Reading…', 'Consultando…'))
    layout.addWidget(body, 1)

    def received(output, success):
        body.setPlainText(output or (empty if success and empty else tr('Data unavailable.', 'Datos no disponibles.')))
    run_command(body, command, received, timeout)
    return body


def pending_button(layout, name, command, unavailable=None):
    button = W.QPushButton(name)
    status = label(role='sub')
    status.setWordWrap(True)
    button.setEnabled(bool(shutil.which(command[0])))
    if not button.isEnabled() and unavailable:
        status.setText(unavailable)

    def start():
        button.setEnabled(False)
        status.setText(tr('Running…', 'En curso…'))

        def finish(output, success):
            button.setEnabled(True)
            status.setText(output or (tr('Completed', 'Completado') if success else
                                     tr('The system could not complete the operation.', 'El sistema no pudo completar la operación.')))
        run_command(button, command, finish, 20000)
    button.clicked.connect(start)
    layout.addWidget(button)
    layout.addWidget(status)


def brightness_panel(layout):
    status = label(role='sub')
    slider = W.QSlider(C.Qt.Orientation.Horizontal)
    slider.setRange(1, 100)
    slider.setAccessibleName(tr('Internal display brightness', 'Brillo de la pantalla interna'))
    apply = W.QPushButton(tr('Apply brightness', 'Aplicar brillo'))
    slider.setEnabled(False)
    apply.setEnabled(False)
    row = W.QHBoxLayout()
    row.addWidget(slider, 1)
    row.addWidget(status)
    row.addWidget(apply)
    layout.addLayout(row)

    def observed(output, success):
        fields = output.splitlines()[0].split(',') if success and output else []
        if len(fields) > 3 and re.fullmatch(r'\d{1,3}%', fields[3]):
            slider.setValue(max(1, int(fields[3][:-1])))
            status.setText(fields[3])
            slider.setEnabled(True)
            apply.setEnabled(True)
        else:
            status.setText(tr('No internal backlight', 'Sin retroiluminación interna'))

    def adjust():
        command = ('brightnessctl', '--class=backlight', 'set', f'{slider.value()}%')
        apply.setEnabled(False)

        def done(output, success):
            apply.setEnabled(True)
            if not success:
                status.setText(output or tr('Brightness could not be changed', 'No se pudo cambiar el brillo'))
        run_command(slider, command, done)
    slider.valueChanged.connect(lambda value: status.setText(f'{value}%'))
    apply.clicked.connect(adjust)
    status.setText(tr('Reading…', 'Consultando…'))
    run_command(slider, ('brightnessctl', '--class=backlight', '--machine-readable', 'info'), observed)


def audio_devices(layout, role):
    input_device = role == 'source'
    title = tr('Input device', 'Dispositivo de entrada') if input_device else tr('Output device', 'Dispositivo de salida')
    row = W.QHBoxLayout()
    row.addWidget(label(title))
    combo = W.QComboBox()
    combo.setAccessibleName(title)
    combo.setEnabled(False)
    combo.setSizeAdjustPolicy(W.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(22)
    row.addWidget(combo, 1)
    apply = W.QPushButton(tr('Set default', 'Establecer como predeterminado'))
    apply.setEnabled(False)
    row.addWidget(apply)
    layout.addLayout(row)
    status = label(tr('Reading…', 'Consultando…'), 'sub')
    layout.addWidget(status)

    def devices(output, success):
        if success:
            try:
                for item in json.loads(output):
                    name = item['name']
                    if not input_device or not name.endswith('.monitor'):
                        combo.addItem(item.get('description', name), name)
            except (ValueError, KeyError, TypeError):
                combo.clear()
        if combo.count():
            def selected(output, success):
                index = combo.findData(output) if success else -1
                if index >= 0:
                    combo.setCurrentIndex(index)
                combo.setEnabled(True)
                apply.setEnabled(True)
                status.setText(output if success else '')
            run_command(combo, ('pactl', f'get-default-{role}'), selected)
        else:
            status.setText(tr('No device available', 'Sin dispositivos disponibles'))

    def change():
        apply.setEnabled(False)

        def done(output, success):
            apply.setEnabled(True)
            status.setText(tr('Default changed', 'Se cambió el dispositivo predeterminado') if success else
                           output or tr('Could not set the default', 'No se pudo cambiar el predeterminado'))
        run_command(combo, ('pactl', f'set-default-{role}', combo.currentData()), done)
    apply.clicked.connect(change)
    run_command(combo, ('pactl', '-f', 'json', 'list', role + 's'), devices)


def power_profiles(layout):
    modes = {'power-saver': tr('Power saver', 'Ahorro'), 'balanced': tr('Balanced', 'Equilibrado'),
             'performance': tr('Performance', 'Rendimiento')}
    combo = W.QComboBox()
    status = label(tr('Reading power profiles…', 'Consultando perfiles de energía…'), 'sub')
    combo.setAccessibleName(tr('Power profile', 'Perfil de energía'))
    combo.setEnabled(False)
    layout.addWidget(combo)
    layout.addWidget(status)

    def observe(value, success):
        index = combo.findData(value) if success else -1
        if index >= 0:
            with C.QSignalBlocker(combo):
                combo.setCurrentIndex(index)
            combo.setEnabled(True)
            status.setText('')
        else:
            status.setText(tr('Power profiles unavailable', 'Perfiles de energía no disponibles'))

    def profiles(output, success):
        if success:
            for key in re.findall(r'^\s*\*?\s*([\w-]+):\s*$', output, re.M):
                if key in modes:
                    combo.addItem(modes[key], key)
        run_command(combo, ('powerprofilesctl', 'get'), observe)

    def changed(index):
        combo.setEnabled(False)
        run_command(combo, ('powerprofilesctl', 'set', combo.itemData(index)),
                    lambda _output, _ok: run_command(combo, ('powerprofilesctl', 'get'), observe))
    run_command(combo, ('powerprofilesctl', 'list'), profiles)
    combo.currentIndexChanged.connect(changed)


class Backup(W.QWidget):
    def __init__(self):
        super().__init__()
        self.process = None
        self.destination = None
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        self.status = label(tr('Choose a folder and a separate destination. Each archive is a new file.',
                               'Elige una carpeta y otro destino. Cada copia se guarda como archivo nuevo.'), 'sub')
        self.status.setWordWrap(True)
        body.addWidget(self.status)
        self.start_button = W.QPushButton(tr('Create archive…', 'Crear copia…'))
        self.start_button.clicked.connect(self.begin)
        body.addWidget(self.start_button)
        self.progress = W.QProgressBar(minimum=0, maximum=0)
        self.progress.hide()
        body.addWidget(self.progress)

    def begin(self):
        source = W.QFileDialog.getExistingDirectory(self, tr('Folder to back up', 'Carpeta para copiar'), str(Path.home()))
        if not source:
            return
        target = W.QFileDialog.getExistingDirectory(self, tr('Destination directory', 'Carpeta de destino'), str(Path.home()))
        if not target:
            return
        source, target = Path(source).resolve(), Path(target).resolve()
        if not source.name or target.is_relative_to(source):
            self.status.setText(tr('Choose a destination outside the folder being backed up.',
                                   'Elige un destino fuera de la carpeta que vas a copiar.'))
            return
        try:
            folder = Path(tempfile.mkdtemp(prefix='OneOS-backup-', dir=target))
        except OSError as error:
            self.status.setText(str(error))
            return
        self.destination = folder / 'backup.tar.gz'
        self.start_button.setEnabled(False)
        self.progress.show()
        self.status.setText(tr('Creating archive…', 'Creando copia…'))

        def finish(output, success):
            self.process = None
            self.start_button.setEnabled(True)
            self.progress.hide()
            if success:
                self.status.setText(str(self.destination))
            else:
                shutil.rmtree(folder, ignore_errors=True)
                self.status.setText(output[:1200] or tr('Archive could not be created', 'No se pudo crear la copia'))
        self.process = run_command(self, ('tar', '-czf', str(self.destination), '-C', str(source.parent), '--', source.name),
                                   finish, timeout=0)


class SystemPages:
    """Build secondary panels on demand, so the first Settings frame has no service wait."""
    def __init__(self, settings, open_mode, command_button):
        self.window = settings
        self.open = open_mode
        self.command_button = command_button

    def build(self, section, page):
        handlers = {
            'Home': self.home, 'Users': self.users, 'Bluetooth': self.bluetooth, 'Internet': self.internet,
            'Linked devices': self.linked_devices,
            'Power': self.power, 'Applications': self.apps, 'Privacy': self.privacy, 'Security': self.security,
            'Gaming': self.gaming,
            'Pointer': self.pointer, 'Language': self.language, 'Date and time': self.date_time,
            'Printers': self.printers, 'Devices': self.devices, 'Backup': self.backup,
        }
        handlers[section](page)

    def card(self, layout, name):
        return self.window.card(layout, name)

    def text(self, layout, value, role='sub'):
        widget = label(value, role)
        widget.setWordWrap(True)
        layout.addWidget(widget)

    def button(self, layout, title, *command):
        return self.command_button(self.window, layout, title, command)

    def home(self, layout):
        layout.addWidget(feature_banner(build_label(), 'welcome',
                                        f'{platform.node()}  ·  {getpass.getuser()}  ·  {platform.machine()}'))
        summary = W.QHBoxLayout()
        summary.setSpacing(10)
        layout.addLayout(summary)
        disk = shutil.disk_usage(Path.home())
        storage = self.card(summary, tr('Home storage', 'Almacenamiento personal'))
        self.text(storage, C.QLocale().formattedDataSize(disk.free), 'metric')
        capacity = C.QLocale().formattedDataSize(disk.total)
        self.text(storage, tr(f'Available out of {capacity}', f'Disponibles de {capacity}'))
        usage = W.QProgressBar()
        usage.setAccessibleName(tr('Used storage', 'Almacenamiento utilizado'))
        usage.setTextVisible(False)
        usage.setFixedHeight(7)
        usage.setValue(round(100 * disk.used / max(1, disk.total)))
        storage.addWidget(usage)
        power = self.card(summary, tr('Power supply', 'Alimentación'))
        icon = label()
        icon.setPixmap(one_icon('power').pixmap(32, 32))
        power.addWidget(icon)
        self.text(power, battery_status())
        summary.setStretch(0, 1)
        summary.setStretch(1, 1)
        links = self.card(layout, tr('Quick access', 'Accesos rápidos'))
        shortcuts = W.QGridLayout()
        shortcuts.setSpacing(8)
        for index, (section, icon) in enumerate((('Network', 'network'), ('Pointer', 'pointer'),
                                                 ('Display', 'desktop'), ('Personalization', 'appearance'),
                                                 ('Bluetooth', 'bluetooth'), ('Updates', 'updates'))):
            action = W.QPushButton(one_icon(icon), self.window.section_title(section))
            action.setObjectName('shortcutTile')
            action.setIconSize(C.QSize(32, 32))
            action.clicked.connect(lambda _checked=False, key=section: self.window.select_section(key))
            shortcuts.addWidget(action, index // 2, index % 2)
        links.addLayout(shortcuts)

    def users(self, layout):
        panel = self.card(layout, tr('Current user', 'Usuario actual'))
        self.text(panel, getpass.getuser(), 'metric')
        self.text(panel, str(Path.home()))
        self.button(panel, tr('Change password…', 'Cambiar contraseña…'), 'konsole', '--hold', '-e', 'passwd')
        self.button(panel, tr('Manage local users…', 'Gestionar usuarios locales…'), 'systemsettings', 'kcm_users')
        sessions = self.card(layout, tr('Local sessions', 'Sesiones locales'))
        system_output(sessions, 'logind', ('loginctl', 'list-sessions', '--no-pager'))

    def bluetooth(self, layout):
        panel = self.card(layout, tr('Bluetooth adapter', 'Adaptador Bluetooth'))
        panel.addWidget(BluetoothPanel())
        self.button(layout, tr('Pair and manage devices…', 'Emparejar y gestionar dispositivos…'), 'blueman-manager')

    def internet(self, layout):
        panel = self.card(layout, tr('Network addresses', 'Direcciones de red'))
        system_output(panel, 'IP', ('ip', '--brief', 'address'))
        panel = self.card(layout, tr('Active connections', 'Conexiones activas'))
        system_output(panel, 'NetworkManager', ('nmcli', '-f', 'NAME,TYPE,DEVICE', 'connection', 'show', '--active'))
        self.button(layout, tr('Manage network profiles…', 'Gestionar perfiles de red…'), 'nm-connection-editor')

    def power(self, layout):
        self.text(self.card(layout, tr('Battery', 'Batería')), battery_status(), 'widgetTitle')
        power_profiles(self.card(layout, tr('Power profile', 'Perfil de energía')))
        idle = self.card(layout, tr('Screen and inactivity', 'Pantalla e inactividad'))
        for title, key, default in ((tr('Lock after', 'Bloquear al cabo de'), 'power/lock_minutes', 10),
                                    (tr('Turn display off after', 'Apagar pantalla al cabo de'), 'power/screen_minutes', 15)):
            self.text(idle, title)
            preferences_combo(idle, title, key, [(0, tr('Never', 'Nunca')), *( (i, f'{i} min') for i in (2, 5, 10, 15, 30) )], default)
        brightness_panel(self.card(layout, tr('Internal display brightness', 'Brillo de la pantalla interna')))

    def apps(self, layout):
        panel = self.card(layout, tr('Software management', 'Gestión de software'))
        self.window.button(panel, tr('Open One Store', 'Abrir One Store'), lambda: self.open('store'))
        default_apps(self.card(layout, tr('Default applications', 'Aplicaciones predeterminadas')))
        store_sources(self.card(layout, tr('Software sources', 'Fuentes de software')))

    def gaming(self, layout):
        games = self.card(layout, tr('Game clients', 'Clientes de juegos'))
        for title, command in (('Steam', 'steam'), ('Heroic', 'heroic'), ('Lutris', 'lutris')):
            self.button(games, title, command)
        self.window.button(games, tr('Browse applications', 'Explorar aplicaciones'), lambda: self.open('store'))
        power_profiles(self.card(layout, tr('Power profile', 'Perfil de energía')))
        if shutil.which('vulkaninfo'):
            system_output(self.card(layout, 'Vulkan'), 'Vulkan', ('vulkaninfo', '--summary'))
        self.button(layout, tr('Controller settings…', 'Ajustes de mandos…'), 'systemsettings', 'kcm_gamecontroller')

    def privacy(self, layout):
        panel = self.card(layout, tr('Flatpak overrides for this user', 'Permisos modificados en Flatpak para este usuario'))
        system_output(panel, 'Flatpak', ('flatpak', 'override', '--user', '--show'),
                      tr('No global overrides for this user.', 'Sin cambios globales de permisos para este usuario.'))
        self.button(layout, tr('Manage application permissions…', 'Gestionar permisos de aplicaciones…'), 'systemsettings', 'kcm_flatpak')

    def security(self, layout):
        firmware = self.card(layout, tr('Firmware', 'Firmware'))
        self.text(firmware, 'UEFI' if Path('/sys/firmware/efi').is_dir() else tr('UEFI data unavailable', 'Datos UEFI no disponibles'))
        system_output(firmware, 'Secure Boot', ('mokutil', '--sb-state'))
        pending_button(firmware, tr('Check firmware updates', 'Consultar actualizaciones de firmware'), ('fwupdmgr', 'get-updates'))
        panel = self.card(layout, 'AppArmor')
        try:
            enabled = Path('/sys/module/apparmor/parameters/enabled').read_text().strip()
        except OSError:
            value = tr('Kernel state unavailable.', 'Estado del kernel no disponible.')
        else:
            value = tr('Enabled by the kernel.', 'Activado en el kernel.') if enabled == 'Y' else enabled
        self.text(panel, value)
        self.button(layout, tr('Lock screen', 'Bloquear pantalla'), 'one-lock')

    def pointer(self, layout):
        self.card(layout, tr('Touchpad', 'Panel táctil')).addWidget(TouchpadPanel())
        self.button(layout, tr('Mouse settings…', 'Configurar el ratón…'), 'systemsettings', 'kcm_mouse')
        system_output(self.card(layout, tr('X11 input devices', 'Dispositivos de entrada X11')), 'XInput', ('xinput', '--list'))

    def language(self, layout):
        system_output(self.card(layout, tr('Current locale', 'Configuración regional actual')), 'Locale', ('locale',))
        self.button(layout, tr('Language and formats…', 'Idiomas y formatos…'), 'systemsettings', 'kcm_regionandlang')

    def date_time(self, layout):
        system_output(self.card(layout, tr('System clock', 'Reloj del sistema')), 'logind', ('timedatectl', 'status'))
        self.button(layout, tr('Date and time settings…', 'Configurar fecha y hora…'), 'systemsettings', 'kcm_clock')

    def printers(self, layout):
        self.card(layout, tr('Printers and print queue', 'Impresoras y cola de impresión')).addWidget(PrinterQueue())
        if not shutil.which('system-config-printer'):
            self.window.button(layout, tr('Install printing support…', 'Instalar soporte de impresión…'), install_printing)
        self.button(layout, tr('Open document scanner…', 'Abrir escáner de documentos…'), 'skanlite')

    def linked_devices(self, layout):
        layout.addWidget(LinkedDevicesPanel(lambda: self.window.select_section('Sound')))

    def devices(self, layout):
        system_output(self.card(layout, tr('Storage devices', 'Dispositivos de almacenamiento')), 'lsblk',
                      ('lsblk', '-o', 'NAME,TYPE,SIZE,FSTYPE,TRAN'))
        system_output(self.card(layout, tr('USB devices', 'Dispositivos USB')), 'USB', ('lsusb',))
        system_output(self.card(layout, tr('PCI devices and drivers', 'Dispositivos PCI y controladores')), 'PCI',
                      ('lspci', '-nnk'))
        diagnostics(self.card(layout, tr('Diagnostic report', 'Informe de diagnóstico')))

    def backup(self, layout):
        self.window.backup_panel = Backup()
        self.card(layout, tr('Manual folder backup', 'Copia manual de carpetas')).addWidget(self.window.backup_panel)

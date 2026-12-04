"""Small panels backed by the desktop's installed services."""
import json
import re

from gi.repository import Gio, GLib
from PyQt6 import QtCore as C, QtWidgets as W
from one_maintenance_ui import action, message
from silver_glass import appearance, build_label, run_command, settings_text as tr

FLATHUB = 'https://dl.flathub.org/repo/flathub.flatpakrepo'


def preferences_combo(layout, title, key, options, default):
    settings = appearance()
    choices = W.QComboBox()
    choices.setAccessibleName(title)
    for value, name in options:
        choices.addItem(name, value)
    index = choices.findData(settings.value(key, default, type=type(default)))
    choices.setCurrentIndex(max(0, index))
    choices.currentIndexChanged.connect(lambda _: (settings.setValue(key, choices.currentData()), settings.sync()))
    layout.addWidget(choices)
    return choices


def default_apps(layout):
    form = W.QFormLayout()
    layout.addLayout(form)
    status = message(layout, '')
    for name, mime_types in (
        (tr('Browser', 'Navegador'), ('x-scheme-handler/https', 'x-scheme-handler/http', 'text/html', 'application/xhtml+xml')),
        (tr('Email', 'Correo'), ('x-scheme-handler/mailto',)),
        (tr('Images', 'Imágenes'), ('image/png', 'image/jpeg', 'image/webp')),
        ('PDF', ('application/pdf',)),
    ):
        choices = W.QComboBox()
        choices.setAccessibleName(name)
        primary = mime_types[0]
        apps = sorted(Gio.AppInfo.get_all_for_type(primary), key=lambda entry: entry.get_display_name().casefold())
        current = Gio.AppInfo.get_default_for_type(primary, False)
        choices.addItem(tr('Choose an application', 'Elige una aplicación'), None)
        for app in apps:
            choices.addItem(app.get_display_name(), app)
            if current and current.equal(app):
                choices.setCurrentIndex(choices.count() - 1)
        choices.setEnabled(bool(apps))

        def select(_, choices=choices, mime_types=mime_types):
            app = choices.currentData()
            if app is None:
                return
            try:
                for mime in mime_types:
                    app.set_as_default_for_type(mime)
                status.setText(tr('Default application updated.', 'Aplicación predeterminada actualizada.'))
            except GLib.Error as error:
                status.setText(error.message)

        choices.activated.connect(select)
        form.addRow(name, choices)


def store_sources(layout):
    status = message(layout, '')
    button = action(layout, tr('Enable Flathub for my account', 'Activar Flathub para mi cuenta'), lambda: enable())
    action(layout, tr('Check software sources', 'Comprobar fuentes de software'), lambda: check())
    action(layout, tr('Diagnose Discover', 'Diagnosticar Discover'), lambda: diagnose())
    diagnostics_status = message(layout, '')

    def diagnose():
        diagnostics_status.setText(tr('Diagnosing…', 'Ejecutando diagnóstico…'))

        def network(state, ok):
            if ok and state in ('none', 'portal', 'limited'):
                diagnostics_status.setText(tr('The network is offline, limited or behind a sign-in page.',
                                              'La red está desconectada, limitada o requiere iniciar sesión.'))
                return

            def backend(_, ready):
                if not ready:
                    diagnostics_status.setText(tr('PackageKit did not respond.', 'PackageKit no respondió.'))
                    return

                def catalog(text, ok):
                    if not ok or not text:
                        diagnostics_status.setText(tr('PackageKit responded. Refresh the application catalog in Discover.',
                                                      'PackageKit respondió. Actualiza el catálogo de aplicaciones en Discover.'))
                    else:
                        diagnostics_status.setText(tr('PackageKit and the local catalog responded. Installing software can request an administrator password.',
                                                      'PackageKit y el catálogo local respondieron. Instalar software puede requerir la contraseña de un administrador.'))

                run_command(button, ('appstreamcli', 'status'), catalog, timeout=8000)

            run_command(button, ('gdbus', 'call', '--system', '--dest', 'org.freedesktop.PackageKit',
                                 '--object-path', '/org/freedesktop/PackageKit', '--method',
                                 'org.freedesktop.DBus.Properties.Get', 'org.freedesktop.PackageKit', 'BackendName'),
                        backend, timeout=8000)

        run_command(button, ('nmcli', 'networking', 'connectivity'), network, timeout=5000)

    def check():
        status.setText(tr('Checking…', 'Comprobando…'))

        def done(data, ok):
            if not ok:
                status.setText(tr('Flatpak could not list its sources.', 'Flatpak no pudo consultar sus fuentes.'))
            else:
                remotes = data.splitlines()
                status.setText(tr('Flatpak sources', 'Fuentes Flatpak') + '\n' +
                               ('\n'.join(remotes) or tr('There are no active sources.', 'No hay fuentes activas.')))
                button.setEnabled('flathub' not in remotes)

        run_command(button, ('flatpak', 'remotes', '--columns=name'), done, timeout=8000)

    def enable():
        button.setEnabled(False)
        status.setText(tr('Connecting to Flathub…', 'Conectando a Flathub…'))

        def done(output, ok):
            if ok:
                check()
            else:
                button.setEnabled(True)
                status.setText(output or tr('Flathub is unavailable. Check your connection.',
                                             'Flathub no está disponible. Comprueba tu conexión.'))

        run_command(button, ('flatpak', 'remote-add', '--user', '--if-not-exists', 'flathub', FLATHUB),
                    done, timeout=45000)

    check()


class WifiProfiles(W.QWidget):
    def __init__(self):
        super().__init__()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.choices = W.QComboBox()
        self.choices.setAccessibleName(tr('Saved Wi-Fi networks', 'Redes Wi-Fi guardadas'))
        layout.addWidget(self.choices)
        self.auto = W.QCheckBox(tr('Connect automatically', 'Conectar automáticamente'))
        layout.addWidget(self.auto)
        self.auto.clicked.connect(lambda flag: self.modify(
            ('connection', 'modify', 'uuid', self.choices.currentData(), 'connection.autoconnect', 'yes' if flag else 'no')))
        self.status = message(layout, '')
        self.forget_button = action(layout, tr('Forget selected network…', 'Olvidar la red seleccionada…'), self.forget)
        action(layout, tr('Refresh saved networks', 'Actualizar redes guardadas'), self.refresh)
        self.choices.currentIndexChanged.connect(self.selected)
        self.refresh()

    def refresh(self):
        def done(data, ok):
            with C.QSignalBlocker(self.choices):
                current = self.choices.currentData()
                self.choices.clear()
                for line in data.splitlines() if ok else ():
                    fields = line.split(':', 2)
                    if len(fields) == 3 and fields[1] in ('wifi', '802-11-wireless') and re.fullmatch(r'[a-f0-9-]{36}', fields[0]):
                        self.choices.addItem(fields[2], fields[0])
                if current:
                    self.choices.setCurrentIndex(max(0, self.choices.findData(current)))
            if not ok:
                self.status.setText(tr('Network profiles are unavailable.', 'Los perfiles de red no están disponibles.'))
            elif not self.choices.count():
                self.status.setText(tr('No saved Wi-Fi networks.', 'No hay redes Wi-Fi guardadas.'))
            self.selected()
        run_command(self, ('nmcli', '-t', '--escape', 'no', '-f', 'UUID,TYPE,NAME', 'connection', 'show'),
                    done, timeout=8000)

    def selected(self):
        uuid = self.choices.currentData()
        self.auto.setEnabled(False)
        self.forget_button.setEnabled(bool(uuid))
        if uuid:
            def done(value, ok):
                if self.choices.currentData() == uuid:
                    self.auto.setChecked(value == 'yes')
                    self.auto.setEnabled(ok)

            run_command(self, ('nmcli', '-g', 'connection.autoconnect', 'connection', 'show', 'uuid', uuid), done)

    def modify(self, command):
        self.auto.setEnabled(False)
        self.forget_button.setEnabled(False)

        def done(text, ok):
            self.status.setText(tr('Network profile updated.', 'Perfil de red actualizado.') if ok else text)
            self.refresh()

        run_command(self, ('nmcli', *command), done, timeout=10000)

    def forget(self):
        uuid = self.choices.currentData()
        if uuid and W.QMessageBox.question(self, tr('Forget Wi-Fi network', 'Olvidar red Wi-Fi'),
                                           tr('Remove the saved settings for this network?',
                                              '¿Eliminar los ajustes guardados de esta red?'),
                                           defaultButton=W.QMessageBox.StandardButton.No) == W.QMessageBox.StandardButton.Yes:
            self.modify(('connection', 'delete', 'uuid', uuid))


def application_volume(layout):
    inputs = W.QComboBox()
    inputs.setAccessibleName(tr('Application audio stream', 'Flujo de audio de la aplicación'))
    layout.addWidget(inputs)
    volume = W.QSlider(C.Qt.Orientation.Horizontal)
    volume.setRange(0, 150)
    volume.setAccessibleName(tr('Application volume', 'Volumen de la aplicación'))
    layout.addWidget(volume)
    status = message(layout, '')

    def select():
        entry = inputs.currentData()
        volume.setEnabled(entry is not None)
        if entry:
            volume.setValue(entry[1])

    def refresh():
        def done(text, ok):
            inputs.clear()
            for item in json.loads(text) if ok else ():
                properties = item.get('properties', {})
                values = [int(value['value_percent'].rstrip('%')) for value in item.get('volume', {}).values()
                          if re.fullmatch(r'\d+%', value.get('value_percent', ''))]
                name = properties.get('application.name') or properties.get('media.name') or tr('Audio stream', 'Flujo de audio')
                inputs.addItem(name, (item['index'], max(values, default=100)))
            select()
            status.setText('' if inputs.count() else tr('Start audio playback to show applications.',
                                                         'Inicia la reproducción de audio para mostrar las aplicaciones.'))
        run_command(inputs, ('pactl', '-f', 'json', 'list', 'sink-inputs'), done, timeout=5000)

    def change():
        selected = inputs.currentData()
        if selected:
            run_command(volume, ('pactl', 'set-sink-input-volume', str(selected[0]), f'{volume.value()}%'),
                        lambda _, ok: status.setText('' if ok else tr('This audio stream has closed.', 'Este flujo de audio se cerró.')))

    inputs.currentIndexChanged.connect(select)
    volume.sliderReleased.connect(change)
    action(layout, tr('Load active audio streams', 'Cargar flujos de audio activos'), refresh)
    refresh()


def diagnostics(layout):
    parent = layout.parentWidget()
    status = message(layout, '')

    def export():
        path, _ = W.QFileDialog.getSaveFileName(parent, tr('Save diagnostic report', 'Guardar diagnóstico'),
                                               'OneOS-diagnostics.txt', 'Text (*.txt)')
        if not path:
            return

        commands = (
            ('Kernel', ('uname', '-smr')),
            ('Processor', ('lscpu',)),
            ('Disks', ('lsblk', '-o', 'NAME,TYPE,SIZE,FSTYPE,TRAN')),
            ('PCI devices and drivers', ('lspci', '-nnk')),
            ('USB devices', ('lsusb',)),
            ('Network adapters', ('nmcli', '-t', '-f', 'TYPE,STATE', 'device')),
            ('Radio switches', ('rfkill', '-n', '-o', 'TYPE,SOFT,HARD')),
            ('Display sizes', ('xrandr', '--listactivemonitors')),
            ('Audio', ('pactl', 'get-sink-volume', '@DEFAULT_SINK@')),
        )
        lines = [build_label()]
        status.setText(tr('Collecting diagnostic data…', 'Recopilando diagnóstico…'))

        def next_command(index):
            if index == len(commands):
                output = C.QSaveFile(path)
                raw = '\n\n'.join(lines).encode()
                saved = (output.open(C.QIODevice.OpenModeFlag.WriteOnly) and
                         output.write(raw) == len(raw) and output.commit())
                status.setText(tr('Diagnostics saved.', 'Diagnóstico guardado.') if saved else
                               tr('Could not write the report.', 'No se pudo guardar el diagnóstico.'))
                return
            name, command = commands[index]

            def done(text, ok):
                lines.append(f'{name}\n{text if ok else "Unavailable"}')
                next_command(index + 1)

            run_command(parent, command, done, timeout=5000)

        next_command(0)

    action(layout, tr('Save diagnostics…', 'Guardar diagnóstico…'), export)

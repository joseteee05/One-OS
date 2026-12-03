"""Settings screens for updates, recovery and portable preferences."""
import json
from pathlib import Path
import sys

from PyQt6 import QtCore as C, QtWidgets as W
from one_system import installer_command, launch_installer
from one_updates import installed_version, is_live, read_history, reboot_pending
from silver_glass import appearance, build_label, label, run_command, settings_text as tr

MODULES = Path(__file__).resolve().parent
MAINTAIN = ('pkexec', '/usr/lib/oneos/maintain')


def action(layout, title, callback, *, primary=False):
    button = W.QPushButton(title)
    if primary:
        button.setObjectName('primary')
    button.clicked.connect(callback)
    layout.addWidget(button)
    return button


def message(layout, text):
    item = label(text, 'sub')
    item.setTextFormat(C.Qt.TextFormat.PlainText)
    item.setWordWrap(True)
    layout.addWidget(item)
    return item


class UpdatePanel(W.QWidget):
    def __init__(self):
        super().__init__()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.status = message(layout, tr(
            'One OS updates keep your account, applications and personal files.',
            'Las actualizaciones de One OS conservan tu cuenta, tus aplicaciones y tus archivos.'))
        self.package_version = message(layout, build_label())
        self.refresh_version()
        if reboot_pending():
            self.status.setText(tr('Restart pending to use the updated components.',
                                   'Reinicio pendiente para cargar los componentes actualizados.'))
        self.progress = W.QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.settings = appearance()
        self.channel = W.QComboBox()
        self.channel.addItem('Beta', 'beta')
        self.channel.addItem(tr('Stable', 'Estable'), 'stable')
        default = 'stable' if installed_version() == '1.0' else 'beta'
        self.channel.setCurrentIndex(max(0, self.channel.findData(self.settings.value('updates/channel', default))))
        channel_row = W.QFormLayout()
        channel_row.addRow(tr('Update channel', 'Canal de actualización'), self.channel)
        layout.addLayout(channel_row)
        self.check_button = action(layout, tr('Check for One OS updates', 'Comprobar actualizaciones de One OS'),
                                   self.check, primary=True)
        self.install_button = action(layout, tr('Download and install', 'Descargar e instalar'), self.download, primary=True)
        self.install_button.hide()
        self.local_button = action(layout, tr('Install a signed update file…', 'Instalar una actualización firmada…'), self.local)
        self.repair_button = action(layout, tr('Repair interrupted packages…', 'Reparar paquetes interrumpidos…'), self.repair)
        self.history_button = action(layout, tr('Update history', 'Historial de actualizaciones'), self.history)
        self.buttons = (self.channel, self.check_button, self.install_button, self.local_button, self.repair_button)
        self.candidate = None
        self.channel.currentIndexChanged.connect(self.change_channel)
        try:
            if is_live():
                self.disable_live()
        except OSError:
            self.disable_live()

    def disable_live(self):
        for button in self.buttons:
            button.setEnabled(False)
        self.status.setText(tr('Updates are available after installation.', 'Las actualizaciones están disponibles después de instalar.'))

    def refresh_version(self):
        version = installed_version()
        self.package_version.setText(f'{build_label()} · {version}' if version else build_label())

    def change_channel(self):
        self.settings.setValue('updates/channel', self.channel.currentData())
        self.settings.sync()
        self.candidate = None
        self.install_button.hide()
        self.status.setText(tr('Check for updates in the selected channel.',
                               'Comprueba si hay actualizaciones en el canal seleccionado.'))

    def busy(self, active, text):
        self.progress.setVisible(active)
        self.status.setText(text)
        for button in self.buttons:
            button.setEnabled(not active)

    def check(self):
        self.install_button.hide()
        self.busy(True, tr('Checking for updates…', 'Comprobando actualizaciones…'))

        def done(output, ok):
            self.candidate = json.loads(output) if ok else None
            if self.candidate:
                self.install_button.show()
                summary = tr(f'Available version {self.candidate[2]}.', f'Versión disponible {self.candidate[2]}.')
            elif ok:
                summary = tr('Your system is up to date.', 'Tu sistema está al día.')
            else:
                summary = tr('Could not reach the update channel. Check your connection and retry.',
                             'No se pudo consultar el canal. Comprueba tu conexión e inténtalo de nuevo.')
            self.busy(False, summary)

        run_command(self, (sys.executable, str(MODULES / 'one_updates.py'), 'check', '--channel', self.channel.currentData()),
                    done, timeout=30000)

    def download(self):
        if not self.candidate:
            return
        self.busy(True, tr('Downloading the package and signature…', 'Descargando el paquete y su firma…'))

        def done(output, ok):
            if ok:
                self.maintain('install', *json.loads(output))
            else:
                self.busy(False, tr('Download interrupted. Try again to resume.',
                                    'Descarga interrumpida. Inténtalo de nuevo para reanudarla.'))

        run_command(self, (sys.executable, str(MODULES / 'one_updates.py'), 'download', *self.candidate[:2]),
                    done, timeout=650000)

    def local(self):
        package, _ = W.QFileDialog.getOpenFileName(self, tr('Select an update', 'Seleccionar actualización'), '', 'One OS (*.deb)')
        if not package:
            return
        bundle = package + '.sigstore.json'
        if not Path(bundle).is_file():
            bundle, _ = W.QFileDialog.getOpenFileName(self, tr('Select the signature', 'Seleccionar la firma'), '',
                                                     'Sigstore (*.sigstore.json)')
        if bundle:
            self.maintain('install', package, bundle)

    def repair(self):
        answer = W.QMessageBox.question(self, tr('Repair packages', 'Reparar paquetes'),
                                      tr('Continue configuring packages that were left unfinished?',
                                         '¿Continuar la configuración de los paquetes que quedaron pendientes?'),
                                      defaultButton=W.QMessageBox.StandardButton.No)
        if answer == W.QMessageBox.StandardButton.Yes:
            self.maintain('repair')

    def maintain(self, operation, *paths):
        self.busy(True, tr('Administrator authentication and verification…',
                           'Autenticación de administrador y verificación…'))
        dialog = W.QDialog(self.window())
        dialog.setWindowTitle(tr('One OS Maintenance', 'Mantenimiento de One OS'))
        dialog.setWindowFlag(C.Qt.WindowType.WindowCloseButtonHint, False)
        body = W.QVBoxLayout(dialog)
        message(body, tr('Keep this window open while the package manager is working.',
                         'Mantén esta ventana abierta mientras trabaja el gestor de paquetes.'))
        progress = W.QProgressBar()
        progress.setRange(0, 0)
        body.addWidget(progress)
        dialog.setWindowModality(C.Qt.WindowModality.ApplicationModal)

        def done(output, ok):
            dialog.accept()
            dialog.deleteLater()
            self.refresh_version()
            if ok:
                self.install_button.hide()
                self.busy(False, tr('Finished. Restart One OS to use the updated components.',
                                    'Operación completada. Reinicia One OS para cargar los componentes actualizados.'))
            else:
                self.busy(False, tr('The operation could not be completed.', 'La operación no pudo completarse.'))
                error = W.QMessageBox(W.QMessageBox.Icon.Warning, self.windowTitle(), self.status.text(), parent=self)
                error.setTextFormat(C.Qt.TextFormat.PlainText)
                error.setDetailedText(output[-1800:])
                error.exec()

        dialog.show()
        run_command(self, (*MAINTAIN, operation, *paths), done, timeout=0)

    def history(self):
        entries = read_history()
        statuses = {'installed': tr('Installed', 'Instalada'), 'installing': tr('In progress', 'En curso'),
                    'interrupted': tr('Interrupted', 'Interrumpida'), 'repaired': tr('Repaired', 'Reparada')}
        text = '\n'.join(f"{row['time']}    {row['version']}    {statuses.get(row['status'], row['status'])}"
                         for row in reversed(entries))
        box = W.QMessageBox(W.QMessageBox.Icon.Information, tr('Update history', 'Historial de actualizaciones'),
                            text or tr('There are no recorded updates.', 'Aún no hay actualizaciones registradas.'), parent=self)
        box.setTextFormat(C.Qt.TextFormat.PlainText)
        box.exec()


class RecoveryPanel(W.QWidget):
    def __init__(self):
        super().__init__()
        self.busy = False
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label(tr('Keep personal files', 'Conservar archivos personales'), 'widgetTitle'))
        message(layout, tr(
            'To reinstall and keep your files, create a verified copy on a separate drive. Start from the One OS USB, reinstall, then restore the copy from this screen.',
            'Para reinstalar y conservar tus archivos, crea una copia verificada en otra unidad. Arranca desde el USB de One OS, reinstala y vuelve a esta pantalla para recuperar la copia.'))
        message(layout, tr('The copy includes your personal folders and settings. It skips caches, Trash, mounted volumes and links outside your home.',
                           'La copia incluye tus carpetas y ajustes personales. Omite cachés, papelera, volúmenes montados y enlaces fuera de tu carpeta personal.'))
        self.backup = action(layout, tr('Create a backup on another drive…', 'Crear copia en otra unidad…'),
                             lambda: self.choose('backup'), primary=True)
        self.selected = action(layout, tr('Back up a personal folder…', 'Copiar una carpeta personal…'),
                               self.choose_personal_folder)
        self.verify = action(layout, tr('Verify a backup…', 'Verificar una copia…'), lambda: self.choose('verify'))
        self.restore = action(layout, tr('Restore to a new folder…', 'Recuperar en una carpeta nueva…'),
                              lambda: self.choose('restore'))
        layout.addWidget(label(tr('Start over', 'Empezar desde cero'), 'widgetTitle'))
        message(layout, tr(
            'Boot from the One OS USB and choose Erase disk in the installer. The confirmation shows the exact disk.',
            'Arranca desde el USB de One OS y elige Borrar disco en el instalador. La confirmación muestra el disco exacto.'))
        storage = message(layout, '')
        run_command(storage, ('lsblk', '-n', '-o', 'NAME,SIZE,TYPE,FSTYPE'),
                    lambda text, ok: storage.setText(tr('Detected storage', 'Almacenamiento detectado') + '\n' + text if ok else ''),
                    timeout=5000)
        if installer_command():
            self.backup.setEnabled(False)
            self.selected.setEnabled(False)
            self.restore.setEnabled(False)
            message(layout, tr('Review the disk and partition summary in the installer before confirming any erase.',
                               'Revisa el resumen de disco y particiones del instalador antes de confirmar un borrado.'))
            action(layout, tr('Open the One OS installer…', 'Abrir el instalador de One OS…'),
                   lambda: launch_installer(self))
        self.progress = W.QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.status = message(layout, '')

    def choose_personal_folder(self):
        source = W.QFileDialog.getExistingDirectory(self, tr('Choose a personal folder', 'Elige una carpeta personal'),
                                                     str(Path.home()))
        if source:
            self.choose('backup', '--folder', source)

    def choose(self, operation, *arguments):
        folder = W.QFileDialog.getExistingDirectory(self, tr('Select a folder on your drive', 'Elige una carpeta en la unidad'))
        if not folder:
            return
        self.busy = True
        self.progress.show()
        self.status.setText(tr('Working…', 'Procesando…'))
        buttons = (self.backup, self.selected, self.verify, self.restore)
        enabled = [button.isEnabled() for button in buttons]
        for button in buttons:
            button.setEnabled(False)

        def done(output, ok):
            self.busy = False
            self.progress.hide()
            for button, active in zip(buttons, enabled):
                button.setEnabled(active)
            if ok and operation != 'restore':
                data = json.loads(output)
                if operation == 'backup':
                    self.status.setText(tr(f"Backup verified. {data['directory']}",
                                           f"Copia verificada. {data['directory']}"))
                else:
                    self.status.setText(tr(f"Verified backup containing {data['files']} files.",
                                           f"Copia verificada con {data['files']} archivos."))
            elif ok:
                self.status.setText(tr(f'Restored files are in {output}', f'Los archivos recuperados están en {output}'))
            else:
                self.status.setText(output or tr('Recovery operation failed.', 'La operación de recuperación falló.'))

        run_command(self, (sys.executable, str(MODULES / 'one_recovery.py'), operation, folder, *arguments), done, timeout=0)


PORTABLE = ('appearance/', 'desktop/', 'dock/', 'keyboard/', 'notifications/', 'power/', 'display/')


def portable_value(value):
    return type(value) in (str, bool, int) or (isinstance(value, list) and len(value) <= 64
                                              and all(isinstance(item, str) and len(item) <= 4096 for item in value))


def portable_preferences(layout):
    def export():
        path, _ = W.QFileDialog.getSaveFileName(layout.parentWidget(), tr('Export preferences', 'Exportar preferencias'),
                                               'OneOS-Preferences.json', 'JSON (*.json)')
        if path:
            preferences = appearance()
            data = {key: preferences.value(key) for key in preferences.allKeys()
                    if key.startswith(PORTABLE) and portable_value(preferences.value(key))}
            output = C.QSaveFile(path)
            if not output.open(C.QIODevice.OpenModeFlag.WriteOnly):
                status.setText(tr('Could not write the file.', 'No se pudo escribir el archivo.'))
                return
            raw = json.dumps(data, ensure_ascii=False, indent=2).encode()
            saved = output.write(raw) == len(raw) and output.commit()
            status.setText(tr('Preferences exported.', 'Preferencias exportadas.') if saved else
                           tr('Could not write the file.', 'No se pudo escribir el archivo.'))

    def restore():
        path, _ = W.QFileDialog.getOpenFileName(layout.parentWidget(), tr('Import preferences', 'Importar preferencias'),
                                               '', 'JSON (*.json)')
        if not path:
            return
        try:
            with open(path, 'rb') as source:
                raw = source.read(65537)
            if len(raw) > 65536:
                raise ValueError('size')
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError('format')
            preferences = appearance()
            for key, value in data.items():
                if key.startswith(PORTABLE) and portable_value(value):
                    preferences.setValue(key, value)
            preferences.sync()
            status.setText(tr('Preferences imported.', 'Preferencias importadas.'))
        except (OSError, ValueError):
            status.setText(tr('Invalid preference file.', 'Archivo de preferencias no válido.'))

    action(layout, tr('Export preferences…', 'Exportar preferencias…'), export)
    action(layout, tr('Import preferences…', 'Importar preferencias…'), restore)
    status = message(layout, '')

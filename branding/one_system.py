"""System integration shared by the shell and native settings."""

import os
from pathlib import Path
import re
import shutil

from PyQt6 import QtCore as C, QtWidgets as W

from silver_glass import appearance, label, read_command, run_command, settings_text


KEYBOARD_LAYOUTS = (
    ('es', 'Spanish (Spain)', 'Español (España)'),
    ('latam', 'Spanish (Latin America)', 'Español (Latinoamérica)'),
    ('us', 'English (US)', 'Inglés (EE. UU.)'),
    ('gb', 'English (UK)', 'Inglés (Reino Unido)'),
    ('fr', 'French', 'Francés'),
    ('de', 'German', 'Alemán'),
    ('it', 'Italian', 'Italiano'),
    ('pt', 'Portuguese (Portugal)', 'Portugués (Portugal)'),
    ('br', 'Portuguese (Brazil)', 'Portugués (Brasil)'),
)


def kernel_arguments():
    try:
        return Path('/proc/cmdline').read_text(encoding='utf-8', errors='replace').split()
    except OSError:
        return []


def store_command():
    application = shutil.which("plasma-discover")
    return (application,) if application else ()


def installer_command():
    if 'boot=live' not in kernel_arguments() or not shutil.which('calamares-install-debian'):
        return ()
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    if not runtime:
        return ()
    return ('flock', '-n', str(Path(runtime) / 'oneos-installer.lock'), 'calamares-install-debian')


def launch_installer(parent):
    command = installer_command()
    if command:
        def finish(_, success):
            if not success:
                message = settings_text('Check whether the installer is already open and retry from the Live session.',
                                        'Comprueba si el instalador ya está abierto y vuelve a intentarlo en modo Live.')
                W.QMessageBox.warning(parent, settings_text('Install One OS', 'Instalar One OS'), message)

        run_command(parent, command, finish, timeout=0)


def apply_saved_keyboard(owner):
    layout = appearance().value('keyboard/layout', '', type=str)
    if layout in {entry[0] for entry in KEYBOARD_LAYOUTS}:
        read_command(owner, ('setxkbmap', '-layout', layout, '-variant', ''), lambda _: None)


class KeyboardPanel(W.QWidget):
    def __init__(self):
        super().__init__()
        self.settings = appearance()
        self.layouts = W.QComboBox()
        self.layouts.addItem(settings_text('Choose a layout', 'Elige una distribución'))
        for code, english, spanish in KEYBOARD_LAYOUTS:
            self.layouts.addItem(settings_text(english, spanish), code)
        self.apply = W.QPushButton(settings_text('Apply layout', 'Aplicar distribución'))
        self.apply.setObjectName('primary')
        self.apply.setEnabled(False)
        self.layouts.currentIndexChanged.connect(lambda _: self.apply.setEnabled(bool(self.layouts.currentData())))
        self.apply.clicked.connect(self.change_layout)
        self.status = label(role='sub')
        self.sample = W.QLineEdit(placeholderText=settings_text('Type here to test the keyboard', 'Escribe aquí para probar el teclado'))
        form = W.QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow(settings_text('Layout', 'Distribución'), self.layouts)
        form.addRow(self.apply)
        form.addRow(self.sample)
        form.addRow(self.status)

    def showEvent(self, event):
        super().showEvent(event)
        if self.layouts.isEnabled():
            read_command(self, ('setxkbmap', '-query'), self.show_current)

    def show_current(self, text):
        layout = re.search(r'^layout:\s*(\w+)', text, re.MULTILINE)
        index = self.layouts.findData(layout[1]) if layout else -1
        if index > 0:
            self.layouts.setCurrentIndex(index)
        if layout:
            self.status.setText(settings_text(f'Current layout ({layout[1]})', f'Distribución actual ({layout[1]})'))
        else:
            self.status.setText(settings_text('Keyboard layout could not be detected.', 'No se pudo detectar la distribución del teclado.'))

    def change_layout(self):
        layout = self.layouts.currentData()
        if not layout:
            return
        self.layouts.setEnabled(False)
        self.apply.setEnabled(False)

        def finish(_, success):
            self.layouts.setEnabled(True)
            self.apply.setEnabled(True)
            if success:
                self.settings.setValue('keyboard/layout', layout)
                self.settings.sync()
                self.status.setText(settings_text('Layout saved for your next sessions.', 'Distribución guardada para tus próximas sesiones.'))
                self.sample.setFocus()
            else:
                self.status.setText(settings_text('Could not change the keyboard layout.', 'No se pudo cambiar la distribución del teclado.'))

        run_command(self, ('setxkbmap', '-layout', layout, '-variant', ''), finish)

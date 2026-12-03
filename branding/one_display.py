"""Display controls for One Shell's X11 session."""

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import re

from PyQt6 import QtCore as C, QtWidgets as W

from silver_glass import appearance, label, read_command, run_command, settings_text


@dataclass(frozen=True)
class Mode:
    resolution: str
    rate: str

    def description(self):
        size = self.resolution.replace('x', ' × ', 1) if self.resolution[0].isdigit() else self.resolution
        refresh = C.QLocale().toString(float(self.rate), 'f', 2)
        return f'{size} · {refresh} Hz'


@dataclass
class Output:
    name: str
    primary: bool
    modes: list[Mode] = field(default_factory=list)
    current: Mode | None = None
    edid: str = ''

    @property
    def key(self):
        return (hashlib.sha256(self.edid.encode()).hexdigest()[:16] if self.edid else self.name)


def connected_outputs(text):
    outputs = []
    output = None
    reading_edid = False
    for line in text.splitlines():
        if not line.startswith((' ', '\t')):
            reading_edid = False
            header = re.match(r'^(\S+) connected( primary)?(?:\s|$)', line)
            output = Output(header[1], bool(header[2])) if header else None
            if output:
                outputs.append(output)
            continue
        if output is None:
            continue
        if line.strip() == 'EDID:':
            reading_edid = True
            continue
        if reading_edid and re.fullmatch(r'[0-9a-fA-F]{32}', line.strip()):
            output.edid += line.strip()
            continue
        reading_edid = False
        mode = re.match(r'^\s+(\S+)\s+(\d.*)$', line)
        if mode:
            for value in mode[2].split():
                rate = re.fullmatch(r'(\d+(?:\.\d+)?)([+*]*)', value)
                if rate:
                    choice = Mode(mode[1], rate[1])
                    if choice not in output.modes:
                        output.modes.append(choice)
                    if '*' in rate[2]:
                        output.current = choice
    return sorted((output for output in outputs if output.current), key=lambda output: not output.primary)


class DisplayPanel(W.QWidget):
    preview_seconds = 15

    def __init__(self):
        super().__init__()
        self.busy = False
        self.loading = False
        runtime = C.QStandardPaths.writableLocation(C.QStandardPaths.StandardLocation.RuntimeLocation)
        self.lock = C.QLockFile(str(Path(runtime) / 'oneos-display-preview.lock'))
        self.lock.setStaleLockTime(0)
        self.status = label(role='sub')
        self.status.setWordWrap(True)
        self.outputs = W.QComboBox()
        self.outputs.setAccessibleName(settings_text('Selected display', 'Pantalla seleccionada'))
        self.remember = W.QCheckBox(settings_text('Remember confirmed modes', 'Recordar los modos confirmados'))
        self.remember.setChecked(appearance().value('display/remember', True, type=bool))
        self.remember.toggled.connect(self.persist)
        self.modes = W.QComboBox()
        self.outputs.currentIndexChanged.connect(self.update_modes)
        self.modes.currentIndexChanged.connect(self.update_buttons)
        self.apply = W.QPushButton(settings_text('Preview mode', 'Probar modo'))
        self.apply.setObjectName('primary')
        self.apply.clicked.connect(self.preview_mode)
        self.refresh_button = W.QPushButton(settings_text('Detect displays', 'Detectar pantallas'))
        self.refresh_button.clicked.connect(lambda: self.refresh())
        form = W.QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow(settings_text('Display', 'Pantalla'), self.outputs)
        form.addRow(settings_text('Resolution and refresh rate', 'Resolución y frecuencia'), self.modes)
        buttons = W.QHBoxLayout()
        buttons.addWidget(self.refresh_button)
        buttons.addStretch()
        buttons.addWidget(self.apply)
        form.addRow(self.remember)
        form.addRow(buttons)
        form.addRow(self.status)
        self.update_buttons()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self, message=''):
        if self.loading or self.busy:
            return
        self.loading = True
        self.update_buttons()
        self.status.setText(settings_text('Detecting active displays…', 'Detectando pantallas activas…'))
        read_command(self, ('xrandr', '--query', '--props'), lambda text: self.load_outputs(text, message))

    def load_outputs(self, text, message):
        selected = self.outputs.currentData()
        outputs = connected_outputs(text)
        with C.QSignalBlocker(self.outputs):
            self.outputs.clear()
            for output in outputs:
                caption = f'{output.name} ({settings_text("primary", "principal")})' if output.primary else output.name
                self.outputs.addItem(caption, output)
            if selected:
                index = next((i for i, output in enumerate(outputs) if output.name == selected.name), 0)
                self.outputs.setCurrentIndex(index)
        self.loading = False
        self.update_modes()
        if not outputs and not message:
            message = settings_text('No active X11 displays were found.', 'No se detectaron pantallas activas en X11.')
        self.status.setText(message or settings_text('Changes apply to this session.', 'Los cambios se aplican a esta sesión.'))

    def update_modes(self):
        output = self.outputs.currentData()
        with C.QSignalBlocker(self.modes):
            self.modes.clear()
            if output:
                for mode in output.modes:
                    self.modes.addItem(mode.description(), mode)
                self.modes.setCurrentIndex(output.modes.index(output.current))
        self.update_buttons()

    def update_buttons(self):
        idle = not self.busy and not self.loading
        output = self.outputs.currentData()
        mode = self.modes.currentData()
        self.outputs.setEnabled(idle and bool(output))
        self.modes.setEnabled(idle and bool(output))
        self.refresh_button.setEnabled(idle)
        self.apply.setEnabled(idle and bool(output and mode and mode != output.current))

    def change_mode(self, output, mode, callback):
        run_command(self, ('xrandr', '--output', output.name, '--mode', mode.resolution, '--rate', mode.rate),
                    lambda _, succeeded: callback(succeeded))

    def preview_mode(self):
        output = self.outputs.currentData()
        mode = self.modes.currentData()
        if not self.apply.isEnabled() or output is None or mode is None:
            return
        if not self.lock.tryLock(0):
            self.status.setText(settings_text('Another display change is in progress.',
                                              'Ya hay un cambio de pantalla en curso.'))
            return
        self.busy = True
        self.update_buttons()
        self.change_mode(output, mode, lambda ok: self.confirm_mode(output, mode) if ok else self.restore_mode(output, failed=True))

    def persist(self, value):
        settings = appearance()
        settings.setValue('display/remember', value)
        settings.sync()

    def confirm_mode(self, output, mode):
        prompt = W.QMessageBox(self)
        prompt.setWindowTitle(settings_text('Confirm display mode', 'Confirmar modo de pantalla'))
        keep = prompt.addButton(settings_text('Keep', 'Mantener'), W.QMessageBox.ButtonRole.AcceptRole)
        restore = prompt.addButton(settings_text('Restore', 'Restaurar'), W.QMessageBox.ButtonRole.RejectRole)
        prompt.setDefaultButton(restore)
        prompt.setEscapeButton(restore)
        seconds = self.preview_seconds

        def countdown():
            nonlocal seconds
            if seconds == 0:
                prompt.reject()
                return
            prompt.setText(settings_text(f'Restoring the previous mode in {seconds} s.',
                                         f'Se restaurará el modo anterior en {seconds} s.'))
            seconds -= 1

        timer = C.QTimer(prompt)
        timer.timeout.connect(countdown)

        def finish(_):
            timer.stop()
            if prompt.clickedButton() is keep:
                settings = appearance()
                if self.remember.isChecked():
                    settings.setValue(f'display/profiles/{output.key}', [mode.resolution, mode.rate])
                    settings.sync()
                self.finish_mode(settings_text('Display mode kept.', 'Se mantuvo el modo de pantalla.'))
            else:
                self.restore_mode(output)
            prompt.deleteLater()

        prompt.finished.connect(finish)
        countdown()
        timer.start(1000)
        prompt.open()

    def restore_mode(self, output, failed=False):
        def restored(ok):
            if failed:
                message = settings_text('Could not apply the selected mode.', 'No se pudo aplicar el modo seleccionado.')
            else:
                message = settings_text('Previous display mode restored.', 'Se restauró el modo anterior.')
            if not ok:
                message = settings_text('Could not restore the previous mode.', 'No se pudo restaurar el modo anterior.')
            self.finish_mode(message)

        self.change_mode(output, output.current, restored)

    def finish_mode(self, message):
        self.lock.unlock()
        self.busy = False
        self.refresh(message)

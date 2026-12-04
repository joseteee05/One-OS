"""Touchpad controls for the libinput X11 devices in One Shell."""

import re

from PyQt6 import QtCore as C, QtWidgets as W
from silver_glass import appearance, label, run_command, settings_text as tr


DEVICES = re.compile(r'↳\s*(.*?)\s+id=(\d+)\s+\[slave\s+pointer', re.I)
PROPERTY = re.compile(r'^\s*(libinput [^\n]+?)\s+\(\d+\):\s*([01](?:\s*,\s*[01])*)\s*$', re.M)
TAPPING = 'libinput Tapping Enabled'
METHOD = 'libinput Click Method Enabled'
FEATURES = (
    (TAPPING, 'Tap to click', 'Tocar para hacer clic'),
    ('libinput Natural Scrolling Enabled', 'Natural scrolling', 'Desplazamiento natural'),
    ('libinput Disable While Typing Enabled', 'Pause the touchpad while typing', 'Pausar el panel al escribir'),
    ('libinput Left Handed Enabled', 'Swap left and right buttons', 'Intercambiar los botones izquierdo y derecho'),
)
CONTROLLED = {name for name, _, _ in FEATURES} | {METHOD}


def parse_properties(text):
    return {key: tuple(value.strip() for value in values.split(',')) for key, values in PROPERTY.findall(text)}


def touchpads(owner, complete):
    def list_devices(text, _ok):
        candidates = [(name, number) for name, number in DEVICES.findall(text) if 'XTEST' not in name]
        devices = []

        def read(index):
            if index >= len(candidates):
                complete(devices)
                return
            name, number = candidates[index]

            def found(output, _success):
                fields = parse_properties(output)
                if TAPPING in fields or (METHOD in fields and 'touchpad' in name.casefold()):
                    devices.append((name, number, fields))
                read(index + 1)

            run_command(owner, ('xinput', 'list-props', number), found, timeout=3000)

        read(0)

    run_command(owner, ('xinput', 'list', '--short'), list_devices, timeout=3000)


def allowed(name, values, fields):
    if name not in CONTROLLED or name not in fields:
        return False
    if name != METHOD:
        return values in (('0',), ('1',))
    options = fields.get('libinput Click Methods Available', ())
    return ((values == ('1', '0') and options[:1] == ('1',)) or
            (values == ('0', '1') and options[1:2] == ('1',)))


def restore_touchpads(owner, settings):
    profiles = settings.value('touchpad/profiles', {}, type=dict)
    if not profiles:
        return

    def apply(devices):
        for name, number, fields in devices:
            for key, stored in profiles.get(name, {}).items():
                values = tuple(stored) if isinstance(stored, (list, tuple)) else ()
                if allowed(key, values, fields) and fields[key] != values:
                    run_command(owner, ('xinput', 'set-prop', number, key, *values), lambda *_: None)

    touchpads(owner, apply)


class TouchpadPanel(W.QWidget):
    def __init__(self):
        super().__init__()
        self.settings = appearance()
        self.devices = W.QComboBox()
        self.devices.setAccessibleName(tr('Touchpad device', 'Dispositivo del panel táctil'))
        self.status = label(role='sub')
        self.status.setWordWrap(True)
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        selector = W.QHBoxLayout()
        selector.addWidget(self.devices, 1)
        self.reload = W.QPushButton(tr('Refresh devices', 'Actualizar dispositivos'))
        selector.addWidget(self.reload)
        body.addLayout(selector)
        self.options = W.QWidget()
        controls = W.QVBoxLayout(self.options)
        controls.setContentsMargins(0, 0, 0, 0)
        self.flags = {}
        for name, english, spanish in FEATURES:
            box = W.QCheckBox(tr(english, spanish))
            self.flags[name] = box
            box.toggled.connect(lambda checked, key=name: self.change(key, ('1' if checked else '0',)))
            controls.addWidget(box)
        methods = W.QFormLayout()
        self.click = W.QComboBox()
        methods.addRow(tr('Physical right-click', 'Clic físico derecho'), self.click)
        controls.addLayout(methods)
        body.addWidget(self.options)
        self.help = label(tr('When tapping is enabled, one finger taps for left-click and two fingers usually tap for right-click.',
                             'Con los toques activados, un dedo hace clic izquierdo y dos dedos suelen hacer clic derecho.'), 'sub')
        self.help.setWordWrap(True)
        body.addWidget(self.help)
        body.addWidget(self.status)
        self.click.currentIndexChanged.connect(lambda _: self.change(METHOD, self.click.currentData() or ()))
        self.devices.currentIndexChanged.connect(self.sync)
        self.reload.clicked.connect(self.scan)
        self.scan()

    def scan(self):
        self.reload.setEnabled(False)
        self.devices.setEnabled(False)
        self.options.setEnabled(False)
        self.status.setText(tr('Reading touchpad devices…', 'Consultando paneles táctiles…'))

        def ready(devices):
            selected = self.devices.currentText()
            with C.QSignalBlocker(self.devices):
                self.devices.clear()
                for device in devices:
                    self.devices.addItem(device[0], device)
                self.devices.setCurrentIndex(max(0, self.devices.findText(selected)))
            self.reload.setEnabled(True)
            self.devices.setEnabled(bool(devices))
            self.sync()

        touchpads(self, ready)

    def sync(self):
        device = self.devices.currentData()
        self.options.setVisible(bool(device))
        self.help.setVisible(bool(device and TAPPING in device[2]))
        self.options.setEnabled(bool(device))
        self.status.setText('' if device else tr('No compatible libinput touchpad was detected.',
                                                 'No se detectó un panel táctil compatible con libinput.'))
        fields = device[2] if device else {}
        for name, box in self.flags.items():
            with C.QSignalBlocker(box):
                box.setEnabled(name in fields)
                box.setChecked(fields.get(name) == ('1',))
        with C.QSignalBlocker(self.click):
            self.click.clear()
            for values, english, spanish in ((('1', '0'), 'Press the lower-right corner', 'Pulsar la esquina inferior derecha'),
                                             (('0', '1'), 'Press with two fingers', 'Pulsar con dos dedos')):
                if allowed(METHOD, values, fields):
                    self.click.addItem(tr(english, spanish), values)
            self.click.setCurrentIndex(self.click.findData(fields.get(METHOD)))
            self.click.setEnabled(self.click.count() > 0)

    def change(self, key, values):
        device = self.devices.currentData()
        if not device or not allowed(key, tuple(values), device[2]):
            return
        name, number, fields = device
        self.options.setEnabled(False)
        self.devices.setEnabled(False)
        self.reload.setEnabled(False)

        def reply(_text, success):
            if success:
                values_by_device = self.settings.value('touchpad/profiles', {}, type=dict)
                values_by_device.setdefault(name, {})[key] = list(values)
                self.settings.setValue('touchpad/profiles', values_by_device)
                self.settings.sync()
                fields[key] = tuple(values)
                self.devices.setItemData(self.devices.currentIndex(), (name, number, fields))
            self.reload.setEnabled(True)
            self.devices.setEnabled(True)
            self.sync()
            self.status.setText(tr('Touchpad preference saved.', 'Preferencia del panel táctil guardada.') if success else
                                tr('This setting could not be applied to the device.', 'No se pudo aplicar este ajuste al dispositivo.'))

        run_command(self, ('xinput', 'set-prop', number, key, *values), reply, timeout=3000)

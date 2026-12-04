"""Radio controls that distinguish a disabled adapter from a missing one."""

import re
from PyQt6 import QtCore as C, QtWidgets as W
from silver_glass import ToggleSwitch, label, one_icon, run_command, settings_text as tr

WIFI_DEVICES = ('nmcli', '--terse', '--fields', 'TYPE', 'device', 'status')
BLUEZ_SHOW = ('bluetoothctl', '--timeout', '4', 'show')


def wifi_present(output):
    return 'wifi' in output.splitlines()


def bluetooth_power(output):
    match = re.search(r'^\s*Powered:\s+(yes|no)\s*$', output, re.M)
    return match[1] == 'yes' if match else None


class RadioToggle(W.QWidget):
    state_changed = C.pyqtSignal(object)

    def __init__(self, radio):
        super().__init__()
        self.radio = radio
        self.busy = False
        self.state = None
        title = 'Wi-Fi' if radio == 'wifi' else 'Bluetooth'
        layout = W.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        artwork = label()
        artwork.setPixmap(one_icon('network' if radio == 'wifi' else 'bluetooth').pixmap(24, 24))
        layout.addWidget(artwork)
        description = W.QVBoxLayout()
        description.setSpacing(2)
        description.addWidget(label(title, 'sectionName'))
        self.toggle = ToggleSwitch(title)
        self.toggle.setEnabled(False)
        self.toggle.toggled.connect(self.change)
        self.status = label(tr('Checking…', 'Comprobando…'), 'sub')
        self.status.setWordWrap(True)
        description.addWidget(self.status)
        layout.addLayout(description, 1)
        layout.addWidget(self.toggle)
        self.timer = C.QTimer(self, interval=3500)
        self.timer.timeout.connect(self.refresh)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def refresh(self):
        if not self.busy:
            self.busy = True
            self.query(self.show_state)

    def query(self, done):
        unavailable = tr('Service unavailable', 'Servicio no disponible')
        missing = tr('No compatible adapter', 'No hay adaptador compatible')

        if self.radio == 'wifi':
            def devices(output, success):
                if not success or not wifi_present(output):
                    done(None, missing if success else unavailable)
                    return

                def radio(output, success):
                    state = output.strip()
                    done(state == 'enabled' if success and state in ('enabled', 'disabled') else None,
                         '' if success and state in ('enabled', 'disabled') else unavailable)
                run_command(self, ('nmcli', 'radio', 'wifi'), radio, timeout=5000)
            run_command(self, WIFI_DEVICES, devices, timeout=5000)
        else:
            def bluez(output, success):
                state = bluetooth_power(output)
                missing_controller = 'No default controller' in output
                done(state, '' if state is not None else missing if success or missing_controller else unavailable)
            run_command(self, BLUEZ_SHOW, bluez, timeout=6000)

    def show_state(self, state, message):
        self.busy = False
        before, self.state = self.state, state
        with C.QSignalBlocker(self.toggle):
            self.toggle.setChecked(state is True)
        self.toggle.setEnabled(state is not None)
        self.status.setText(message or (tr('On', 'Activado') if state else tr('Off', 'Desactivado')))
        if before != state:
            self.state_changed.emit(state)

    def change(self, enabled):
        if self.busy:
            with C.QSignalBlocker(self.toggle):
                self.toggle.setChecked(self.state is True)
            return
        self.busy = True
        self.toggle.setEnabled(False)
        self.status.setText(tr('Applying…', 'Aplicando…'))
        prefix = ('nmcli', 'radio', 'wifi') if self.radio == 'wifi' else ('bluetoothctl', '--timeout', '4', 'power')
        command = (*prefix, 'on' if enabled else 'off')

        def applied(_, success):
            def updated(state, message):
                if not success or state != enabled:
                    message = message or tr('The adapter did not change state', 'El adaptador no cambió de estado')
                self.show_state(state, message)
            self.query(updated)
        run_command(self, command, applied, timeout=6500)


class BluetoothPanel(W.QWidget):
    def __init__(self):
        super().__init__()
        self.powered = False
        self.layout = W.QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.radio = RadioToggle('bluetooth')
        self.radio.state_changed.connect(self.radio_changed)
        self.layout.addWidget(self.radio)
        self.devices = W.QListWidget()
        self.devices.setAccessibleName(tr('Paired devices', 'Dispositivos emparejados'))
        self.devices.setMaximumHeight(160)
        self.layout.addWidget(self.devices)
        self.status = label(role='sub')
        self.layout.addWidget(self.status)
        buttons = W.QHBoxLayout()
        self.reload = W.QPushButton(tr('Refresh paired devices', 'Actualizar emparejados'))
        self.reload.clicked.connect(self.refresh)
        buttons.addWidget(self.reload)
        self.connect_button = W.QPushButton(tr('Connect', 'Conectar'))
        self.connect_button.clicked.connect(lambda: self.operate('connect'))
        buttons.addWidget(self.connect_button)
        self.disconnect_button = W.QPushButton(tr('Disconnect', 'Desconectar'))
        self.disconnect_button.clicked.connect(lambda: self.operate('disconnect'))
        buttons.addWidget(self.disconnect_button)
        self.forget_button = W.QPushButton(tr('Forget…', 'Olvidar…'))
        self.forget_button.clicked.connect(self.forget)
        buttons.addWidget(self.forget_button)
        self.layout.addLayout(buttons)
        self.devices.currentItemChanged.connect(lambda *_: self.update_buttons())
        self.working = False
        self.update_buttons()

    def update_buttons(self):
        available = self.powered and not self.working
        self.reload.setEnabled(available)
        self.connect_button.setEnabled(available and self.devices.currentItem() is not None)
        self.disconnect_button.setEnabled(self.connect_button.isEnabled())
        self.forget_button.setEnabled(self.connect_button.isEnabled())

    def radio_changed(self, state):
        self.powered = state is True
        self.update_buttons()
        if self.powered:
            self.refresh()
        else:
            self.devices.clear()
            self.status.clear()

    def refresh(self):
        if not self.powered or self.working:
            return
        self.working = True
        self.update_buttons()

        def devices(output, success):
            self.devices.clear()
            if success and self.powered:
                for address, title in re.findall(r'^Device ((?:[A-Fa-f0-9]{2}:){5}[A-Fa-f0-9]{2}) (.+)$', output, re.M):
                    item = W.QListWidgetItem(title, self.devices)
                    item.setData(C.Qt.ItemDataRole.UserRole, address)
                self.status.setText('' if self.devices.count() else tr('No paired devices', 'Sin dispositivos emparejados'))
            elif self.powered:
                self.status.setText(tr('Could not list paired devices', 'No se pudieron leer los emparejados'))
            self.working = False
            self.update_buttons()

        run_command(self, ('bluetoothctl', '--timeout', '4', 'devices', 'Paired'), devices, timeout=6000)

    def forget(self):
        item = self.devices.currentItem()
        if item and W.QMessageBox.question(self, tr('Forget Bluetooth device', 'Olvidar dispositivo Bluetooth'),
                                           tr('Remove this pairing?', '¿Eliminar este emparejamiento?'),
                                           defaultButton=W.QMessageBox.StandardButton.No) == W.QMessageBox.StandardButton.Yes:
            self.operate('remove')

    def operate(self, operation):
        item = self.devices.currentItem()
        if not self.powered or self.working or item is None:
            return
        address = item.data(C.Qt.ItemDataRole.UserRole)
        self.working = True
        self.update_buttons()
        self.status.setText(tr('Applying…', 'Aplicando…'))

        def done(_, success):
            self.working = False
            self.update_buttons()
            if not self.powered:
                return
            if success:
                if operation == 'remove':
                    self.refresh()
                    return
                message = (tr('Device connected', 'Dispositivo conectado') if operation == 'connect'
                           else tr('Device disconnected', 'Dispositivo desconectado'))
            else:
                message = tr('Could not change the connection', 'No se pudo cambiar la conexión')
            self.status.setText(message)

        run_command(self, ('bluetoothctl', '--timeout', '12', operation, address), done, timeout=14000)

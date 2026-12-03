"""NetworkManager controls for the native Network settings page."""

from dataclasses import dataclass
import re

from PyQt6 import QtCore as C, QtWidgets as W

from silver_glass import label, run_command, settings_text
from one_radios import WIFI_DEVICES, wifi_present


@dataclass(frozen=True)
class AccessPoint:
    ssid: str
    address: str
    signal: int
    security: str
    active: bool

    @property
    def secured(self):
        return self.security not in ('', '--', 'OWE')

    @property
    def enterprise(self):
        return '802.1X' in self.security or 'EAP' in self.security


def parse_scan(text):
    """Split nmcli's terse rows while respecting escaped colons and backslashes."""
    networks = {}
    for row in text.splitlines():
        fields = ['']
        escaped = False
        for character in row:
            if escaped:
                fields[-1] += character
                escaped = False
            elif character == '\\':
                escaped = True
            elif character == ':':
                fields.append('')
            else:
                fields[-1] += character
        if len(fields) != 5:
            continue
        active, ssid, address, signal, security = fields
        if not ssid or not signal.isdecimal() or not re.fullmatch(r'([\da-fA-F]{2}:){5}[\da-fA-F]{2}', address):
            continue
        access_point = AccessPoint(ssid, address, int(signal), security, active == '*')
        key = ssid, security
        previous = networks.get(key)
        if previous is None or (access_point.active, access_point.signal) > (previous.active, previous.signal):
            networks[key] = access_point
    return sorted(networks.values(), key=lambda network: (not network.active, -network.signal, network.ssid.casefold()))


class NetworkPanel(W.QWidget):
    def __init__(self):
        super().__init__()
        self.busy = False
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.connections = label(role='sub')
        self.connections.setWordWrap(True)
        layout.addWidget(self.connections)
        self.networks = W.QTreeWidget()
        self.networks.setHeaderLabels([settings_text('Network', 'Red'), settings_text('Signal', 'Señal'),
                                       settings_text('Security', 'Seguridad')])
        self.networks.setRootIsDecorated(False)
        self.networks.setUniformRowHeights(True)
        self.networks.setMinimumHeight(190)
        self.networks.header().setSectionResizeMode(0, W.QHeaderView.ResizeMode.Stretch)
        self.networks.header().setSectionResizeMode(1, W.QHeaderView.ResizeMode.ResizeToContents)
        self.networks.header().setSectionResizeMode(2, W.QHeaderView.ResizeMode.ResizeToContents)
        self.networks.currentItemChanged.connect(lambda *_: self.update_buttons())
        self.networks.itemActivated.connect(lambda *_: self.connect_selected())
        layout.addWidget(self.networks)
        buttons = W.QHBoxLayout()
        self.scan_button = W.QPushButton(settings_text('Scan', 'Buscar redes'))
        self.scan_button.clicked.connect(lambda: self.refresh(rescan=True))
        buttons.addWidget(self.scan_button)
        self.radio_button = W.QPushButton(settings_text('Enable Wi-Fi', 'Activar Wi-Fi'))
        self.radio_button.clicked.connect(self.enable_radio)
        self.radio_button.hide()
        buttons.addWidget(self.radio_button)
        buttons.addStretch()
        self.connect_button = W.QPushButton(settings_text('Connect', 'Conectar'))
        self.connect_button.setObjectName('primary')
        self.connect_button.clicked.connect(self.connect_selected)
        buttons.addWidget(self.connect_button)
        layout.addLayout(buttons)
        self.status = label(role='sub')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.update_buttons()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def set_busy(self, busy):
        self.busy = busy
        self.update_buttons()

    def current_network(self):
        item = self.networks.currentItem()
        return item.data(0, C.Qt.ItemDataRole.UserRole) if item else None

    def update_buttons(self):
        network = self.current_network()
        self.scan_button.setEnabled(not self.busy)
        self.radio_button.setEnabled(not self.busy)
        self.connect_button.setEnabled(not self.busy and bool(network and not network.active))

    def refresh(self, *, rescan=False, message=''):
        if self.busy:
            return
        self.set_busy(True)
        self.status.setText(message or settings_text('Detecting networks…', 'Detectando redes…'))
        run_command(self, ('nmcli', '--terse', '--escape', 'no', '--fields', 'TYPE,NAME',
                           'connection', 'show', '--active'), self.show_connections, timeout=5000)
        run_command(self, WIFI_DEVICES, lambda text, success: self.detect_adapter(text, success, rescan, message),
                    timeout=5000)

    def show_connections(self, output, success):
        connections = [name for row in output.splitlines()
                       for kind, separator, name in (row.partition(':'),) if separator and kind in ('wifi', '802-11-wireless')]
        if connections and success:
            prefix = settings_text('Connected to Wi-Fi', 'Conectado por Wi-Fi a')
            self.connections.setText(prefix + ' ' + ', '.join(connections))
        else:
            self.connections.clear()

    def detect_adapter(self, output, success, rescan, message):
        if not success or not wifi_present(output):
            self.radio_button.hide()
            status = (settings_text('No Wi-Fi adapter detected.', 'No se detectó un adaptador Wi-Fi.') if success else
                      settings_text('NetworkManager is unavailable.', 'NetworkManager no está disponible.'))
            self.show_scan('', message or status)
            return
        run_command(self, ('nmcli', 'radio', 'wifi'),
                    lambda radio, ok: self.scan(radio if ok else '', rescan, message), timeout=5000)

    def scan(self, radio, rescan, message):
        self.radio_button.setVisible(radio == 'disabled')
        if radio != 'enabled':
            status = (settings_text('Wi-Fi is disabled.', 'El Wi-Fi está desactivado.') if radio == 'disabled' else
                      settings_text('Could not read the Wi-Fi radio state.', 'No se pudo leer el estado del Wi-Fi.'))
            self.show_scan('', message or status)
            return
        command = ('nmcli', '--terse', '--escape', 'yes', '--fields', 'IN-USE,SSID,BSSID,SIGNAL,SECURITY',
                   'device', 'wifi', 'list', '--rescan', 'yes' if rescan else 'auto')

        def result(text, success):
            error = settings_text('Wi-Fi scan failed. Check whether the adapter is blocked.',
                                  'Falló la búsqueda. Comprueba si el adaptador está bloqueado.')
            self.show_scan(text if success else '', message or ('' if success else error))

        run_command(self, command, result, timeout=20000)

    def show_scan(self, text, message):
        previous = self.current_network()
        self.networks.clear()
        for network in parse_scan(text):
            name = network.ssid
            if network.active:
                name += settings_text(' (connected)', ' (conectada)')
            security = network.security if network.secured else settings_text('None', 'Sin contraseña')
            row = W.QTreeWidgetItem([name, f'{network.signal}%', security])
            row.setData(0, C.Qt.ItemDataRole.UserRole, network)
            self.networks.addTopLevelItem(row)
            if previous and (previous.ssid, previous.security) == (network.ssid, network.security):
                self.networks.setCurrentItem(row)
        if not self.networks.currentItem():
            self.networks.setCurrentItem(self.networks.topLevelItem(0))
        self.set_busy(False)
        if not message and not self.networks.topLevelItemCount():
            message = settings_text('No nearby Wi-Fi networks were found.', 'No se encontraron redes Wi-Fi cercanas.')
        self.status.setText(message)

    def enable_radio(self):
        self.set_busy(True)

        def finish(_, success):
            self.set_busy(False)
            message = '' if success else settings_text('Could not enable Wi-Fi.', 'No se pudo activar el Wi-Fi.')
            self.refresh(rescan=success, message=message)

        run_command(self, ('nmcli', 'radio', 'wifi', 'on'), finish)

    def connect_selected(self):
        network = self.current_network()
        if self.busy or network is None or network.active:
            return
        if network.enterprise:
            self.status.setText(settings_text('Use advanced connections to configure an enterprise Wi-Fi profile.',
                                              'Usa las conexiones avanzadas para configurar la red Wi-Fi empresarial.'))
            return
        password = ''
        if network.secured:
            hint = settings_text('Enter the Wi-Fi password. Leave it blank to try a saved password.',
                                 'Escribe la contraseña del Wi-Fi. Déjala en blanco para probar una contraseña guardada.')
            password, accepted = W.QInputDialog.getText(self, 'Wi-Fi', hint, W.QLineEdit.EchoMode.Password)
            if not accepted:
                return
        self.set_busy(True)
        self.status.setText(settings_text('Connecting…', 'Conectando…'))
        command = ['nmcli', '--wait', '25']
        if password:
            command.append('--ask')

        def finish(_, success):
            self.set_busy(False)
            message = (settings_text('Wi-Fi connected.', 'Wi-Fi conectado.') if success else
                       settings_text('Could not connect. Check the Wi-Fi password or use advanced connections.',
                                     'No se pudo conectar. Comprueba la contraseña o usa las conexiones avanzadas.'))
            self.refresh(message=message)

        run_command(self, (*command, 'device', 'wifi', 'connect', network.address), finish, timeout=30000,
                    input_data=(password + '\n').encode() if password else None)

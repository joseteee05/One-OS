"""One OS controls for KDE Connect and the optional AirPlay receiver."""

from pathlib import Path
import re
import secrets
import shutil

from gi.repository import Gio, GLib
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

from one_maintenance_ui import action, message
from silver_glass import appearance, run_command, settings_text as tr


SERVICE = 'org.kde.kdeconnect'
ROOT = '/modules/kdeconnect'
DAEMON = SERVICE + '.daemon'
DEVICE = SERVICE + '.device'
PROPERTIES = 'org.freedesktop.DBus.Properties'
SHARE = 'kdeconnect_share'
NOTIFICATIONS = 'kdeconnect_notifications'
DEVICE_ID = re.compile(r'[A-Za-z0-9_]{1,128}\Z')
RAOP_CONFIG = Path('/etc/pipewire/pipewire.conf.d/60-oneos-airplay.conf')


def activate_devices():
    if not shutil.which('kdeconnectd'):
        return
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        bus.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'StartServiceByName',
                 GLib.Variant('(su)', (SERVICE, 0)), None, Gio.DBusCallFlags.NONE, 5500, None, None)
    except GLib.Error:
        pass


class DeviceClient:
    def __init__(self):
        self.bus = None

    def call(self, path, interface, method, parameters=None):
        if self.bus is None:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        return self.bus.call_sync(SERVICE, path, interface, method, parameters, None,
                                  Gio.DBusCallFlags.NO_AUTO_START, 400, None).unpack()

    def list_devices(self):
        identifiers, = self.call(ROOT, DAEMON, 'devices', GLib.Variant('(bb)', (False, False)))
        devices = {}
        for identifier in identifiers:
            if not DEVICE_ID.fullmatch(identifier):
                continue
            try:
                state, = self.call(f'{ROOT}/devices/{identifier}', PROPERTIES, 'GetAll',
                                   GLib.Variant('(s)', (DEVICE,)))
            except GLib.Error:
                continue  # Device left discovery before its properties were read.
            if state.get('isReachable') or state.get('isPaired'):
                devices[identifier] = state
        return devices

    def refresh(self):
        return self.call(ROOT, DAEMON, 'forceOnNetworkChange')

    def device_call(self, identifier, method, parameters=None):
        if not DEVICE_ID.fullmatch(identifier):
            raise ValueError('Invalid linked device identifier')
        return self.call(f'{ROOT}/devices/{identifier}', DEVICE, method, parameters)

    def enable_plugin(self, identifier, plugin, enabled):
        self.device_call(identifier, 'setPluginEnabled', GLib.Variant('(sb)', (plugin, enabled)))

    def prepare_pairing(self, identifier, state):
        for plugin in state.get('supportedPlugins', ()):
            self.enable_plugin(identifier, plugin, plugin == SHARE)


class AirPlayReceiver(W.QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr('Receive AirPlay', 'Recibir AirPlay'))
        self.setAttribute(C.Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setMinimumWidth(420)
        self.name = 'One OS'
        self.pin = str(secrets.randbelow(9000) + 1000)
        layout = W.QVBoxLayout(self)
        message(layout, tr('On the iPhone, open Control Centre → Screen Mirroring and select One OS on the same network.',
                           'En el iPhone, abre Centro de control → Duplicar pantalla y elige One OS en la misma red.'))
        pin_label = W.QLabel(self.pin, alignment=C.Qt.AlignmentFlag.AlignCenter, objectName='metric')
        pin_label.setAccessibleName(tr('AirPlay access code', 'Código de acceso de AirPlay'))
        layout.addWidget(pin_label)
        self.status = message(layout, tr('Starting the receiver…', 'Iniciando el receptor…'))
        action(layout, tr('Stop receiving', 'Dejar de recibir'), self.close, primary=True)
        self.process = C.QProcess(self)
        self.process.setProcessChannelMode(C.QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_status)
        self.process.finished.connect(self.finished_receiver)
        self.process.errorOccurred.connect(self.receiver_error)
        self.process.start('uxplay', ['-n', self.name, '-nh', '-pin' + self.pin, '-d'])

    def read_status(self):
        output = bytes(self.process.readAllStandardOutput()).decode(errors='replace')
        if 'register_dnssd: advertised AirPlay service' in output:
            self.status.setText(tr('Ready to connect · PIN required', 'Listo para conectar · Requiere PIN'))

    def receiver_error(self, error):
        if error == C.QProcess.ProcessError.FailedToStart:
            self.status.setText(tr('The AirPlay receiver could not be started.', 'No se pudo iniciar el receptor AirPlay.'))

    def finished_receiver(self, code, _status):
        if code:
            self.status.setText(tr('The receiver stopped. Check local network access and try again.',
                                   'El receptor se detuvo. Comprueba el acceso a la red local y vuelve a intentarlo.'))

    def closeEvent(self, event):
        if self.process.state() != C.QProcess.ProcessState.NotRunning:
            self.process.terminate()
            if not self.process.waitForFinished(600):
                self.process.kill()
                self.process.waitForFinished(400)
        super().closeEvent(event)


class LinkedDevicesPanel(W.QWidget):
    def __init__(self, open_sound):
        super().__init__()
        self.settings = appearance()
        self.client = DeviceClient()
        self.devices = {}
        self.receiver = None
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        message(layout, tr('Open KDE Connect on your iPhone or Android and join the same local network.',
                           'Abre KDE Connect en tu iPhone o Android y conéctalo a la misma red local.'))
        self.enable = W.QCheckBox(tr('Connect phones on this network', 'Vincular móviles en esta red'))
        self.enable.setChecked(self.settings.value('link/enabled', False, type=bool))
        self.enable.toggled.connect(self.toggle)
        layout.addWidget(self.enable)
        self.list = W.QListWidget()
        self.list.setAccessibleName(tr('Discovered and linked devices', 'Dispositivos cercanos y vinculados'))
        self.list.setMinimumHeight(115)
        self.list.setMaximumHeight(155)
        self.list.itemSelectionChanged.connect(self.update_actions)
        layout.addWidget(self.list)
        self.status = message(layout, '')
        device_actions = W.QHBoxLayout()
        self.refresh_button = action(device_actions, tr('Search again', 'Volver a buscar'), self.refresh)
        self.pair_button = action(device_actions, tr('Link', 'Vincular'), self.pair, primary=True)
        self.unpair_button = action(device_actions, tr('Unlink', 'Desvincular'), self.unpair)
        self.send_button = action(device_actions, tr('Send files…', 'Enviar archivos…'), self.send)
        layout.addLayout(device_actions)
        self.notifications = W.QCheckBox(tr('Show this phone’s notifications', 'Mostrar notificaciones de este móvil'))
        self.notifications.toggled.connect(self.notification_setting)
        layout.addWidget(self.notifications)
        message(layout, tr('On Android, allow notification access in KDE Connect and choose which apps to share.',
                           'En Android, concede a KDE Connect acceso a las notificaciones y elige las apps que quieres compartir.'))
        action(layout, tr('Open Downloads', 'Abrir Descargas'), self.downloads)

        layout.addWidget(W.QLabel('AirPlay', objectName='widgetTitle'))
        message(layout, tr('Receive the iPhone screen here or choose a compatible AirPlay speaker under Sound.',
                           'Recibe la pantalla del iPhone aquí o elige un altavoz AirPlay compatible en Sonido.'))
        airplay_actions = W.QHBoxLayout()
        self.receive = action(airplay_actions, tr('Receive AirPlay…', 'Recibir AirPlay…'), self.open_receiver)
        self.sound = action(airplay_actions, tr('Open audio outputs', 'Abrir salidas de audio'), open_sound)
        layout.addLayout(airplay_actions)
        self.setup = action(layout, tr('Install device and AirPlay support…', 'Instalar soporte de móviles y AirPlay…'), self.install)
        self.service_status = message(layout, '')
        self.poller = C.QTimer(self, interval=2000)
        self.poller.timeout.connect(self.sync)
        self.sync()

    def showEvent(self, event):
        super().showEvent(event)
        if self.enable.isChecked():
            activate_devices()
        self.poller.start()
        self.sync()

    def hideEvent(self, event):
        self.poller.stop()
        super().hideEvent(event)

    def toggle(self, enabled):
        self.settings.setValue('link/enabled', enabled)
        self.settings.sync()
        if enabled:
            activate_devices()
        else:
            C.QProcess.startDetached('kdeconnect-cli', ['--disable-backend', 'LanLinkProvider'])
        self.refresh() if enabled else self.sync()

    def refresh(self):
        def recheck(*_):
            self.sync()
        run_command(self, ('kdeconnect-cli', '--enable-backend', 'LanLinkProvider'), recheck, timeout=6000)
        run_command(self, ('kdeconnect-cli', '--refresh'), recheck, timeout=6000)

    def sync(self):
        present = bool(shutil.which('kdeconnectd') and shutil.which('kdeconnect-cli'))
        receiving = bool(shutil.which('uxplay'))
        available = RAOP_CONFIG.is_file()
        self.enable.setEnabled(present)
        self.receive.setEnabled(receiving)
        self.sound.setEnabled(available)
        self.setup.setVisible(not (present and receiving and available))
        state = {}
        if present and self.enable.isChecked():
            try:
                state = self.client.list_devices()
            except GLib.Error:
                pass
        current, _ = self.selected()
        if self.devices != state:
            self.devices = state
            with C.QSignalBlocker(self.list):
                self.list.clear()
                for identifier, device in sorted(state.items(), key=lambda entry: (not entry[1].get('isPaired'), entry[1].get('name', '').casefold())):
                    caption = (tr('Linked', 'Vinculado') if device.get('isPaired') else tr('Nearby', 'Cercano'))
                    if not device.get('isReachable'):
                        caption = tr('Offline', 'Desconectado')
                    elif device.get('isPairRequestedByPeer'):
                        caption = tr('Link request', 'Solicitud de vinculación')
                    item = W.QListWidgetItem(f"{device.get('name', identifier)}  ·  {caption}", self.list)
                    item.setData(C.Qt.ItemDataRole.UserRole, identifier)
                    if identifier == current:
                        self.list.setCurrentItem(item)
                if self.list.currentItem() is None and self.list.count():
                    self.list.setCurrentRow(0)
        if not state:
            self.status.setText(tr('Search from both devices to make them discoverable.', 'Inicia la búsqueda en ambos equipos.')
                                if self.enable.isChecked() else tr('Turn on linking to find nearby phones.', 'Activa la vinculación para buscar móviles cercanos.'))
        self.update_actions()

    def selected(self):
        item = self.list.currentItem()
        identifier = item.data(C.Qt.ItemDataRole.UserRole) if item else ''
        return identifier, self.devices.get(identifier, {})

    def update_actions(self):
        identifier, device = self.selected()
        reachable = bool(identifier and device.get('isReachable'))
        paired = bool(device.get('isPaired'))
        requested = device.get('isPairRequestedByPeer')
        self.refresh_button.setEnabled(self.enable.isEnabled() and self.enable.isChecked())
        self.pair_button.setText(tr('Accept link', 'Aceptar vínculo') if requested else tr('Link', 'Vincular'))
        self.pair_button.setEnabled(reachable and not paired and not device.get('isPairRequested'))
        self.unpair_button.setEnabled(paired)
        self.send_button.setEnabled(reachable and paired and SHARE in device.get('supportedPlugins', ()))
        can_notify = paired and NOTIFICATIONS in device.get('supportedPlugins', ())
        self.notifications.setVisible(can_notify)
        with C.QSignalBlocker(self.notifications):
            active = False
            if can_notify:
                try:
                    active, = self.client.device_call(identifier, 'isPluginEnabled', GLib.Variant('(s)', (NOTIFICATIONS,)))
                except GLib.Error:
                    pass
            self.notifications.setChecked(active)

    def pair(self):
        identifier, device = self.selected()
        incoming = device.get('isPairRequestedByPeer')
        try:
            if incoming:
                code = device.get('verificationKey', '')
                prompt = (tr('Verify that the other device shows this code: ', 'Comprueba que el otro dispositivo muestre este código: ') + code
                          if code else tr('Accept the request from this device?', '¿Aceptar la solicitud de este dispositivo?'))
                if W.QMessageBox.question(self, tr('Link device', 'Vincular dispositivo'), prompt) != W.QMessageBox.StandardButton.Yes:
                    self.client.device_call(identifier, 'cancelPairing')
                    self.sync()
                    return
            self.client.prepare_pairing(identifier, device)
            self.client.device_call(identifier, 'acceptPairing' if incoming else 'requestPairing')
            if not incoming:
                self.status.setText(tr('Approve the request on your phone to finish linking.', 'Acepta la solicitud en el móvil para terminar.'))
        except (GLib.Error, ValueError):
            self.status.setText(tr('The link could not be started.', 'No se pudo iniciar la vinculación.'))
        self.sync()

    def unpair(self):
        identifier, _ = self.selected()
        try:
            self.client.device_call(identifier, 'unpair')
        except (GLib.Error, ValueError):
            self.status.setText(tr('The device could not be unlinked.', 'No se pudo desvincular el dispositivo.'))
        self.sync()

    def send(self):
        identifier, _ = self.selected()
        paths, _ = W.QFileDialog.getOpenFileNames(self, tr('Send files', 'Enviar archivos'))
        for path in paths:
            def result(_details, success):
                self.status.setText(tr('Transfer requested.', 'Transferencia solicitada.') if success else
                                    tr('Could not send the file. Check the link.', 'No se pudo enviar el archivo. Comprueba el vínculo.'))
            run_command(self, ('kdeconnect-cli', '--device', identifier, '--share', C.QUrl.fromLocalFile(path).toString()),
                        result, timeout=15000)

    def notification_setting(self, enabled):
        identifier, _ = self.selected()
        try:
            self.client.enable_plugin(identifier, NOTIFICATIONS, enabled)
        except (GLib.Error, ValueError):
            self.status.setText(tr('Could not change notifications for this device.', 'No se pudieron cambiar las notificaciones del dispositivo.'))
        self.update_actions()

    def downloads(self):
        folder = C.QStandardPaths.writableLocation(C.QStandardPaths.StandardLocation.DownloadLocation)
        if folder:
            G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(folder))

    def open_receiver(self):
        if self.receiver is None:
            self.receiver = AirPlayReceiver(self)
            self.receiver.destroyed.connect(lambda: setattr(self, 'receiver', None))
        self.receiver.show()
        self.receiver.raise_()

    def install(self):
        self.service_status.setText(tr('Authorize setup in the system prompt. Sign in again when installation finishes.',
                                       'Autoriza la instalación cuando aparezca el aviso. Vuelve a iniciar sesión al terminar.'))
        C.QProcess.startDetached('pkexec', ['/usr/lib/oneos/setup-services', 'connectivity'])

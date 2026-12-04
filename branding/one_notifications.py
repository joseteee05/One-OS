"""One Shell's session-local freedesktop notification center."""
from gi.repository import Gio, GLib
from PyQt6 import QtCore, QtWidgets

from one_sounds import NOTIFICATION_TONES, SoundPlayer
from silver_glass import appearance, label, settings_text

INTERFACE = 'org.freedesktop.Notifications'
OBJECT = '/org/freedesktop/Notifications'
SCHEMA = """
<node><interface name="org.freedesktop.Notifications">
  <method name="GetCapabilities"><arg type="as" direction="out"/></method>
  <method name="GetServerInformation">
    <arg type="s" direction="out"/><arg type="s" direction="out"/>
    <arg type="s" direction="out"/><arg type="s" direction="out"/>
  </method>
  <method name="Notify">
    <arg type="s" direction="in"/><arg type="u" direction="in"/>
    <arg type="s" direction="in"/><arg type="s" direction="in"/>
    <arg type="s" direction="in"/><arg type="as" direction="in"/>
    <arg type="a{sv}" direction="in"/><arg type="i" direction="in"/>
    <arg type="u" direction="out"/>
  </method>
  <method name="CloseNotification"><arg type="u" direction="in"/></method>
  <signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal>
</interface></node>
"""


class Notifications(QtCore.QObject):
    def __init__(self, app):
        super().__init__(app)
        self.messages = {}
        self.actions = {}
        self.sequence = 0
        self.dialog = None
        self.button = None
        self.bus = None
        self.settings = appearance()
        self.banner = None
        self.sound = SoundPlayer(self)
        self.last_sound = QtCore.QElapsedTimer()
        if app.platformName() != 'xcb':
            return
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.process_messages)
        self.timer.start(80)

        try:
            bus = Gio.bus_get_sync(Gio.BusType.SESSION)
            reply = bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                                  'RequestName', GLib.Variant('(su)', (INTERFACE, 4)),
                                  GLib.VariantType('(u)'), Gio.DBusCallFlags.NONE, 350)
            if reply.unpack()[0] != 1:
                return
            schema = Gio.DBusNodeInfo.new_for_xml(SCHEMA)
            bus.register_object(OBJECT, schema.interfaces[0], self.dispatch, None, None)
            self.bus = bus
        except GLib.Error:
            return

    def process_messages(self):
        context = GLib.MainContext.default()
        for _ in range(12):
            if not context.pending():
                break
            context.iteration(False)

    def dispatch(self, bus, sender, path, interface, method, parameters, invocation):
        if method == 'GetCapabilities':
            invocation.return_value(GLib.Variant('(as)', (['body', 'sound'],)))
        elif method == 'GetServerInformation':
            invocation.return_value(GLib.Variant('(ssss)', ('One Shell', 'iOne', '1.0', '1.2')))
        elif method == 'Notify':
            name, replace, _, title, body, _, hints, _ = parameters.unpack()
            if replace in self.messages:
                identifier = replace
                self.messages.pop(identifier)
            else:
                self.sequence = self.sequence % 4_294_967_295 + 1
                identifier = self.sequence
            self.messages[identifier] = (name[:120], title[:160], body[:500], QtCore.QTime.currentTime())
            if len(self.messages) > 40:
                self.close_message(next(iter(self.messages)), 1)
            invocation.return_value(GLib.Variant('(u)', (identifier,)))
            self.present(identifier, hints.get('suppress-sound', False))
        elif method == 'CloseNotification':
            identifier, = parameters.unpack()
            self.close_message(identifier, 3)
            invocation.return_value(GLib.Variant('()', ()))
            self.refresh()

    def publish(self, name, title, body, action=None):
        self.sequence = self.sequence % 4_294_967_295 + 1
        identifier = self.sequence
        self.messages[identifier] = (name, title, body, QtCore.QTime.currentTime())
        if action:
            self.actions[identifier] = action
        if len(self.messages) > 40:
            self.close_message(next(iter(self.messages)), 1)
        self.present(identifier)

    def present(self, identifier, suppress_sound=False):
        self.refresh()
        self.settings.sync()
        if self.settings.value('notifications/quiet', False, type=bool):
            return
        if self.settings.value('notifications/banners', True, type=bool):
            self.show_banner(identifier, self.messages[identifier])
        can_play = not self.last_sound.isValid() or self.last_sound.hasExpired(450)
        if can_play and not suppress_sound and self.settings.value('notifications/sounds', True, type=bool):
            tone = self.settings.value('notifications/tone', 'crystal', type=str)
            self.sound.play(tone if tone in NOTIFICATION_TONES else 'crystal')
            self.last_sound.start()

    def invoke(self, identifier):
        action = self.actions.get(identifier)
        if action:
            action()
            if self.banner:
                self.banner.hide()

    def close_message(self, identifier, reason):
        if self.banner is not None and identifier == self.banner_identifier:
            self.banner.hide()
        self.actions.pop(identifier, None)
        if self.messages.pop(identifier, None) is not None and self.bus:
            self.bus.emit_signal(None, OBJECT, INTERFACE, 'NotificationClosed',
                                 GLib.Variant('(uu)', (identifier, reason)))

    def clear(self):
        for identifier in tuple(self.messages):
            self.close_message(identifier, 2)
        self.refresh()

    def show_banner(self, identifier, message):
        screen = QtWidgets.QApplication.primaryScreen()
        if screen is None:
            return
        if self.banner is None:
            flags = (QtCore.Qt.WindowType.Tool | QtCore.Qt.WindowType.FramelessWindowHint |
                     QtCore.Qt.WindowType.WindowStaysOnTopHint | QtCore.Qt.WindowType.WindowDoesNotAcceptFocus)
            self.banner = QtWidgets.QFrame(flags=flags, objectName='card')
            self.banner.setWindowTitle('One Shell Notification Banner')
            self.banner.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
            self.banner.setFixedWidth(330)
            layout = QtWidgets.QVBoxLayout(self.banner)
            self.banner_app = label(role='sub')
            self.banner_title = label(role='widgetTitle')
            self.banner_body = label(role='sub')
            for widget in (self.banner_app, self.banner_title, self.banner_body):
                widget.setWordWrap(True)
                layout.addWidget(widget)
            self.banner_action = QtWidgets.QPushButton(settings_text('Open', 'Abrir'))
            self.banner_action.clicked.connect(lambda: self.invoke(self.banner_identifier))
            layout.addWidget(self.banner_action)
            self.banner_timer = QtCore.QTimer(self)
            self.banner_timer.setSingleShot(True)
            self.banner_timer.timeout.connect(self.banner.hide)
        name, title, body, _ = message
        self.banner_identifier = identifier
        self.banner_app.setText(name[:60])
        self.banner_title.setText(title)
        self.banner_body.setText(body[:180])
        self.banner_body.setVisible(bool(body))
        self.banner_action.setVisible(identifier in self.actions)
        self.banner.adjustSize()
        geometry = screen.geometry()
        self.banner.move(geometry.right() - self.banner.width() - 13, geometry.top() + 42)
        self.banner.show()
        self.banner_timer.start(5000)

    def set_quiet(self, quiet):
        self.settings.setValue('notifications/quiet', quiet)
        self.settings.sync()
        if quiet and self.banner:
            self.banner.hide()

    def show(self, geometry):
        if not self.dialog:
            self.dialog = QtWidgets.QDialog()
            self.dialog.setWindowTitle('One Shell Notifications')
            self.dialog.resize(390, 440)
            layout = QtWidgets.QVBoxLayout(self.dialog)
            layout.setContentsMargins(15, 15, 15, 15)
            layout.addWidget(label(settings_text('Notifications', 'Notificaciones'), 'heading'))
            self.quiet = QtWidgets.QCheckBox(settings_text('Do not disturb', 'No molestar'))
            self.quiet.toggled.connect(self.set_quiet)
            layout.addWidget(self.quiet)
            self.status = label(role='sub')
            layout.addWidget(self.status)
            self.items = QtWidgets.QListWidget()
            self.items.setWordWrap(True)
            layout.addWidget(self.items, 1)
            self.items.itemActivated.connect(lambda item: self.invoke(item.data(QtCore.Qt.ItemDataRole.UserRole)))
            self.clear_button = QtWidgets.QPushButton(settings_text('Clear all', 'Borrar todas'))
            self.clear_button.clicked.connect(self.clear)
            layout.addWidget(self.clear_button)
        self.dialog.move(geometry.x() + 24, geometry.y() + 48)
        self.settings.sync()
        with QtCore.QSignalBlocker(self.quiet):
            self.quiet.setChecked(self.settings.value('notifications/quiet', False, type=bool))
        self.refresh()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def refresh(self):
        count = len(self.messages)
        if self.button:
            description = settings_text(f'Notifications ({count})', f'Notificaciones ({count})')
            self.button.setToolTip(description)
            self.button.setAccessibleName(description)
        if not self.dialog:
            return
        self.status.setText(settings_text(f'{count} notifications', f'{count} notificaciones') if self.bus else
                            settings_text('Notifications service is unavailable.', 'El servicio de notificaciones no está disponible.'))
        self.clear_button.setEnabled(count > 0)
        self.items.clear()
        grouped = {}
        for identifier, notice in reversed(tuple(self.messages.items())):
            grouped.setdefault(notice[0] or 'One OS', []).append((identifier, notice))
        for name, notices in grouped.items():
            group = QtWidgets.QListWidgetItem(name)
            font = group.font()
            font.setBold(True)
            group.setFont(font)
            group.setFlags(QtCore.Qt.ItemFlag.NoItemFlags)
            self.items.addItem(group)
            for identifier, (_, title, body, time) in notices:
                details = time.toString('HH:mm')
                item = QtWidgets.QListWidgetItem(f'{title}\n{body}\n{details}' if body else f'{title}\n{details}')
                item.setData(QtCore.Qt.ItemDataRole.UserRole, identifier)
                if identifier in self.actions:
                    item.setToolTip(settings_text('Open with Enter', 'Abrir con Intro'))
                item.setSizeHint(QtCore.QSize(0, 76))
                self.items.addItem(item)

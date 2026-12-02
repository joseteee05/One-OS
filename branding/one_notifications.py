"""One Shell's session-local freedesktop notification center."""
from gi.repository import Gio, GLib
from PyQt6 import QtCore, QtWidgets

from silver_glass import label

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
        self.sequence = 0
        self.dialog = None
        self.button = None
        self.bus = None
        if app.platformName() != 'xcb':
            return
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

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.process_messages)
        self.timer.start(80)

    def process_messages(self):
        context = GLib.MainContext.default()
        for _ in range(12):
            if not context.pending():
                break
            context.iteration(False)

    def dispatch(self, bus, sender, path, interface, method, parameters, invocation):
        if method == 'GetCapabilities':
            invocation.return_value(GLib.Variant('(as)', (['body'],)))
        elif method == 'GetServerInformation':
            invocation.return_value(GLib.Variant('(ssss)', ('One Shell', 'iOne', '1.0', '1.2')))
        elif method == 'Notify':
            name, replace, _, title, body, _, _, _ = parameters.unpack()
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
            self.refresh()
        elif method == 'CloseNotification':
            identifier, = parameters.unpack()
            self.close_message(identifier, 3)
            invocation.return_value(GLib.Variant('()', ()))
            self.refresh()

    def close_message(self, identifier, reason):
        if self.messages.pop(identifier, None) is not None:
            self.bus.emit_signal(None, OBJECT, INTERFACE, 'NotificationClosed',
                                 GLib.Variant('(uu)', (identifier, reason)))

    def clear(self):
        for identifier in tuple(self.messages):
            self.close_message(identifier, 2)
        self.refresh()

    def show(self, geometry):
        if not self.dialog:
            self.dialog = QtWidgets.QDialog()
            self.dialog.setWindowTitle('One Shell Notifications')
            self.dialog.resize(390, 440)
            layout = QtWidgets.QVBoxLayout(self.dialog)
            layout.setContentsMargins(15, 15, 15, 15)
            layout.addWidget(label('Notifications', 'heading'))
            self.status = label(role='sub')
            layout.addWidget(self.status)
            self.items = QtWidgets.QListWidget()
            self.items.setWordWrap(True)
            layout.addWidget(self.items, 1)
            self.clear_button = QtWidgets.QPushButton('Clear All')
            self.clear_button.clicked.connect(self.clear)
            layout.addWidget(self.clear_button)
        self.dialog.move(geometry.x() + 24, geometry.y() + 48)
        self.refresh()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def refresh(self):
        count = len(self.messages)
        if self.button:
            description = f'Notifications ({count})'
            self.button.setToolTip(description)
            self.button.setAccessibleName(description)
        if not self.dialog:
            return
        self.status.setText(f'{count} notifications' if self.bus else 'Another notification service is active or D-Bus is unavailable.')
        self.clear_button.setEnabled(count > 0)
        self.items.clear()
        for name, title, body, time in reversed(tuple(self.messages.values())):
            details = f'{name} · {time.toString("HH:mm")}' if name else time.toString('HH:mm')
            item = QtWidgets.QListWidgetItem(f'{title}\n{body}\n{details}' if body else f'{title}\n{details}')
            item.setSizeHint(QtCore.QSize(0, 76))
            self.items.addItem(item)

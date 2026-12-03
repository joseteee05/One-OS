"""X11 titlebar gestures and window placement for One Shell."""
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from silver_glass import read_command


def zone_at(point, screen, edge=23):
    left = point.x() < screen.left() + edge
    right = point.x() > screen.right() - edge
    if not (left or right):
        return None
    vertical = -1 if point.y() < screen.top() + edge else 1 if point.y() > screen.bottom() - edge else 0
    return right, vertical


def target_area(work, right, vertical=0):
    return tile_area(work, int(right), 2, int(vertical > 0), 2 if vertical else 1)


def tile_area(work, column, columns, row=0, rows=1):
    left = work.width() * column // columns
    right = work.width() * (column + 1) // columns
    top = work.height() * row // rows
    bottom = work.height() * (row + 1) // rows
    return C.QRect(work.x() + left, work.y() + top, right - left, bottom - top)


def place_window(owner, identifier, area, activate=None):
    def resize():
        def positioned(extents):
            fields = extents.partition('=')[2].strip().split(', ')
            left, right, top, bottom = map(int, fields) if len(fields) == 4 and all(v.isdecimal() for v in fields) else (0, 0, 0, 0)
            geometry = f'0,{area.x()},{area.y()},{max(100, area.width() - left - right)},{max(100, area.height() - top - bottom)}'
            read_command(owner, ('wmctrl', '-ir', identifier, '-e', geometry), lambda _: activate() if activate else None)

        read_command(owner, ('xprop', '-id', identifier, '_NET_FRAME_EXTENTS'), positioned)

    read_command(owner, ('wmctrl', '-ir', identifier, '-b', 'remove,maximized_vert,maximized_horz'),
                 lambda _: C.QTimer.singleShot(60, resize))


def set_workspace_names(names):
    from Xlib import X, display
    connection = display.Display()
    try:
        root = connection.screen().root
        root.change_property(connection.intern_atom('_NET_DESKTOP_NAMES'), connection.intern_atom('UTF8_STRING'),
                             8, ('\0'.join(names) + '\0').encode(), X.PropModeReplace)
        connection.sync()
    finally:
        connection.close()


class SnapPreview:
    def __init__(self, app, work_area):
        from Xlib import X, display, error
        self.X, self.error = X, error
        self.app, self.work_area = app, work_area
        self.connection = display.Display()
        self.root = self.connection.screen().root
        self.active_atom = self.connection.intern_atom('_NET_ACTIVE_WINDOW')
        self.extents_atom = self.connection.intern_atom('_NET_FRAME_EXTENTS')
        self.pressed = False
        self.drag = self.target = None
        self.preview = W.QWidget(flags=(C.Qt.WindowType.Tool | C.Qt.WindowType.FramelessWindowHint |
                                        C.Qt.WindowType.X11BypassWindowManagerHint | C.Qt.WindowType.WindowTransparentForInput |
                                        C.Qt.WindowType.WindowDoesNotAcceptFocus))
        self.preview.setAttribute(C.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.preview.setWindowOpacity(.43)
        self.preview.setStyleSheet('background: #9e88da; border: 3px solid #e8ddff; border-radius: 12px;')
        self.timer = C.QTimer(app, interval=65)
        self.timer.timeout.connect(self.poll)
        self.timer.start()

    def titlebar_at(self, point):
        active = self.root.get_full_property(self.active_atom, self.X.AnyPropertyType)
        if not active or not active.value[0]:
            return None
        client = self.connection.create_resource_object('window', int(active.value[0]))
        frame = client.get_full_property(self.extents_atom, self.X.AnyPropertyType)
        if not frame or len(frame.value) != 4:
            return None
        position = self.root.translate_coords(client, 0, 0)
        geometry = client.get_geometry()
        top = frame.value[2]
        if (top >= 12 and position.y - top <= point.y() < position.y and
                position.x <= point.x() < position.x + geometry.width - 80):
            return f'{client.id:#x}'
        return None

    def poll(self):
        try:
            pointer = self.root.query_pointer()
            pressed = bool(pointer.mask & self.X.Button1Mask)
            point = G.QCursor.pos()
            if pressed and not self.pressed:
                identifier = self.titlebar_at(point)
                self.drag = (identifier, point) if identifier else None
            if pressed and self.drag and (point - self.drag[1]).manhattanLength() > 26:
                screen = self.app.screenAt(point)
                zone = zone_at(point, screen.geometry()) if screen else None
                self.target = target_area(self.work_area(screen), *zone) if zone else None
                if self.target:
                    self.preview.setGeometry(self.target.adjusted(6, 6, -6, -6))
                    self.preview.show()
                    self.preview.raise_()
                else:
                    self.preview.hide()
            if self.pressed and not pressed:
                self.preview.hide()
                if self.target is not None and self.drag is not None:
                    place_window(self.app, self.drag[0], self.target)
                self.drag = self.target = None
            self.pressed = pressed
        except (OSError, self.error.XError):
            self.preview.hide()
            self.drag = self.target = None

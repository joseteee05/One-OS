#!/usr/bin/python3
"""The native One Shell X11 session."""
import calendar
import os
from pathlib import Path
import shutil
import subprocess
import sys

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from gi.repository import Gio, GLib
from one_alarms import AlarmService
from one_clipboard import ClipboardHistory
from one_link import activate_devices
from one_notifications import Notifications
from one_display import connected_outputs
from one_windows import SnapPreview, place_window, set_workspace_names, tile_area
from one_system import apply_saved_keyboard, installer_command, kernel_arguments, launch_installer
from one_touchpad import restore_touchpads
from silver_glass import (ONE_BROWSER_DESKTOP, one_icon, appearance, apply_palette, asset, dark_appearance,
                          graphics_profile, icon_variant, label, has_compositor, one_browser_icon,
                          read_command, run_command, settings_text, wallpaper_path, watch_settings)

Qt = C.Qt
UI = Path(__file__).with_name('one-ui.py') if os.environ.get('ONEOS_PREFLIGHT') == '1' else '/usr/bin/one-ui'


def start(*args):
    try:
        log = None if os.environ.get('ONEOS_PREFLIGHT') == '1' else subprocess.DEVNULL
        return subprocess.Popen(args, start_new_session=True, stdout=log, stderr=log)
    except OSError:
        return None


def output(*args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=1).strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def tool(text, action, icon=None, role='barButton'):
    button = DockTile() if role == 'dockTile' else W.QToolButton()
    button.setObjectName(role)
    button.setAccessibleName(text)
    button.setToolTip(text)
    if icon:
        pixmap = one_icon(icon)
        if icon == 'oneos' and pixmap.isNull():
            pixmap = G.QIcon(str(asset('oneos-icon.svg')))
        button.setIcon(pixmap)
    else:
        button.setText(text)
    button.clicked.connect(action)
    return button


class DockTile(W.QToolButton):
    def __init__(self):
        super().__init__()
        self.base_size = 30
        self.reduce_motion = False
        self.animation = C.QVariantAnimation(self)
        self.animation.setDuration(95)
        self.animation.setEasingCurve(C.QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self.render_icon)

    def render_icon(self, size):
        self.setIconSize(C.QSize(size, size))

    def set_tile_size(self, size):
        self.setFixedSize(size, size)
        self.base_size = size * 4 // 5
        self.render_icon(self.base_size)

    def animate(self, target):
        self.animation.stop()
        if self.reduce_motion:
            self.render_icon(self.base_size)
            return
        self.animation.setStartValue(self.iconSize().width())
        self.animation.setEndValue(target)
        self.animation.start()

    def enterEvent(self, event):
        super().enterEvent(event)
        self.animate(self.width() * 9 // 10)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.animate(self.base_size)


class Wallpaper:
    def __init__(self):
        self.fallback = ''
        self.image = G.QPixmap()
        self.soft = G.QPixmap()
        self.geometry = C.QRect()
        self.path = ''

    def set_root_background(self):
        if not has_compositor() or not shutil.which('feh'):
            return
        image = C.QTemporaryFile()
        if image.open() and self.image.save(image, 'BMP'):
            image.close()
            app = W.QApplication.instance()
            read_command(app, ('feh', '--no-fehbg', '--bg-scale', image.fileName()), lambda _: image.remove())

    def load(self, path, fallback):
        if path == self.path:
            return
        self.path = path
        self.fallback = fallback
        self.image = G.QPixmap()
        self.soft = G.QPixmap()

    def resize(self, geometry, opaque):
        if geometry.size() != self.geometry.size():
            self.image = G.QPixmap()
            self.soft = G.QPixmap()
        self.geometry = geometry
        if self.image.isNull():
            for filename in dict.fromkeys((self.path, self.fallback)):
                reader = G.QImageReader(filename)
                dimensions = reader.size()
                if dimensions.isValid():
                    reader.setScaledSize(dimensions.scaled(geometry.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding))
                scaled = reader.read()
                if not scaled.isNull():
                    x = (scaled.width() - geometry.width()) // 2
                    y = (scaled.height() - geometry.height()) // 2
                    self.image = G.QPixmap.fromImage(scaled.copy(x, y, geometry.width(), geometry.height()))
                    self.set_root_background()
                    break
        if not opaque and os.environ.get('ONEOS_COMPOSITOR') != 'glx' and self.soft.isNull() and not self.image.isNull():
            self.soft = self.image.scaled(max(1, geometry.width() // 24), max(1, geometry.height() // 24),
                                          Qt.AspectRatioMode.IgnoreAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation)


class Desktop(W.QWidget):
    def __init__(self, wallpaper):
        flags = (Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint |
                 Qt.WindowType.WindowDoesNotAcceptFocus)
        if not has_compositor():
            flags |= Qt.WindowType.X11BypassWindowManagerHint
        super().__init__(flags=flags)
        self.wallpaper = wallpaper
        self.setWindowTitle('One Shell Desktop')
        if has_compositor():
            self.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDesktop)
            output('xprop', '-id', hex(int(self.winId())), '-f', '_NET_WM_WINDOW_TYPE', '32a',
                   '-set', '_NET_WM_WINDOW_TYPE', '_NET_WM_WINDOW_TYPE_DESKTOP')

    def paintEvent(self, event):
        painter = G.QPainter(self)
        painter.fillRect(self.rect(), G.QColor('#b9b4c4'))
        painter.drawPixmap(self.rect(), self.wallpaper.image)


class GlassSurface(W.QWidget):
    def __init__(self, wallpaper, radius, parent=None, flags=Qt.WindowType.Widget):
        super().__init__(parent, flags)
        self.wallpaper = wallpaper
        self.radius = radius
        self.dark = False
        self.reduce_transparency = False
        self.profile = 'silver'
        self.backing = G.QPixmap()
        self.appearance_key = None
        self.composited = os.environ.get('ONEOS_COMPOSITOR') == 'glx' and self.isWindow()
        if self.composited:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def outline(self, inset=0):
        rect = C.QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        outline = G.QPainterPath()
        outline.addRoundedRect(rect, self.radius, self.radius)
        return outline

    def resizeEvent(self, event):
        if self.isWindow() and not self.composited:
            self.setMask(G.QRegion(self.outline().toFillPolygon().toPolygon()))
        super().resizeEvent(event)

    def paintEvent(self, event):
        soft = self.wallpaper.soft
        origin = C.QPoint()
        if not self.composited and not self.reduce_transparency:
            origin = self.mapToGlobal(C.QPoint()) - self.wallpaper.geometry.topLeft()
        ratio = self.devicePixelRatioF()
        key = (self.size(), ratio, origin, soft.cacheKey(), self.dark, self.reduce_transparency, self.profile)
        if key != self.appearance_key:
            self.appearance_key = key
            self.backing = G.QPixmap(round(self.width() * ratio), round(self.height() * ratio))
            self.backing.setDevicePixelRatio(ratio)
            self.backing.fill(Qt.GlobalColor.transparent)
            self.draw_surface(origin, soft)
        painter = G.QPainter(self)
        painter.drawPixmap(0, 0, self.backing)

    def draw_surface(self, origin, soft):
        painter = G.QPainter(self.backing)
        painter.setRenderHint(G.QPainter.RenderHint.Antialiasing)
        painter.setClipPath(self.outline())
        if not self.composited and not self.reduce_transparency:
            painter.fillRect(self.rect(), G.QColor('#b9b4c4'))
            full = self.wallpaper.geometry
            if not soft.isNull() and not full.isEmpty():
                dx, dy = soft.width() / full.width(), soft.height() / full.height()
                source = C.QRectF(origin.x() * dx, origin.y() * dy, self.width() * dx, self.height() * dy)
                painter.setRenderHint(G.QPainter.RenderHint.SmoothPixmapTransform)
                painter.drawPixmap(C.QRectF(self.rect()), soft, source)
        tint = G.QLinearGradient(0, 0, 0, self.height())
        ultra = self.profile == 'ultra' and self.composited
        tint.setColorAt(0, G.QColor(37, 49, 80, 158 if ultra else 220) if self.dark
                        else G.QColor(251, 253, 255, 156 if ultra else 225))
        tint.setColorAt(1, G.QColor(15, 23, 45, 219 if ultra else 234) if self.dark
                        else G.QColor(213, 227, 255, 195 if ultra else 222))
        if self.reduce_transparency:
            painter.fillRect(self.rect(), G.QColor('#222d47' if self.dark else '#edf2fb'))
        else:
            painter.fillRect(self.rect(), tint)
        edge = G.QLinearGradient(0, 0, 0, self.height())
        edge.setColorAt(0, G.QColor('#91a4d5' if self.dark else '#ffffff'))
        edge.setColorAt(1, G.QColor('#4e6089' if self.dark else '#a6baf1'))
        painter.setPen(G.QPen(G.QBrush(edge), 1.2))
        painter.drawPath(self.outline(0.7))
        if not self.reduce_transparency:
            painter.setPen(G.QColor(126, 158, 255, 35) if self.dark else G.QColor(255, 255, 255, 100))
            painter.drawPath(self.outline(2.2))


class WidgetColumn(W.QWidget):
    def event(self, event):
        handled = super().event(event)
        if event.type() in (C.QEvent.Type.LayoutRequest, C.QEvent.Type.Resize, C.QEvent.Type.Show):
            shape = G.QRegion()
            for card in self.findChildren(GlassSurface, options=C.Qt.FindChildOption.FindDirectChildrenOnly):
                if not card.isHidden():
                    outline = G.QRegion(card.outline().toFillPolygon().toPolygon())
                    shape = shape.united(outline.translated(card.pos()))
            self.setMask(shape)
        return handled


class CalendarCard(GlassSurface):
    def __init__(self, wallpaper):
        super().__init__(wallpaper, 16)
        self.month = C.QDate.currentDate()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(3)
        row = W.QHBoxLayout()
        self.title = label(role='widgetTitle')
        row.addWidget(self.title, 1)
        for text, step, name in [('‹', -1, 'Previous month'), ('›', 1, 'Next month')]:
            button = tool(text, lambda checked=False, step=step: self.advance(step), role='calendarArrow')
            button.setAccessibleName(name)
            button.setToolTip(name)
            row.addWidget(button)
        layout.addLayout(row)
        grid = W.QGridLayout()
        grid.setSpacing(1)
        layout.addLayout(grid)
        locale = C.QLocale()
        first = locale.firstDayOfWeek().value
        for column in range(7):
            day = (first + column - 1) % 7 + 1
            header = label(locale.standaloneDayName(day, C.QLocale.FormatType.NarrowFormat), 'status')
            header.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(header, 0, column)
        self.days = []
        for index in range(42):
            day = label(role='status')
            day.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(day, 1 + index // 7, index % 7)
            self.days.append(day)
        self.first_weekday = first - 1
        self.update_days()

    def advance(self, step):
        self.month = self.month.addMonths(step)
        self.update_days()

    def update_days(self):
        locale = C.QLocale()
        today = C.QDate.currentDate()
        self.title.setText(locale.toString(self.month, 'MMMM yyyy'))
        weeks = calendar.Calendar(self.first_weekday).monthdayscalendar(self.month.year(), self.month.month())
        days = [day for week in weeks for day in week]
        for index, cell in enumerate(self.days):
            number = days[index] if index < len(days) else 0
            cell.setVisible(index < len(days))
            cell.setText(str(number) if number else '')
            now = number and C.QDate(self.month.year(), self.month.month(), number) == today
            cell.setStyleSheet('background: #7585b8; color: white; border-radius: 5px;' if now else '')


class SystemCard(GlassSurface):
    def __init__(self, wallpaper):
        super().__init__(wallpaper, 16)
        layout = W.QGridLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setHorizontalSpacing(8)
        layout.setVerticalSpacing(4)
        layout.addWidget(label('System', 'widgetTitle'), 0, 0, 1, 3)
        self.rows = []
        self.previous_cpu = None
        for row, name in enumerate(('CPU', 'Memory', 'Storage'), 1):
            layout.addWidget(label(name, 'status'), row, 0)
            bar = W.QProgressBar()
            bar.setTextVisible(False)
            bar.setFixedHeight(6)
            layout.addWidget(bar, row, 1)
            value = label('—', 'status')
            value.setAlignment(Qt.AlignmentFlag.AlignRight)
            layout.addWidget(value, row, 2)
            self.rows.append((bar, value))
        layout.setColumnStretch(1, 1)

    def cpu_usage(self):
        with Path('/proc/stat').open() as counters:
            ticks = [int(value) for value in counters.readline().split()[1:9]]
        total, idle = sum(ticks), sum(ticks[3:5])
        previous = self.previous_cpu
        self.previous_cpu = total, idle
        if previous is None or total <= previous[0]:
            return None
        return round(100 * (1 - (idle - previous[1]) / (total - previous[0])))

    def memory_usage(self):
        fields = {}
        for line in Path('/proc/meminfo').read_text().splitlines():
            key, value = line.split(':', 1)
            fields[key] = int(value.split()[0])
        return round(100 * (1 - fields['MemAvailable'] / fields['MemTotal']))

    def storage_usage(self):
        total, used, free = shutil.disk_usage(Path.home())
        return round(100 * used / total), f'{free / 2**30:.1f} GiB free'

    def refresh(self):
        for (bar, value), sample in zip(self.rows, (self.cpu_usage, self.memory_usage, self.storage_usage)):
            try:
                reading = sample()
            except (OSError, ValueError, KeyError, ZeroDivisionError):
                reading = None
            if isinstance(reading, tuple):
                percentage, text = reading
            else:
                percentage, text = reading or 0, f'{reading}%' if reading is not None else '—'
            bar.setValue(percentage)
            value.setText(text)


class MediaCard(GlassSurface):
    PLAYER = 'org.mpris.MediaPlayer2.Player'
    PATH = '/org/mpris/MediaPlayer2'

    def __init__(self, wallpaper):
        super().__init__(wallpaper, 16)
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        except GLib.Error:
            self.bus = None
        self.service = ''
        self.pending = False
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 7)
        layout.setSpacing(2)
        self.title = label('Media', 'widgetTitle')
        layout.addWidget(self.title)
        self.subtitle = label('No active player', 'sub')
        layout.addWidget(self.subtitle)
        controls = W.QHBoxLayout()
        self.buttons = []
        for method, name, icon in (
            ('Previous', 'Previous track', 'media-skip-backward'),
            ('PlayPause', 'Play or pause', 'media-playback-start'),
            ('Next', 'Next track', 'media-skip-forward'),
        ):
            button = tool(name, lambda checked=False, name=method: self.control(name), icon)
            controls.addWidget(button)
            self.buttons.append(button)
            button.setEnabled(False)
        layout.addLayout(controls)

    def call(self, service, path, interface, method, parameters, callback):
        def finish(bus, result, *_):
            try:
                reply = bus.call_finish(result).unpack()
            except GLib.Error:
                reply = ()
            callback(reply)

        self.bus.call(service, path, interface, method, parameters, None,
                      Gio.DBusCallFlags.NO_AUTO_START, 600, None, finish)

    def control(self, method):
        if self.service:
            self.call(self.service, self.PATH, self.PLAYER, method, None, lambda _: self.refresh())

    def refresh(self):
        if not self.bus or self.pending:
            return
        self.pending = True
        self.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                  'ListNames', None, self.update_service)

    def update_service(self, reply):
        names = reply[0] if reply else ()
        service = next((name for name in sorted(names) if name.startswith('org.mpris.MediaPlayer2.')), '')
        if service:
            self.call(service, self.PATH, 'org.freedesktop.DBus.Properties', 'GetAll',
                      GLib.Variant('(s)', (self.PLAYER,)),
                      lambda result: self.update_state(service, result[0]) if result else self.update_state('', {}))
        else:
            self.update_state('', {})

    def update_state(self, service, properties):
        self.pending = False
        self.service = service
        meta = properties.get('Metadata', {})
        title = meta.get('xesam:title') or 'Media'
        artists = ', '.join(meta.get('xesam:artist', []))
        status = properties.get('PlaybackStatus', 'No active player')
        self.title.setText(self.title.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight,
                                                               max(120, self.width() - 24)))
        self.subtitle.setText(self.subtitle.fontMetrics().elidedText(artists or status,
                                                                     Qt.TextElideMode.ElideRight,
                                                                     max(120, self.width() - 24)))
        playing = status == 'Playing'
        self.buttons[1].setIcon(G.QIcon.fromTheme('media-playback-pause' if playing else 'media-playback-start'))
        play_capability = 'CanPause' if playing else 'CanPlay'
        for button, capability in zip(self.buttons, ('CanGoPrevious', play_capability, 'CanGoNext')):
            button.setEnabled(properties.get('CanControl', False) and properties.get(capability, False))


class Shell:
    def __init__(self, app, *, live):
        self.app = app
        self.live = live
        self.settings = appearance()
        apply_palette(app, dark_appearance(self.settings),
                      self.settings.value('appearance/accent', '#6879df', type=str),
                      self.settings.value('appearance/text_scale', 100, type=int), icon_variant(self.settings))
        self.notifications = Notifications(app)
        if app.platformName() == 'xcb':
            self.alarms = AlarmService(app)
            if self.settings.value('link/enabled', False, type=bool):
                activate_devices()
        self.wallpaper = Wallpaper()
        self.desktop = Desktop(self.wallpaper)
        self.windows = [self.desktop]
        self.glass = []
        self.screen = None
        self.tasks = {}
        self.dock_commands = {}
        self.window_classes = {}
        self.window_connection = None
        self.window_notifier = None
        self.window_dirty = False
        self.focus_maximized = False
        self.power_state = None
        self.visible_outputs = set()
        self.display_query = None
        self.margins = None
        self.dock_entries = []
        self.known_windows = {}
        self.window_query = None
        self.window_refresh = C.QTimer(app, interval=45, singleShot=True)
        self.window_refresh.timeout.connect(self.refresh_windows)
        self.dock_timer = C.QTimer(app)
        self.dock_timer.setInterval(125)
        self.dock_timer.timeout.connect(self.update_dock_visibility)
        self.dock_alignment = 'center'
        self.clipboard_history = ClipboardHistory(app)
        self.init_bar(live)
        self.init_dock()
        self.init_widgets()
        self.preferences = None
        self.sync_appearance()
        self.select_screen()
        app.primaryScreenChanged.connect(lambda _: self.select_screen())
        app.screenAdded.connect(lambda _: C.QTimer.singleShot(350, self.screens_changed))
        app.screenRemoved.connect(lambda _: C.QTimer.singleShot(350, self.screens_changed))
        self.desktop.show()
        self.top.show()
        self.apply_layout()
        self.desktop.lower()
        if app.platformName() == 'xcb':
            try:
                from Xlib import X, display, error
                self.window_connection = display.Display()
                self.window_error = error.XError
                self.window_root = self.window_connection.screen().root
                self.window_atom_events = {
                    self.window_connection.intern_atom(name) for name in
                    ('_NET_CLIENT_LIST', '_NET_ACTIVE_WINDOW', '_NET_WM_NAME', 'WM_NAME', '_NET_WM_STATE')
                }
                self.window_root.change_attributes(event_mask=X.PropertyChangeMask)
                self.window_connection.flush()
                self.window_notifier = C.QSocketNotifier(self.window_connection.fileno(), C.QSocketNotifier.Type.Read, app)
                self.window_notifier.activated.connect(lambda *_: self.read_window_events())
            except (ImportError, OSError):
                pass
            apply_saved_keyboard(app)
            restore_touchpads(app, self.settings)
            C.QTimer.singleShot(800, self.restore_display_profiles)
            saved_names = self.settings.value('desktop/names', [], type=list)
            if saved_names:
                try:
                    set_workspace_names(saved_names)
                except (ImportError, OSError):
                    pass
            if os.environ.get('ONEOS_SAFE_GRAPHICS') != '1' and os.environ.get('ONEOS_PREFLIGHT') != '1':
                try:
                    self.snap_preview = SnapPreview(app, self.work_area)
                except (ImportError, OSError):
                    pass
            if os.environ.get('ONEOS_PREFLIGHT') != '1' and not self.settings.value('startup/welcomed', False, type=bool):
                C.QTimer.singleShot(800, lambda: self.open_ui('welcome', '--first-run'))
        self.clock_timer = C.QTimer(app)
        self.clock_timer.timeout.connect(self.tick)
        self.clock_timer.start(5000)
        self.tick()
        self.power_timer = C.QTimer(app, interval=30000)
        self.power_timer.timeout.connect(self.update_battery)
        self.power_timer.start()
        self.update_battery()
        self.stats_timer = C.QTimer(app)
        self.stats_timer.timeout.connect(self.refresh)
        self.stats_timer.start(2000)
        watch_settings(app, self.settings, self.sync_preferences)
        if not live and app.platformName() == 'xcb' and os.environ.get('ONEOS_PREFLIGHT') != '1':
            C.QTimer.singleShot(1000, self.start_user_apps)
            self.updates_timer = C.QTimer(app, interval=3 * 60 * 60 * 1000)
            self.updates_timer.timeout.connect(self.check_app_updates)
            self.updates_timer.start()
            C.QTimer.singleShot(90000, self.check_app_updates)
        self.refresh()
        self.refresh_windows()

    def start_user_apps(self):
        for identity in self.settings.value('desktop/startup_apps', [], type=list):
            entry = Gio.DesktopAppInfo.new(identity)
            if entry is not None and entry.should_show():
                try:
                    entry.launch([], None)
                except GLib.Error as error:
                    print(f'Could not start {identity}: {error}', file=sys.stderr)

    def panel(self, title, radius):
        flags = (Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint |
                 Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        window = GlassSurface(self.wallpaper, radius, flags=flags)
        window.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDock)
        window.setWindowTitle(title)
        # Older Qt XCB builds ignore the widget attribute when sending a frameless window's type.
        if self.app.platformName() == 'xcb':
            output('xprop', '-id', hex(int(window.winId())), '-f', '_NET_WM_WINDOW_TYPE', '32a',
                   '-set', '_NET_WM_WINDOW_TYPE', '_NET_WM_WINDOW_TYPE_DOCK')
        self.windows.append(window)
        self.glass.append(window)
        return window

    def popup_item(self, menu, name, action):
        menu.addAction(name).triggered.connect(action)

    def init_bar(self, live):
        self.top = self.panel('One Shell Taskbar', 14)
        row = W.QHBoxLayout(self.top)
        row.setContentsMargins(15, 2, 12, 2)
        row.setSpacing(5)
        self.bar_row = row
        brand = W.QPushButton('One OS')
        brand.setIcon(one_icon('welcome', 'oneos'))
        brand.setIconSize(C.QSize(19, 19))
        brand.setObjectName('brand')
        menu = W.QMenu(brand)
        self.popup_item(menu, settings_text('Welcome to One OS', 'Bienvenida'), lambda: self.open_ui('welcome'))
        self.popup_item(menu, settings_text('About One OS', 'Acerca de One OS'), lambda: self.open_ui('about'))
        self.popup_item(menu, settings_text('Settings', 'Ajustes'), lambda: self.open_ui('settings'))
        self.popup_item(menu, 'One Store', lambda: self.open_ui('store'))
        self.popup_item(menu, settings_text('Clock', 'Reloj'), lambda: self.open_ui('clock'))
        self.popup_item(menu, settings_text('Clipboard', 'Portapapeles'), lambda: self.clipboard_history.open(self.top))
        self.popup_item(menu, settings_text('Help', 'Ayuda'), lambda: self.open_ui('help'))
        if live and installer_command():
            self.popup_item(menu, settings_text('Install One OS', 'Instalar One OS'),
                            lambda: launch_installer(self.top))
        menu.addSeparator()
        if shutil.which('one-lock'):
            self.popup_item(menu, settings_text('Lock screen', 'Bloquear pantalla'), lambda: start('one-lock'))
        self.popup_item(menu, settings_text('Suspend', 'Suspender'), lambda: start('systemctl', 'suspend'))
        self.popup_item(menu, settings_text('Log out', 'Cerrar sesión'), self.app.quit)
        self.popup_item(menu, settings_text('Restart…', 'Reiniciar…'),
                        lambda: self.confirm_power('reboot', settings_text('Restart', 'Reiniciar')))
        self.popup_item(menu, settings_text('Shut down…', 'Apagar…'),
                        lambda: self.confirm_power('poweroff', settings_text('Shut down', 'Apagar')))
        brand.setMenu(menu)
        row.addWidget(brand)
        self.active_application = label(role='activeApplication')
        self.active_application.setMaximumWidth(190)
        self.active_application.hide()
        self.active_window = None
        row.addWidget(self.active_application)
        self.main_shortcuts = W.QWidget()
        shortcuts = W.QHBoxLayout(self.main_shortcuts)
        shortcuts.setContentsMargins(1, 0, 0, 0)
        shortcuts.setSpacing(3)
        for title, mode, icon in (
            (settings_text('Apps', 'Aplicaciones'), 'launcher', 'view-grid'),
            (settings_text('Files', 'Archivos'), 'files', 'system-file-manager'),
            ('One Store', 'store', 'system-software-install'),
            (settings_text('Settings', 'Ajustes'), 'settings', 'preferences-system'),
        ):
            button = tool(title, lambda checked=False, mode=mode: self.open_ui(mode), icon, 'taskbarShortcut')
            button.setText(title)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            shortcuts.addWidget(button)
        row.addWidget(self.main_shortcuts)
        self.search_shortcut = tool(settings_text('Search', 'Buscar'), lambda: self.open_ui('search'),
                                    'system-search', 'taskbarSearch')
        self.search_shortcut.setText(settings_text('Search', 'Buscar'))
        self.search_shortcut.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        row.addWidget(self.search_shortcut)
        self.task_group = W.QWidget()
        self.task_row = W.QHBoxLayout(self.task_group)
        self.task_row.setContentsMargins(0, 0, 0, 0)
        self.task_row.setSpacing(4)
        self.task_buttons = {}
        row.addWidget(self.task_group)
        row.addStretch()
        self.overview_shortcut = tool(settings_text('Windows', 'Ventanas'), self.window_menu,
                                      'preferences-system-windows', 'taskbarShortcut')
        self.overview_shortcut.setText(settings_text('Windows', 'Ventanas'))
        self.overview_shortcut.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        row.addWidget(self.overview_shortcut)
        notify = tool('Notifications', lambda: self.notifications.show(self.screen.geometry()), 'notifications')
        self.notifications.button = notify
        row.addWidget(notify)
        for name, icon, action in (
            (settings_text('Switch light or dark appearance', 'Cambiar tema claro u oscuro'),
             'preferences-desktop-theme', self.toggle_theme),
        ):
            row.addWidget(tool(name, action, icon))
        controls = tool(settings_text('Controls', 'Controles'), lambda: self.open_ui('controls'), 'controls',
                        'settingsShortcut')
        controls.setText(settings_text('Controls', 'Controles'))
        controls.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        row.addWidget(controls)
        self.battery = label(role='status')
        row.addWidget(self.battery)
        self.bar_clock = W.QToolButton(objectName='taskbarClock')
        self.bar_clock.setToolTip(settings_text('Calendar', 'Calendario'))
        self.bar_clock.clicked.connect(lambda: self.open_ui('calendar'))
        row.addWidget(self.bar_clock)

    def confirm_power(self, command, title):
        question = settings_text('Save your open work before continuing.', 'Guarda el trabajo abierto antes de continuar.')
        answer = W.QMessageBox.question(self.top, title, question, defaultButton=W.QMessageBox.StandardButton.No)
        if answer != W.QMessageBox.StandardButton.Yes:
            return

        def finish(text, ok):
            if not ok:
                message = settings_text('Could not complete the power action.', 'No se pudo completar la acción de energía.')
                W.QMessageBox.warning(self.top, title, text or message)

        run_command(self.app, ('systemctl', command), finish, timeout=10000)

    def init_dock(self):
        self.dock = self.panel('One Shell Dock', 19)
        self.dock_layout = W.QHBoxLayout(self.dock)
        self.dock_layout.setContentsMargins(11, 6, 11, 3)
        self.dock_layout.setSpacing(7)
        entries = [
            ('launcher', 'One Launcher', 'view-grid', (sys.executable, UI, 'launcher')),
            ('files', 'One Files', 'system-file-manager', (sys.executable, UI, 'files')),
            ('store', 'One Store', 'system-software-install', (sys.executable, UI, 'store')),
            ('settings', settings_text('Settings', 'Ajustes'), 'one-settings', (sys.executable, UI, 'settings')),
            ('notes', 'One Notes', 'accessories-text-editor', (sys.executable, UI, 'notes')),
            ('calendar', 'One Calendar', 'office-calendar', (sys.executable, UI, 'calendar')),
            ('monitor', 'One Monitor', 'utilities-system-monitor', (sys.executable, UI, 'monitor')),
        ]
        try:
            browser = Gio.DesktopAppInfo.new(ONE_BROWSER_DESKTOP)
        except TypeError:
            browser = None  # PyGObject raises for an absent desktop entry.
        self.browser_icon = one_browser_icon(browser)
        if browser and browser.get_filename():
            entries.append(('browser', browser.get_display_name(), 'internet-web-browser',
                            ('gio', 'launch', browser.get_filename())))
        else:
            browser_program = next((name for name in ('one-browser', 'firefox-esr', 'firefox', 'chromium')
                                    if shutil.which(name)), None)
            if browser_program:
                title = 'One Browser' if browser_program == 'one-browser' else settings_text('Browser', 'Navegador')
                entries.append(('browser', title, 'internet-web-browser', (browser_program,)))
        for key, name, icon, programs in (
            ('photos', 'Photos', 'image-x-generic', ('gwenview',)),
            ('music', 'Media player', 'multimedia-player', ('vlc', 'elisa')),
            ('terminal', 'Terminal', 'utilities-terminal', ('konsole', 'x-terminal-emulator')),
        ):
            program = next((name for name in programs if shutil.which(name)), None)
            if program:
                entries.append((key, name, icon, (program,)))
        if shutil.which('dolphin'):
            entries.append(('trash', 'Trash', 'user-trash', ('dolphin', 'trash:/')))
        for desktop in self.settings.value('dock/custom', [], type=list):
            app = Gio.DesktopAppInfo.new(desktop)
            if app and app.get_filename():
                entries.append((desktop, app.get_display_name(), 'application-x-executable',
                                ('gio', 'launch', app.get_filename())))
        hidden = set(self.settings.value('dock/hidden', [], type=list))
        for key, name, icon, command in entries:
            self.add_dock_tile(key, name, icon, command, hidden)

    def dock_icon(self, key, fallback='application-x-executable'):
        if key in ('browser', ONE_BROWSER_DESKTOP) and not self.browser_icon.isNull():
            return self.browser_icon
        return one_icon(key, fallback)

    def add_dock_tile(self, key, name, icon, command, hidden):
        self.dock_commands[key] = command
        cell = W.QVBoxLayout()
        cell.setSpacing(1)
        button = tool(name, lambda checked=False, key=key, cmd=command: self.launch(key, cmd),
                      icon, 'dockTile')
        button.setIcon(self.dock_icon(key, icon))
        button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        button.customContextMenuRequested.connect(
            lambda point, tile=button, key=key, command=command: self.dock_menu(tile, point, key, command))
        cell.addWidget(button)
        indicator = label('●', 'status')
        indicator.setFixedHeight(9)
        indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        indicator.setStyleSheet('color: transparent; font-size: 8px;')
        cell.addWidget(indicator)
        self.dock_layout.addLayout(cell)
        self.dock_entries.append((key, button, indicator))
        button.setHidden(key in hidden)
        indicator.setHidden(key in hidden)

    def dock_windows(self, key):
        aliases = {'store': ('discover',), 'browser': ('one-browser', 'onebrowser', 'firefox', 'chromium'), 'photos': ('gwenview',),
                   'music': ('elisa', 'vlc'), 'terminal': ('konsole', 'xterm'), 'trash': ('dolphin',)}
        app = self.tasks.get(key)
        preferred = key.removesuffix('.desktop').lower().split('.')[-1]
        return [(wid, title) for wid, (pid, title) in self.known_windows.items()
                if (app and pid == app.pid) or preferred in
                {name.split('.')[-1] for name in self.window_classes.get(wid, '').split('|')}
                or any(name in self.window_classes.get(wid, '') for name in aliases.get(key, ()))]

    def dock_menu(self, tile, point, key, command):
        menu = W.QMenu(tile)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.popup_item(menu, settings_text('Open or focus', 'Abrir o enfocar'), lambda: self.launch(key, command))
        self.popup_item(menu, settings_text('Open another window', 'Abrir otra ventana'), lambda: start(*command))
        if key != 'launcher':
            self.popup_item(menu, settings_text('Remove from Dock', 'Quitar del Dock'), lambda: self.hide_dock_item(key))
        for wid, title in self.dock_windows(key):
            self.popup_item(menu, title, lambda wid=wid: start('wmctrl', '-ia', wid))
        menu.popup(tile.mapToGlobal(point))

    def hide_dock_item(self, key):
        hidden = self.settings.value('dock/hidden', [], type=list)
        if key not in hidden:
            self.settings.setValue('dock/hidden', hidden + [key])
            self.settings.sync()
        self.sync_dock()

    def sync_dock(self):
        hidden = set(self.settings.value('dock/hidden', [], type=list))
        added = False
        for desktop in self.settings.value('dock/custom', [], type=list):
            if desktop not in self.dock_commands:
                app = Gio.DesktopAppInfo.new(desktop)
                if app and app.get_filename():
                    self.add_dock_tile(desktop, app.get_display_name(), 'application-x-executable',
                                       ('gio', 'launch', app.get_filename()), hidden)
                    added = True
        if not added and hidden == getattr(self, 'dock_hidden', None):
            return
        self.dock_hidden = hidden
        for key, tile, indicator in self.dock_entries:
            tile.setHidden(key in hidden)
            indicator.setHidden(key in hidden)
        self.dock.adjustSize()
        if self.screen:
            self.position_dock(self.screen.geometry())

    def init_widgets(self):
        flags = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool |
                 Qt.WindowType.WindowStaysOnBottomHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.widgets = WidgetColumn(flags=flags)
        self.widgets.setWindowTitle('One Shell Widgets')
        self.windows.append(self.widgets)
        self.widget_layout = W.QVBoxLayout(self.widgets)
        self.widget_layout.setContentsMargins(0, 0, 0, 0)
        self.widget_layout.setSpacing(8)
        self.greeting = label(role='greeting')
        self.date = label(role='sub')
        self.greeting_card = self.add_card(self.greeting, self.date)
        self.clock_face = label(role='clockFace')
        self.clock_card = self.add_card(self.clock_face)
        self.calendar = CalendarCard(self.wallpaper)
        self.system = SystemCard(self.wallpaper)
        self.media = MediaCard(self.wallpaper)
        for card in (self.calendar, self.system, self.media):
            self.widget_layout.addWidget(card)
            self.glass.append(card)

    def add_card(self, *children):
        card = GlassSurface(self.wallpaper, 16)
        layout = W.QVBoxLayout(card)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(3)
        for child in children:
            layout.addWidget(child)
        self.widget_layout.addWidget(card)
        self.glass.append(card)
        return card

    def sync_appearance(self):
        self.settings.sync()
        dark = dark_appearance(self.settings)
        accent = self.settings.value('appearance/accent', '#6879df', type=str)
        wallpaper = self.settings.value('appearance/wallpaper', '', type=str)
        opaque = self.settings.value('appearance/reduce_transparency', False, type=bool)
        still = self.settings.value('appearance/reduce_motion', False, type=bool)
        profile = graphics_profile(self.settings)
        variant = icon_variant(self.settings)
        lightweight = profile == 'essential'
        opaque = opaque or lightweight
        still = still or lightweight
        alignment = self.settings.value('dock/alignment', 'center', type=str)
        auto_hide = self.settings.value('dock/auto_hide', False, type=bool)
        layout = self.settings.value('desktop/layout', 'classic', type=str)
        classic = layout == 'classic'
        widgets_enabled = self.settings.value('desktop/widgets', False, type=bool)
        hover_enabled = self.settings.value('dock/hover_motion', True, type=bool)
        scale = self.settings.value('appearance/text_scale', 100, type=int)
        dock_max = self.settings.value('dock/hide_maximized', False, type=bool)
        preferences = dark, accent, wallpaper, opaque, still, alignment, auto_hide, widgets_enabled, hover_enabled, classic, scale, dock_max, profile, variant
        if preferences == self.preferences:
            return
        previous = self.preferences
        self.preferences = preferences
        self.dark = dark
        self.dock_alignment = alignment
        self.classic = classic
        original = os.environ.get('ONEOS_WALLPAPER')
        image = wallpaper_path(self.settings, dark)
        if original and not dark and not wallpaper:
            image = original
        fallback = wallpaper_path(self.settings, dark, custom=False)
        self.wallpaper.load(image, fallback)
        if self.screen:
            self.wallpaper.resize(self.screen.geometry(), opaque)
            self.desktop.update()
            self.place_bar(self.screen.geometry())
            self.position_dock(self.screen.geometry())
            self.apply_layout()
        if previous is None or previous[:2] != preferences[:2] or previous[10] != scale or previous[13] != variant:
            apply_palette(self.app, dark, accent, scale, variant)
            for key, icon_button, _ in self.dock_entries:
                icon_button.setIcon(self.dock_icon(key))
        if previous is None or previous[0] != dark:
            config = os.environ.get('ONEOS_WM_CONFIG')
            if config:
                try:
                    old, new = ('SilverGlass', 'SilverGlassDark') if dark else ('SilverGlassDark', 'SilverGlass')
                    path = Path(config)
                    contents = path.read_text()
                    updated = contents.replace(f'<name>{old}</name>', f'<name>{new}</name>', 1)
                    if updated != contents:
                        path.write_text(updated)
                        start('openbox', '--reconfigure')
                except OSError as error:
                    print(f'Could not apply the window theme: {error}', file=sys.stderr)
        for glass in self.glass:
            glass.dark = dark
            glass.reduce_transparency = opaque
            glass.profile = profile
            glass.update()
        for _, button, _ in self.dock_entries:
            button.reduce_motion = still or not hover_enabled
            if button.reduce_motion:
                button.animate(button.base_size)

    def apply_layout(self):
        auto_hide = self.preferences[6] or (self.preferences[11] and self.focus_maximized)
        self.widgets.setVisible(self.preferences[7])
        self.dock.setVisible(self.classic and not auto_hide)
        self.task_group.setVisible(not self.classic)
        self.main_shortcuts.setVisible(not self.classic)
        self.active_application.setVisible(self.classic and bool(self.active_application.text()))
        self.top.setWindowTitle('One Shell Top Bar' if self.classic else 'One Shell Taskbar')
        self.sync_margins()
        if self.classic and auto_hide:
            self.dock_timer.start()
        else:
            self.dock_timer.stop()

    def work_area(self, screen):
        top = 42 if self.classic else 0
        bottom = 0 if self.classic and (self.preferences[6] or self.preferences[11]) else 89 if self.classic else 72
        return screen.geometry().adjusted(0, top, 0, -bottom)

    def sync_margins(self):
        config = os.environ.get('ONEOS_WM_CONFIG')
        if not config or not self.screen:
            return
        margins = (42, 0 if (self.preferences[6] or self.preferences[11]) else 89) if self.classic else (0, 72)
        if margins == self.margins:
            return
        path = Path(config)
        try:
            previous = path.read_text()
            start_at = previous.index('<margins>')
            end = previous.index('</margins>', start_at) + len('</margins>')
            updated = previous[:start_at] + f'<margins><top>{margins[0]}</top><bottom>{margins[1]}</bottom></margins>' + previous[end:]
            if updated != previous:
                path.write_text(updated)
                start('openbox', '--reconfigure')
            self.margins = margins
        except (OSError, ValueError):
            return

    def select_screen(self):
        name = self.settings.value('desktop/panel_monitor', '', type=str)
        selected = next((screen for screen in self.app.screens() if screen.name() == name), self.app.primaryScreen())
        if self.screen is not selected:
            self.set_screen(selected)

    def screens_changed(self):
        self.select_screen()
        self.restore_display_profiles()

    def restore_display_profiles(self):
        if self.display_query is not None or not self.settings.value('display/remember', True, type=bool):
            return

        def done(data):
            self.display_query = None
            outputs = connected_outputs(data)
            new = {output.key for output in outputs} - self.visible_outputs
            self.visible_outputs = {output.key for output in outputs}
            for output in outputs:
                if output.key not in new:
                    continue
                stored = self.settings.value(f'display/profiles/{output.key}', [], type=list)
                mode = next((mode for mode in output.modes if [mode.resolution, mode.rate] == stored), None)
                if mode and mode != output.current:
                    start('xrandr', '--output', output.name, '--mode', mode.resolution, '--rate', mode.rate)

        self.display_query = read_command(self.app, ('xrandr', '--query', '--props'), done, timeout=5000)

    def check_app_updates(self):
        if not self.settings.value('notifications/app_updates', True, type=bool):
            return

        def flatpak(text):
            available = tuple(sorted(set(text.splitlines())))
            if available and available != getattr(self, 'reported_updates', ()):
                self.reported_updates = available
                self.notifications.publish('One Store', settings_text('Application updates available',
                                                                      'Hay actualizaciones de aplicaciones'),
                                           settings_text('Open Discover to review the available updates.',
                                                         'Abre Discover para revisar las actualizaciones.'),
                                           lambda: start('plasma-discover', '--mode', 'update'))

        read_command(self.app, ('flatpak', 'remote-ls', '--updates', '--cached', '--columns=application'),
                     flatpak, timeout=8000)

    def sync_idle(self):
        if self.app.platformName() != 'xcb' or os.environ.get('ONEOS_PREFLIGHT') == '1':
            return
        if self.live:
            if self.power_state != 'live':
                self.power_state = 'live'
                start('xset', 's', 'off')
                start('xset', '-dpms')
            return
        lock = self.settings.value('power/lock_minutes', 10, type=int)
        dim = self.settings.value('power/screen_minutes', 15, type=int)
        state = max(0, min(120, lock)) * 60, max(0, min(120, dim)) * 60
        if state != self.power_state:
            self.power_state = state
            start('xset', 's', str(state[0]), '0')
            start('xset', 'dpms', '0', '0', str(state[1]))

    def toggle_theme(self):
        self.settings.setValue('appearance/mode', 'light' if self.dark else 'dark')
        self.sync_appearance()

    def set_screen(self, screen):
        if self.screen:
            try:
                self.screen.geometryChanged.disconnect(self.place)
            except RuntimeError:
                pass
        self.screen = screen
        if screen:
            screen.geometryChanged.connect(self.place)
            self.place(screen.geometry())

    def place(self, geometry):
        self.wallpaper.resize(geometry, self.preferences[3])
        x, y, width, height = geometry.getRect()
        self.desktop.setGeometry(geometry)
        self.place_bar(geometry)
        self.sync_margins()
        size = min(56, max(32, (width - 100) // len(self.dock_entries) - 9))
        for _, button, _ in self.dock_entries:
            button.set_tile_size(size)
        self.dock.adjustSize()
        self.position_dock(geometry)
        self.calendar.setVisible(height >= 580)
        self.media.setVisible(height >= 740)
        for card, part in ((self.greeting_card, 8), (self.clock_card, 10),
                           (self.calendar, 21), (self.system, 12), (self.media, 12)):
            card.setMinimumHeight(min(215, height * part // 100))
        self.widgets.setFixedWidth(min(255, max(205, width * 15 // 100)))
        self.widgets.adjustSize()
        self.widgets.move(x + max(20, width // 48), y + max(45, height // 12))
        for window in self.windows:
            window.update()

    def place_bar(self, geometry):
        x, y, width, height = geometry.getRect()
        if self.classic:
            self.bar_row.setContentsMargins(8, 2, 9, 2)
            self.top.setGeometry(x + 8, y + 5, width - 16, 35)
        else:
            inset = 13
            bar_height = 55
            self.bar_row.setContentsMargins(12, 7, 12, 7)
            self.top.setGeometry(x + inset, y + height - bar_height - inset, width - 2 * inset, bar_height)
        detailed = width >= 1050
        style = Qt.ToolButtonStyle.ToolButtonTextBesideIcon if detailed else Qt.ToolButtonStyle.ToolButtonIconOnly
        for shortcut in (*self.main_shortcuts.findChildren(W.QToolButton), self.overview_shortcut, self.search_shortcut):
            shortcut.setToolButtonStyle(style)

    def position_dock(self, geometry):
        x, y, width, height = geometry.getRect()
        free = width - self.dock.width()
        if self.dock_alignment == 'left':
            offset = 13
        elif self.dock_alignment == 'right':
            offset = free - 13
        else:
            offset = free // 2
        self.dock.move(x + max(0, offset), y + height - self.dock.height() - 13)

    def update_dock_visibility(self):
        if self.screen is None:
            return
        cursor = G.QCursor.pos()
        geometry = self.screen.geometry()
        reveal = geometry.contains(cursor) and cursor.y() >= geometry.bottom() - 5
        staying = self.dock.isVisible() and self.dock.geometry().adjusted(-8, -8, 8, 20).contains(cursor)
        self.dock.setVisible(reveal or staying)

    def tick(self):
        now = C.QDateTime.currentDateTime()
        locale = C.QLocale()
        date_pattern = settings_text('ddd, MMM d', 'ddd d MMM')
        self.bar_clock.setText(locale.toString(now, date_pattern + '  HH:mm') if self.classic
                               else now.toString('HH:mm') + '\n' + locale.toString(now.date(), 'dd MMM'))
        self.date.setText(locale.toString(now.date(), date_pattern))
        self.clock_face.setText(now.toString('HH:mm'))
        hour = now.time().hour()
        if hour < 12:
            greeting = settings_text('Good morning', 'Buenos días')
        elif hour < 19:
            greeting = settings_text('Good afternoon', 'Buenas tardes')
        else:
            greeting = settings_text('Good evening', 'Buenas noches')
        self.greeting.setText(greeting)

    def update_battery(self):
        batteries = []
        for device in Path('/sys/class/power_supply').glob('*'):
            try:
                if (device / 'type').read_text().strip() == 'Battery':
                    batteries.append(int((device / 'capacity').read_text()))
            except (OSError, ValueError):
                continue
        self.battery.setVisible(bool(batteries))
        if batteries:
            percentage = round(sum(batteries) / len(batteries))
            self.battery.setText(f'{percentage}%')
            self.battery.setToolTip(settings_text('Battery charge', 'Carga de la batería'))

    @staticmethod
    def parse_windows(result):
        windows = {}
        for line in result.splitlines():
            fields = line.split(None, 4)
            if len(fields) == 5 and not fields[4].startswith(('One Shell ', 'One Window Overview')):
                wid, _, pid, _, title = fields
                if pid.isdecimal():
                    windows[wid] = int(pid), title
        return windows

    def sync_preferences(self):
        self.sync_appearance()
        self.sync_idle()
        self.sync_dock()
        self.select_screen()

    def refresh(self):
        if self.widgets.isVisible():
            self.system.refresh()
            if not self.media.isHidden():
                self.media.refresh()
        key = C.QDate.currentDate()
        if getattr(self, 'calendar_date', None) != key:
            self.calendar_date = key
            self.calendar.update_days()
        self.tasks = {key: task for key, task in self.tasks.items() if task.poll() is None}
        if self.window_notifier is None:
            self.refresh_windows()

    def read_window_events(self):
        while self.window_connection.pending_events():
            event = self.window_connection.next_event()
            if getattr(event, 'atom', None) in self.window_atom_events:
                self.window_dirty = True
        if self.window_dirty and not self.window_refresh.isActive():
            self.window_refresh.start()

    def refresh_windows(self):
        if self.window_query is None:
            self.window_dirty = False
            self.window_query = read_command(self.app, ('wmctrl', '-lp'), self.update_indicators)

    def update_indicators(self, result):
        self.window_query = None
        windows = self.parse_windows(result)
        self.window_classes = {wid: name for wid, name in self.window_classes.items() if wid in windows}
        if self.window_connection:
            from Xlib import X
            for wid in windows.keys() - self.window_classes.keys():
                try:
                    client = self.window_connection.create_resource_object('window', int(wid, 16))
                    names = client.get_wm_class() or ()
                    self.window_classes[wid] = '|'.join(name.casefold() for name in names)
                    client.change_attributes(event_mask=X.PropertyChangeMask)
                except (self.window_error, ValueError):
                    continue
            self.window_connection.flush()
            if self.window_notifier is not None:
                self.read_window_events()
        self.known_windows = windows
        if self.classic:
            if self.active_window is None:
                self.active_window = read_command(self.app, ('xprop', '-root', '_NET_ACTIVE_WINDOW'),
                                                  self.update_active_application)
        else:
            self.update_tasks(windows)
        for key, _, indicator in self.dock_entries:
            active = bool(self.dock_windows(key))
            color = ('#d4dbf0' if self.dark else '#626f9d') if active else 'transparent'
            style = f'color: {color}; font-size: 8px;'
            if indicator.styleSheet() != style:
                indicator.setStyleSheet(style)

    def update_active_application(self, result):
        self.active_window = None
        identifier = result.rsplit(' ', 1)[-1]
        title = ''
        normalized = ''
        try:
            normalized = f'{int(identifier, 16):#010x}'
        except ValueError:
            pass
        else:
            _, title = self.known_windows.get(normalized, (None, ''))
        self.active_application.setVisible(bool(title) and self.classic)
        self.active_application.setText(self.active_application.fontMetrics().elidedText(
            title, Qt.TextElideMode.ElideRight, self.active_application.maximumWidth()))

        if self.preferences[11] and normalized in self.known_windows:
            read_command(self.app, ('xprop', '-id', normalized, '_NET_WM_STATE'), self.update_maximized)
        elif self.focus_maximized:
            self.update_maximized('')

    def update_maximized(self, state):
        maximized = all(f'_NET_WM_STATE_MAXIMIZED_{dimension}' in state for dimension in ('HORZ', 'VERT'))
        if maximized != self.focus_maximized:
            self.focus_maximized = maximized
            self.apply_layout()

    def update_tasks(self, windows):
        available = tuple(windows.items())
        visible = dict(available[-3:]) if self.top.width() >= 1180 else dict(available[-1:])
        for wid in tuple(self.task_buttons):
            if wid not in visible:
                self.task_buttons.pop(wid).deleteLater()
        for wid, (_, title) in visible.items():
            if wid not in self.task_buttons:
                button = tool(title, lambda checked=False, wid=wid: start('wmctrl', '-ia', wid), role='runningTask')
                self.task_row.addWidget(button)
                self.task_buttons[wid] = button
            button = self.task_buttons[wid]
            button.setText(button.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, 112))
            button.setToolTip(title)
            button.setAccessibleName(title)

    def open_ui(self, mode, *arguments):
        self.launch(mode, (sys.executable, UI, mode, *arguments))

    def launch(self, key, command):
        windows = self.dock_windows(key)
        if windows:
            start('wmctrl', '-ia', windows[-1][0])
            return
        task = self.tasks.get(key)
        if task and task.poll() is None:
            read_command(self.app, ('wmctrl', '-lp'), lambda result: self.activate_task(task.pid, result))
            return
        task = start(*command)
        if task:
            self.tasks[key] = task

    def activate_task(self, process_id, result):
        for wid, (pid, _) in self.parse_windows(result).items():
            if pid == process_id:
                start('wmctrl', '-ia', wid)
                return

    def window_menu(self):
        if getattr(self, 'overview', None) and self.overview.isVisible():
            self.overview.activateWindow()
            return
        dialog = W.QDialog()
        self.overview = dialog
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.finished.connect(lambda: setattr(self, 'overview', None))
        dialog.setWindowTitle('One Window Overview')
        dialog.resize(625, 425)
        layout = W.QVBoxLayout(dialog)
        layout.setContentsMargins(17, 15, 17, 15)
        layout.addWidget(label(settings_text('Desktops', 'Escritorios'), 'heading'))
        workspaces = W.QHBoxLayout()
        layout.addLayout(workspaces)
        layout.addWidget(label(settings_text('Open windows', 'Ventanas abiertas'), 'widgetTitle'))
        only_current = W.QCheckBox(settings_text('Current desktop only', 'Solo escritorio actual'))
        layout.addWidget(only_current)
        windows = W.QListWidget()
        windows.setAccessibleName(settings_text('Open windows', 'Ventanas abiertas'))
        layout.addWidget(windows, 1)
        status = label(settings_text('Loading windows…', 'Cargando ventanas…'), 'sub')
        layout.addWidget(status)
        windows.itemActivated.connect(lambda item: self.activate_window(dialog, item))
        actions = W.QHBoxLayout()
        layout.addLayout(actions)
        for title, action in (
            (settings_text('Focus', 'Mostrar'), lambda item: self.activate_window(dialog, item)),
            (settings_text('Toggle always on top', 'Cambiar siempre visible'),
             lambda item: start('wmctrl', '-ir', item.data(Qt.ItemDataRole.UserRole), '-b', 'toggle,above')),
        ):
            button = W.QPushButton(title)
            button.setEnabled(False)
            windows.currentItemChanged.connect(lambda item, _, button=button: button.setEnabled(item is not None))
            button.clicked.connect(lambda checked=False, action=action: action(windows.currentItem()))
            actions.addWidget(button)
        place = W.QPushButton(settings_text('Place window', 'Colocar ventana'))
        place.setEnabled(False)
        windows.currentItemChanged.connect(lambda item, _: place.setEnabled(item is not None))
        destinations = W.QMenu(place)
        for caption, options in (
            (settings_text('Halves', 'Mitades'), [(settings_text('Left', 'Izquierda'), (0, 2)),
                                                  (settings_text('Right', 'Derecha'), (1, 2))]),
            (settings_text('Thirds', 'Tercios'), [(settings_text('Left', 'Izquierda'), (0, 3)),
                                                  (settings_text('Center', 'Centro'), (1, 3)),
                                                  (settings_text('Right', 'Derecha'), (2, 3))]),
            (settings_text('Corners', 'Esquinas'), [
                (settings_text('Top left', 'Superior izquierda'), (0, 2, 0, 2)),
                (settings_text('Top right', 'Superior derecha'), (1, 2, 0, 2)),
                (settings_text('Bottom left', 'Inferior izquierda'), (0, 2, 1, 2)),
                (settings_text('Bottom right', 'Inferior derecha'), (1, 2, 1, 2)),
            ]),
        ):
            section = destinations.addMenu(caption)
            for name, position in options:
                self.popup_item(section, name,
                                lambda position=position: self.snap_window(dialog, windows.currentItem(), position))
        place.setMenu(destinations)
        actions.addWidget(place)
        move = W.QPushButton(settings_text('Move to desktop…', 'Mover a escritorio…'))
        move.setEnabled(False)
        windows.currentItemChanged.connect(lambda item, _: move.setEnabled(item is not None))
        actions.addWidget(move)

        def loaded(desktops):
            self.fill_workspaces(dialog, workspaces, desktops)
            rows = self.desktop_rows(desktops)
            current = next((index for index, active, _ in rows if active), '')
            move.clicked.connect(lambda: self.move_to_desktop(dialog, windows.currentItem(), rows))

            def refresh():
                read_command(dialog, ('wmctrl', '-lp'), lambda result: self.fill_windows(
                    windows, status, result, current if only_current.isChecked() else ''))

            only_current.toggled.connect(refresh)
            refresh()

        dialog.show()
        read_command(dialog, ('wmctrl', '-d'), loaded)

    @staticmethod
    def desktop_rows(result):
        rows = [line.split(None, 9) for line in result.splitlines()]
        return [(fields[0], fields[1] == '*', fields[9]) for fields in rows
                if len(fields) == 10 and fields[0].isdecimal()]

    def move_to_desktop(self, dialog, item, rows):
        if not item or not rows:
            return
        names = [name for _, _, name in rows]
        chosen, accepted = W.QInputDialog.getItem(dialog, settings_text('Move window', 'Mover ventana'),
                                                  settings_text('Desktop', 'Escritorio'), names, editable=False)
        if accepted:
            start('wmctrl', '-ir', item.data(Qt.ItemDataRole.UserRole), '-t', rows[names.index(chosen)][0])
            dialog.close()

    def rename_workspace(self, dialog, index, rows):
        names = [name for _, _, name in rows]
        position = next(i for i, row in enumerate(rows) if row[0] == index)
        chosen, accepted = W.QInputDialog.getText(dialog, settings_text('Rename desktop', 'Renombrar escritorio'),
                                                  settings_text('Name', 'Nombre'), text=names[position])
        choice = chosen.strip()[:48]
        if accepted and choice and choice not in names:
            names[position] = choice
            try:
                set_workspace_names(names)
            except (OSError, ImportError) as error:
                W.QMessageBox.warning(dialog, settings_text('Desktops', 'Escritorios'), str(error))
                return
            self.settings.setValue('desktop/names', names)
            self.settings.sync()
            dialog.close()

    def fill_workspaces(self, dialog, workspaces, result):
        rows = self.desktop_rows(result)
        for index, active, name in rows:
            button = W.QToolButton(text=name)
            button.setCheckable(True)
            button.setChecked(active)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setIcon(G.QIcon(self.wallpaper.image.scaled(90, 43, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)))
            button.setIconSize(C.QSize(90, 43))
            button.clicked.connect(lambda checked=False, index=index: self.switch_workspace(dialog, index))
            button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            button.customContextMenuRequested.connect(lambda _, index=index: self.rename_workspace(dialog, index, rows))
            workspaces.addWidget(button, 1)

    def fill_windows(self, windows, status, result, desktop=''):
        windows.clear()
        if desktop:
            result = '\n'.join(line for line in result.splitlines() if
                               len(line.split(None, 2)) == 3 and line.split(None, 2)[1] in (desktop, '-1'))
        for wid, (_, title) in self.parse_windows(result).items():
            name = self.window_classes.get(wid, '').split('|')[0]
            icon = G.QIcon.fromTheme(name)
            item = W.QListWidgetItem(icon if not icon.isNull() else one_icon('windows'), title, windows)
            item.setData(Qt.ItemDataRole.UserRole, wid)
        if windows.count():
            windows.setCurrentRow(0)
            status.hide()
        else:
            status.setText(settings_text('No application windows are open.', 'No hay ventanas de aplicaciones abiertas.'))

    def switch_workspace(self, dialog, index):
        start('wmctrl', '-s', index)
        dialog.close()

    def activate_window(self, dialog, item):
        if item:
            dialog.close()
            start('wmctrl', '-ia', item.data(Qt.ItemDataRole.UserRole))

    def snap_window(self, dialog, item, position):
        if not item:
            return
        window = item.data(Qt.ItemDataRole.UserRole)
        dialog.close()
        place_window(self.app, window, tile_area(self.work_area(self.screen), *position),
                     lambda: start('wmctrl', '-ia', window))

    def ready(self, live_check):
        expected = [self.desktop, self.top]
        if self.classic and not self.preferences[6]:
            expected.append(self.dock)
        if self.preferences[7]:
            expected.append(self.widgets)
        names = [window.windowTitle() for window in expected]
        if not all(window.isVisible() for window in expected) or not output('wmctrl', '-m'):
            return False
        if not all('IsViewable' in output('xwininfo', '-name', name) for name in names):
            return False
        if live_check:
            if not getattr(self, 'ci_welcome_seen', False):
                welcome = settings_text('Welcome to One OS', 'Bienvenida a One OS')
                if 'IsViewable' not in output('xwininfo', '-name', welcome):
                    return False
                print('One OS CI: first-run Welcome mapped', flush=True)
                self.ci_welcome_seen = True
            title = settings_text('One Settings', 'Ajustes')
            if 'IsViewable' not in output('xwininfo', '-name', title):
                if 'settings' not in self.tasks:
                    self.open_ui('settings')
                return False
            if not getattr(self, 'ci_installer_started', False):
                if not Path('/sys/class/block/vda').exists():
                    return False
                print('One OS CI: Settings mapped and disposable disk detected; opening Calamares', flush=True)
                self.ci_installer_started = True
                launch_installer(self.top)
                return False
            for line in output('wmctrl', '-lx').splitlines():
                fields = line.split(None, 4)
                if len(fields) >= 3 and 'calamares' in fields[2].casefold():
                    if 'IsViewable' in output('xwininfo', '-id', fields[0]):
                        print('One OS CI: Calamares window mapped', flush=True)
                        break
            else:
                return False
        (Path.home() / '.oneos-shell-ready').touch()
        return True


def main():
    app = W.QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName('One Shell')
    G.QIcon.setThemeName('breeze')
    G.QIcon.setFallbackThemeName('hicolor')
    arguments = kernel_arguments()
    shell = Shell(app, live='boot=live' in arguments)
    if os.environ.get('ONEOS_PREFLIGHT') == '1' or 'oneos-ci' in arguments:
        health = C.QTimer(app)

        def verify_session():
            if shell.ready(live_check='oneos-ci' in arguments):
                health.stop()

        health.timeout.connect(verify_session)
        health.start(1500)
    if os.environ.get('ONEOS_SMOKE_TEST') == '1':
        C.QTimer.singleShot(300, app.quit)
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())

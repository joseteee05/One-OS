"""One UI's shared Silver Glass palette and controls."""
import os
import re
from pathlib import Path
from functools import lru_cache

from PyQt6 import QtCore, QtGui, QtSvg, QtWidgets, sip
from one_locale import CATALAN

WALLPAPER = '/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg'
ONE_BROWSER_DESKTOP = 'com.ione.onebrowser.desktop'


def settings_text(english, spanish):
    language = QtCore.QLocale().language()
    if language == QtCore.QLocale.Language.Catalan:
        return CATALAN.get(english, english)
    return spanish if language == QtCore.QLocale.Language.Spanish else english


def watch_palette(app):
    """Apply shared appearance settings to windows that are already open."""
    settings = appearance()
    previous = None

    def refresh():
        nonlocal previous
        settings.sync()
        palette = (dark_appearance(settings), settings.value('appearance/accent', '#6879df', type=str),
                   settings.value('appearance/text_scale', 100, type=int), icon_variant(settings))
        if palette != previous:
            apply_palette(app, *palette)
            previous = palette

    watch_settings(app, settings, refresh)


def watch_settings(owner, settings, callback):
    path = Path(settings.fileName())
    watcher = QtCore.QFileSystemWatcher(owner)
    debounce = QtCore.QTimer(owner, interval=65, singleShot=True)
    clock = QtCore.QTimer(owner, interval=60000)

    def refresh():
        # QSettings writes atomically, so both a replaced file and a newly
        # created settings directory need their watches attached again.
        parent = next((part for part in path.parents if part.is_dir()), None)
        if parent is not None and str(parent) not in watcher.directories():
            if watcher.directories():
                watcher.removePaths(watcher.directories())
            watcher.addPath(str(parent))
        if path.is_file() and str(path) not in watcher.files():
            watcher.addPath(str(path))
        callback()

    watcher.fileChanged.connect(lambda _: debounce.start())
    watcher.directoryChanged.connect(lambda _: debounce.start())
    debounce.timeout.connect(refresh)
    clock.timeout.connect(refresh)
    clock.start()
    refresh()


def build_label():
    bundled = Path(__file__).with_name('oneos-release')
    source = bundled if bundled.is_file() else Path('/etc/oneos-release')
    release = dict(line.split('=', 1) for line in source.read_text().splitlines() if '=' in line)
    version = f"One OS {release['ONEOS_VERSION']}"
    if release['ONEOS_CHANNEL'] == 'beta':
        version += f" Beta {release['ONEOS_BUILD']}/{release['ONEOS_BUILD_TOTAL']}"
    return version


def run_command(owner, command, callback, timeout=1500, *, input_data=None):
    """Deliver command output while its owner and the application are alive."""
    app = QtCore.QCoreApplication.instance()
    process = QtCore.QProcess(app)
    environment = QtCore.QProcessEnvironment.systemEnvironment()
    environment.insert('LC_ALL', 'C.UTF-8')
    process.setProcessEnvironment(environment)
    timer = QtCore.QTimer(process)
    timer.setSingleShot(True)
    timer.timeout.connect(process.kill)
    finished = False

    def cleanup():
        nonlocal finished
        finished = True
        timer.stop()
        for connection in lifecycle:
            QtCore.QObject.disconnect(connection)

    def finish(success):
        if finished or sip.isdeleted(process):
            return
        cleanup()
        stream = process.readAllStandardOutput() if success else process.readAllStandardError()
        output = bytes(stream).decode(errors='replace').strip()
        process.deleteLater()
        callback(output, success)

    def cancel():
        if finished or sip.isdeleted(process):
            return
        cleanup()
        if process.state() != QtCore.QProcess.ProcessState.NotRunning:
            process.kill()
            process.waitForFinished(1000)
        process.deleteLater()

    def on_error(error):
        if error == QtCore.QProcess.ProcessError.FailedToStart:
            finish(False)

    lifecycle = (owner.destroyed.connect(cancel), app.aboutToQuit.connect(cancel))
    process.finished.connect(lambda code, status: finish(code == 0 and status == QtCore.QProcess.ExitStatus.NormalExit))
    process.errorOccurred.connect(on_error)
    if input_data is not None:
        def send_input():
            process.write(input_data)
            process.closeWriteChannel()

        process.started.connect(send_input)
    if timeout:
        timer.start(timeout)
    process.start(command[0], list(command[1:]))
    return process


def read_command(owner, command, callback, timeout=1500):
    return run_command(owner, command, lambda text, success: callback(text if success else ''), timeout)


def appearance():
    return QtCore.QSettings('iOne', 'One OS')


def has_compositor():
    return os.environ.get('ONEOS_COMPOSITOR') in ('glx', 'xrender')


def reduced_effect(settings, preference):
    return (graphics_profile(settings) == 'essential'
            or settings.value('appearance/' + preference, False, type=bool))


def graphics_profile(settings):
    profile = settings.value('appearance/graphics_profile', '', type=str)
    if profile in ('essential', 'silver', 'ultra'):
        return profile
    return 'essential' if settings.value('appearance/lightweight', False, type=bool) else 'silver'


def icon_variant(settings):
    variant = settings.value('appearance/icons', '', type=str)
    if variant in ('Standard', 'Dark', 'Clear', 'Tinted', 'Monochrome'):
        return variant
    return 'Dark' if dark_appearance(settings) else 'Standard'


def appearance_mode(settings):
    return settings.value('appearance/mode', 'dark' if settings.value('dark', False, type=bool) else 'light')


def dark_appearance(settings):
    mode = appearance_mode(settings)
    return mode == 'dark' or (mode == 'auto' and not 7 <= QtCore.QTime.currentTime().hour() < 19)


def wallpaper_path(settings, dark, *, custom=True):
    selected = settings.value('appearance/wallpaper', '', type=str) if custom else ''
    if selected and Path(selected).is_file():
        return selected
    painted = asset('silver-dark.jpg' if dark else 'silver-light.jpg')
    if painted.is_file():
        return str(painted)
    if dark:
        return str(asset('oneos-dark.svg'))
    return str(Path(__file__).with_name('oneos.svg')) if Path(__file__).with_name('oneos.svg').is_file() else WALLPAPER


def apply_palette(app, dark, accent='#6879df', scale=100, variant=None):
    if not QtGui.QColor(accent).isValid():
        accent = '#6879df'
    accent_color = QtGui.QColor(accent)
    action = accent_color.darker(151).name()
    action_hover = accent_color.darker(127).name()
    ink = '#eef2ff' if dark else '#17213c'
    secondary = '#b0bdda' if dark else '#54617d'
    surface = '#131c30' if dark else '#edf2fb'
    highlight = '#304266' if dark else '#ffffff'
    lowlight = '#23314e' if dark else '#e7eefb'
    edge = '#3a4b70' if dark else '#cbd7ed'
    selection = '#354b7a' if dark else '#dce7ff'
    pane = '#1c2943' if dark else '#f9fbff'
    rails = '#17223a' if dark else '#e4ecfa'
    hero_edge = '#647dac' if dark else '#7087bd'
    hero_fill = ('qlineargradient(x1:0,y1:1,x2:1,y2:0,stop:0 #14213c,stop:.58 #28436f,stop:1 #594e9b)'
                 if dark else
                 'qlineargradient(x1:0,y1:1,x2:1,y2:0,stop:0 #203658,stop:.56 #3a5691,stop:1 #6556a4)')
    if app.style().objectName() != 'fusion':
        app.setStyle('Fusion')
    root = os.environ.get('ONEOS_ICON_DIR')
    if root and root not in QtGui.QIcon.themeSearchPaths():
        QtGui.QIcon.setThemeSearchPaths([root, *QtGui.QIcon.themeSearchPaths()])
    QtGui.QIcon.setThemeName('OneIcons' + (variant or ('Dark' if dark else 'Standard')))
    QtGui.QIcon.setFallbackThemeName('hicolor')
    palette = app.palette()
    palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor(surface))
    palette.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor(pane))
    palette.setColor(QtGui.QPalette.ColorRole.AlternateBase, QtGui.QColor(rails))
    palette.setColor(QtGui.QPalette.ColorRole.Button, QtGui.QColor(surface))
    palette.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.HighlightedText, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.Highlight, QtGui.QColor(selection))
    app.setPalette(palette)
    gradient = f'qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {highlight},stop:1 {lowlight})'
    stylesheet = f"""
        QWidget {{ font-family: "Inter", "Noto Sans", sans-serif; font-size: 13px; color: {ink}; }}
        QMainWindow, QDialog {{ background: {surface}; }}
        QFrame#windowSurface {{ background: {surface}; border: 1px solid {edge}; border-radius: 15px; }}

        QFrame#card {{ background: {pane}; border: 1px solid {edge}; border-radius: 15px; }}
        QFrame#sidebar {{ background: {rails}; border: 1px solid {edge}; border-radius: 14px; }}
        QFrame#settingsHeader {{
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {pane},stop:1 {selection});
            border: 1px solid {edge}; border-radius: 15px;
        }}
        QFrame#featureSurface {{ background: {hero_fill}; border: 1px solid {hero_edge}; border-radius: 18px; }}
        QLabel#featureTitle {{ color: #ffffff; font-size: 30px; font-weight: 720; }}
        QLabel#featureDetail {{ color: #dce8ff; font-size: 13px; }}
        QFrame#settingsProfile {{ background: {pane}; border: 1px solid {edge}; border-radius: 11px; }}
        QFrame#toolbarSurface {{ background: {rails}; border: 1px solid {edge}; border-radius: 12px; }}
        QFrame#contentWell {{ background: {pane}; border: 1px solid {edge}; border-radius: 15px; }}
        QFrame#footerSurface {{ background: {rails}; border: 1px solid {edge}; border-radius: 11px; }}
        QLabel#metric {{ font-size: 23px; font-weight: 620; }}
        QCheckBox {{ spacing: 8px; padding: 4px 0; }}
        QTextBrowser, QPlainTextEdit {{
            background: {pane}; border: 1px solid {edge}; border-radius: 10px; padding: 5px;
        }}
        QLabel#heading {{ font-size: 25px; font-weight: 700; }}
        QLabel#sectionName {{ font-size: 12px; color: {secondary}; font-weight: 650; }}
        QLabel#heroTitle {{ font-size: 47px; font-weight: 700; }}
        QLabel#sub, QLabel#status {{ color: {secondary}; }}
        QLabel#status {{ font-size: 11px; }}
        QLabel#activeApplication {{ font-weight: 650; margin-left: 5px; }}
        QLabel#widgetTitle {{ font-weight: 650; font-size: 15px; }}
        QLabel#greeting {{ font-weight: 650; font-size: 18px; }}
        QLabel#clockFace {{ font-size: 39px; font-weight: 300; }}
        QPushButton, QToolButton, QComboBox {{
            background: {gradient}; border: 1px solid {edge}; border-radius: 10px; padding: 6px 10px;
        }}
        QPushButton:hover, QToolButton:hover, QComboBox:hover {{ background: {highlight}; }}
        QPushButton:pressed, QToolButton:checked, QPushButton:checked {{ background: {selection}; }}
        QPushButton:disabled, QToolButton:disabled {{ color: {secondary}; }}
        QPushButton#primary {{ background: {action}; color: white; border-color: {action}; font-weight: 650; }}
        QPushButton#primary:hover {{ background: {action_hover}; }}
        QPushButton#shortcutTile {{ text-align: left; min-height: 39px; padding: 8px 11px; font-weight: 620; }}
        QToolButton#welcomeShortcut {{ min-height: 65px; font-weight: 620; }}
        QToolButton#barButton, QPushButton#barButton, QToolButton#calendarArrow {{
            background: transparent; padding: 2px 6px; border: 1px solid transparent; border-radius: 7px;
        }}
        QPushButton#brand {{ background: {selection}; border: 1px solid {edge}; border-radius: 10px;
                             padding: 6px 9px; font-weight: 700; }}
        QToolButton#taskbarShortcut, QToolButton#taskbarClock {{
            background: transparent; border: 1px solid transparent; border-radius: 9px; padding: 5px 6px;
        }}
        QToolButton#taskbarShortcut:hover, QToolButton#taskbarClock:hover {{
            background: {highlight}; border-color: {edge};
        }}
        QToolButton#taskbarSearch {{ background: {pane}; border: 1px solid {edge};
                                    border-radius: 11px; padding: 5px 9px; color: {secondary}; }}
        QToolButton#runningTask {{ background: {pane}; border-radius: 7px;
                                   border-bottom: 2px solid {accent}; padding: 4px 7px; }}
        QToolButton#runningTask:hover {{ background: {selection}; }}
        QToolButton#taskbarClock {{ text-align: center; font-size: 11px; }}
        QPushButton#brand::menu-indicator {{ width: 0px; }}
        QToolButton#barButton:hover, QPushButton#barButton:hover, QPushButton#brand:hover,
        QToolButton#calendarArrow:hover {{ background: {highlight}; }}
        QToolButton#settingsShortcut {{ background: {selection}; border-radius: 8px; padding: 2px 8px; font-weight: 650; }}
        QToolButton#settingsShortcut:hover {{ background: {highlight}; }}
        QToolButton#settingsNavArrow {{ min-width: 19px; font-size: 17px; padding: 0 4px; }}
        QToolButton#closeWindow, QToolButton#minimizeWindow, QToolButton#maximizeWindow {{
            border: 1px solid transparent; background: transparent; border-radius: 6px; padding: 0;
        }}
        QToolButton#minimizeWindow:hover, QToolButton#maximizeWindow:hover {{ background: {selection}; }}
        QToolButton#closeWindow:hover {{ background: #b94152; color: white; }}
        QToolButton:focus, QPushButton:focus, QLineEdit:focus, QComboBox:focus,
        QListWidget:focus, QTreeView:focus, QPlainTextEdit:focus {{
            border: 2px solid {accent};
        }}
        QTabWidget::pane {{ background: {pane}; border: 1px solid {edge}; border-radius: 12px; top: -1px; }}
        QTabBar::tab {{ background: {rails}; color: {secondary}; border: 1px solid {edge};
                        border-radius: 8px; padding: 8px 11px; margin: 0 3px 4px 0; }}
        QTabBar::tab:hover {{ background: {highlight}; color: {ink}; }}
        QTabBar::tab:selected {{ background: {selection}; color: {ink}; font-weight: 650; }}
        QTabBar#fileTabs::tab {{
            color: {secondary}; background: {surface}; border: 1px solid {edge};
            border-radius: 8px; padding: 6px 12px; margin-right: 3px;
        }}
        QTabBar#fileTabs::tab:selected {{ color: {ink}; background: {selection}; border-bottom: 2px solid {accent}; }}
        QListWidget#places::item:selected {{ background: {selection}; color: {ink}; }}
        QScrollBar:vertical {{ border: 0; background: transparent; width: 9px; margin: 3px 1px; }}
        QScrollBar:horizontal {{ border: 0; background: transparent; height: 9px; margin: 1px 3px; }}
        QScrollBar::handle {{ background: {selection}; border-radius: 3px; min-height: 20px; min-width: 20px; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
        QComboBox {{ combobox-popup: 0; }}
        QComboBox::drop-down {{ border: none; width: 17px; }}
        QComboBox QAbstractItemView {{ background: {surface}; color: {ink};
            selection-background-color: {selection}; selection-color: {ink}; }}
        QComboBox QAbstractItemView::item:selected {{ background: {selection}; color: {ink}; }}
        QToolButton#dockTile {{ background: transparent; border: 1px solid transparent; padding: 0; border-radius: 13px; }}
        QToolButton#dockTile:hover {{ background: {selection}; border-color: {edge}; }}
        QLineEdit, QTextEdit, QListWidget, QListView, QTreeView {{
            background: {pane}; border: 1px solid {edge}; border-radius: 10px; padding: 5px;
            selection-background-color: {selection}; selection-color: {ink};
        }}
        QListWidget#appGrid, QListWidget#places, QListView#fileGrid {{ background: transparent; border: none; }}
        QListWidget#appGrid::item:selected, QListView#fileGrid::item:selected {{
            background: {selection}; color: {ink};
        }}
        QListWidget#places::item {{ min-height: 24px; padding: 3px 6px; }}
        QListWidget::item, QListView::item {{ padding: 4px; border-radius: 8px; }}
        QListWidget::item:hover, QListView::item:hover {{ background: {highlight}; }}
        QMenu {{ background: {pane}; border: 1px solid {edge}; padding: 5px; }}
        QMenu::item {{ padding: 7px 17px; }}
        QMenu::item:selected {{ background: {selection}; border-radius: 7px; }}
        QProgressBar {{ border: none; background: {lowlight}; border-radius: 3px; }}
        QProgressBar::chunk {{ border-radius: 3px; background: {accent}; }}
        QSlider::groove:horizontal {{ height: 6px; border-radius: 3px; background: {lowlight}; }}
        QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
        QSlider::handle:horizontal {{ width: 15px; margin: -5px 0; border-radius: 7px; background: {highlight}; border: 1px solid {edge}; }}
        QFrame#preview, QFrame#result {{ background: {pane}; border: 1px solid {edge}; border-radius: 13px; }}
        QListWidget#sections {{ background: transparent; border: 0; }}
        QListWidget#sections::item {{ min-height: 34px; padding-left: 8px; border-radius: 8px; }}
        QListWidget#sections::item:selected {{ background: {selection}; color: {ink};
                                            border-left: 3px solid {accent}; padding-left: 5px; }}
        QListWidget#sections::item:disabled {{ background: transparent; color: {secondary}; }}
        QListWidget#storeList::item {{ min-height: 43px; padding: 5px 8px; }}
        QListWidget#alarmList::item {{ min-height: 34px; padding: 6px 9px; }}
        QListWidget#storeList::item:selected {{ background: {selection}; color: {ink}; }}
        QLabel#filePreview {{ background: {pane}; border: 1px solid {edge}; border-radius: 13px; }}
        QScrollArea#settingsScroll, QWidget#settingsPage {{ background: transparent; border: none; }}
        QLabel#count {{ color: {secondary}; font-size: 11px; }}
        QHeaderView::section {{ padding: 5px; background: {surface}; border: 0; }}
        QToolTip {{ background: {highlight}; color: {ink}; border: 1px solid {edge}; padding: 4px; }}
    """
    scale = min(140, max(100, scale))
    if scale != 100:
        stylesheet = re.sub(r'(font-size: )(\d+)px', lambda match: match[1] + str(round(int(match[2]) * scale / 100)) + 'px', stylesheet)
    app.setStyleSheet(stylesheet)


def label(text='', role=''):
    widget = QtWidgets.QLabel(text)
    widget.setTextFormat(QtCore.Qt.TextFormat.PlainText)
    widget.setObjectName(role)
    return widget


def feature_banner(title, icon, detail=''):
    banner = QtWidgets.QFrame(objectName='featureSurface')
    row = QtWidgets.QHBoxLayout(banner)
    row.setContentsMargins(21, 14, 21, 14)
    row.setSpacing(15)
    artwork = label()
    artwork.setPixmap(one_icon(icon).pixmap(54, 54))
    row.addWidget(artwork)
    titles = QtWidgets.QVBoxLayout()
    titles.setSpacing(2)
    headline = label(title, 'featureTitle')
    headline.setWordWrap(True)
    titles.addWidget(headline)
    if detail:
        subtitle = label(detail, 'featureDetail')
        subtitle.setWordWrap(True)
        titles.addWidget(subtitle)
    row.addLayout(titles, 1)
    return banner


class ToggleSwitch(QtWidgets.QCheckBox):
    def __init__(self, title):
        super().__init__()
        self.setAccessibleName(title)
        self.setToolTip(title)
        self.setFixedSize(44, 26)

    def hitButton(self, position):
        return self.rect().contains(position)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        track = QtCore.QRectF(2, 3, 40, 20)
        dark = self.palette().color(QtGui.QPalette.ColorRole.Window).lightness() < 128
        active = self.isChecked()
        track_color = '#536fe2' if active else '#526386' if dark else '#c2cee6'
        if not self.isEnabled():
            painter.setOpacity(.55)
        painter.setPen(QtGui.QPen(QtGui.QColor('#889bca' if dark else '#9aafd7'), 1))
        painter.setBrush(QtGui.QColor(track_color))
        painter.drawRoundedRect(track, 10, 10)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor('#ffffff' if active or not dark else '#dae5ff'))
        painter.drawEllipse(QtCore.QRectF(25 if active else 5, 6, 14, 14))
        if self.hasFocus():
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            painter.setPen(QtGui.QPen(QtGui.QColor('#819aff' if dark else '#3f55be'), 1.4))
            painter.drawRoundedRect(track.adjusted(-1.5, -1.5, 1.5, 1.5), 11, 11)


def tile_icon(icon, size, dark):
    """Place a real application icon on a raised tile for the launcher grid."""
    pixmap = QtGui.QPixmap(size, size)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    gradient = QtGui.QLinearGradient(0, 0, 0, size)
    gradient.setColorAt(0, QtGui.QColor('#303f5e' if dark else '#ffffff'))
    gradient.setColorAt(1, QtGui.QColor('#19243e' if dark else '#dce6fa'))
    painter.setBrush(gradient)
    painter.setPen(QtGui.QColor('#516484' if dark else '#e1e9fa'))
    painter.drawRoundedRect(QtCore.QRectF(1, 1, size - 2, size - 2), 12, 12)
    margin = size // 5
    icon.paint(painter, QtCore.QRect(margin, margin, size - 2 * margin, size - 2 * margin))
    painter.end()
    return QtGui.QIcon(pixmap)


def asset(name):
    bundled = Path(__file__).parent / name
    return bundled if bundled.is_file() else Path('/usr/share/oneos') / name


def one_browser_icon(entry):
    filename = entry.get_filename() if entry else None
    if not filename:
        return QtGui.QIcon()
    # The One Browser package ships its own icon beside its desktop entry.
    return QtGui.QIcon(str(Path(filename).parent.parent / 'pixmaps/com.ione.onebrowser.png'))


CORE_ICONS = {
    'view-grid': 'launcher', 'system-file-manager': 'files', 'folder': 'files', 'folder-open': 'files',
    'system-software-install': 'store', 'one-settings': 'settings', 'preferences-system': 'settings',
    'accessories-text-editor': 'notes', 'office-calendar': 'calendar', 'accessories-calculator': 'calculator',
    'utilities-system-monitor': 'monitor', 'view-task': 'tasks', 'alarm-symbolic': 'focus',
    'clock': 'clock', 'help-contents': 'help', 'system-search': 'search',
    'go-home': 'home', 'oneos': 'welcome', 'help-about': 'about',
    'notifications': 'notifications', 'internet-web-browser': 'browser', 'image-x-generic': 'photos',
    'multimedia-player': 'music', 'audio-x-generic': 'music', 'video-x-generic': 'video',
    'utilities-terminal': 'terminal', 'user-trash': 'trash', 'camera-photo': 'camera',
    'x-office-document': 'documents', 'text-x-generic': 'documents', 'package-x-generic': 'archive',
    'drive-harddisk': 'disks', 'dialog-password': 'passwords', 'applications-games': 'gaming',
    'network-wireless': 'network', 'network-wired': 'network', 'audio-volume-high': 'sound',
    'preferences-system-windows': 'windows', 'system-users': 'users', 'bluetooth': 'bluetooth',
    'preferences-desktop-theme': 'appearance', 'preferences-desktop': 'desktop',
    'preferences-desktop-wallpaper': 'wallpaper', 'battery': 'power', 'preferences-desktop-privacy': 'privacy',
    'security-high': 'security', 'input-keyboard': 'keyboard', 'input-mouse': 'pointer',
    'preferences-desktop-accessibility': 'accessibility', 'preferences-desktop-locale': 'language',
    'preferences-system-time': 'clock', 'printer': 'printers', 'computer': 'devices',
    'system-software-update': 'updates', 'document-save': 'backup', 'video-display': 'desktop',
    'folder-download': 'downloads', 'folder-music': 'music', 'folder-pictures': 'photos',
    'folder-videos': 'video', 'folder-documents': 'documents', 'internet-mail': 'mail',
    'applications-other': 'launcher', 'application-x-executable': 'launcher', 'folder-desktop': 'desktop',
}


def one_icon(name, fallback=None):
    name = CORE_ICONS.get(name, name)
    if QtGui.QIcon.themeName() == 'OneIconsTinted' and re.fullmatch(r'[a-z-]+', name):
        accent = appearance().value('appearance/accent', '#6879df', type=str)
        if QtGui.QColor(accent).isValid():
            path = Path(os.environ.get('ONEOS_ICON_DIR', '/usr/share/icons')) / 'OneIconsTinted/scalable/apps' / f'oneos-{name}.svg'
            if path.is_file():
                return tinted_icon(path, accent)
    icon = QtGui.QIcon.fromTheme('oneos-' + name)
    if not icon.isNull():
        return icon
    filename = asset('icons/' + name + '.png')
    return QtGui.QIcon(str(filename)) if filename.is_file() else QtGui.QIcon.fromTheme(fallback or name)


@lru_cache(maxsize=128)
def tinted_icon(path, accent):
    color = QtGui.QColor(accent)
    shades = (color.lighter(178).name(), color.name(), color.darker(205).name())
    svg = path.read_text(encoding='utf-8')
    for default, shade in zip(('#f0eafa', '#b28ed9', '#3e275d'), shades):
        svg = svg.replace(default, shade)
    renderer = QtSvg.QSvgRenderer(QtCore.QByteArray(svg.encode()))
    pixmap = QtGui.QPixmap(256, 256)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QtGui.QIcon(pixmap)


class GlassArtwork(QtWidgets.QWidget):
    def __init__(self, path):
        super().__init__()
        self.artwork = QtGui.QPixmap(str(path))
        self.illustration = QtGui.QPixmap()
        self.last_area = QtCore.QSize()
        self.setMinimumWidth(94)

    def paintEvent(self, event):
        area = self.size().boundedTo(QtCore.QSize(265, 225))
        if area != self.last_area:
            self.last_area = area
            self.illustration = self.artwork.scaled(area, QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                                                   QtCore.Qt.TransformationMode.SmoothTransformation)
        painter = QtGui.QPainter(self)
        painter.drawPixmap((self.width() - self.illustration.width()) // 2,
                           (self.height() - self.illustration.height()) // 2, self.illustration)

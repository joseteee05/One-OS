"""One UI's shared Silver Glass palette and controls."""
import os
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets, sip

WALLPAPER = '/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg'


def settings_text(english, spanish):
    return spanish if QtCore.QLocale().language() == QtCore.QLocale.Language.Spanish else english


def build_label():
    bundled = Path(__file__).with_name('oneos-release')
    source = bundled if bundled.is_file() else Path('/etc/oneos-release')
    release = dict(line.split('=', 1) for line in source.read_text().splitlines() if '=' in line)
    return f"One OS {release['ONEOS_VERSION']} Beta {release['ONEOS_BUILD']}/{release['ONEOS_BUILD_TOTAL']}"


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
    return (settings.value('appearance/lightweight', False, type=bool)
            or settings.value('appearance/' + preference, False, type=bool))


def appearance_mode(settings):
    return settings.value('appearance/mode', 'dark' if settings.value('dark', False, type=bool) else 'light')


def dark_appearance(settings):
    mode = appearance_mode(settings)
    return mode == 'dark' or (mode == 'auto' and not 7 <= QtCore.QTime.currentTime().hour() < 19)


def wallpaper_path(settings, dark, *, custom=True):
    selected = settings.value('appearance/wallpaper', '', type=str) if custom else ''
    if selected and Path(selected).is_file():
        return selected
    if dark:
        return str(asset('oneos-dark.svg'))
    return str(Path(__file__).with_name('oneos.svg')) if Path(__file__).with_name('oneos.svg').is_file() else WALLPAPER


def apply_palette(app, dark, accent='#6879df'):

    if not QtGui.QColor(accent).isValid():
        accent = '#6879df'
    ink = '#f5f3f8' if dark else '#24212a'
    secondary = '#c4bfcc' if dark else '#5f596b'
    surface = '#25232c' if dark else '#eae8ef'
    highlight = '#3e3849' if dark else '#fcfbff'
    lowlight = '#25232d' if dark else '#e3dfea'
    edge = '#4d465b' if dark else '#ffffff'
    selection = '#504061' if dark else '#e6def2'
    pane = '#211e29' if dark else '#f7f5fa'
    if app.style().objectName() != 'fusion':
        app.setStyle('Fusion')
    QtGui.QIcon.setThemeName('breeze-dark' if dark else 'breeze')
    QtGui.QIcon.setFallbackThemeName('hicolor')
    palette = app.palette()
    palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor(surface))
    palette.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor(pane))
    palette.setColor(QtGui.QPalette.ColorRole.Button, QtGui.QColor(surface))
    palette.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.HighlightedText, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.Highlight, QtGui.QColor(selection))
    app.setPalette(palette)
    gradient = f'qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {highlight},stop:1 {lowlight})'
    glass_fill = 'rgba(30, 27, 38, 247)' if dark else 'rgba(247, 244, 252, 246)'
    app.setStyleSheet(f"""
        QWidget {{ font-family: "Inter", "Noto Sans", sans-serif; font-size: 13px; color: {ink}; }}
        QMainWindow, QDialog {{ background: {gradient}; }}
        QFrame#windowSurface {{ background: {gradient}; border: 1px solid {edge}; border-radius: 17px; }}
        QMainWindow#glassApp[translucentGlass="true"] {{ background: transparent; }}
        QFrame#windowSurface[translucentGlass="true"] {{ background: {glass_fill}; }}

        QFrame#card {{ background: {pane}; border: 1px solid {edge}; border-radius: 15px; }}
        QFrame#sidebar {{ background: {lowlight}; border: 1px solid {edge}; border-radius: 16px; }}
        QFrame#settingsHeader, QFrame#featureSurface {{
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {highlight},stop:1 {selection});
            border: 1px solid {edge}; border-radius: 16px;
        }}
        QLabel#metric {{ font-size: 23px; font-weight: 620; }}
        QCheckBox {{ spacing: 8px; padding: 4px 0; }}
        QTextBrowser, QPlainTextEdit {{
            background: {pane}; border: 1px solid {edge}; border-radius: 10px; padding: 5px;
        }}
        QLabel#heading {{ font-size: 25px; font-weight: 650; }}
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
        QPushButton#primary {{ background: #544368; color: white; border-color: #74618c; }}
        QPushButton#primary:hover {{ background: #654f7e; }}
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
        QToolButton#closeWindow, QToolButton#minimizeWindow, QToolButton#maximizeWindow {{
            border: 1px solid transparent; background: transparent; border-radius: 6px; padding: 0;
        }}
        QToolButton#minimizeWindow:hover, QToolButton#maximizeWindow:hover {{ background: {selection}; }}
        QToolButton#closeWindow:hover {{ background: #b94152; color: white; }}
        QToolButton:focus, QPushButton:focus, QLineEdit:focus {{
            border: 1px solid {accent};
        }}
        QScrollBar:vertical {{ border: 0; background: transparent; width: 9px; margin: 3px 1px; }}
        QScrollBar:horizontal {{ border: 0; background: transparent; height: 9px; margin: 1px 3px; }}
        QScrollBar::handle {{ background: {selection}; border-radius: 3px; min-height: 20px; min-width: 20px; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
        QComboBox::drop-down {{ border: none; width: 17px; }}
        QToolButton#dockTile {{ background: transparent; border: 1px solid transparent; padding: 0; border-radius: 13px; }}
        QToolButton#dockTile:hover {{ background: {highlight}; border-color: {edge}; }}
        QLineEdit, QTextEdit, QListWidget, QListView, QTreeView {{
            background: {pane}; border: 1px solid {edge}; border-radius: 10px; padding: 5px;
            selection-background-color: {selection}; selection-color: {ink};
        }}
        QListWidget#appGrid, QListWidget#places, QListView#fileGrid {{ background: transparent; border: none; }}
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
        QListWidget#sections::item {{ min-height: 31px; padding-left: 9px; }}
        QListWidget#sections::item:selected {{ background: {selection}; color: {ink}; }}
        QLabel#filePreview {{ background: {pane}; border: 1px solid {edge}; border-radius: 13px; }}
        QScrollArea#settingsScroll, QWidget#settingsPage {{ background: transparent; border: none; }}
        QLabel#count {{ color: {secondary}; font-size: 11px; }}
        QHeaderView::section {{ padding: 5px; background: {surface}; border: 0; }}
        QToolTip {{ background: {highlight}; color: {ink}; border: 1px solid {edge}; padding: 4px; }}
    """)


def label(text='', role=''):
    widget = QtWidgets.QLabel(text)
    widget.setTextFormat(QtCore.Qt.TextFormat.PlainText)
    widget.setObjectName(role)
    return widget


def tile_icon(icon, size, dark):
    """Place a real application icon on a raised tile for the launcher grid."""
    pixmap = QtGui.QPixmap(size, size)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    gradient = QtGui.QLinearGradient(0, 0, 0, size)
    gradient.setColorAt(0, QtGui.QColor('#443d50' if dark else '#ffffff'))
    gradient.setColorAt(1, QtGui.QColor('#2c2635' if dark else '#e2dbea'))
    painter.setBrush(gradient)
    painter.setPen(QtGui.QColor('#716582' if dark else '#ffffff'))
    painter.drawRoundedRect(QtCore.QRectF(1, 1, size - 2, size - 2), 12, 12)
    margin = size // 5
    icon.paint(painter, QtCore.QRect(margin, margin, size - 2 * margin, size - 2 * margin))
    painter.end()
    return QtGui.QIcon(pixmap)


def asset(name):
    bundled = Path(__file__).parent / name
    return bundled if bundled.is_file() else Path('/usr/share/oneos') / name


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
    filename = asset('icons/' + CORE_ICONS.get(name, name) + '.png')
    return QtGui.QIcon(str(filename)) if filename.is_file() else QtGui.QIcon.fromTheme(fallback or name)


class GlassTitleBar(QtWidgets.QWidget):
    def __init__(self, window, title):
        super().__init__(window)
        self.window = window
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(2, 0, 2, 0)
        row.setSpacing(6)
        text = label(title, 'widgetTitle')
        text.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(text, 1)
        for glyph, name, role, action in (
            ('−', 'Minimize', 'minimizeWindow', window.showMinimized),
            ('□', 'Maximize or restore', 'maximizeWindow', self.toggle_maximized),
            ('×', 'Close', 'closeWindow', window.close),
        ):
            button = QtWidgets.QToolButton(objectName=role, text=glyph)
            button.setFixedSize(25, 23)
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.clicked.connect(action)
            row.addWidget(button)

    def toggle_maximized(self):
        if self.window.isMaximized():
            self.window.showNormal()
        else:
            self.window.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self.window.windowHandle().startSystemMove()
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self.toggle_maximized()
        super().mouseDoubleClickEvent(event)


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

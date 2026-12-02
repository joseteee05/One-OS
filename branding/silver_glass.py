"""One UI's shared Silver Glass palette and controls."""
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

WALLPAPER = '/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg'


def appearance():
    return QtCore.QSettings('iOne', 'One OS')


def appearance_mode(settings):
    return settings.value('appearance/mode', 'dark' if settings.value('dark', False, type=bool) else 'light')


def dark_appearance(settings):
    mode = appearance_mode(settings)
    return mode == 'dark' or (mode == 'auto' and not 7 <= QtCore.QTime.currentTime().hour() < 19)


def wallpaper_path(settings, dark):
    custom = settings.value('appearance/wallpaper', '', type=str)
    if custom and Path(custom).is_file():
        return custom
    if dark:
        return str(asset('oneos-dark.svg'))
    return str(Path(__file__).with_name('oneos.svg')) if Path(__file__).with_name('oneos.svg').is_file() else WALLPAPER


def apply_palette(app, dark, accent='#6879df'):

    if not QtGui.QColor(accent).isValid():
        accent = '#6879df'
    ink = '#f2f3f8' if dark else '#191b24'
    secondary = '#bbc2d2' if dark else '#545b6e'
    surface = '#292e3c' if dark else '#e6e9f4'
    highlight = '#3e4659' if dark else '#f7f8fd'
    lowlight = '#252b39' if dark else '#d3d9e9'
    edge = '#5b657a' if dark else '#ffffff'
    selection = '#4b5571' if dark else '#c6cee8'
    pane = '#202430' if dark else '#f1f3fa'
    app.setStyle('Fusion')
    QtGui.QIcon.setThemeName('breeze-dark' if dark else 'breeze')
    QtGui.QIcon.setFallbackThemeName('hicolor')
    palette = app.palette()
    palette.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.HighlightedText, QtGui.QColor(ink))
    palette.setColor(QtGui.QPalette.ColorRole.Highlight, QtGui.QColor(selection))
    app.setPalette(palette)
    gradient = f'qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {highlight},stop:1 {lowlight})'
    app.setStyleSheet(f"""
        QWidget {{ font-family: sans-serif; font-size: 13px; color: {ink}; }}
        QMainWindow, QDialog {{ background: {gradient}; }}
        QFrame#windowSurface, QFrame#card, QFrame#sidebar {{ background: {gradient}; border: 1px solid {edge}; border-radius: 17px; }}
        QLabel#heading {{ font-size: 25px; font-weight: 650; }}
        QLabel#heroTitle {{ font-size: 47px; font-weight: 700; }}
        QLabel#sub, QLabel#status {{ color: {secondary}; }}
        QLabel#status {{ font-size: 11px; }}
        QLabel#widgetTitle {{ font-weight: 650; font-size: 15px; }}
        QLabel#greeting {{ font-weight: 650; font-size: 18px; }}
        QLabel#clockFace {{ font-size: 39px; font-weight: 300; }}
        QPushButton, QToolButton, QComboBox {{
            background: {gradient}; border: 1px solid {edge}; border-radius: 10px; padding: 6px 10px;
        }}
        QPushButton:hover, QToolButton:hover, QComboBox:hover {{ background: {highlight}; }}
        QPushButton:pressed, QToolButton:checked, QPushButton:checked {{ background: {selection}; }}
        QPushButton:disabled, QToolButton:disabled {{ color: {secondary}; }}
        QPushButton#primary {{ background: #41475b; color: white; border-color: #687087; }}
        QPushButton#primary:hover {{ background: #515970; }}
        QToolButton#barButton, QPushButton#barButton, QToolButton#calendarArrow {{
            background: transparent; padding: 2px 6px; border: 1px solid transparent; border-radius: 7px;
        }}
        QPushButton#brand {{ background: transparent; border: none; padding: 2px 7px; font-weight: 700; }}
        QPushButton#brand::menu-indicator {{ width: 0px; }}
        QToolButton#barButton:hover, QPushButton#barButton:hover, QPushButton#brand:hover,
        QToolButton#calendarArrow:hover {{ background: {highlight}; }}
        QToolButton#closeDot, QToolButton#minimizeDot, QToolButton#maximizeDot {{
            border: 1px solid rgba(255,255,255,190); border-radius: 6px; padding: 0;
        }}
        QToolButton#closeDot {{ background: #e97172; }}
        QToolButton#minimizeDot {{ background: #e6b753; }}
        QToolButton#maximizeDot {{ background: #66b885; }}
        QToolButton#closeDot:hover, QToolButton#minimizeDot:hover, QToolButton#maximizeDot:hover {{
            border: 2px solid {ink};
        }}
        QScrollBar:vertical {{ border: 0; background: transparent; width: 9px; margin: 3px 1px; }}
        QScrollBar:horizontal {{ border: 0; background: transparent; height: 9px; margin: 1px 3px; }}
        QScrollBar::handle {{ background: {selection}; border-radius: 3px; min-height: 20px; min-width: 20px; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
        QComboBox::drop-down {{ border: none; width: 17px; }}
        QToolButton#dockTile {{ background: {gradient}; padding: 0; border-radius: 13px; }}
        QToolButton#dockTile:hover {{ background: {highlight}; }}
        QLineEdit, QTextEdit, QListWidget, QListView, QTreeView {{
            background: {pane}; border: 1px solid {edge}; border-radius: 10px; padding: 5px;
            selection-background-color: {selection}; selection-color: {ink};
        }}
        QListWidget#appGrid, QListWidget#places, QListView#fileGrid {{ background: transparent; border: none; }}
        QListWidget::item, QListView::item {{ padding: 4px; border-radius: 8px; }}
        QListWidget::item:hover, QListView::item:hover {{ background: {highlight}; }}
        QMenu {{ background: {surface}; border: 1px solid {edge}; padding: 4px; }}
        QMenu::item {{ padding: 5px 16px; }}
        QMenu::item:selected {{ background: {selection}; }}
        QProgressBar {{ border: none; background: {lowlight}; border-radius: 3px; }}
        QProgressBar::chunk {{ border-radius: 3px; background: {accent}; }}
        QSlider::groove:horizontal {{ height: 6px; border-radius: 3px; background: {lowlight}; }}
        QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
        QSlider::handle:horizontal {{ width: 15px; margin: -5px 0; border-radius: 7px; background: {highlight}; border: 1px solid {edge}; }}
        QFrame#preview, QFrame#result {{ background: {pane}; border: 1px solid {edge}; border-radius: 13px; }}
        QListWidget#sections {{ background: transparent; border: 0; }}
        QListWidget#sections::item {{ min-height: 28px; padding-left: 9px; }}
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
    gradient.setColorAt(0, QtGui.QColor('#474f62' if dark else '#ffffff'))
    gradient.setColorAt(1, QtGui.QColor('#2c3345' if dark else '#c7cee3'))
    painter.setBrush(gradient)
    painter.setPen(QtGui.QColor('#636f88' if dark else '#ffffff'))
    painter.drawRoundedRect(QtCore.QRectF(1, 1, size - 2, size - 2), 12, 12)
    margin = size // 5
    icon.paint(painter, QtCore.QRect(margin, margin, size - 2 * margin, size - 2 * margin))
    painter.end()
    return QtGui.QIcon(pixmap)


def asset(name):
    bundled = Path(__file__).with_name(name)
    return bundled if bundled.is_file() else Path('/usr/share/oneos') / name


class GlassTitleBar(QtWidgets.QWidget):
    def __init__(self, window, title):
        super().__init__(window)
        self.window = window
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(2, 0, 2, 0)
        row.setSpacing(6)
        for name, role, action in (
            ('Close', 'closeDot', window.close),
            ('Minimize', 'minimizeDot', window.showMinimized),
            ('Maximize or restore', 'maximizeDot', self.toggle_maximized),
        ):
            button = QtWidgets.QToolButton(objectName=role)
            button.setFixedSize(13, 13)
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.clicked.connect(action)
            row.addWidget(button)
        text = label(title, 'status')
        text.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        text.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(text, 1)
        row.addSpacing(50)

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
        self.setMinimumWidth(94)

    def paintEvent(self, event):
        area = self.size().boundedTo(QtCore.QSize(265, 225))
        illustration = self.artwork.scaled(area, QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                                          QtCore.Qt.TransformationMode.SmoothTransformation)
        painter = QtGui.QPainter(self)
        painter.drawPixmap((self.width() - illustration.width()) // 2,
                           (self.height() - illustration.height()) // 2, illustration)

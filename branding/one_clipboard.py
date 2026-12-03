"""Opt-in clipboard history with no storage of clipboard contents on disk."""
from dataclasses import dataclass
import time

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from silver_glass import appearance, label, one_icon, settings_text as tr


SENSITIVE = {
    'x-kde-passwordmanagerhint', 'application/x-kde-passwordmanagerhint', 'application/x-secret',
    'org.nspasteboard.concealedtype', 'x-special/gnome-copied-files', 'application/x-kde-cutselection',
}


@dataclass
class Item:
    value: str | G.QImage
    title: str
    copied: float
    pinned: bool = False


class ClipboardHistory(C.QObject):
    def __init__(self, app):
        super().__init__(app)
        self.settings = appearance()
        self.clipboard = app.clipboard()
        self.items = []
        self.dialog = None
        self.clipboard.dataChanged.connect(self.capture)
        timer = C.QTimer(self, interval=60000)
        timer.timeout.connect(self.expire)
        timer.start()

    def capture(self):
        if not self.settings.value('clipboard/history', False, type=bool):
            return
        mime = self.clipboard.mimeData()
        if mime is None or SENSITIVE.intersection(value.lower() for value in mime.formats()):
            return
        if mime.hasUrls() and any(url.scheme() not in ('http', 'https') or url.userInfo() for url in mime.urls()):
            return
        if mime.hasText():
            value = mime.text()
            if not value.strip() or len(value.encode('utf-8')) > 64 * 1024:
                return
            title = ' '.join(value.split())[:180]
        elif mime.hasImage():
            value = self.clipboard.image()
            if value.isNull() or value.sizeInBytes() > 2 * 1024 * 1024:
                return
            title = tr(f'Image · {value.width()} × {value.height()}', f'Imagen · {value.width()} × {value.height()}')
        else:
            return
        self.expire()
        previous = next((item for item in self.items if item.value == value), None)
        if previous is not None:
            self.items.remove(previous)
        elif len(self.items) >= 30:
            oldest = next((item for item in reversed(self.items) if not item.pinned), None)
            if oldest is None:
                return
            self.items.remove(oldest)
        self.items.insert(0, Item(value, title, time.monotonic(), bool(previous and previous.pinned)))
        self.refresh()

    def expire(self):
        cutoff = time.monotonic() - 3600
        before = len(self.items)
        self.items[:] = [item for item in self.items if item.pinned or item.copied >= cutoff]
        if before != len(self.items):
            self.refresh()

    def open(self, parent):
        if self.dialog is not None:
            self.dialog.raise_()
            return
        self.expire()
        dialog = self.dialog = W.QDialog(parent)
        dialog.setWindowTitle(tr('One Clipboard', 'Portapapeles de One OS'))
        dialog.setWindowIcon(one_icon('clipboard'))
        dialog.resize(510, 398)
        layout = W.QVBoxLayout(dialog)
        opt_in = W.QCheckBox(tr('Keep clipboard history for this session',
                              'Guardar el historial durante esta sesión'))
        opt_in.setChecked(self.settings.value('clipboard/history', False, type=bool))
        opt_in.toggled.connect(self.enable)
        layout.addWidget(opt_in)
        layout.addWidget(label(tr('Unpinned items expire after one hour.',
                                  'Los elementos sin fijar caducan tras una hora.'), 'sub'))
        self.search = W.QLineEdit(placeholderText=tr('Search clipboard history', 'Buscar en el historial'))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)
        layout.addWidget(self.search)
        self.list = W.QListWidget()
        self.list.setAccessibleName(tr('Clipboard items', 'Elementos del portapapeles'))
        self.list.itemActivated.connect(self.copy)
        layout.addWidget(self.list, 1)
        row = W.QHBoxLayout()
        for caption, handler in ((tr('Copy', 'Copiar'), self.copy), (tr('Pin or unpin', 'Fijar o soltar'), self.pin),
                                 (tr('Remove', 'Quitar'), self.remove), (tr('Clear history', 'Borrar historial'), self.clear)):
            button = W.QPushButton(caption)
            button.clicked.connect(handler)
            row.addWidget(button)
        layout.addLayout(row)
        self.refresh()
        dialog.exec()
        self.dialog = None
        dialog.deleteLater()

    def enable(self, enabled):
        self.settings.setValue('clipboard/history', enabled)
        self.settings.sync()
        if not enabled:
            self.clear()

    def refresh(self):
        if self.dialog is None:
            return
        query = self.search.text().casefold().strip()
        self.list.clear()
        for index, item in enumerate(self.items):
            if query not in item.title.casefold():
                continue
            row = W.QListWidgetItem(('★  ' if item.pinned else '') + item.title)
            row.setData(C.Qt.ItemDataRole.UserRole, index)
            self.list.addItem(row)
        if self.list.count():
            self.list.setCurrentRow(0)

    def selected(self):
        row = self.list.currentItem()
        return row.data(C.Qt.ItemDataRole.UserRole) if row is not None else None

    def copy(self):
        index = self.selected()
        if index is None:
            return
        value = self.items[index].value
        if isinstance(value, str):
            self.clipboard.setText(value)
        else:
            self.clipboard.setImage(value)

    def pin(self):
        index = self.selected()
        if index is not None:
            self.items[index].pinned = not self.items[index].pinned
            self.refresh()

    def remove(self):
        index = self.selected()
        if index is not None:
            self.items.pop(index)
            self.refresh()

    def clear(self):
        self.items.clear()
        self.refresh()

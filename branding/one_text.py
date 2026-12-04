"""UTF-8 editor with atomic saves and protection against external edits."""
from pathlib import Path

from PyQt6 import QtCore as C, QtGui as G, QtPrintSupport as Print, QtWidgets as W
from silver_glass import label, settings_text as tr


MAX_FILE = 8 * 1024 * 1024


def identity(path):
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


class TextEditor(W.QWidget):
    def __init__(self):
        super().__init__()
        self.path = None
        self.original = None
        self.bom = False
        self.newline = '\n'
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        bar = W.QHBoxLayout()
        for caption, shortcut, handler in (
            (tr('New', 'Nuevo'), G.QKeySequence.StandardKey.New, self.new),
            (tr('Open…', 'Abrir…'), G.QKeySequence.StandardKey.Open, self.open_dialog),
            (tr('Save', 'Guardar'), G.QKeySequence.StandardKey.Save, self.save),
            (tr('Save as…', 'Guardar como…'), G.QKeySequence.StandardKey.SaveAs, self.save_as),
            (tr('Print…', 'Imprimir…'), G.QKeySequence.StandardKey.Print, self.print_document),
        ):
            button = W.QPushButton(caption)
            button.clicked.connect(handler)
            G.QShortcut(G.QKeySequence(shortcut), self, activated=handler)
            bar.addWidget(button)
        bar.addStretch()
        layout.addLayout(bar)
        self.edit = W.QPlainTextEdit()
        self.edit.setAccessibleName(tr('Document text', 'Texto del documento'))
        self.edit.setTabStopDistance(32)
        self.edit.cursorPositionChanged.connect(self.track)
        self.edit.document().modificationChanged.connect(self.track)
        layout.addWidget(self.edit, 1)
        self.status = label(role='status')
        layout.addWidget(self.status)
        self.track()

    def track(self, *_):
        if not hasattr(self, 'status'):
            return
        name = self.path.name if self.path else tr('Untitled', 'Sin título')
        cursor = self.edit.textCursor()
        state = ' •' if self.edit.document().isModified() else ''
        self.status.setText(f'{name}{state}  ·  UTF‑8  ·  {cursor.blockNumber() + 1}:{cursor.positionInBlock() + 1}')

    def discard(self):
        if not self.edit.document().isModified():
            return True
        buttons = W.QMessageBox.StandardButton
        answer = W.QMessageBox.question(self, tr('Unsaved changes', 'Cambios sin guardar'),
                                       tr('Save the changes to this document?', '¿Guardar los cambios del documento?'),
                                       buttons.Save | buttons.Discard | buttons.Cancel, buttons.Save)
        return answer == buttons.Discard or (answer == buttons.Save and self.save())

    def new(self):
        if self.discard():
            self.path = self.original = None
            self.newline = '\n'
            self.bom = False
            self.edit.clear()
            self.edit.document().setModified(False)
            self.track()

    def open_dialog(self):
        filename, _ = W.QFileDialog.getOpenFileName(self, tr('Open text file', 'Abrir archivo de texto'))
        if filename:
            self.open_file(filename)

    def open_file(self, filename):
        if not self.discard():
            return
        try:
            path = Path(filename).resolve(strict=True)
            before = identity(path)
            if not path.is_file() or before[2] > MAX_FILE:
                raise ValueError(tr('Choose a text file smaller than 8 MiB.', 'Elige un texto de menos de 8 MiB.'))
            with path.open('rb') as source:
                data = source.read(MAX_FILE + 1)
            if len(data) > MAX_FILE or identity(path) != before or b'\x00' in data:
                raise ValueError(tr('The file is unavailable or has changed.', 'El archivo no está disponible o ha cambiado.'))
            text = data.decode('utf-8-sig')
        except (OSError, ValueError) as error:
            W.QMessageBox.warning(self, 'One Text', str(error))
            return
        self.path, self.original = path, before
        self.newline = '\r\n' if b'\r\n' in data else '\n'
        self.bom = data.startswith(b'\xef\xbb\xbf')
        self.edit.setPlainText(text)
        self.edit.document().setModified(False)
        self.track()

    def save(self):
        if self.path is None:
            return self.save_as()
        try:
            unchanged = identity(self.path) == self.original
        except OSError:
            unchanged = False
        if not unchanged:
            W.QMessageBox.information(self, 'One Text', tr(
                'This file changed on disk. Save your text to a new file.',
                'El archivo cambió en el disco. Guarda el texto en un archivo nuevo.'))
            return self.save_as()
        return self.write(self.path)

    def save_as(self):
        filename, _ = W.QFileDialog.getSaveFileName(self, tr('Save text file', 'Guardar archivo de texto'))
        return bool(filename) and self.write(Path(filename).resolve())

    def print_document(self):
        printer = Print.QPrinter(Print.QPrinter.PrinterMode.HighResolution)
        printer.setDocName(self.path.name if self.path else tr('Untitled', 'Sin título'))
        if Print.QPrintDialog(printer, self).exec() == W.QDialog.DialogCode.Accepted:
            self.edit.document().print(printer)

    def write(self, path):
        data = self.edit.toPlainText().replace('\n', self.newline).encode('utf-8-sig' if self.bom else 'utf-8')
        target = C.QSaveFile(str(path))
        if (len(data) > MAX_FILE or not target.open(C.QIODevice.OpenModeFlag.WriteOnly)
                or target.write(data) != len(data) or not target.commit()):
            W.QMessageBox.warning(self, 'One Text', target.errorString() if len(data) <= MAX_FILE else
                                  tr('This file exceeds 8 MiB.', 'Este archivo supera los 8 MiB.'))
            return False
        self.path = path
        try:
            self.original = identity(path)
        except OSError:
            self.original = None
        self.edit.document().setModified(False)
        self.track()
        return True

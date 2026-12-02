"""Native local notes, calculation, calendar and resource monitoring."""
from pathlib import Path
import shutil

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

from silver_glass import appearance, label, run_command, settings_text as tr


def feature(layout, title, description=None):
    panel = W.QFrame(objectName='featureSurface')
    row = W.QVBoxLayout(panel)
    row.setContentsMargins(17, 12, 17, 13)
    row.addWidget(label(title, 'heading'))
    if description:
        row.addWidget(label(description, 'sub'))
    layout.addWidget(panel)
    return row


def toolbar_button(layout, text, action):
    button = W.QPushButton(text)
    button.clicked.connect(action)
    layout.addWidget(button)
    return button


class Notes(W.QWidget):
    def __init__(self):
        super().__init__()
        self.path = None
        self.body = W.QVBoxLayout(self)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.header = feature(self.body, 'One Notes')
        self.location = label(role='sub')
        self.header.addWidget(self.location)
        toolbar = W.QHBoxLayout()
        toolbar_button(toolbar, tr('New', 'Nueva'), self.new)
        toolbar_button(toolbar, tr('Open…', 'Abrir…'), self.open)
        toolbar.addStretch()
        toolbar_button(toolbar, tr('Save as…', 'Guardar como…'), self.save_as)
        save = toolbar_button(toolbar, tr('Save', 'Guardar'), self.save)
        save.setObjectName('primary')
        self.body.addLayout(toolbar)
        self.editor = W.QPlainTextEdit(placeholderText=tr('Write a note…', 'Escribe una nota…'))
        self.body.addWidget(self.editor, 1)
        self.editor.document().modificationChanged.connect(self.update_location)
        for key, action in ((G.QKeySequence.StandardKey.Save, self.save),
                            (G.QKeySequence.StandardKey.Open, self.open)):
            shortcut = G.QShortcut(G.QKeySequence(key), self)
            shortcut.activated.connect(action)
        self.update_location()

    def update_location(self):
        title = str(self.path) if self.path else tr('Untitled note', 'Nota sin título')
        if self.editor.document().isModified():
            title += tr(' · Unsaved changes', ' · Cambios sin guardar')
        self.location.setText(self.location.fontMetrics().elidedText(title, C.Qt.TextElideMode.ElideMiddle, 590))
        self.location.setToolTip(title)

    def confirm_draft(self):
        if not self.editor.document().isModified():
            return True
        buttons = W.QMessageBox.StandardButton
        answer = W.QMessageBox.question(self, 'One Notes',
                                        tr('Save changes to this note?', '¿Guardar los cambios en esta nota?'),
                                        buttons.Save | buttons.Discard | buttons.Cancel, buttons.Save)
        return answer == buttons.Discard or (answer == buttons.Save and self.save())

    def new(self):
        if self.confirm_draft():
            self.path = None
            self.editor.clear()
            self.update_location()
            self.editor.setFocus()

    def open(self):
        if not self.confirm_draft():
            return
        name, _ = W.QFileDialog.getOpenFileName(self, tr('Open a note', 'Abrir una nota'), str(Path.home()),
                                                tr('Text (*.txt *.md);;All files (*)', 'Texto (*.txt *.md);;Todos los archivos (*)'))
        if name:
            self.read_file(Path(name))

    def read_file(self, path):
        try:
            with path.open('rb') as source:
                data = source.read(5 * 1024 * 1024 + 1)
            if len(data) > 5 * 1024 * 1024 or b'\0' in data:
                raise ValueError(tr('Choose a UTF-8 text file up to 5 MiB.', 'Elige un archivo de texto UTF-8 de hasta 5 MiB.'))
            text = data.decode('utf-8-sig')
        except (OSError, ValueError) as error:
            W.QMessageBox.warning(self, 'One Notes', str(error))
            return False
        self.path = path
        self.editor.setPlainText(text)
        self.update_location()
        return True

    def save(self):
        return self.write_file(self.path) if self.path else self.save_as()

    def save_as(self):
        path = self.path or Path.home() / 'Documents' / 'Note.md'
        name, _ = W.QFileDialog.getSaveFileName(self, tr('Save a note', 'Guardar nota'), str(path),
                                                tr('Markdown (*.md);;Plain text (*.txt);;All files (*)',
                                                   'Markdown (*.md);;Texto plano (*.txt);;Todos los archivos (*)'))
        return bool(name) and self.write_file(Path(name))

    def write_file(self, path):
        data = self.editor.toPlainText().encode()
        target = C.QSaveFile(str(path))
        if not target.open(C.QIODevice.OpenModeFlag.WriteOnly) or target.write(data) != len(data) or not target.commit():
            W.QMessageBox.warning(self, 'One Notes', target.errorString())
            return False
        self.path = path
        self.editor.document().setModified(False)
        self.update_location()
        return True


class Calculator(W.QWidget):
    def __init__(self, calculate):
        super().__init__()
        self.calculate = calculate
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        feature(body, 'One Calculator')
        self.expression = W.QLineEdit(placeholderText='(24 + 18) / 6')
        self.expression.setAccessibleName(tr('Expression', 'Expresión'))
        self.expression.returnPressed.connect(self.evaluate)
        body.addWidget(self.expression)
        self.result = label(role='metric')
        self.result.setAlignment(C.Qt.AlignmentFlag.AlignRight)
        self.result.setTextInteractionFlags(C.Qt.TextInteractionFlag.TextSelectableByMouse)
        self.result.setWordWrap(True)
        body.addWidget(self.result)
        grid = W.QGridLayout()
        for position, key in enumerate(('7', '8', '9', ' / ', '4', '5', '6', ' * ',
                                        '1', '2', '3', ' - ', '0', '.', '(', ' + ', 'C', ')', '%', '=')):
            button = W.QPushButton(key.strip())
            if key == '=':
                button.setObjectName('primary')
                button.clicked.connect(self.evaluate)
            elif key == 'C':
                button.clicked.connect(self.clear)
            else:
                button.clicked.connect(lambda _checked=False, value=key: self.expression.insert(value))
            button.setMinimumHeight(35)
            grid.addWidget(button, position // 4, position % 4)
        body.addLayout(grid)
        self.expression.setFocus()

    def evaluate(self):
        value = self.calculate(self.expression.text())
        self.result.setText(value if value is not None else tr('Check the expression', 'Revisa la expresión'))

    def clear(self):
        self.expression.clear()
        self.result.clear()


class Calendar(W.QWidget):
    def __init__(self):
        super().__init__()
        self.settings = appearance()
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        feature(body, 'One Calendar')
        self.calendar = W.QCalendarWidget()
        self.calendar.setGridVisible(True)
        body.addWidget(self.calendar, 2)
        self.title = label(role='widgetTitle')
        body.addWidget(self.title)
        self.events = W.QListWidget()
        self.events.setMaximumHeight(125)
        body.addWidget(self.events, 1)
        actions = W.QHBoxLayout()
        self.entry = W.QLineEdit(maxLength=160, placeholderText=tr('Event title', 'Título del evento'))
        actions.addWidget(self.entry, 1)
        toolbar_button(actions, tr('Add', 'Añadir'), self.add)
        self.remove_button = toolbar_button(actions, tr('Remove', 'Eliminar'), self.remove)
        body.addLayout(actions)
        self.calendar.selectionChanged.connect(self.refresh)
        self.entry.returnPressed.connect(self.add)
        self.events.currentRowChanged.connect(lambda row: self.remove_button.setEnabled(row >= 0))
        self.refresh()

    def key(self):
        return 'calendar/' + self.calendar.selectedDate().toString(C.Qt.DateFormat.ISODate)

    def load(self):
        self.settings.sync()
        return self.settings.value(self.key(), [], type=list)

    def refresh(self):
        date = C.QLocale().toString(self.calendar.selectedDate(), C.QLocale.FormatType.LongFormat)
        self.title.setText(date)
        self.events.clear()
        self.events.addItems(self.load())
        self.remove_button.setEnabled(False)

    def add(self):
        value = self.entry.text().strip()
        if value:
            self.settings.setValue(self.key(), [*self.load(), value])
            self.settings.sync()
            self.entry.clear()
            self.refresh()

    def remove(self):
        row = self.events.currentRow()
        events = self.load()
        if 0 <= row < len(events) and self.events.currentItem().text() == events[row]:
            del events[row]
            self.settings.setValue(self.key(), events)
            self.settings.sync()
        self.refresh()


class Monitor(W.QWidget):
    def __init__(self):
        super().__init__()
        self.previous_cpu = None
        self.query = None
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        feature(body, 'One Monitor', tr('Live resources and processes', 'Recursos y procesos en directo'))
        meters = W.QGridLayout()
        self.cpu = self.meter(meters, 'CPU', 0)
        self.memory = self.meter(meters, tr('Memory', 'Memoria'), 1)
        self.storage = self.meter(meters, tr('Home storage', 'Almacenamiento personal'), 2)
        body.addLayout(meters)
        self.table = W.QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(('PID', tr('Process', 'Proceso'), tr('User', 'Usuario'), '% CPU', '% RAM'))
        self.table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(1, W.QHeaderView.ResizeMode.Stretch)
        body.addWidget(self.table, 1)
        self.status = label(role='sub')
        body.addWidget(self.status)
        self.timer = C.QTimer(self, interval=2000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()

    @staticmethod
    def meter(layout, title, row):
        caption = label(title, 'widgetTitle')
        meter = W.QProgressBar()
        meter.setAccessibleName(title)
        meter.setFormat('—')
        layout.addWidget(caption, row, 0)
        layout.addWidget(meter, row, 1)
        return meter

    @staticmethod
    def update_meter(meter, amount, total):
        if total > 0:
            meter.setValue(min(100, max(0, round(100 * amount / total))))
            meter.setFormat('%p%')

    def refresh(self):
        try:
            with Path('/proc/stat').open() as stats:
                values = [int(field) for field in stats.readline().split()[1:9]]
            current_cpu = sum(values), sum(values[3:5])
            if self.previous_cpu:
                delta = current_cpu[0] - self.previous_cpu[0]
                self.update_meter(self.cpu, delta - (current_cpu[1] - self.previous_cpu[1]), delta)
            self.previous_cpu = current_cpu
            memory = {line.split(':', 1)[0]: int(line.split()[1])
                      for line in Path('/proc/meminfo').read_text().splitlines() if len(line.split()) >= 2}
            self.update_meter(self.memory, memory['MemTotal'] - memory['MemAvailable'], memory['MemTotal'])
            disk = shutil.disk_usage(Path.home())
            self.update_meter(self.storage, disk.used, disk.total)
        except (OSError, ValueError, KeyError):
            pass
        if self.query is None:
            self.query = run_command(self, ('ps', '-eo', 'pid,comm,user,pcpu,pmem', '--sort=-pcpu'), self.processes)

    def processes(self, output, success):
        self.query = None
        rows = [line.split(None, 4) for line in output.splitlines()[1:81]] if success else []
        self.table.setRowCount(len(rows))
        for row, fields in enumerate(rows):
            if len(fields) == 5:
                for column, value in enumerate(fields):
                    self.table.setItem(row, column, W.QTableWidgetItem(value))
        self.status.setText(tr('Processes sampled every 2 seconds', 'Procesos consultados cada 2 segundos') if success
                            else tr('Process data unavailable', 'Datos de procesos no disponibles'))

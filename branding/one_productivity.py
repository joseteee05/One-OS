"""Native local notes, calculation, calendar and resource monitoring."""
import json
from pathlib import Path
import shutil

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

from one_alarms import AlarmPanel
from one_sounds import SoundPlayer
from silver_glass import appearance, feature_banner, label, run_command, settings_text as tr


def feature(layout, title, description=None):
    panel = W.QFrame(objectName='featureSurface')
    row = W.QVBoxLayout(panel)
    row.setContentsMargins(17, 12, 17, 13)
    row.addWidget(label(title, 'featureTitle'))
    if description:
        row.addWidget(label(description, 'featureDetail'))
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
        self.location = label(role='featureDetail')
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
        body.addWidget(feature_banner('One Calculator', 'calculator'))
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
        body.addWidget(feature_banner('One Calendar', 'calendar'))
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
        body.addWidget(feature_banner('One Monitor', 'monitor', tr('Live resources and processes', 'Recursos y procesos en directo')))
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


class Tasks(W.QWidget):
    def __init__(self):
        super().__init__()
        self.settings = appearance()
        try:
            saved = json.loads(self.settings.value('tasks/local', '[]', type=str))
        except ValueError:
            saved = []
        self.entries = [item for item in saved if isinstance(item, dict) and isinstance(item.get('title'), str)
                        and isinstance(item.get('done'), bool)] if isinstance(saved, list) else []
        rows = W.QVBoxLayout(self)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.addWidget(feature_banner('One Tasks', 'tasks'))
        actions = W.QHBoxLayout()
        self.entry = W.QLineEdit(placeholderText=tr('New task', 'Nueva tarea'), maxLength=200)
        self.entry.returnPressed.connect(self.add)
        actions.addWidget(self.entry, 1)
        add = toolbar_button(actions, tr('Add', 'Añadir'), self.add)
        add.setObjectName('primary')
        rows.addLayout(actions)
        self.list = W.QListWidget()
        self.list.setAccessibleName(tr('Tasks', 'Tareas'))
        rows.addWidget(self.list, 1)
        footer = W.QHBoxLayout()
        self.status = label(role='sub')
        footer.addWidget(self.status, 1)
        self.remove_button = toolbar_button(footer, tr('Remove selected', 'Eliminar seleccionada'), self.remove)
        rows.addLayout(footer)
        self.list.itemChanged.connect(self.checked)
        self.list.currentRowChanged.connect(lambda index: self.remove_button.setEnabled(index >= 0))
        self.render()

    def save(self):
        self.settings.setValue('tasks/local', json.dumps(self.entries, ensure_ascii=False))
        self.settings.sync()
        self.update_status()

    def render(self):
        with C.QSignalBlocker(self.list):
            self.list.clear()
            for row in self.entries:
                item = W.QListWidgetItem(row['title'], self.list)
                item.setFlags(item.flags() | C.Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(C.Qt.CheckState.Checked if row['done'] else C.Qt.CheckState.Unchecked)
        self.remove_button.setEnabled(False)
        self.update_status()

    def update_status(self):
        pending = sum(not row['done'] for row in self.entries)
        self.status.setText(tr(f'{pending} pending · {len(self.entries)} total',
                               f'{pending} pendientes · {len(self.entries)} en total'))

    def checked(self, item):
        row = self.list.row(item)
        if 0 <= row < len(self.entries):
            self.entries[row]['done'] = item.checkState() == C.Qt.CheckState.Checked
            self.save()

    def add(self):
        title = self.entry.text().strip()
        if title:
            self.entries.append({'title': title, 'done': False})
            self.save()
            self.entry.clear()
            self.render()
            self.list.setCurrentRow(self.list.count() - 1)

    def remove(self):
        row = self.list.currentRow()
        if 0 <= row < len(self.entries):
            self.entries.pop(row)
            self.save()
            self.render()


class Clock(W.QWidget):
    def __init__(self):
        super().__init__()
        self.sound = SoundPlayer(self)
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        body.addWidget(feature_banner(tr('Clock', 'Reloj'), 'clock'))
        tabs = W.QTabWidget()
        body.addWidget(tabs, 1)
        tabs.addTab(AlarmPanel(), tr('Alarms', 'Alarmas'))

        world = W.QWidget()
        locations = W.QVBoxLayout(world)
        self.clocks = []
        for city, zone in ((tr('Local time', 'Hora local'), C.QTimeZone.systemTimeZone()),
                           ('Madrid', C.QTimeZone(b'Europe/Madrid')),
                           ('London', C.QTimeZone(b'Europe/London')),
                           ('New York', C.QTimeZone(b'America/New_York')),
                           ('Tokyo', C.QTimeZone(b'Asia/Tokyo'))):
            row = W.QHBoxLayout()
            row.addWidget(label(city), 1)
            current = label(role='metric')
            row.addWidget(current)
            locations.addLayout(row)
            self.clocks.append((zone, current))
        locations.addStretch()
        tabs.addTab(world, tr('World clock', 'Reloj mundial'))

        self.elapsed = C.QElapsedTimer()
        self.saved_ms = 0
        stopwatch = W.QWidget()
        stopwatch_layout = W.QVBoxLayout(stopwatch)
        self.stopwatch_display = label(role='heroTitle')
        self.stopwatch_display.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
        stopwatch_layout.addWidget(self.stopwatch_display, 1)
        actions = W.QHBoxLayout()
        self.start_stopwatch = toolbar_button(actions, tr('Start', 'Iniciar'), self.toggle_stopwatch)
        toolbar_button(actions, tr('Reset', 'Reiniciar'), self.reset_stopwatch)
        stopwatch_layout.addLayout(actions)
        tabs.addTab(stopwatch, tr('Stopwatch', 'Cronómetro'))

        self.countdown = C.QElapsedTimer()
        self.duration_ms = 0
        countdown = W.QWidget()
        countdown_layout = W.QVBoxLayout(countdown)
        self.interval = W.QTimeEdit(C.QTime(0, 5, 0))
        self.interval.setDisplayFormat('HH:mm:ss')
        self.interval.setAccessibleName(tr('Timer duration', 'Duración del temporizador'))
        countdown_layout.addWidget(self.interval)
        self.countdown_display = label(role='heroTitle')
        self.countdown_display.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
        countdown_layout.addWidget(self.countdown_display, 1)
        self.countdown_status = label(role='sub')
        countdown_layout.addWidget(self.countdown_status)
        controls = W.QHBoxLayout()
        toolbar_button(controls, tr('Start', 'Iniciar'), self.start_countdown)
        toolbar_button(controls, tr('Cancel', 'Cancelar'), self.cancel_countdown)
        countdown_layout.addLayout(controls)
        tabs.addTab(countdown, tr('Timer', 'Temporizador'))

        self.timer = C.QTimer(self, interval=100)
        self.timer.timeout.connect(self.update_clocks)
        self.timer.start()
        self.update_clocks()

    @staticmethod
    def formatted(milliseconds):
        hours, rest = divmod(milliseconds // 1000, 3600)
        minutes, seconds = divmod(rest, 60)
        return f'{hours:02}:{minutes:02}:{seconds:02}'

    def toggle_stopwatch(self):
        if self.elapsed.isValid():
            self.saved_ms += self.elapsed.elapsed()
            self.elapsed.invalidate()
            self.start_stopwatch.setText(tr('Resume', 'Reanudar'))
        else:
            self.elapsed.start()
            self.start_stopwatch.setText(tr('Pause', 'Pausar'))
        self.update_clocks()

    def reset_stopwatch(self):
        self.saved_ms = 0
        if self.elapsed.isValid():
            self.elapsed.restart()
        else:
            self.start_stopwatch.setText(tr('Start', 'Iniciar'))
        self.update_clocks()

    def start_countdown(self):
        self.duration_ms = self.interval.time().msecsSinceStartOfDay()
        if self.duration_ms:
            self.countdown_status.clear()
            self.countdown.start()
            self.update_clocks()

    def cancel_countdown(self):
        self.countdown.invalidate()
        self.countdown_status.clear()
        self.update_clocks()

    def update_clocks(self):
        now = C.QDateTime.currentDateTimeUtc()
        for zone, current in self.clocks:
            local = now.toTimeZone(zone).toString('HH:mm')
            if current.text() != local:
                current.setText(local)
        elapsed = self.saved_ms + (self.elapsed.elapsed() if self.elapsed.isValid() else 0)
        self.stopwatch_display.setText(self.formatted(elapsed))
        remaining = 0
        if self.countdown.isValid():
            remaining = self.duration_ms - self.countdown.elapsed()
            if remaining <= 0:
                self.countdown.invalidate()
                self.countdown_status.setText(tr('Timer finished', 'Temporizador terminado'))
                self.sound.play('timer')
        self.countdown_display.setText(self.formatted(max(0, remaining + 999)))


class Help(W.QWidget):
    def __init__(self):
        super().__init__()
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        body.addWidget(feature_banner('One Help', 'help'))
        topics = W.QComboBox()
        topics.addItem(tr('Getting started', 'Primeros pasos'), 'GETTING-STARTED.md')
        topics.addItem(tr('Install One OS', 'Instalar One OS'), 'INSTALL.md')
        topics.addItem(tr('Build 05 changes', 'Cambios de la Build 05'), 'CHANGELOG.md')
        body.addWidget(topics)
        self.reader = W.QTextBrowser(openExternalLinks=True)
        self.reader.document().setDocumentMargin(16)
        body.addWidget(self.reader, 1)
        topics.currentIndexChanged.connect(lambda: self.show_document(topics.currentData()))
        self.show_document(topics.currentData())

    def show_document(self, document):
        local = Path(__file__).resolve().parent.parent
        if document == 'GETTING-STARTED.md':
            local = local / 'docs'
        filename = local / document
        if not filename.is_file():
            filename = Path('/usr/share/doc/oneos-native') / document
        try:
            self.reader.setMarkdown(filename.read_text())
        except OSError:
            self.reader.setPlainText(tr('This document is unavailable.', 'El documento no está disponible.'))

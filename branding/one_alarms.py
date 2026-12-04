"""Local alarm scheduling for One Shell and the Reloj editor."""

from collections import deque
from datetime import date, datetime, time, timedelta
import json
from uuid import uuid4

from PyQt6 import QtCore as C, QtWidgets as W

from one_sounds import ALARM_CHOICES, ALARM_TONES, SoundPlayer
from silver_glass import appearance, feature_banner, label, one_icon, settings_text as tr, watch_settings


REPEATS = ('once', 'daily', 'weekdays')


def setting(settings, key, fallback):
    try:
        value = json.loads(settings.value(key, '', type=str))
    except ValueError:
        return fallback
    return value if isinstance(value, type(fallback)) else fallback


def alarms_from(settings):
    alarms = []
    for alarm in setting(settings, 'clock/alarms', []):
        try:
            at = time.fromisoformat(alarm['time'])
            if at.tzinfo is not None or at.isoformat(timespec='minutes') != alarm['time']:
                continue
            if alarm['repeat'] == 'once':
                date.fromisoformat(alarm['date'])
            if alarm['repeat'] not in REPEATS or not isinstance(alarm['id'], str):
                continue
            if not isinstance(alarm['title'], str) or not isinstance(alarm['enabled'], bool):
                continue
        except (KeyError, TypeError, ValueError):
            continue
        alarms.append(alarm)
    return alarms


def occurrence(alarm, now):
    at = time.fromisoformat(alarm['time'])
    if alarm['repeat'] == 'once':
        dates = (date.fromisoformat(alarm['date']),)
    else:
        dates = (now.date(), now.date() - timedelta(days=1))
    for day in dates:
        if alarm['repeat'] == 'weekdays' and day.weekday() > 4:
            continue
        target = datetime.combine(day, at)
        if timedelta(0) <= now - target <= timedelta(minutes=3):
            return target.isoformat(timespec='minutes')
    return None


def next_date(value, now):
    return now.date() + timedelta(days=datetime.combine(now.date(), time.fromisoformat(value)) <= now)


def alarm_title(alarm):
    return alarm['title'] or tr('Alarm', 'Alarma')


def alarm_sound(alarm):
    tone = alarm.get('sound')
    return tone if tone in ALARM_TONES else 'morning'


class AlarmService(C.QObject):
    def __init__(self, app):
        super().__init__(app)
        self.settings = appearance()
        self.player = SoundPlayer(self)
        self.pending = deque()
        self.snoozed = []
        self.dialog = None
        self.timer = C.QTimer(self, interval=3500)
        self.timer.timeout.connect(self.check)
        watch_settings(self, self.settings, self.reload)
        app.aboutToQuit.connect(self.player.stop)
        self.timer.start()

    def reload(self):
        self.settings.sync()
        self.alarms = alarms_from(self.settings)
        self.fired = setting(self.settings, 'clock/fired', {})
        active = {alarm['id'] for alarm in self.alarms if alarm['enabled']}
        self.pending = deque(alarm for alarm in self.pending if alarm['id'] in active)
        self.snoozed = [(deadline, alarm) for deadline, alarm in self.snoozed if alarm['id'] in active]

    def check(self):
        now = datetime.now()
        scheduled = False
        for alarm in self.alarms:
            if not alarm['enabled']:
                continue
            due = occurrence(alarm, now)
            if due and self.fired.get(alarm['id']) != due:
                self.fired[alarm['id']] = due
                self.pending.append(alarm)
                scheduled = True
        if scheduled:
            valid = {alarm['id'] for alarm in self.alarms}
            self.fired = {name: value for name, value in self.fired.items() if name in valid}
            self.settings.setValue('clock/fired', json.dumps(self.fired))
            self.settings.sync()
        self.pending.extend(alarm for deadline, alarm in self.snoozed if now >= deadline)
        self.snoozed = [(deadline, alarm) for deadline, alarm in self.snoozed if now < deadline]
        if not self.dialog and self.pending:
            self.ring(self.pending.popleft())

    def ring(self, alarm):
        dialog = W.QDialog(flags=C.Qt.WindowType.WindowStaysOnTopHint | C.Qt.WindowType.Dialog)
        dialog.setWindowTitle(alarm_title(alarm))
        dialog.setAttribute(C.Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = W.QVBoxLayout(dialog)
        layout.addWidget(feature_banner(alarm_title(alarm), 'clock', C.QLocale().toString(C.QTime.currentTime(), 'HH:mm')))
        buttons = W.QDialogButtonBox()
        stop = buttons.addButton(tr('Stop', 'Detener'), W.QDialogButtonBox.ButtonRole.AcceptRole)
        stop.setObjectName('primary')
        stop.clicked.connect(dialog.accept)
        later = buttons.addButton(tr('Snooze 5 minutes', 'Posponer 5 minutos'), W.QDialogButtonBox.ButtonRole.ActionRole)
        later.clicked.connect(lambda: self.snooze(alarm))
        layout.addWidget(buttons)
        dialog.finished.connect(self.dismiss)
        dialog.resize(430, 165)
        self.dialog = dialog
        dialog.show()
        dialog.raise_()
        self.player.play(alarm_sound(alarm), self.settings.value('clock/volume', 65, type=int), repeat=True)

    def snooze(self, alarm):
        self.snoozed.append((datetime.now() + timedelta(minutes=5), alarm))
        self.dialog.accept()

    def dismiss(self):
        self.player.stop()
        self.dialog = None


class AlarmPanel(W.QWidget):
    def __init__(self):
        super().__init__()
        self.settings = appearance()
        self.preview = SoundPlayer(self)
        layout = W.QVBoxLayout(self)
        layout.addWidget(label(tr('Scheduled alarms', 'Alarmas programadas'), 'widgetTitle'))
        self.list = W.QListWidget(objectName='alarmList')
        self.list.setAccessibleName(tr('Alarms', 'Alarmas'))
        self.list.setIconSize(C.QSize(29, 29))
        layout.addWidget(self.list, 1)
        self.hint = label(role='sub')
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        buttons = W.QHBoxLayout()
        new = W.QPushButton(tr('Add alarm', 'Añadir alarma'), objectName='primary')
        new.clicked.connect(lambda: self.edit_alarm())
        self.edit = W.QPushButton(tr('Edit', 'Editar'))
        self.edit.clicked.connect(lambda: self.edit_alarm(self.selected()))
        self.remove = W.QPushButton(tr('Remove', 'Quitar'))
        self.remove.clicked.connect(self.remove_alarm)
        buttons.addWidget(new)
        buttons.addWidget(self.edit)
        buttons.addWidget(self.remove)
        layout.addLayout(buttons)
        volume = W.QHBoxLayout()
        volume.addWidget(label(tr('Alarm volume', 'Volumen de alarma')))
        slider = W.QSlider(C.Qt.Orientation.Horizontal)
        slider.setAccessibleName(tr('Alarm volume', 'Volumen de alarma'))
        slider.setRange(0, 100)
        slider.setValue(self.settings.value('clock/volume', 65, type=int))
        slider.valueChanged.connect(self.save_volume)
        volume.addWidget(slider, 1)
        test = W.QPushButton(tr('Test sound', 'Probar sonido'))
        test.clicked.connect(lambda: self.preview.play(alarm_sound(self.selected() or {}), slider.value()))
        volume.addWidget(test)
        layout.addLayout(volume)
        self.list.itemSelectionChanged.connect(self.update_buttons)
        self.list.itemChanged.connect(self.enable_alarm)
        watch_settings(self, self.settings, self.refresh)

    def selected(self):
        item = self.list.currentItem()
        return item.data(C.Qt.ItemDataRole.UserRole) if item else None

    def update_buttons(self):
        self.edit.setEnabled(self.selected() is not None)
        self.remove.setEnabled(self.edit.isEnabled())

    def save_volume(self, value):
        self.settings.setValue('clock/volume', value)
        self.settings.sync()

    def refresh(self):
        self.settings.sync()
        previous = self.selected()
        current = previous['id'] if previous else None
        self.alarms = alarms_from(self.settings)
        fired = setting(self.settings, 'clock/fired', {})
        repeat_labels = dict(zip(REPEATS, (tr('Once', 'Una vez'), tr('Daily', 'Cada día'),
                                           tr('Weekdays', 'Entre semana'))))
        with C.QSignalBlocker(self.list):
            self.list.clear()
            for alarm in self.alarms:
                complete = alarm['repeat'] == 'once' and fired.get(alarm['id']) == f"{alarm['date']}T{alarm['time']}"
                missed = alarm['repeat'] == 'once' and (
                    datetime.now() - datetime.fromisoformat(f"{alarm['date']}T{alarm['time']}") > timedelta(minutes=3))
                detail = tr('Completed', 'Completada') if complete else repeat_labels[alarm['repeat']]
                if missed and not complete:
                    detail = tr('Missed', 'Perdida')
                item = W.QListWidgetItem(one_icon('clock'), f"{alarm['time']}  ·  {alarm_title(alarm)}  ·  {detail}", self.list)
                item.setData(C.Qt.ItemDataRole.UserRole, alarm)
                enabled = alarm['enabled'] and not (complete or missed)
                item.setCheckState(C.Qt.CheckState.Checked if enabled else C.Qt.CheckState.Unchecked)
                if alarm['id'] == current:
                    self.list.setCurrentItem(item)
        self.update_buttons()
        self.hint.setText(tr('Alarms ring while One Shell is running.', 'Las alarmas suenan con la sesión de One Shell abierta.')
                          if self.alarms else tr('Choose an hour and repeat schedule.', 'Elige una hora y los días de repetición.'))

    def save(self, alarms):
        self.settings.setValue('clock/alarms', json.dumps(alarms, ensure_ascii=False))
        self.settings.sync()
        self.refresh()

    def enable_alarm(self, item):
        selected = item.data(C.Qt.ItemDataRole.UserRole)
        enabled = item.checkState() == C.Qt.CheckState.Checked
        for alarm in self.alarms:
            if alarm['id'] == selected['id']:
                alarm['enabled'] = enabled
                if enabled and alarm['repeat'] == 'once':
                    alarm['date'] = next_date(alarm['time'], datetime.now()).isoformat()
                break
        self.save(self.alarms)

    def remove_alarm(self):
        selected = self.selected()
        if selected:
            self.save([alarm for alarm in self.alarms if alarm['id'] != selected['id']])

    def edit_alarm(self, alarm=None):
        dialog = W.QDialog(self)
        dialog.setWindowTitle(tr('Edit alarm', 'Editar alarma') if alarm else tr('Add alarm', 'Añadir alarma'))
        form = W.QFormLayout(dialog)
        clock = W.QTimeEdit(C.QTime.fromString(alarm['time'], 'HH:mm') if alarm else C.QTime(7, 0))
        clock.setDisplayFormat('HH:mm')
        form.addRow(tr('Time', 'Hora'), clock)
        repeat = W.QComboBox()
        for title, key in zip((tr('Once', 'Una vez'), tr('Daily', 'Cada día'), tr('Weekdays', 'Entre semana')), REPEATS):
            repeat.addItem(title, key)
        if alarm:
            repeat.setCurrentIndex(repeat.findData(alarm['repeat']))
        form.addRow(tr('Repeat', 'Repetir'), repeat)
        name = W.QLineEdit(alarm['title'] if alarm else '')
        name.setMaxLength(60)
        form.addRow(tr('Label', 'Nombre'), name)
        sound = W.QComboBox()
        for value, english, spanish in ALARM_CHOICES:
            sound.addItem(tr(english, spanish), value)
        sound.setCurrentIndex(sound.findData(alarm_sound(alarm or {})))
        sound_row = W.QHBoxLayout()
        sound_row.addWidget(sound, 1)
        preview = W.QPushButton(tr('Test sound', 'Probar sonido'))
        preview.clicked.connect(lambda: self.preview.play(sound.currentData(),
                                                         self.settings.value('clock/volume', 65, type=int)))
        dialog.finished.connect(self.preview.stop)
        sound_row.addWidget(preview)
        form.addRow(tr('Alarm tone', 'Tono de alarma'), sound_row)
        buttons = W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Save | W.QDialogButtonBox.StandardButton.Cancel)
        buttons.button(W.QDialogButtonBox.StandardButton.Save).setText(tr('Save', 'Guardar'))
        buttons.button(W.QDialogButtonBox.StandardButton.Cancel).setText(tr('Cancel', 'Cancelar'))
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() == W.QDialog.DialogCode.Accepted:
            value = clock.time().toString('HH:mm')
            updated = {'id': alarm['id'] if alarm else uuid4().hex, 'time': value, 'title': name.text().strip(),
                       'repeat': repeat.currentData(), 'date': next_date(value, datetime.now()).isoformat(),
                       'sound': sound.currentData(), 'enabled': True}
            self.save([item for item in self.alarms if item['id'] != updated['id']] + [updated])

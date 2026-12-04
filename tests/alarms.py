#!/usr/bin/env python3
"""Check persistent local alarms and that notification silence is honored."""

from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock
import wave

from PyQt6.QtWidgets import QApplication

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'branding'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

with TemporaryDirectory() as work:
    os.environ['XDG_CONFIG_HOME'] = work
    from one_alarms import AlarmPanel, AlarmService, alarms_from, occurrence
    from one_notifications import Notifications
    from one_sounds import TONES
    from silver_glass import appearance

    app = QApplication([])
    for tone in TONES:
        with wave.open(str(root / 'branding/sounds' / f'{tone}.wav'), 'rb') as sound:
            assert sound.getframerate() == 24000
            assert any(sound.readframes(sound.getnframes())), f'Silent audio file: {tone}'
    now = datetime.now()
    alarm = {'id': 'qa-alarm', 'time': now.strftime('%H:%M'), 'date': now.date().isoformat(),
             'repeat': 'once', 'enabled': True, 'title': 'Fixture alarm'}
    weekday_alarm = dict(alarm, time='07:00', repeat='weekdays')
    assert occurrence(weekday_alarm, datetime(2026, 12, 4, 7, 1))
    assert occurrence(weekday_alarm, datetime(2026, 12, 5, 7, 1)) is None
    assert occurrence(alarm, now - timedelta(minutes=2)) is None

    panel = AlarmPanel()
    panel.save([alarm])
    assert panel.list.count() == 1
    panel.close()
    assert alarms_from(appearance()) == [alarm]

    service = AlarmService(app)
    service.timer.stop()
    service.player.play = Mock()
    service.check()
    service.player.play.assert_called_once_with('morning', 65, repeat=True)
    assert service.dialog.isVisible()
    assert json.loads(appearance().value('clock/fired'))[alarm['id']] == occurrence(alarm, now)
    service.snooze(alarm)
    assert service.dialog is None and len(service.snoozed) == 1
    service.snoozed = [(now - timedelta(seconds=1), alarm)]
    service.check()
    assert service.dialog.isVisible() and service.player.play.call_count == 2
    service.dialog.accept()
    service.check()
    assert service.player.play.call_count == 2, 'The same occurrence rang twice'
    panel.save([alarm, dict(alarm, id='another-alarm', sound='sunrise')])
    service.reload()
    service.check()
    service.player.play.assert_called_with('sunrise', 65, repeat=True)
    service.dialog.accept()

    notifications = Notifications(app)
    notifications.sound.play = Mock()
    notifications.settings.setValue('notifications/banners', False)
    notifications.settings.setValue('notifications/tone', 'orbit')
    notifications.publish('One OS', 'Fixture', '')
    notifications.sound.play.assert_called_once_with('orbit')
    notifications.last_sound.invalidate()
    notifications.present(1, suppress_sound=True)
    notifications.set_quiet(True)
    notifications.publish('One OS', 'Quiet fixture', '')
    assert notifications.sound.play.call_count == 1
print('PASS: saved alarms ring after the clock closes, snooze or stop correctly, and notification sound respects silence.')

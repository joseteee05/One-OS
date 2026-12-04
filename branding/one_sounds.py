"""Play One OS audio cues through the session's configured audio output."""

import shutil

from PyQt6 import QtCore as C, QtWidgets as W

from silver_glass import asset


NOTIFICATION_TONES = ('crystal', 'orbit', 'soft')
TONES = (*NOTIFICATION_TONES, 'timer', 'morning')


class SoundPlayer(C.QObject):
    def __init__(self, owner):
        super().__init__(owner)
        self.active = None

    def play(self, tone, volume=60, *, repeat=False):
        self.stop()
        if tone not in TONES or volume <= 0:
            return
        file = asset(f'sounds/{tone}.wav')
        executable = shutil.which('mpv')
        if not executable or not file.is_file():
            W.QApplication.beep()
            return
        process = C.QProcess(self)
        process.setStandardOutputFile(process.nullDevice())
        process.setStandardErrorFile(process.nullDevice())
        arguments = ['--no-config', '--no-video', '--idle=no', '--really-quiet', f'--volume={min(100, volume)}']
        if repeat:
            arguments.append('--loop-file=inf')
        arguments.extend(('--', str(file)))
        self.active = process

        def finish():
            if self.active is process:
                self.active = None
            process.deleteLater()

        def failed(error):
            if error == C.QProcess.ProcessError.FailedToStart:
                W.QApplication.beep()
                finish()

        process.finished.connect(finish)
        process.errorOccurred.connect(failed)
        process.start(executable, arguments)

    def stop(self):
        if self.active is not None:
            self.active.kill()
            self.active = None

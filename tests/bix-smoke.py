"""Exercise the installed BIX window and its default microphone in Wayland."""

import os
from pathlib import Path
import subprocess
import sys

from app import Bix, Gtk4LayerShell, normalize
from gi.repository import Gdk, GLib


class Smoke(Bix):
    def __init__(self, output):
        super().__init__()
        self.output = output
        self.result = None

    def do_activate(self):
        super().do_activate()
        GLib.timeout_add(900, self.verify_window)
        GLib.timeout_add_seconds(20, self.timeout)

    def verify_window(self):
        assert Gtk4LayerShell.is_layer_window(self.window), 'BIX did not use layer-shell'
        assert isinstance(self.mic_image.get_paintable(), Gdk.Texture), 'Missing BIX microphone icon'
        assert self.worker is None, 'The microphone started without a click'
        subprocess.run(['grim', str(self.output / 'BIX-Wayland.png')], check=True)

        self.suggestions.get_first_child().emit('clicked')
        assert self.answer.get_text().startswith('Son las'), self.answer.get_text()
        assert self.speaker is None, 'A typed request played speech'
        GLib.timeout_add(200, self.verify_answer)

    def verify_answer(self):
        subprocess.run(['grim', str(self.output / 'BIX-respuesta.png')], check=True)
        self.mic.emit('clicked')
        assert self.mic_label.get_text() == 'Detener'
        assert not self.entry.get_sensitive()
        assert not self.suggestions.get_visible()

    def show_listening(self):
        super().show_listening()
        if not self.stopped.is_set():
            GLib.timeout_add(250, self.play_fixture)

    def play_fixture(self):
        assert self.answer.get_text() == 'Escuchando…'
        subprocess.run(['grim', str(self.output / 'BIX-escucha.png')], check=True)
        phrase = Path(os.environ['XDG_RUNTIME_DIR']) / 'phrase.wav'
        subprocess.Popen(['pw-play', str(phrase)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def finish_listening(self, text, error):
        super().finish_listening(text, error)
        if self.stopped.is_set():
            return
        print(f'Recognition through the virtual microphone: {text!r}. {error}', flush=True)
        if (normalize(text) in {'que hora es', 'hora', 'dime la hora'}
                and self.answer.get_text().startswith('Son las') and self.speaker):
            GLib.timeout_add(100, self.verify_speech_output)
        else:
            self.result = False
            self.quit()

    def verify_speech_output(self):
        code = self.speaker.poll()
        if code is None:
            return GLib.SOURCE_CONTINUE
        print(f'Speech synthesis exit code: {code}', flush=True)
        assert code == 0
        assert self.mic_label.get_text() == 'Hablar'
        assert self.entry.get_sensitive()
        self.mic.emit('clicked')
        self.mic.emit('clicked')
        GLib.timeout_add(100, self.verify_cancelled)
        return GLib.SOURCE_REMOVE

    def verify_cancelled(self):
        if self.worker:
            return GLib.SOURCE_CONTINUE
        assert not self.response.get_visible()
        assert self.mic.get_sensitive() and self.entry.get_sensitive()
        assert self.suggestions.get_visible()
        self.result = True
        self.quit()
        return GLib.SOURCE_REMOVE

    def timeout(self):
        print('BIX did not finish testing the microphone', flush=True)
        self.result = False
        self.quit()


app = Smoke(Path(sys.argv[1]))
try:
    app.run([])
    assert app.result, 'Voice request or answer failed'
finally:
    app.stop_speaking()
    app.cleanup()
print('PASS: Wayland window, typed command, push-to-talk, and spoken reply on a disconnected network.')

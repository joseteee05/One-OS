"""BIX, the One OS voice launcher."""

import ctypes
from datetime import datetime
import re
import subprocess
import threading
import unicodedata

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
try:
    # The layer-shell library installs its Wayland hooks before GTK loads.
    ctypes.CDLL('libgtk4-layer-shell.so.0', mode=ctypes.RTLD_GLOBAL)
    gi.require_version('Gtk4LayerShell', '1.0')
    from gi.repository import Gtk4LayerShell
except (OSError, ImportError, ValueError):
    Gtk4LayerShell = None

from gi.repository import Gdk, Gio, GLib, Gtk

from speech import Model, listen


STYLE = b"""
window.bix { background: transparent; }
.bix-bar {
    background-image: linear-gradient(180deg, #17151c, #26232d);
    border: 1px solid #625b6e;
    border-radius: 30px;
    box-shadow: 0 8px 26px rgba(0, 0, 0, 0.56);
    padding: 5px 8px 5px 12px;
}
.bix-bar:focus-within { border-color: #9c8ce1; }
.bix-bar entry {
    background: transparent; color: #faf8ff;
    border: 0; outline: none; box-shadow: none; padding: 0 8px;
    font-size: 15px;
}
.bix-bar entry:focus, .bix-bar entry text:focus { outline: none; box-shadow: none; }
.bix-bar entry placeholder { color: #d7d0df; opacity: 1; }
.bix-bar button {
    background: #373241; border: 1px solid transparent;
    border-radius: 22px; color: #f0ebff;
}
.bix-bar button:hover, .bix-bar button:focus-visible { background: #514762; border-color: #baaae8; }
.bix-bar button.recording { background: #593154; color: #ffe1f8; }
.bix-answer {
    background: #211e28; color: #eee9fb;
    border: 1px solid #60576d; border-radius: 19px;
    padding: 12px 16px;
}
"""
HELP = 'Di «abre Ajustes», «abre el navegador» o «dime la hora». También puedes escribir «busca documentos».'
VOICE_PHRASES = (
    'abre los ajustes', 'abre ajustes', 'abre el navegador', 'abre one browser',
    'abre la calculadora', 'abre mis archivos', 'abre archivos', 'qué hora es',
    'dime la hora', 'hora', 'qué día es hoy', 'dime la fecha', 'fecha', 'ayuda',
    'qué puedes hacer',
)
MONTHS = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
          'septiembre', 'octubre', 'noviembre', 'diciembre')


def normalize(text):
    folded = unicodedata.normalize('NFKD', text.casefold())
    plain = ''.join(c for c in folded if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[a-z0-9]+', plain))


def open_app(app_id):
    app = Gio.DesktopAppInfo.new(app_id)
    if not app:
        return False
    return app.launch([], None)


def reply(query):
    command = normalize(query)
    if command in {'ayuda', 'que puedes hacer', 'como funciona bix'}:
        return HELP
    if command in {'hora', 'que hora es', 'dime la hora'}:
        now = datetime.now()
        return f'Son las {now.hour:02d}:{now.minute:02d}.'
    if command in {'fecha', 'que dia es hoy', 'dime la fecha'}:
        now = datetime.now()
        return f'Hoy es {now.day} de {MONTHS[now.month - 1]} de {now.year}.'

    requested = re.sub(r'^(?:abre|abrir|inicia|abrime) (?:(?:el|la|los|las) )?', '', command)
    try:
        if requested in {'navegador', 'one browser', 'internet'}:
            browser = Gio.AppInfo.get_default_for_uri_scheme('http', False)
            if browser and browser.launch([], None):
                return 'Abriendo el navegador.'
            if open_app('com.ione.onebrowser.desktop'):
                return 'Abriendo One Browser.'
        elif requested in {'archivos', 'mis archivos', 'carpeta personal'}:
            if Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(GLib.get_home_dir()).get_uri(), None):
                return 'Abriendo tus archivos.'
        elif requested in {'ajustes', 'configuracion'}:
            if open_app('pearos-systemsettings.desktop'):
                return 'Abriendo Ajustes.'
        elif requested in {'calculadora', 'la calculadora'}:
            if open_app('calculator.desktop') or open_app('org.kde.kcalc.desktop'):
                return 'Abriendo la calculadora.'
        else:
            return f'Por ahora puedo abrir apps, buscar en el escritorio y decirte la hora o la fecha. {HELP}'
    except GLib.Error:
        pass
    return 'No pude abrir esa función del escritorio.'


class Bix(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='io.oneos.Bix')
        self.model = None
        self.window = None
        self.worker = None
        self.speaker = None
        self.stopped = threading.Event()

    def do_activate(self):
        if self.window:
            self.window.present()
            return

        self.window = Gtk.ApplicationWindow(application=self, title='BIX')
        self.window.set_decorated(False)
        self.window.set_resizable(False)
        self.window.add_css_class('bix')
        self.window.connect('close-request', self.close_window)
        self.configure_wayland()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        root.set_size_request(430, -1)
        for side in ('start', 'end', 'top', 'bottom'):
            getattr(root, f'set_margin_{side}')(26)

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bar.add_css_class('bix-bar')
        bar.set_size_request(-1, 53)
        self.entry = Gtk.Entry(placeholder_text='Busca o pregunta a BIX', hexpand=True)
        self.entry.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, 'system-search-symbolic')
        self.entry.set_max_length(160)
        self.entry.connect('activate', lambda entry: self.submit(entry.get_text()))
        bar.append(self.entry)

        self.mic = Gtk.Button(icon_name='microphone-sensitivity-high-symbolic')
        self.mic.set_size_request(40, 40)
        self.mic.set_tooltip_text('Hablar con BIX')
        self.mic.update_property([Gtk.AccessibleProperty.LABEL], ['Hablar con BIX'])
        self.mic.connect('clicked', self.toggle_mic)
        bar.append(self.mic)
        root.append(bar)

        self.answer = Gtk.Label(xalign=0, wrap=True, max_width_chars=52)
        self.answer.add_css_class('bix-answer')
        self.answer.set_visible(False)
        root.append(self.answer)
        self.window.set_child(root)

        keyboard = Gtk.EventControllerKey()
        keyboard.connect('key-pressed', self.key_pressed)
        self.window.add_controller(keyboard)

        css = Gtk.CssProvider()
        css.load_from_data(STYLE)
        Gtk.StyleContext.add_provider_for_display(self.window.get_display(), css,
                                                   Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window.present()
        self.entry.grab_focus()

    def configure_wayland(self):
        if Gtk4LayerShell and Gtk4LayerShell.is_supported():
            Gtk4LayerShell.init_for_window(self.window)
            Gtk4LayerShell.set_namespace(self.window, 'oneos-bix')
            Gtk4LayerShell.set_layer(self.window, Gtk4LayerShell.Layer.OVERLAY)
            Gtk4LayerShell.set_keyboard_mode(self.window, Gtk4LayerShell.KeyboardMode.ON_DEMAND)

    def set_answer(self, message):
        self.answer.set_label(message)
        self.answer.set_visible(bool(message))

    def submit(self, query, *, voice=False):
        if not query.strip() or self.worker:
            return
        search = re.match(r'^\s*busca(?:r)?[\s:,-]+(.+)$', query, re.IGNORECASE)
        if search:
            try:
                bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
                bus.call_sync('org.kde.krunner', '/App', 'org.kde.krunner.App', 'query',
                              GLib.Variant('(s)', (search[1].strip(),)), None,
                              Gio.DBusCallFlags.NONE, 1000, None)
            except GLib.Error:
                self.set_answer('No se pudo abrir la búsqueda del escritorio.')
            else:
                self.window.close()
            return
        response = reply(query)
        self.set_answer(response)
        if voice:
            self.stop_speaking()
            try:
                self.speaker = subprocess.Popen(['espeak-ng', '-v', 'es', '-s', '158', '--', response],
                                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass

    def stop_speaking(self):
        if self.speaker and self.speaker.poll() is None:
            self.speaker.terminate()
        self.speaker = None

    def toggle_mic(self, _button):
        if self.worker:
            self.stopped.set()
            return
        self.stop_speaking()
        self.stopped.clear()
        self.mic.set_icon_name('media-playback-stop-symbolic')
        self.mic.set_tooltip_text('Detener la escucha')
        self.mic.update_property([Gtk.AccessibleProperty.LABEL], ['Detener la escucha'])
        self.mic.add_css_class('recording')
        self.entry.set_sensitive(False)
        self.set_answer('Preparando el micrófono…')
        self.worker = threading.Thread(target=self.transcribe)
        self.worker.start()

    def transcribe(self):
        try:
            if self.model is None:
                self.model = Model()
            GLib.idle_add(self.show_listening)
            GLib.idle_add(self.finish_listening, listen(self.model, self.stopped, VOICE_PHRASES), '')
        except (RuntimeError, OSError) as error:
            GLib.idle_add(self.finish_listening, '', str(error))

    def show_listening(self):
        if self.window and not self.stopped.is_set():
            self.set_answer('Escuchando…')

    def finish_listening(self, text, error):
        self.worker = None
        if not self.window:
            return
        self.mic.set_icon_name('microphone-sensitivity-high-symbolic')
        self.mic.set_tooltip_text('Hablar con BIX')
        self.mic.update_property([Gtk.AccessibleProperty.LABEL], ['Hablar con BIX'])
        self.mic.remove_css_class('recording')
        self.entry.set_sensitive(True)
        self.entry.grab_focus()
        if text and '[unk]' not in text.split():
            self.entry.set_text(text)
            self.submit(text, voice=True)
        else:
            self.set_answer(error or 'No he entendido la frase. Puedes intentarlo de nuevo o escribirla.')

    def key_pressed(self, _controller, key, _keycode, _state):
        if key == Gdk.KEY_Escape:
            self.window.close()
            return True
        return False

    def close_window(self, _window):
        self.stopped.set()
        self.stop_speaking()
        self.window = None
        return False

    def cleanup(self):
        if self.worker:
            self.stopped.set()
            self.worker.join()
        if self.model:
            self.model.close()


if __name__ == '__main__':
    app = Bix()
    try:
        raise SystemExit(app.run())
    finally:
        app.cleanup()

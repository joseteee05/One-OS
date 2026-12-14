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

from speech import ASSETS, Model, listen


STYLE = b"""
window.bix, window.bix.background {
    background: transparent;
    border-radius: 22px;
}
.bix-panel {
    background-image:
        radial-gradient(ellipse at 9% 0%, rgba(116, 101, 224, 0.26), transparent 55%),
        linear-gradient(155deg, #1d203b, #15192b 58%, #101427);
    border: 1px solid #5a5e81;
    border-radius: 22px;
    color: #f4f4ff;
    padding: 14px 15px 13px;
}
.bix-mark {
    min-width: 24px;
    min-height: 24px;
    border-radius: 100px;
    border: 1px solid rgba(220, 228, 255, 0.6);
    background-image:
        radial-gradient(circle at 30% 23%, #f1e8ff, transparent 37%),
        linear-gradient(143deg, #9fbaff, #7969ef 54%, #472f8f);
    box-shadow: 0 0 14px rgba(145, 128, 255, 0.40);
}
.bix-title { color: #fff; font-size: 1.06em; font-weight: 700; }
.bix-caption { color: #c0c5de; font-size: 0.89em; }
.bix-prompt {
    background: #101528;
    border: 1px solid #474d73;
    border-radius: 14px;
    padding: 4px;
}
.bix-prompt:focus-within { border-color: #9c9bfb; }
.bix-prompt entry {
    background: transparent;
    color: #faf8ff;
    border: 0;
    box-shadow: none;
    padding: 0 8px;
    font-size: 1.04em;
}
.bix-prompt entry:focus, .bix-prompt entry text:focus {
    outline: none;
    box-shadow: none;
}
.bix-prompt entry placeholder { color: #c1c6e1; opacity: 1; }
.bix-panel button {
    background: #282e49;
    border: 1px solid #43496b;
    border-radius: 9px;
    color: #f1f1ff;
    box-shadow: none;
    min-height: 25px;
    padding: 2px 9px;
}
.bix-panel button:hover { background: #394365; border-color: #737eaf; }
.bix-panel button:focus-visible { outline: 2px solid #aeb8ff; outline-offset: -2px; }
.bix-panel button.bix-close {
    background: transparent;
    border-color: transparent;
    color: #d7dcf6;
    min-width: 26px;
    padding: 0;
}
.bix-panel button.bix-close:hover { background: #394365; }
.bix-panel button.bix-voice {
    background-image: linear-gradient(145deg, #7866ec, #5d4acf);
    border-color: #a293ff;
    color: #fff;
    min-height: 38px;
    padding: 0 11px;
}
.bix-panel button.bix-voice:hover { background-image: linear-gradient(145deg, #8b7bff, #644fdd); }
.bix-panel button.bix-voice.recording {
    background-image: linear-gradient(145deg, #a63d66, #742345);
    border-color: #de7da7;
}
.bix-response {
    background: #222940;
    border: 1px solid #454d72;
    border-radius: 12px;
    color: #f4f3ff;
    padding: 11px 12px;
}
.bix-response.busy { background: #292541; border-color: #6a629c; }
.bix-response.error { background: #3a253c; border-color: #85617f; }
.bix-indicator {
    background: #a69aff;
    border-radius: 100px;
    min-width: 7px;
    min-height: 7px;
    margin-top: 6px;
}
.bix-response.busy .bix-indicator { background: #ed9dcc; }
.bix-response.error .bix-indicator { background: #ffb59f; }
"""
HELP = 'Di «abre Ajustes», «abre el navegador» o «dime la hora». Prueba «pon el volumen al cincuenta por ciento» o «pon un temporizador de cinco minutos».'
VOICE_PHRASES = (
    'abre los ajustes', 'abre ajustes', 'abre el navegador', 'abre one browser',
    'abre la calculadora', 'abre mis archivos', 'abre archivos', 'qué hora es',
    'dime la hora', 'hora', 'qué día es hoy', 'dime la fecha', 'fecha', 'ayuda',
    'qué puedes hacer', 'pon el volumen al cincuenta por ciento',
    'pon el brillo al cincuenta por ciento', 'pon un temporizador de cinco minutos',
    'activa no molestar', 'abre los ajustes de sonido', 'abre los ajustes de wifi', 'abre los ajustes de pantalla',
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


NUMBERS = {'uno': 1, 'dos': 2, 'tres': 3, 'cinco': 5, 'diez': 10, 'quince': 15,
           'veinte': 20, 'treinta': 30, 'cuarenta': 40, 'cincuenta': 50, 'setenta': 70, 'cien': 100}
SETTINGS = {'sonido': 'kcm_pulseaudio', 'wifi': 'kcm_networkmanagement',
            'wi fi': 'kcm_networkmanagement', 'pantalla': 'kcm_kscreen', 'bateria': 'kcm_powerdevilprofilesconfig'}


def system_action(command):
    level = re.fullmatch(r'(?:pon|ajusta) (?:el )?(volumen|brillo) (?:al? )?(\w+)(?: por ciento)?', command)
    timer = re.fullmatch(r'(?:pon |inicia )?(?:un )?temporizador (?:de |para )?(\w+) minutos?', command)
    try:
        if command in {'activa no molestar', 'pon no molestar'}:
            subprocess.run(('/usr/bin/python3', '/usr/lib/oneos/desktop_tools.py', 'voice', 'quiet', '1800'),
                           check=True, capture_output=True, timeout=15)
            return 'No molestar durante treinta minutos.'
        if level or timer:
            amount = (level or timer)[2 if level else 1]
            value = int(amount) if amount.isdecimal() else NUMBERS.get(amount, -1)
            if not (0 <= value <= 100 if level else 1 <= value <= 120):
                return 'Indica una cantidad válida.'
            action = ('volume' if level[1] == 'volumen' else 'brightness') if level else 'timer'
            subprocess.run(('/usr/bin/python3', '/usr/lib/oneos/desktop_tools.py', 'voice', action, str(value)),
                           check=True, capture_output=True, timeout=15)
            return (f'{level[1].capitalize()} al {value} por ciento.' if level
                    else f'Temporizador de {value} minutos iniciado.')
        prefix = 'abre los ajustes de '
        if command.startswith(prefix) and (module := SETTINGS.get(command.removeprefix(prefix))):
            subprocess.Popen(('/usr/bin/kcmshell6', module), start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return 'Abriendo el ajuste solicitado.'
    except (OSError, subprocess.SubprocessError):
        return 'Ese control no está disponible en este equipo o sesión.'
    return None


def reply(query):
    command = normalize(query)
    if answer := system_action(command):
        return answer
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

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=11)
        root.set_size_request(466, -1)
        root.add_css_class('bix-panel')
        self.window.set_child(root)

        header = Gtk.Box(spacing=10)
        mark = Gtk.Box(valign=Gtk.Align.CENTER)
        mark.add_css_class('bix-mark')
        header.append(mark)
        name = Gtk.Label(label='BIX')
        name.add_css_class('bix-title')
        header.append(name)
        caption = Gtk.Label(label='Asistente local', hexpand=True, xalign=0)
        caption.add_css_class('bix-caption')
        header.append(caption)
        close = Gtk.Button(label='×')
        close.add_css_class('bix-close')
        close.set_tooltip_text('Cerrar BIX')
        close.update_property([Gtk.AccessibleProperty.LABEL], ['Cerrar BIX'])
        close.connect('clicked', lambda _button: self.window.close())
        header.append(close)
        root.append(header)

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bar.add_css_class('bix-prompt')
        self.entry = Gtk.Entry(placeholder_text='Busca o pregunta a BIX', hexpand=True)
        self.entry.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, 'system-search-symbolic')
        self.entry.set_max_length(160)
        self.entry.update_property([Gtk.AccessibleProperty.LABEL], ['Busca o pregunta a BIX'])
        self.entry.connect('activate', lambda entry: self.submit(entry.get_text()))
        bar.append(self.entry)

        self.mic = Gtk.Button()
        self.mic.add_css_class('bix-voice')
        voice = Gtk.Box(spacing=7, valign=Gtk.Align.CENTER)
        self.mic_image = Gtk.Image(pixel_size=16)
        self.mic_label = Gtk.Label()
        voice.append(self.mic_image)
        voice.append(self.mic_label)
        self.mic.set_child(voice)
        self.update_mic(recording=False)
        self.mic.connect('clicked', self.toggle_mic)
        bar.append(self.mic)
        root.append(bar)

        self.suggestions = Gtk.Box(spacing=7)
        for label, query in (('Hora', 'dime la hora'), ('Abrir Ajustes', 'abre ajustes'),
                             ('Abrir Archivos', 'abre archivos')):
            button = Gtk.Button(label=label)
            button.connect('clicked', self.choose_suggestion, query)
            self.suggestions.append(button)
        root.append(self.suggestions)

        self.response = Gtk.Box(spacing=9, visible=False)
        self.response.add_css_class('bix-response')
        indicator = Gtk.Box(valign=Gtk.Align.START)
        indicator.add_css_class('bix-indicator')
        self.response.append(indicator)
        self.answer = Gtk.Label(xalign=0, wrap=True, selectable=True, hexpand=True, max_width_chars=52)
        self.response.append(self.answer)
        root.append(self.response)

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

    def choose_suggestion(self, _button, query):
        self.entry.set_text(query)
        self.entry.grab_focus()
        self.submit(query)

    def set_answer(self, message, *, state='answer'):
        self.answer.set_label(message)
        self.response.set_css_classes(['bix-response', state])
        self.response.set_visible(bool(message))
        self.suggestions.set_visible(state != 'busy')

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
                self.set_answer('No se pudo abrir la búsqueda del escritorio.', state='error')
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

    def update_mic(self, *, recording):
        icon, label = ('stop.png', 'Detener la escucha') if recording else ('microphone.png', 'Hablar con BIX')
        self.mic_image.set_from_file(str(ASSETS / icon))
        self.mic_label.set_label('Detener' if recording else 'Hablar')
        self.mic.set_tooltip_text(label)
        self.mic.update_property([Gtk.AccessibleProperty.LABEL], [label])
        if recording:
            self.mic.add_css_class('recording')
        else:
            self.mic.remove_css_class('recording')

    def toggle_mic(self, _button):
        if self.worker:
            self.stopped.set()
            self.mic.set_sensitive(False)
            self.set_answer('Cerrando el micrófono…', state='busy')
            return
        self.stop_speaking()
        self.stopped.clear()
        self.update_mic(recording=True)
        self.entry.set_sensitive(False)
        self.set_answer('Preparando el micrófono…', state='busy')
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
            self.set_answer('Escuchando…', state='busy')

    def finish_listening(self, text, error):
        self.worker = None
        if not self.window:
            return
        self.update_mic(recording=False)
        self.mic.set_sensitive(True)
        self.entry.set_sensitive(True)
        self.entry.grab_focus()
        if self.stopped.is_set():
            self.set_answer('')
        elif text and '[unk]' not in text.split():
            self.entry.set_text(text)
            self.submit(text, voice=True)
        else:
            self.set_answer(error or 'No he entendido la frase. Puedes intentarlo de nuevo o escribirla.',
                            state='error')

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

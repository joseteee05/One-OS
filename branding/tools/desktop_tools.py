"""Session tools for the native One OS Settings application."""

from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

SPANISH = next((os.environ[key] for key in ('LC_ALL', 'LC_MESSAGES', 'LANG') if os.environ.get(key)), '').startswith('es')
HOME = Path.home()
CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or HOME / '.config') / 'oneos'
LIBRARY = Path(__file__).resolve().parent
MAINTAIN = '/usr/lib/oneos/maintain'
DIALOG = '/usr/bin/kdialog'
TITLE = 'ONE OS'

NATIVE = {
    'screens': (
        ('kcm_kscreen', 'Arrange displays', 'Organizar pantallas'),
        ('kcm_kscreen', 'Set resolution and scale', 'Elegir resolución y escala'),
    ),
    'energy': (('kcm_powerdevilprofilesconfig', 'Power profiles and charge limits', 'Perfiles y límite de carga'),),
    'notifications': (('kcm_notifications', 'Notification rules by app', 'Avisos por aplicación'),),
    'lock': (('kcm_screenlocker', 'Lock screen and timeout', 'Pantalla de bloqueo y espera'),
             ('kcm_access', 'Accessibility and contrast', 'Accesibilidad y contraste')),
    'touchpad': (('kcm_touchpad', 'Touchpad actions', 'Configurar el panel táctil'),),
}

APP_ACTIONS = {
    'scan': (('skanpage',), ('simple-scan',)),
    'activity': (('plasma-systemmonitor',),),
    'autostart': (('kcmshell6', 'kcm_autostart'),),
    'phone': (('kdeconnect-app',), ('kcmshell6', 'kcm_kdeconnect')),
}


def tr(english, spanish):
    return spanish if SPANISH else english


def command(*args, timeout=12, check=True):
    return subprocess.run(args, text=True, capture_output=True, timeout=timeout, check=check)


def launch(*args):
    if not shutil.which(args[0]):
        raise ValueError(tr('This component is unavailable.', 'Este componente no está disponible.'))
    subprocess.Popen(args, start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dialog(*arguments):
    result = command(DIALOG, '--title', TITLE, *arguments, timeout=None, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def choose(title, rows):
    return dialog('--menu', title, *(part for pair in rows for part in pair))


def document(title, contents):
    with tempfile.NamedTemporaryFile(mode='w', prefix='oneos-report-', suffix='.txt') as report:
        report.write(contents)
        report.flush()
        command(DIALOG, '--title', title, '--textbox', report.name, '660', '440', timeout=None, check=False)


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ''


def disks():
    result = command('lsblk', '--bytes', '--json', '--nodeps', '--output',
                     'PATH,SIZE,TYPE,MODEL,TRAN,RM,RO')
    return [disk for disk in json.loads(result.stdout)['blockdevices'] if disk['type'] == 'disk']


def disk_report():
    lines = [tr('Detected storage devices', 'Unidades detectadas'), '']
    for disk in disks():
        model = (disk['model'] or tr('Disk', 'Disco')).strip()
        transport = disk['tran'] or tr('internal or virtual', 'interno o virtual')
        access = tr('read-only', 'solo lectura') if disk['ro'] else tr('writable', 'escritura')
        lines.append(f"{model} · {disk['size']/10**9:.1f} GB · {transport} · {access}")
    return '\n'.join(lines)


def diagnostic_report():
    power = sorted(Path('/sys/class/power_supply').glob('BAT*'))
    rows = [('One OS', read('/etc/oneos-plasma-release') or '—'),
            ('Kernel', os.uname().release),
            ('UEFI', '✓' if Path('/sys/firmware/efi').is_dir() else '—'),
            (tr('Graphics', 'Gráfica'), ', '.join(sorted({entry.resolve().name or '—'
                  for entry in Path('/sys/class/drm').glob('card[0-9]*/device/driver')}))),
            ('Wi-Fi', tr('Detected', 'Detectado') if list(Path('/sys/class/net').glob('*/wireless')) else '—'),
            ('Bluetooth', '✓' if list(Path('/sys/class/bluetooth').glob('hci*')) else '—'),
            (tr('Sound', 'Sonido'), '✓' if list(Path('/sys/class/sound').glob('card*')) else '—'),
            (tr('Touchpad', 'Panel táctil'), '✓' if any('touchpad' in read(entry).casefold()
                for entry in Path('/sys/class/input').glob('event*/device/name')) else '—'),
            (tr('Battery', 'Batería'), ', '.join(read(bat / 'capacity') + '%' for bat in power) or '—')]
    return '\n'.join(f'{name}    {value or "—"}' for name, value in rows) + '\n\n' + disk_report() + '\n'


def diagnostics():
    text = diagnostic_report()
    document(tr('Hardware diagnostics', 'Diagnóstico de hardware'), text)
    if dialog('--yesno', tr('Save a copy of the report?', '¿Guardar una copia del informe?')) is not None:
        path = dialog('--getsavefilename', str(HOME / 'One-OS-diagnostics.txt'), '*.txt')
        if path:
            with Path(path).open('x') as output:
                output.write(text)


def maintenance(operation):
    if dialog('--yesno', {
        'graphics-once': tr('Try accelerated graphics on the next boot?', '¿Probar gráficos acelerados en el próximo arranque?'),
        'rollback': tr('Restore the previous verified One OS desktop package?',
                       '¿Restaurar el paquete de escritorio anterior de One OS?'),
        'repair-boot-menu': tr('Rebuild the One OS GRUB boot menu?', '¿Regenerar el menú de arranque GRUB de One OS?'),
    }[operation]) is None:
        return
    launch('konsole', '--noclose', '-e', 'pkexec', MAINTAIN, operation)


def history():
    mode = choose(tr('File versions', 'Versiones de archivos'), (
        ('track', tr('Track a file', 'Guardar versiones de un archivo')),
        ('restore', tr('Restore a copy of an earlier version', 'Recuperar una versión en una copia')),
        ('untrack', tr('Stop tracking a file', 'Dejar de guardar nuevas versiones')),
    ))
    if mode is None:
        return
    tool = ('/usr/bin/python3', str(LIBRARY / 'file_history.py'))
    if mode == 'track':
        path = dialog('--getopenfilename', str(HOME))
        if path:
            command(*tool, 'track', path)
            command('systemctl', '--user', 'enable', '--now', 'oneos-file-history.timer', timeout=30)
            dialog('--msgbox', tr('The first version was saved.', 'Se guardó la primera versión.'))
        return
    paths = json.loads(command(*tool, 'tracked').stdout)
    selection = choose(tr('Tracked files', 'Archivos seguidos'), tuple((str(i), path) for i, path in enumerate(paths)))
    if selection is None:
        return
    path = paths[int(selection)]
    if mode == 'untrack':
        command(*tool, 'untrack', path)
        return
    versions = json.loads(command(*tool, 'list', path).stdout)
    version = choose(tr('Saved versions', 'Versiones guardadas'),
                     tuple((str(i), date) for i, date in enumerate(versions, 1)))
    if version:
        created = command(*tool, 'restore', path, version).stdout.strip()
        dialog('--msgbox', tr('Version recovered in', 'Versión recuperada en') + '\n' + created)


def search(query=''):
    args = ['qdbus6', 'org.kde.krunner', '/App', 'org.kde.krunner.App']
    if query:
        launch(*args[:-1], args[-1] + '.query', query)
    else:
        launch(*args[:-1], args[-1] + '.display')


def workspaces():
    CONFIG.mkdir(mode=0o700, exist_ok=True, parents=True)
    preset = CONFIG / 'workspace.json'
    apps = [('nautilus', tr('Files', 'Archivos')),
            ('oneos-settings', tr('Settings', 'Ajustes')),
            ('one-browser', 'One Browser'), ('konsole', tr('Terminal', 'Terminal')),
            ('kclock', tr('Clock', 'Reloj')), ('plasma-discover', 'Discover'), ('oneos-bix', 'BIX')]
    apps = [(exe, label) for exe, label in apps if shutil.which(exe)]
    option = choose(tr('Workspace applications', 'Apps del espacio de trabajo'), (
        ('save', tr('Save an application group', 'Guardar un grupo de aplicaciones')),
        ('open', tr('Reopen saved applications', 'Reabrir las aplicaciones guardadas')),
        ('session', tr('Restore the Plasma session on login', 'Restaurar la sesión de Plasma al entrar')),
    ))
    if option == 'session':
        launch('kcmshell6', 'kcm_smserver')
    elif option == 'save':
        selected = dialog('--separate-output', '--checklist', tr('Applications', 'Aplicaciones'),
                          *(value for exe, label in apps for value in (exe, label, 'off')))
        if selected is not None:
            chosen = [exe for exe, _ in apps if exe in selected.splitlines()]
            with tempfile.NamedTemporaryFile(mode='w', dir=CONFIG, delete=False) as output:
                json.dump(chosen, output)
                temporary = Path(output.name)
            temporary.replace(preset)
    elif option == 'open':
        if not preset.is_file():
            raise ValueError(tr('Save a group first.', 'Guarda primero un grupo.'))
        selected = json.loads(preset.read_text())
        for exe, _ in apps:
            if exe in selected:
                launch(exe)


@contextmanager
def quiet_notifications(reason):
    # The notification server drops the inhibition when this session bus client exits.
    from gi.repository import Gio, GLib

    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    server = 'org.freedesktop.Notifications'
    path = '/org/freedesktop/Notifications'
    cookie, = bus.call_sync(server, path, server, 'Inhibit',
                            GLib.Variant('(ssa{sv})', ('One OS', reason, {})),
                            GLib.VariantType.new('(u)'), Gio.DBusCallFlags.NONE, 3000).unpack()
    try:
        yield
    finally:
        bus.call_sync(server, path, server, 'UnInhibit', GLib.Variant('(u)', (cookie,)), None,
                      Gio.DBusCallFlags.NONE, 3000)


def games():
    if not shutil.which('gamemoderun'):
        raise ValueError(tr('GameMode is unavailable on this installation.', 'GameMode no está disponible en esta instalación.'))
    selected = dialog('--getopenfilename', str(HOME))
    if not selected:
        return
    game = Path(selected)
    if not game.is_file() or not os.access(game, os.X_OK):
        raise ValueError(tr('Select an executable game.', 'Selecciona un ejecutable del juego.'))
    overlay = shutil.which('mangohud')
    args = ['gamemoderun']
    if overlay and dialog('--yesno', tr('Show performance statistics?', '¿Mostrar estadísticas de rendimiento?')) is not None:
        args.append(overlay)
    if dialog('--yesno', tr('Silence notifications while playing?', '¿Silenciar los avisos durante la partida?')) is None:
        launch(*args, str(game))
        return
    with quiet_notifications(tr('Game mode', 'Modo Juego')):
        subprocess.run((*args, str(game)), check=False)


def capture_streams():
    nodes = json.loads(command('pw-dump').stdout)
    active = set()
    for node in nodes:
        info = node.get('info', {})
        if info.get('state') != 'running':
            continue
        media_class = info.get('props', {}).get('media.class', '')
        if media_class == 'Stream/Input/Video':
            active.add(tr('Video capture stream', 'Flujo de captura de vídeo'))
        elif media_class == 'Stream/Input/Audio':
            active.add(tr('Audio capture stream', 'Flujo de captura de audio'))
    return sorted(active)


def media_record():
    current = capture_streams()
    CONFIG.mkdir(mode=0o700, exist_ok=True, parents=True)
    file = CONFIG / 'capture-history.json'
    try:
        entries = json.loads(file.read_text())
    except (OSError, ValueError):
        entries = []
    if not entries and not current:
        return
    if entries and entries[-1]['streams'] == current:
        return
    entries.append({'time': datetime.now().astimezone().isoformat(timespec='seconds'), 'streams': current})
    with tempfile.NamedTemporaryFile(mode='w', dir=CONFIG, delete=False) as output:
        json.dump(entries[-100:], output)
        temporary = Path(output.name)
    temporary.replace(file)


def media():
    option = choose(tr('Capture activity', 'Actividad de captura'), (
        ('now', tr('Current capture streams', 'Flujos de captura actuales')),
        ('history', tr('View local capture history', 'Ver el historial local de capturas')),
        ('enable', tr('Enable capture history', 'Activar el historial de capturas')),
        ('disable', tr('Pause capture history', 'Pausar el historial de capturas')),
    ))
    if option == 'now':
        status = ', '.join(capture_streams()) or tr('No active PipeWire capture streams detected.',
                                                   'PipeWire no detecta flujos de captura activos.')
        dialog('--msgbox', status)
    elif option == 'history':
        content = read(CONFIG / 'capture-history.json')
        entries = json.loads(content) if content else []
        report = '\n'.join(f"{row['time']}    {', '.join(row['streams']) or '—'}" for row in entries)
        document(tr('Capture history', 'Historial de capturas'),
                 report or tr('There are no recorded events.', 'No hay eventos registrados.'))
    elif option in ('enable', 'disable'):
        command('systemctl', '--user', option, '--now', 'oneos-capture-history.timer', timeout=30)
        dialog('--msgbox', tr('Capture history updated.', 'Historial de capturas actualizado.'))


def native(group):
    rows = NATIVE[group]
    if len(rows) == 1:
        launch('kcmshell6', rows[0][0])
        return
    picked = choose(TITLE, tuple((str(i), tr(english, spanish)) for i, (_, english, spanish) in enumerate(rows)))
    if picked is not None:
        launch('kcmshell6', rows[int(picked)][0])


def voice(action, value):
    if action in ('volume', 'brightness') and not 0 <= value <= 100:
        raise ValueError('Choose an intensity between 0 and 100')
    if action == 'volume':
        command('wpctl', 'set-volume', '@DEFAULT_AUDIO_SINK@', f'{value}%')
    elif action == 'brightness':
        command('brightnessctl', '--class=backlight', 'set', f'{value}%')
    elif action == 'quiet':
        command('systemd-run', '--user', '--collect', '--quiet', '--property=Type=notify',
                '--property=NotifyAccess=all', '--property=TimeoutStartSec=8s', '/usr/bin/python3',
                str(LIBRARY / 'desktop_tools.py'), 'inhibit', str(value))
    elif action == 'timer':
        if not 1 <= value <= 120:
            raise ValueError('Choose between 1 and 120 minutes')
        command('systemd-run', '--user', '--collect', '--quiet', f'--on-active={value}m',
                '/usr/bin/notify-send', 'BIX', tr('Timer complete', 'Temporizador terminado'))
    else:
        raise ValueError('Unknown voice action')


def migrate_shortcut():
    storage = Path(os.environ.get('XDG_DATA_HOME') or HOME / '.local/share') / 'oneos/legacy-shortcuts'
    result = command('xdg-user-dir', 'DESKTOP', check=False)
    if result.returncode or not result.stdout.strip():
        return
    desktop = Path(result.stdout.strip()).resolve()
    home = HOME.resolve()
    if desktop == home or not desktop.is_relative_to(home):
        return
    for shortcut in desktop.glob('*.desktop'):
        if shortcut.is_symlink() or not shortcut.is_file() or shortcut.stat().st_size > 65536:
            continue
        text = read(shortcut)
        if re.search(r'(?im)^Name=Install PearOS(?: NiceC0re| Goldwing)?$', text) and re.search(
                r'(?im)^Exec=.*(?:calamares|pearOS-installer|system_install)', text):
            storage.mkdir(mode=0o700, parents=True, exist_ok=True)
            saved = storage / shortcut.name
            if not saved.exists():
                shutil.move(shortcut, saved)


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == 'voice':
        voice(sys.argv[2], int(sys.argv[3]))
        return
    action = sys.argv[1]
    if action == 'inhibit':
        with quiet_notifications('BIX'):
            command('systemd-notify', '--ready')
            time.sleep(min(max(int(sys.argv[2]), 1), 3600))
        return
    if action == 'media-record':
        media_record()
        return
    if action == 'migrate-shortcut':
        migrate_shortcut()
        return
    if action in APP_ACTIONS:
        for arguments in APP_ACTIONS[action]:
            if shutil.which(arguments[0]):
                launch(*arguments)
                return
        raise ValueError(tr('The native application is unavailable.', 'La aplicación nativa no está disponible.'))
    if action in NATIVE:
        native(action)
    elif action in {'graphics-once', 'rollback', 'repair-boot-menu'}:
        maintenance(action)
    elif action == 'disks':
        document(tr('Storage inspection', 'Revisión de unidades'), disk_report())
    elif action == 'diagnostics':
        diagnostics()
    elif action == 'history':
        history()
    elif action == 'search':
        search(sys.argv[2] if len(sys.argv) > 2 else '')
    elif action == 'workspaces':
        workspaces()
    elif action == 'tiles':
        document(tr('Window shortcuts', 'Atajos de ventanas'), tr(
            'Meta + Left / Right    Tile to one side\nMeta + Up / Down    Tile to the top or bottom\nMeta + T    Edit the screen layout',
            'Meta + Izquierda / Derecha    Colocar a un lado\nMeta + Arriba / Abajo    Colocar arriba o abajo\nMeta + T    Editar la distribución'))
    elif action == 'media':
        media()
    elif action == 'games':
        games()
    else:
        raise ValueError('Unknown One OS desktop action')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ImportError, subprocess.SubprocessError) as error:
        if len(sys.argv) > 1 and sys.argv[1] != 'voice':
            dialog('--error', getattr(error, 'stderr', '') or str(error))
        else:
            print(str(error), file=sys.stderr)
        sys.exit(1)

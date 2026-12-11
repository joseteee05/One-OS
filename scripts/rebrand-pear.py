#!/usr/bin/env python3
"""Apply One OS artwork and visible labels to the stock Goldwing desktop."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess


PROJECT = Path(__file__).resolve().parents[1]
BRAND = PROJECT / 'branding'
PRODUCT = re.compile(r'(?<![\w/.-])pear\s*os(?![\w/.-])(?:\s+(?:Goldwing|NiceC0re)(?:\s+Beta)?)?', re.I)
DESKTOP_FIELD = re.compile(r'^(Name|GenericName|Comment|Keywords)(?:\[[^]]+\])?=')
WEB_MIME = ('text/html', 'application/xhtml+xml', 'x-scheme-handler/http', 'x-scheme-handler/https')
BROWSER = 'com.ione.onebrowser.desktop'
VERSION = (BRAND / 'oneos-version').read_text().strip()
INSTALL_APP = 'calamares-install-debian.desktop'
LIVE_INSTALLER_APPLET = 'io.oneos.liveinstaller'
INSTALL_COMMAND = '/usr/bin/pkexec /usr/local/sbin/oneos-live-installer'
WALLPAPER = '/usr/share/wallpapers/OneOS/contents/images/1920x1080.jpg'
APPLICATION_ICONS = {
    'org.gnome.Nautilus.desktop': 'files', 'org.kde.kmail2.desktop': 'mail',
    'org.gnome.Maps.desktop': 'maps', 'org.kde.gwenview.desktop': 'photos',
    'pearos-calendar.desktop': 'calendar', 'pearos-contacts.desktop': 'contacts',
    'pearos-todo.desktop': 'tasks', 'pearos-notes.desktop': 'notes',
    'org.kde.elisa.desktop': 'music', 'org.gnome.Software.desktop': 'store',
    'org.kde.kdeconnect.app.desktop': 'link', 'calculator.desktop': 'calculator',
    'org.kde.discover.desktop': 'store', 'org.kde.kclock.desktop': 'clock',
    'pearos-systemsettings.desktop': 'settings', 'systemsettings.desktop': 'settings',
}


def visible(text):
    return PRODUCT.sub('One OS', text)


def set_values(path, section, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text() if path.is_file() else ''
    match = re.search(rf'(?ms)^\[{re.escape(section)}\]\n.*?(?=^\[|\Z)', text)
    existing = match[0] if match else f'[{section}]\n'
    for key, value in values.items():
        line = f'{key}={value}\n'
        existing, count = re.subn(rf'(?m)^{re.escape(key)}(?:\[\$d\])?=[^\n]*\n?', lambda _: line, existing)
        if not count:
            existing = existing.rstrip('\n') + '\n' + line
    output = text[:match.start()] + existing + text[match.end():] if match else text.rstrip() + '\n' + existing
    path.write_text(output.lstrip('\n'))


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.unlink(missing_ok=True)
    shutil.copyfile(source, destination)
    destination.chmod(0o644)


def replace_text(path, function):
    if path.is_file() and not path.is_symlink():
        text = path.read_text()
        updated = function(text)
        if updated != text:
            path.write_text(updated)


def installed_visual_defaults(root):
    profile = root / 'etc/skel/.config'
    set_values(profile / 'kwinrc', 'Windows', {'Placement': 'Centered'})
    effects = ('macsimize6', 'truely-maximized', 'magiclamp', 'sheet', 'pearos-busywatcher')
    set_values(profile / 'kwinrc', 'Plugins', {name + 'Enabled': 'false' for name in effects})
    set_values(profile / 'kdeglobals', 'KDE', {'AnimationDurationFactor': '0.65'})
    set_values(profile / 'autostart/pearos-notch.desktop', 'Desktop Entry', {'Hidden': 'true'})

    layout = profile / 'plasma-org.kde.plasma.desktop-appletsrc'
    dock = re.search(r'(?m)^\[(Containments\]\[\d+\]\[Applets\]\[\d+)\]\n[^\[]*?^plugin=PearDock$',
                     layout.read_text())
    if not dock:
        raise RuntimeError('The installed desktop dock configuration is missing')
    set_values(layout, dock[1] + '][Configuration][General', {'skinBlur': 'false'})

    dock_qml = root / 'usr/share/plasma/plasmoids/PearDock/contents/ui/main.qml'
    source = dock_qml.read_text()
    for setting in ('blur', 'liquidGelEffect'):
        original = f'{setting}: config.{setting},'
        if source.count(original) != 1:
            raise RuntimeError(f'The dock {setting} option has changed')
        source = source.replace(original, f'{setting}: Plasmoid.configuration.skinBlur && config.{setting},')
    if 'function onSkinNameChanged()' not in source:
        raise RuntimeError('The dock skin change handler has changed')
    source = source.replace('function onSkinNameChanged()', 'function onSkinBlurChanged() { loadSkinConfig(); }\n'
                            '            function onSkinNameChanged()', 1)
    dock_qml.write_text(source)


def add_live_installer_applet(root, layout):
    package = BRAND / 'live-installer-applet'
    target = root / 'usr/share/plasma/plasmoids' / LIVE_INSTALLER_APPLET
    for name in ('metadata.json', 'contents/ui/main.qml'):
        copy(package / name, target / name)

    text = layout.read_text()
    desktop = re.search(r'(?m)^\[Containments\]\[(\d+)\]\n(?=[^\[]*^lastScreen=0$)'
                        r'[^\[]*?^plugin=org.kde.plasma.folder$', text)
    if not desktop:
        raise RuntimeError('The primary Live desktop containment is missing')
    desktop_section = f'Containments][{desktop[1]}'
    existing_ids = [int(value) for value in re.findall(r'(?m)^\[Containments\]\[\d+\]\[Applets\]\[(\d+)\]', text)]
    applet = max(existing_ids) + 1
    set_values(layout, f'{desktop_section}][Applets][{applet}',
               {'immutability': '1', 'plugin': LIVE_INSTALLER_APPLET})

    placement = {}
    section = text[desktop.start():].partition('\n[')[0]
    for key in re.findall(r'(?m)^(ItemGeometries[^=]*)=', section):
        previous = re.search(rf'(?m)^{re.escape(key)}=(.*)$', section)[1]
        width = re.search(r'-(\d+)x', key)
        x = int(width[1]) - 126 if width else 248
        placement[key] = f'{previous.rstrip(";")};Applet-{applet}:{x},8,112,88,0;'
    for width, height in ((1024, 600), (1280, 800), (1366, 768), (1600, 900), (1920, 1080)):
        key = f'ItemGeometries-{width}x{height}'
        if key not in placement:
            placement[key] = f'Applet-{applet}:{width - 126},8,112,88,0;'
    set_values(layout, desktop_section, placement)


def remove_legacy_assistant_popup(root):
    privacy = root / 'usr/share/plasma/plasmoids/PearPrivacy/contents/ui/main.qml'
    source = privacy.read_text()
    # The legacy assistant opens a WebEngine popup whenever its status file
    # is absent, even when nobody asked to open an assistant.
    sections = (
        ('    property bool piriStatusReady:', '    Plasma5Support.DataSource {\n        id: cameraChecker'),
        ('    function checkPiriStatus()', '    function checkScreenRecording()'),
        ('            MouseArea {\n                id: piriIconArea', '            MouseArea {\n                id: cameraPillArea'),
    )
    for first, following in sections:
        start = source.index(first)
        end = source.index(following, start)
        source = source[:start] + source[end:]
    popup = source.index('    PlasmaCore.Dialog {\n        id: piriDialog')
    end = source.rindex('\n}')
    source = source[:popup].rstrip() + source[end:]
    source = re.sub(r'(?m)^ +checkPiri(?:Status|ShowIcon)\(\)\n', '', source)
    privacy.write_text(source.replace('import QtWebEngine\n', ''))


def desktop_identity(root, art, logo):
    apps = root / 'usr/share/icons/hicolor/256x256/apps'
    for image in sorted(art.glob('*.png')):
        copy(image, apps / f'oneos-vivid-{image.name}')
    for directory in ('usr/share/applications', 'usr/share/wayland-sessions', 'etc/xdg/autostart',
                      'etc/skel/.config/autostart', 'home/liveuser/.config/autostart', 'home/liveuser/Desktop'):
        for path in (root / directory).glob('*.desktop'):
            if not path.is_file() or path.is_symlink() or path.name in (BROWSER, 'system_install.desktop'):
                continue
            replace_text(path, lambda text: ''.join(visible(line) if DESKTOP_FIELD.match(line) else line
                                                    for line in text.splitlines(keepends=True)))
            if path.name in APPLICATION_ICONS:
                set_values(path, 'Desktop Entry', {'Icon': 'oneos-vivid-' + APPLICATION_ICONS[path.name]})
            if path.name == 'org.kde.discover.desktop':
                set_values(path, 'Desktop Entry', {'Name': 'One Store', 'Name[es]': 'Tienda de One OS'})
            if re.search(r'(?m)^Exec=pearos-welcome\b', path.read_text()):
                set_values(path, 'Desktop Entry', {'Hidden': 'true', 'NoDisplay': 'true'})
    menu_entry = root / 'usr/share/applications' / INSTALL_APP
    if not menu_entry.is_file():
        raise RuntimeError('The registered Live installer is missing')
    set_values(menu_entry, 'Desktop Entry', {
        'Name': 'Install One OS', 'Name[es]': 'Instalar One OS',
        'GenericName': 'System Installer', 'GenericName[es]': 'Instalador del sistema',
        'Comment': 'Install One OS on this computer', 'Comment[es]': 'Instala One OS en este equipo',
        'Keywords': 'system;installation;installer;', 'Exec': INSTALL_COMMAND,
        'Icon': '/usr/share/pixmaps/pearos-logo.png',
    })
    (root / 'home/liveuser/Desktop/system_install.desktop').unlink(missing_ok=True)
    live_config = root / 'home/liveuser/.config'
    set_values(live_config / 'autostart/pearos-notch.desktop', 'Desktop Entry', {'Hidden': 'true'})
    add_live_installer_applet(root, live_config / 'plasma-org.kde.plasma.desktop-appletsrc')

    for destination in ('etc/xdg/mimeapps.list', 'etc/skel/.config/mimeapps.list', 'home/liveuser/.config/mimeapps.list'):
        set_values(root / destination, 'Default Applications', {mime: BROWSER + ';' for mime in WEB_MIME})

    for config in ('etc/skel/.config', 'home/liveuser/.config'):
        directory = root / config
        for path in directory.glob('*appletsrc'):
            text = path.read_text()
            # Apply the same defaults to the Live and newly created user sessions.
            # The weather widget remains available to add from Plasma.
            sections = re.split(r'(?m)(?=^\[)', text)
            weather = [entry.partition('\n')[0] for entry in sections
                       if re.search(r'(?m)^plugin=PearWeather$', entry)]
            text = ''.join(entry for entry in sections if not any(
                entry.startswith(group + '\n') or entry.startswith(group + '[') for group in weather))
            text = re.sub(r'(?m)^(Image|PreviewImage)=(?:file://)?/usr/share/(?:extras/wallpapers|wallpapers)/.+$',
                          lambda match: f'{match[1]}={WALLPAPER}', text)
            text = re.sub(r'(?m)^launchers=.*$', lambda match: match[0].replace(
                'applications:org.gnome.Software.desktop', 'applications:org.kde.discover.desktop'), text)
            path.write_text(text)
        lock = directory / 'kscreenlockerrc'
        set_values(lock, 'Greeter][Wallpaper][org.kde.image][General',
                   {'Image': WALLPAPER, 'PreviewImage': WALLPAPER})
        set_values(directory / 'kwinrc', 'org.kde.kdecoration2', {'ButtonsOnLeft': '', 'ButtonsOnRight': 'IAX'})
        for toolkit in ('gtk-3.0', 'gtk-4.0'):
            set_values(directory / toolkit / 'settings.ini', 'Settings',
                       {'gtk-decoration-layout': ':minimize,maximize,close'})

    # Use the same compositor defaults in both sessions and avoid the effects on translucent menus.
    for config in ('etc/xdg', 'etc/skel/.config', 'home/liveuser/.config'):
        set_values(root / config / 'kwinrc', 'Plugins', {
            'blurEnabled': 'false', 'contrastEnabled': 'false', 'forceblurEnabled': 'false',
            'translucencyEnabled': 'false',
            'kwin4_effect_pearostinterEnabled': 'false', 'libkwin4_effect_pearostinterEnabled': 'false',
        })

    installed_visual_defaults(root)
    remove_legacy_assistant_popup(root)

    for theme in ('pearOS', 'pearOS-dark'):
        splash = root / 'usr/share/plasma/look-and-feel' / theme / 'contents/splash/images/drawing.svg'
        if not splash.is_file():
            raise RuntimeError(f'Missing expected Plasma splash image: {splash}')
        copy(BRAND / 'oneos-icon.svg', splash)
        replace_text(splash.parent.parent / 'Splash.qml', lambda text: text.replace(
            'height: 120\n            width: 90', 'height: 100\n            width: 100'))
    copy(BRAND / 'oneos-icon.svg', root / 'usr/share/extras/drawing.svg')
    copy(BRAND / 'oneos-icon.svg', root / 'usr/share/extras/drawing-black.svg')
    copy(BRAND / 'oneos-icon.svg', root / 'usr/share/extras/pearlogo.svg')
    copy(logo, root / 'usr/share/pixmaps/pearos-logo.png')
    copy(logo, apps / 'oneos-logo.png')
    dock = root / 'usr/share/plasma/plasmoids/PearDock/contents/ui/integrations'
    replace_text(dock / 'PearFinder.qml', lambda text: text.replace('i18n("Pinder")', 'i18n("Files")')
                 .replace('iconName: "org.gnome.files"', 'iconName: "oneos-vivid-files"'))
    replace_text(dock / 'PearLauncher.qml', lambda text: text.replace('Qt.resolvedUrl("icons/appicons/launchpad_light.png")',
                 '"file:///usr/share/icons/hicolor/256x256/apps/oneos-vivid-launcher.png"'))
    replace_text(dock / 'PearTrash.qml', lambda text: text.replace('hasContents ? "user-trash-full" : "user-trash"',
                 'hasContents ? "user-trash-full" : "oneos-vivid-trash"'))
    plasmoids = root / 'usr/share/plasma/plasmoids'
    replace_text(plasmoids / 'PearAppTitle/contents/config/main.xml',
                 lambda text: text.replace('<default>Pinder</default>', '<default>ONE OS</default>'))
    app_title = plasmoids / 'PearAppTitle/contents/ui/main.qml'
    replace_text(app_title, lambda text: text.replace('Tools.getText()', '''
        {
            const label = String(Tools.getText() || "")
            const app = activeTaskItem ? activeTaskItem.appName : ""
            if (/^calamares(?:\\.desktop)?$/i.test(app) || /^calamares$/i.test(label.trim()))
                return Qt.locale().name.startsWith("es") ? "Instalador de One OS" : "One OS Installer"
            return label
        }'''.strip(), 1))
    menu = plasmoids / 'xyz.pearos.pearmenu/contents'
    replace_text(menu / 'config/main.xml', lambda text: text
                 .replace('<default>system-overview</default>', '<default>/usr/bin/oneos-settings</default>')
                 .replace('<default>systemsettings1</default>', '<default>/usr/bin/oneos-settings</default>')
                 .replace('<default>pamac-manager</default>', '<default>/usr/bin/plasma-discover</default>'))
    replace_text(menu / 'ui/MainMenuButton.qml', lambda text: text.replace('i18n("About This Pear")',
                 'Qt.locale().name.startsWith("es") ? "Acerca de ONE OS" : i18n("About ONE OS")')
                 .replace('KCMLauncher.openInfoCenter("")', 'executable.exec("/usr/bin/oneos-settings")')
                 .replace('KCMLauncher.openSystemSettings("")', 'executable.exec("/usr/bin/oneos-settings")'))
    for metadata in ('usr/share/plasma/plasmoids', 'usr/share/kwin/effects', 'usr/share/plasma/look-and-feel'):
        for path in (root / metadata).glob('*/metadata.json'):
            if path.is_symlink():
                continue
            data = json.loads(path.read_text())
            plugin = data.get('KPlugin', {})
            changes = {}
            for key, value in plugin.items():
                if isinstance(value, str) and key.startswith(('Name', 'Description')):
                    label = visible(value)
                    if key.startswith('Name'):
                        label = re.sub(r'\bPear\b', 'One OS', label, flags=re.I)
                    if label != value:
                        changes[key] = label
            if changes:
                plugin.update(changes)
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def oneos_apps(root):
    library = root / 'usr/lib/oneos'
    share = root / 'usr/share/oneos/settings'
    applications = root / 'usr/share/applications'
    for file in ('Main.qml', 'sections.json'):
        copy(BRAND / 'settings' / file, share / file)
    for name in ('OneSilver.colors', 'OneMidnight.colors'):
        copy(BRAND / name, root / 'usr/share/color-schemes' / name)
    wallpaper = root / WALLPAPER.lstrip('/')
    copy(BRAND / 'oneos-12-wallpaper.jpg', wallpaper)
    (wallpaper.parent.parent.parent / 'metadata.json').write_text(json.dumps({'KPlugin': {'Id': 'OneOS', 'Name': 'One OS'}}) + '\n')
    settings = {'Name': 'One OS Settings', 'Name[es]': 'Ajustes de One OS', 'Type': 'Application',
                'Exec': '/usr/bin/oneos-settings', 'Icon': 'oneos-vivid-settings',
                'Categories': 'System;Settings;', 'Terminal': 'false'}
    set_values(applications / 'pearos-systemsettings.desktop', 'Desktop Entry', settings)
    browser = library / 'launch-browser'
    copy(BRAND / 'oneos-browser-launch.sh', browser)
    browser.chmod(0o755)
    set_values(applications / BROWSER, 'Desktop Entry', {'Exec': '/usr/lib/oneos/launch-browser %U'})
    for name in ('one_recovery.py', 'oneos-recovery-dialog.py', 'one_updates.py'):
        copy(BRAND / name, library / name)
    for source, target in (('oneos-maintain.sh', 'maintain'), ('oneos-plasma-update-dialog.sh', 'updates-dialog')):
        copy(BRAND / source, library / target)
        (library / target).chmod(0o755)
    copy(BRAND / 'org.oneos.maintain.policy', root / 'usr/share/polkit-1/actions/org.oneos.maintain.policy')
    for file, name, translated, executable, icon in (
        ('oneos-updates.desktop', 'One OS Updates', 'Actualizaciones de One OS', '/usr/lib/oneos/updates-dialog', 'updates'),
        ('oneos-recovery.desktop', 'One OS Recovery', 'Recuperación de One OS', '/usr/bin/python3 /usr/lib/oneos/oneos-recovery-dialog.py', 'recovery'),
    ):
        set_values(applications / file, 'Desktop Entry', {'Type': 'Application', 'Name': name,
                   'Name[es]': translated, 'Exec': executable, 'Icon': f'oneos-vivid-{icon}',
                   'Categories': 'System;Settings;', 'Terminal': 'false'})
    theme = root / 'usr/share/sddm/themes/oneos'
    for name in ('Main.qml', 'metadata.desktop'):
        copy(BRAND / 'sddm/oneos' / name, theme / name)
    (theme / 'theme.conf').write_text(f'[General]\nbackground={WALLPAPER}\n'
                                    'logo=/usr/share/pixmaps/pearos-logo.png\n')
    set_values(root / 'etc/sddm.conf.d/90-oneos-theme.conf', 'Theme', {'Current': 'oneos'})
    for name in ('.face', '.face.icon'):
        copy(root / 'usr/share/pixmaps/pearos-logo.png', root / 'etc/skel' / name)
    copy(BRAND / 'oneos-icon.svg', root / 'usr/share/icons/hicolor/scalable/apps/oneos-logo.svg')
    sound_theme = root / 'usr/share/sounds/one-os'
    for sound in sorted((BRAND / 'sounds').glob('*.wav')):
        copy(sound, sound_theme / 'stereo' / sound.name)
    (sound_theme / 'index.theme').write_text('[Sound Theme]\nName=One OS\nInherits=ocean,freedesktop\n'
                                            'Directories=stereo\n\n[stereo]\nOutputProfile=stereo\n')
    for event, sound in {'message-new-instant': 'spark', 'notification': 'pulse', 'alarm-clock-elapsed': 'sunrise',
                         'timer-elapsed': 'timer'}.items():
        (sound_theme / 'stereo' / f'{event}.wav').symlink_to(f'{sound}.wav')
    for name in ('etc/xdg/kdeglobals', 'etc/skel/.config/kdeglobals', 'home/liveuser/.config/kdeglobals'):
        set_values(root / name, 'Sounds', {'Theme': 'one-os'})
    (root / 'etc/oneos-plasma-release').write_text(VERSION + '\n')


def first_setup_rendering(setup):
    wizard = setup / 'gtkapp'
    main = wizard / '__main__.py'
    source, renderer = re.subn(
        r'(?s)# Gsk\.GLShader.*?(?=\nimport gi)',
        '# Match the physical and virtual first-run renderer before GTK initializes.\n'
        'os.environ["GSK_RENDERER"] = "cairo"\n', main.read_text(), count=1)
    if renderer != 1:
        raise RuntimeError('The expected first-setup renderer initialization is missing')
    source = source.replace('from .pages.hello import HelloPage', 'from .pages.oneos_welcome import HelloPage, WelcomePage')
    source = source.replace('        from .pages.welcome import WelcomePage\n', '')
    source = source.replace('Gtk.StackTransitionType.CROSSFADE', 'Gtk.StackTransitionType.NONE')
    source = source.replace('        self.i18n = I18n("en_US")', '''        requested = next((os.environ[key] for key in ("LC_ALL", "LC_MESSAGES", "LANG")
                          if os.environ.get(key)), "en_US").split(".")[0]
        if requested not in {language["code"] for language in list_languages()}:
            requested = "en_US"
        self.i18n = I18n(requested)
        self.state.lng = requested''')
    source = source.replace('from .i18n import I18n', 'from .i18n import I18n, list_languages')
    main.write_text(source)
    copy(BRAND / 'oneos-first-setup-welcome.py', wizard / 'pages/oneos_welcome.py')

    style = wizard / 'style.css'
    style.write_text(style.read_text() + '\n' + (BRAND / 'oneos-first-setup.css').read_text())
    strings = {
        'continue': 'Continuar', 'welcome': 'Bienvenido a One OS',
        'startDescription': 'Configura tu equipo en unos pasos.',
        'finishDescription': 'Tu cuenta está lista. Termina de preparar el escritorio.',
        'country': 'Elige tu país o región', 'wifi': 'Selecciona una red Wi‑Fi',
        'scanning': 'Buscando redes…', 'noNetworks': 'Puedes continuar sin conectarte a una red Wi‑Fi.',
        'chooseNetwork': 'Elige una red o continúa sin conectarte.', 'password': 'Contraseña',
        'join': 'Conectar', 'connected': 'Conectado', 'connecting': 'Conectando a ',
        'connectFailed': 'No se pudo conectar: ', 'unspecifiedError': 'error desconocido',
    }
    for language in ('es_ES', 'es_MX'):
        translation = setup / 'app/i18n' / (language + '.json')
        data = json.loads(translation.read_text())
        data['oneosSetup'] = strings
        translation.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    widgets = wizard / 'widgets.py'
    source = widgets.read_text()
    anchor = '        card.set_size_request(800, 600)'
    compact = '''        monitors = Gdk.Display.get_default().get_monitors()
        geometry = monitors.get_item(0).get_geometry() if monitors.get_n_items() else None
        if geometry and (geometry.height < 680 or geometry.width < 848):
            card.set_size_request(min(800, max(320, geometry.width - 36)),
                                  min(600, max(300, geometry.height - 70)))
            scroller = Gtk.ScrolledWindow()
            scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            scroller.set_margin_bottom(60)
            scroller.set_hexpand(True)
            scroller.set_vexpand(True)
            scroller.set_child(content)
            card.append(scroller)
        else:
            card.set_size_request(800, 600)
            card.append(content)'''
    if source.count(anchor) != 1 or source.count('        card.append(content)\n') != 1:
        raise RuntimeError('The expected first-setup card layout is missing')
    source = source.replace('        card.append(content)\n', '').replace(anchor, compact)
    source = source.replace('from gi.repository import Gtk', 'from gi.repository import Gdk, GLib, Gtk')
    start = source.index('def make_accessibility_footer():')
    end = source.index('def page_root(', start)
    source = source[:start] + '''def make_accessibility_footer():
    spanish = GLib.get_language_names()[0].lower().startswith("es")
    text = ("Usa Tabulador para moverte y Intro para activar un control."
            if spanish else "Use Tab to move and Enter to activate a control.")
    footer = Gtk.Label(label=text, wrap=True, justify=Gtk.Justification.CENTER)
    footer.add_css_class("accessibility-footer-label")
    footer.set_halign(Gtk.Align.CENTER)
    footer.set_margin_top(14)
    return footer


''' + source[end:]
    widgets.write_text(source)

    country = wizard / 'pages/country.py'
    source = country.read_text()
    start = source.index('    def on_show(self):')
    end = source.index('    def _on_back(self):', start)
    source = source[:start] + '''    def on_show(self):
        if self.app.state.country:
            self.select_list.select_value(self.app.state.country)
            return
        if self._suggestions_applied:
            return
        self._suggestions_applied = True
        locale = self.app.i18n.lng
        region = locale.split("_")[-1].upper()
        guess = _LOCALE_REGION_TO_COUNTRY.get(region)
        if guess in COUNTRIES:
            items = [(guess, guess), (SEPARATOR, None)]
            items.extend((country, country) for country in COUNTRIES if country != guess)
            self.select_list.set_items(items)
            self.select_list.select_value(guess)

''' + source[end:]
    source = source.replace('import threading\n', '').replace('from .. import network_backend as netbackend\n', '')
    source = source.replace('make_title("Select Your Country or Region")',
                            'make_title(app.t("oneosSetup.country", "Select Your Country or Region"))')
    source = source.replace('forward_label="Continue"', 'forward_label=app.t("oneosSetup.continue", "Continue")')
    country.write_text(source)
    replace_text(wizard / 'pages/common.py',
                 lambda text: text.replace('scroller.set_margin_top(50)', 'scroller.set_margin_top(22)'))

    wifi = wizard / 'pages/wifi.py'
    source = wifi.read_text().replace('from gi.repository import Gtk, GLib', 'from gi.repository import Gtk, GLib, Pango')
    source = source.replace('make_title("Select a Wi-Fi Network")',
                            'make_title(app.t("oneosSetup.wifi", "Select a Wi-Fi Network"))\n'
                            '        self.title.add_css_class("oneos-wifi-title")')
    source = source.replace('make_description("Scanning for networks...")',
                            'make_description(app.t("oneosSetup.scanning", "Scanning for networks…"))\n'
                            '        self.status.add_css_class("oneos-wifi-status")')
    source = source.replace('        self.listbox.add_css_class("wizard-list")\n', '')
    source = source.replace('        scroller.set_child(self.listbox)',
                            '        scroller.add_css_class("wizard-list")\n'
                            '        scroller.set_child(self.listbox)\n'
                            '        scroller.set_overflow(Gtk.Overflow.HIDDEN)')
    source = source.replace('scroller.set_propagate_natural_width(False)', 'scroller.set_propagate_natural_width(True)')
    source = source.replace('scroller.set_min_content_width(520)', 'scroller.set_min_content_width(410)')
    source = source.replace('scroller.set_max_content_width(520)', 'scroller.set_max_content_width(490)\n'
                            '        scroller.set_size_request(410, 200)')
    source = source.replace('scroller.set_min_content_height(180)', 'scroller.set_min_content_height(200)')
    source = source.replace('scroller.set_max_content_height(180)', 'scroller.set_max_content_height(200)')
    source = source.replace('placeholder_text="Password"', 'placeholder_text=app.t("oneosSetup.password", "Password")')
    source = source.replace('Gtk.Button(label="Join")', 'Gtk.Button(label=app.t("oneosSetup.join", "Join"))')
    source = source.replace('forward_label="Continue"', 'forward_label=app.t("oneosSetup.continue", "Continue")')
    source = source.replace('self.status.set_label("Scanning for networks...")',
                            'self.status.set_label(self.app.t("oneosSetup.scanning", "Scanning for networks…"))')
    source = source.replace('self.status.set_label("No networks found. You can continue without Wi-Fi.")',
                            'self.status.set_label(self.app.t("oneosSetup.noNetworks", "You can continue without Wi-Fi."))')
    source = source.replace('self.status.set_label("Select a network to join, or skip for now.")',
                            'self.status.set_label(self.app.t("oneosSetup.chooseNetwork", "Choose a network or continue without one."))')
    start = source.index('            label_text = net["ssid"]')
    end = source.index('            self.listbox.append(row)', start)
    source = source[:start] + '''            row.ssid = net["ssid"]
            row.secured = bool(net["security"] and net["security"] != "--")
            connected = self.app.t("oneosSetup.connected", "Connected")
            label_text = row.ssid + (" · " + connected if net["active"] else "")
            label = Gtk.Label(label=label_text, xalign=0, hexpand=True)
            label.set_ellipsize(Pango.EllipsizeMode.END)
            label.set_max_width_chars(32)
            label.set_tooltip_text(label_text)
            box.append(label)
            if row.secured:
                box.append(Gtk.Image.new_from_icon_name("changes-prevent-symbolic"))
            meta = Gtk.Label(label=f'{net["signal"]}%')
            meta.set_margin_end(10)
            box.append(meta)
            row.set_child(box)
''' + source[end:]
    source = source.replace('        self._selected_ssid = row.ssid',
                            '        if self._selected_ssid != row.ssid:\n'
                            '            self.password_entry.set_text("")\n'
                            '        self._selected_ssid = row.ssid')
    source = source.replace('self.status.set_label("Connecting to " + self._selected_ssid + "...")',
                            'self.status.set_label(self.app.t("oneosSetup.connecting", "Connecting to ") + self._selected_ssid + "…")')
    source = source.replace('self.status.set_label("Connected.")',
                            'self.status.set_label(self.app.t("oneosSetup.connected", "Connected."))')
    source = source.replace('self.status.set_label("Could not connect: " + (error or "unknown error"))',
                            'self.status.set_label(self.app.t("oneosSetup.connectFailed", "Could not connect: ") +\n'
                            '                                  (error or self.app.t("oneosSetup.unspecifiedError", "unknown error")))')
    wifi.write_text(source)


def local_first_setup(root):
    setup = root / 'usr/share/pearOS-installer/post-install'
    first_setup_rendering(setup)
    main = setup / 'gtkapp/__main__.py'
    contents = main.read_text()
    anchor = '        self.stack.set_visible_child_name(name)\n'
    if contents.count(anchor) != 1:
        raise ValueError('The verified Goldwing setup navigation has changed')
    routing = (
        '        local_only = {"pearid", "analytics", "piri"}\n'
        '        if name in local_only:\n'
        '            current = self.stack.get_visible_child_name()\n'
        '            position = PAGE_ORDER.index(name)\n'
        '            backwards = current in PAGE_ORDER and PAGE_ORDER.index(current) > position\n'
        '            while name in local_only:\n'
        '                position += -1 if backwards else 1\n'
        '                name = PAGE_ORDER[position]\n'
    )
    main.write_text(contents.replace(anchor, routing + anchor))

    finish = setup / 'gtkapp/pages/finish.py'
    contents = finish.read_text()
    upload = '        threading.Thread(\n            target=self._upload_log_and_show, args=(upload_text,), daemon=True\n        ).start()'
    if contents.count(upload) != 1:
        raise ValueError('The verified Goldwing setup error handler has changed')
    finish.write_text(contents.replace(upload, '        uploading_label.set_label("See the setup log on this computer.")'))

    finalizer = setup / 'post_setup'
    contents = finalizer.read_text()
    start = contents.index('# Liquid Gel: requires internet to download source and packages')
    end = contents.index('echo "=== pearOS Installation Script Completed:', start)
    contents = contents[:start] + contents[end:]
    contents = contents.replace('Current=pearOS', 'Current=oneos')
    contents = contents.replace('purge -y electron npm plasma-sdk discover pearos-livecd-desktop',
                                'purge -y pearos-livecd-desktop')
    contents = contents.replace('# Log on desktop (default user when post-install runs after first boot)',
                                '# Keep the privileged setup log separate from the desktop.')
    contents = contents.replace('LOG_DIR="/home/default/Desktop"\nmkdir -p "$LOG_DIR"',
                                'LOG_DIR="/var/log/oneos"\ninstall -d -m0700 "$LOG_DIR"')
    finalizer.write_text(contents)
    replace_text(finish, lambda text: text.replace('/home/default/Desktop/post-install.log',
                                                   '/var/log/oneos/post-install.log'))


def configure_offline_install(root):
    packages = root / 'etc/calamares/modules/packages.conf'
    text = packages.read_text()
    install = re.search(r'(?m)^  - install:\n((?:      - [\w.+-]+\n)+)', text)
    if not install or not re.match(r'  - try_remove:\n', text[install.end():]):
        raise RuntimeError('Unexpected Calamares package operations in the pinned base')
    required = re.findall(r'(?m)^      - ([\w.+-]+)$', install[1])
    installed = subprocess.run(
        ['dpkg-query', f'--admindir={root / "var/lib/dpkg"}', '-W',
         '-f=${Package} ${db:Status-Status}\n', *required],
        capture_output=True, check=False, text=True,
    )
    statuses = dict(line.split(maxsplit=1) for line in installed.stdout.splitlines())
    missing = [name for name in required if statuses.get(name) != 'installed']
    if missing:
        raise RuntimeError('Required for offline installation: ' + ', '.join(missing))
    installed.check_returncode()
    # Calamares copies these packages with the image. Keep the existing live-only cleanup.
    packages.write_text(text[:install.start()] + text[install.end():])
    print('Verified offline installer packages: ' + ', '.join(required), flush=True)


def configure_installer_entropy(root):
    config = root / 'etc/calamares/modules/machineid.conf'
    lines = config.read_text().splitlines(keepends=True)
    if not (root / 'var/lib/systemd').is_dir() or not any(
            line.strip() == '- /var/lib/systemd/random-seed' for line in lines):
        raise RuntimeError('The systemd entropy destination is missing from the pinned base')
    # Only systemd consumes a saved seed on this image. The legacy urandom
    # location is absent in the Live filesystem and can abort machineid.
    config.write_text(''.join(line for line in lines
                              if line.strip() != '- /var/lib/urandom/random-seed'))


def configure_installed_boot(root):
    defaults = root / 'etc/default/grub'
    settings = defaults.read_text()
    settings = re.sub(r'(?m)^GRUB_DISTRIBUTOR=.*$', 'GRUB_DISTRIBUTOR="One OS"', settings)
    settings = re.sub(r'(?m)^GRUB_TIMEOUT_STYLE=.*\n', '', settings)
    settings = re.sub(r'(?m)^GRUB_TIMEOUT=\d+$', 'GRUB_TIMEOUT_STYLE=hidden\nGRUB_TIMEOUT=2', settings)

    # These options apply only to normal Linux entries. GRUB still makes its
    # diagnostic and recovery entries available through Advanced options.
    arguments = ('quiet', 'splash', 'loglevel=3', 'systemd.show_status=error',
                 'rd.systemd.show_status=error', 'vt.global_cursor_default=0')

    def default_arguments(match):
        flags = tuple(flag for flag in match[1].split()
                      if flag.partition('=')[0] not in {arg.partition('=')[0] for arg in arguments})
        return f'GRUB_CMDLINE_LINUX_DEFAULT="{" ".join(flags + arguments)}"'

    settings, count = re.subn(r'(?m)^GRUB_CMDLINE_LINUX_DEFAULT="([^"]*)"$', default_arguments, settings)
    if count != 1:
        raise RuntimeError('Unexpected default GRUB command line in the pinned base')
    defaults.write_text(settings)

    # The Debian generator has a separate switch for its own loading messages.
    generator = root / 'etc/grub.d/10_linux'
    script, count = re.subn(r'(?m)^quiet_boot="[01]"$', 'quiet_boot="1"', generator.read_text())
    if count != 1:
        raise RuntimeError('Unexpected quiet boot setting in the pinned GRUB generator')
    generator.write_text(script)


def install_identity(root, logo):
    installer = root / 'usr/local/sbin/oneos-live-installer'
    copy(BRAND / 'oneos-live-installer', installer)
    installer.chmod(0o755)
    copy(BRAND / 'io.oneos.live-installer.policy', root / 'usr/share/polkit-1/actions/io.oneos.live-installer.policy')
    copy(BRAND / '49-oneos-live-installer.rules', root / 'etc/polkit-1/rules.d/49-oneos-live-installer.rules')
    info = root / 'usr/lib/os-release'
    contents = info.read_text()
    values = {'NAME': 'ONE OS', 'PRETTY_NAME': f'ONE OS {VERSION}', 'VERSION': VERSION, 'VERSION_ID': VERSION,
              'LOGO': 'oneos-logo',
              'HOME_URL': 'https://github.com/joseteee05/One-OS', 'DOCUMENTATION_URL': 'https://github.com/joseteee05/One-OS',
              'SUPPORT_URL': 'https://github.com/joseteee05/One-OS/issues', 'BUG_REPORT_URL': 'https://github.com/joseteee05/One-OS/issues'}
    for key, value in values.items():
        contents, count = re.subn(rf'(?m)^{key}=.*$', f'{key}="{value}"', contents)
        if not count:
            contents += f'{key}="{value}"\n'
    info.write_text(contents)
    if not (root / 'etc/os-release').is_symlink():
        (root / 'etc/os-release').write_text(contents)
    replace_text(root / 'etc/issue', visible)
    replace_text(root / 'etc/issue.net', visible)
    (root / 'etc/hostname').write_text('oneos\n')
    replace_text(root / 'etc/hosts', lambda text: text.rstrip() + '\n127.0.1.1\toneos\n')
    configure_installer_entropy(root)
    configure_installed_boot(root)
    grub_theme = root / 'usr/share/grub/themes/pearOS'
    replace_text(grub_theme / 'theme.txt', visible)
    copy(logo.with_name('oneos-boot.png'), grub_theme / 'background.png')

    replace_text(root / 'etc/calamares/modules/shellprocess-pearos-autouser.conf',
                 lambda text: text.replace('Configure pearOS default user', 'Prepare One OS setup')
                 .replace('Name=pearOS Post Install', 'Name=One OS Setup'))
    branding = root / 'etc/calamares/branding/pearOS'
    replace_text(branding / 'branding.desc', lambda text: re.sub(
        r'(?m)^(\s*(?:version|shortVersion):)[^\n]*$', rf'\g<1> "{VERSION}"', re.sub(
            r'(?m)^(\s*(?:productName|shortProductName|versionedName|shortVersionedName|bootloaderEntryName):[^\n]*)$',
            lambda match: visible(match[0]), text)))
    copy(logo, branding / 'logo.png')
    copy(logo, branding / 'icon.png')
    copy(logo.with_name('oneos-boot.png'), branding / 'welcome.png')
    copy(logo.with_name('oneos-boot.png'), branding / 'slide1.png')
    for stage in ('system_install', 'post-install'):
        app = root / 'usr/share/pearOS-installer' / stage
        for path in (app / 'gtkapp').rglob('*.py'):
            replace_text(path, lambda text: visible(text).replace('pearOS-machine', 'oneos-machine'))
        for path in (app / 'app/i18n').rglob('*.json'):
            replace_text(path, visible)
        for path in (app / 'app/resources').rglob('pear-logo.svg'):
            copy(BRAND / 'oneos-icon.svg', path)
        for path in (app / 'app/resources').rglob('nicec0re-logo.png'):
            copy(logo, path)
    replace_text(root / 'usr/share/pearOS-installer/system_install/gtkapp/pages/menu.py',
                 lambda text: text.replace('["pafari"]', '["one-browser"]'))
    for path in (root / 'usr/share/sddm/themes').glob('pearOS*/metadata.desktop'):
        replace_text(path, lambda text: ''.join(visible(line) if DESKTOP_FIELD.match(line) else line
                                                for line in text.splitlines(keepends=True)))


def boot_identity(root, media, logo):
    uefi = media / 'EFI/BOOT'
    replace_text(media / 'syslinux/syslinux.cfg', visible)
    # The selector matches the display title. All options, paths and entry order stay intact.
    replace_text(uefi / 'ploader.conf', lambda text: 'banner /EFI/BOOT/theme/oneos-banner.png\n' + visible(text))
    copy(logo.with_name('oneos-boot.png'), media / 'syslinux/splash.png')
    copy(logo.with_name('oneos-boot.png'), uefi / 'theme/oneos-banner.png')
    copy(logo, uefi / 'theme/icons/os_pearos.png')
    copy(logo.with_name('oneos-wordmark.png'), root / 'usr/share/plymouth/themes/pear-plymouth/boot.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'media', 'vivid', 'logo'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    configure_offline_install(args.root)
    desktop_identity(args.root, args.vivid, args.logo)
    install_identity(args.root, args.logo)
    oneos_apps(args.root)
    local_first_setup(args.root)
    boot_identity(args.root, args.media, args.logo)


if __name__ == '__main__':
    main()

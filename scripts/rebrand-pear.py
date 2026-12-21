#!/usr/bin/env python3
"""Apply One OS artwork and visible labels to the stock Goldwing desktop."""

import argparse
import gettext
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
INSTALL_COMMAND = '/usr/bin/pkexec /usr/local/sbin/oneos-live-installer'
COMPATIBLE_GRAPHICS = ('nomodeset', 'module_blacklist=nvidia,nvidia_modeset,nvidia_uvm,nvidia_drm')
QUIET_BOOT = ('quiet', 'splash', 'loglevel=3', 'systemd.show_status=error',
              'rd.systemd.show_status=error', 'vt.global_cursor_default=0', 'plymouth.use-simpledrm=1')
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
    set_values(profile / 'kdeglobals', 'KDE', {'AnimationDurationFactor': '0.5'})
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


def installer_shortcuts(root):
    for directory in ('etc/skel/Desktop', 'home/liveuser/Desktop'):
        for path in (root / directory).glob('*.desktop'):
            # These are deployment shortcuts in the base image's account skeleton.
            if path.name in (INSTALL_APP, 'system_install.desktop') or (
                    path.is_file() and re.search(r'(?im)^(?:Name=.*install.*pear\s*os|Exec=.*(?:calamares|pearOS-installer|system_install))',
                                                 path.read_text())):
                path.unlink()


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
    installer_shortcuts(root)
    live_config = root / 'home/liveuser/.config'
    set_values(live_config / 'autostart/pearos-notch.desktop', 'Desktop Entry', {'Hidden': 'true'})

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
    for tool in ('desktop_tools.py', 'file_history.py', 'release_label.py'):
        copy(BRAND / 'tools' / tool, library / tool)
    for unit in ('oneos-file-history.service', 'oneos-file-history.timer',
                 'oneos-capture-history.service', 'oneos-capture-history.timer'):
        copy(BRAND / 'tools' / unit, root / 'usr/lib/systemd/user' / unit)
    system = root / 'usr/lib/systemd/system'
    copy(BRAND / 'tools/oneos-rollback.service', system / 'oneos-rollback.service')
    service = system / 'multi-user.target.wants/oneos-rollback.service'
    service.parent.mkdir(parents=True, exist_ok=True)
    service.unlink(missing_ok=True)
    service.symlink_to('../oneos-rollback.service')
    set_values(applications / 'oneos-search.desktop', 'Desktop Entry', {
        'Type': 'Application', 'Name': 'One OS Search', 'Name[es]': 'Buscar en One OS',
        'Exec': '/usr/bin/python3 /usr/lib/oneos/desktop_tools.py search',
        'Icon': 'system-search', 'Categories': 'Utility;', 'Terminal': 'false',
    })
    set_values(root / 'etc/xdg/autostart/oneos-shortcut-migration.desktop', 'Desktop Entry', {
        'Type': 'Application', 'Name': 'One OS desktop migration',
        'Exec': '/usr/bin/python3 /usr/lib/oneos/desktop_tools.py migrate-shortcut',
        'NoDisplay': 'true',
    })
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
    # SDDM reads drop-ins in name order. Update the base's later theme.conf too.
    for name in ('90-oneos-theme.conf', 'theme.conf'):
        set_values(root / 'etc/sddm.conf.d' / name, 'Theme', {'Current': 'oneos'})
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


def write_installer_country_catalog(root, destination):
    countries = json.loads((root / 'usr/share/iso-codes/json/iso_3166-1.json').read_text())['3166-1']
    spanish = gettext.translation('iso_3166-1', localedir=root / 'usr/share/locale', languages=['es'], fallback=True)
    zones = {}
    for line in (root / 'usr/share/zoneinfo/zone.tab').read_text().splitlines():
        if line and not line.startswith('#'):
            country, _, timezone, *_ = line.split('\t')
            zones.setdefault(country, []).append(timezone)
    entries = []
    for country in countries:
        code = country['alpha_2']
        if code in zones:
            name = country.get('common_name', country['name'])
            translated = spanish.gettext(name)
            if translated == name:
                translated = spanish.gettext(country['name'])
            entries.append([code, name, translated, zones[code]])
    destination.write_text('import QtQuick\nQtObject { readonly property var entries: ' +
                           json.dumps(entries, ensure_ascii=False) + ' }\n')


def configure_direct_installer(root, logo):
    packages = root / 'usr/share/oneos/installer'
    session = root / 'usr/local/bin/oneos-installer-session'
    target = root / 'usr/local/lib/oneos/installer-target'
    for component, destination in (
        ('session', session), ('target', target),
        ('session.desktop', root / 'usr/share/xsessions/oneos-installer.desktop'),
        ('openbox.xml', packages / 'openbox.xml'),
        ('themerc', root / 'usr/share/themes/OneOS-Installer/openbox-3/themerc'),
    ):
        copy(BRAND / 'installer' / component, destination)
    session.chmod(0o755)
    target.chmod(0o755)
    set_values(root / 'etc/sddm.conf.d/autologin.conf', 'Autologin',
               {'User': 'liveuser', 'Session': 'oneos-installer.desktop'})
    set_values(root / 'etc/sddm.conf.d/90-oneos-theme.conf', 'General', {'DisplayServer': 'x11'})

    calamares = root / 'etc/calamares'
    settings = calamares / 'settings.conf'
    style = BRAND / 'installer'
    branding = calamares / 'branding/oneos'
    copy(style / 'branding.desc', branding / 'branding.desc')
    replace_text(branding / 'branding.desc', lambda text: text.replace('@VERSION@', VERSION))
    for filename in ('stylesheet.qss', 'chevron.svg'):
        copy(style / filename, branding / filename)
    for component in style.glob('*.qml'):
        copy(component, branding / component.name)
    for name in ('language', 'keyboard', 'disks', 'users', 'tasks'):
        copy(BRAND / 'icons' / f'{name}.png', branding / f'{name}.png')
    write_installer_country_catalog(root, branding / 'CountryCatalog.qml')
    copy(logo, branding / 'logo.png')
    copy(logo.with_name('oneos-installer-wordmark.png'), branding / 'wordmark.png')
    displaymanager = calamares / 'modules/displaymanager.conf'
    displaymanager.write_text(displaymanager.read_text().rstrip() +
                              '\ndefaultDesktopEnvironment:\n'
                              '    executable: startplasma-wayland\n'
                              '    desktopFile: plasma\n')
    text = settings.read_text()
    if text.count('  - welcome\n') != 1:
        raise RuntimeError('Unexpected welcome page in the pinned Calamares sequence')
    library = root / 'usr/lib'
    for module in ('welcome', 'locale', 'users'):
        plugin = f'calamares/modules/{module}q/libcalamares_viewmodule_{module}q.so'
        if not (library / plugin).is_file() and not any(library.glob(f'*/{plugin}')):
            raise RuntimeError(f'The pinned Calamares installation is missing its native {module}q module')
    for module in ('welcome', 'locale'):
        config = calamares / f'modules/{module}.conf'
        if not config.is_file():
            config = root / f'usr/share/calamares/modules/{module}.conf'
        options = config.read_text().rstrip() if config.is_file() else '---'
        (calamares / f'modules/{module}q.conf').write_text(options + '\nqmlSearch: branding\n')
    text = text.replace('  - welcome\n', '  - welcomeq\n').replace('  - locale\n', '  - localeq\n')
    text, count = re.subn(r'(?ms)^instances:\n.*?(?=^sequence:)', '''instances:
- id: oneos-prepare
  module: shellprocess
  config: shellprocess-oneos-prepare.conf
- id: oneos-verify
  module: shellprocess
  config: shellprocess-oneos-verify.conf

''', text)
    if count != 1 or text.count('  - shellprocess@pearosautouser\n') != 1:
        raise RuntimeError('Unexpected Calamares setup sequence in the pinned base')
    text = text.replace('  - partition\n  - summary', '  - partition\n  - usersq\n  - summary')
    text = text.replace('  - shellprocess@pearosautouser\n', '  - shellprocess@oneos-prepare\n  - usersq\n')
    text = text.replace('  - umount\n', '  - shellprocess@oneos-verify\n  - umount\n')
    text = text.replace('branding: pearOS', 'branding: oneos')
    text = text.replace('prompt-install: false', 'prompt-install: true')
    settings.write_text(text)
    for phase, label in (('prepare', 'Prepare user login'), ('verify', 'Verify installed system files')):
        (calamares / f'modules/shellprocess-oneos-{phase}.conf').write_text(
            f'---\ni18n:\n    name: "{label}"\ndontChroot: true\ntimeout: 180\n'
            f"script:\n    - command: '/usr/local/lib/oneos/installer-target {phase} \"${{ROOT}}\"'\n"
        )
    (calamares / 'modules/shellprocess-pearos-autouser.conf').unlink(missing_ok=True)
    (calamares / 'modules/usersq.conf').write_text('''---
qmlSearch: branding
setRootPassword: false
doAutologin: false
sudoersGroup: sudo
defaultGroups:
    - sudo
    - users
    - lpadmin
userShell: /bin/bash
''')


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

    arguments = QUIET_BOOT + COMPATIBLE_GRAPHICS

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
    recovery_case = '\n\t  recovery)'
    if script.count(recovery_case) != 1:
        raise RuntimeError('Unexpected GRUB entry title logic')
    script = script.replace(recovery_case, '\n\t  accelerated)\n'
                            '                title="${os}, Linux ${version} (accelerated graphics)" ;;\n'
                            '\t  oneos-rollback)\n'
                            '                title="One OS - Restore previous desktop version" ;;'
                            + recovery_case)
    advanced = ('  linux_entry "${OS}" "${version}" advanced ' + chr(92) + '\n'
                '              "${GRUB_CMDLINE_LINUX} ${GRUB_CMDLINE_LINUX_DEFAULT}"')
    if script.count(advanced) != 1:
        raise RuntimeError('Unexpected GRUB advanced entries')
    strip = " ".join(f"-e 's/ {arg} / /g'" for arg in COMPATIBLE_GRAPHICS)
    script = script.replace(advanced, advanced + '\n' +
                            '  accelerated_args=$(printf " %s " "$GRUB_CMDLINE_LINUX_DEFAULT" | sed ' + strip + ')\n' +
                            '  linux_entry "${OS}" "${version}" accelerated "${GRUB_CMDLINE_LINUX} ${accelerated_args}"\n'
                            '  linux_entry "${OS}" "${version}" oneos-rollback "${GRUB_CMDLINE_LINUX} ${GRUB_CMDLINE_LINUX_DEFAULT} oneos.rollback"')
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
    base = ('boot=live', 'components', 'username=liveuser', 'autologin',
            'cow_spacesize=4G', 'nvme_load=yes', 'noprompt')
    options = (
        ('install', 'Install One OS (Compatible Graphics)', base + COMPATIBLE_GRAPHICS + QUIET_BOOT),
        ('accelerated', 'Install One OS (Accelerated Graphics)', base + QUIET_BOOT),
        ('diagnostics', 'One OS - Inspect storage', base + COMPATIBLE_GRAPHICS + QUIET_BOOT + ('oneos.storage-check',)),
    )
    uefi_config = [
        'banner /EFI/BOOT/theme/oneos-banner.png', 'timeout 3', 'silent_menu false',
        'scanfor manual', f'default_selection "{options[0][1]}"',
    ]
    syslinux = media / 'syslinux/syslinux.cfg'
    existing = syslinux.read_text()
    bios_config = [visible(existing[:existing.index('LABEL live\n')].rstrip()),
                   'DEFAULT install', 'ONTIMEOUT install', 'TIMEOUT 30']
    for entry, title, arguments in options:
        args = ' '.join(arguments) + ' --'
        uefi_config.append(f'menuentry "{title}" {{\n'
                           '    icon /EFI/BOOT/theme/icons/os_pearos.png\n'
                           '    loader /EFI/BOOT/vmlinuz\n'
                           '    initrd /EFI/BOOT/initrd\n'
                           f'    options "{args}"\n}}')
        bios_config.append(f'LABEL {entry}\nMENU LABEL {title}\n'
                           'LINUX /live/vmlinuz\nINITRD /live/initrd\n'
                           f'APPEND {args}')
    (uefi / 'ploader.conf').write_text('\n\n'.join(uefi_config) + '\n')
    syslinux.write_text('\n\n'.join(bios_config) + '\n')
    copy(logo.with_name('oneos-boot.png'), media / 'syslinux/splash.png')
    copy(logo.with_name('oneos-boot.png'), uefi / 'theme/oneos-banner.png')
    copy(logo, uefi / 'theme/icons/os_pearos.png')
    set_values(root / 'etc/plymouth/plymouthd.conf', 'Daemon', {'ShowDelay': '0'})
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
    configure_direct_installer(args.root, args.logo)
    boot_identity(args.root, args.media, args.logo)


if __name__ == '__main__':
    main()

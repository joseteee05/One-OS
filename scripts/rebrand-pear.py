#!/usr/bin/env python3
"""Apply the One OS identity to the Pear Project desktop overlay."""

import argparse
import json
from pathlib import Path
import re
import shutil


PRODUCT = re.compile(r'(?<![\w/.-])pear\s*os(?![\w/.-])(?:\s+(?:Goldwing|NiceC0re)(?:\s+Beta)?)?', re.IGNORECASE)
DISPLAY_NAMES = {
    'Pear Dock': 'One Dock', 'Pear Launcher': 'One Launcher',
    'Pear Control Center': 'Centro de control', 'Pear Settings': 'Ajustes',
    'Pinder': 'Archivos', 'Pafari': 'One Browser',
}
DESKTOP_FIELD = re.compile(r'^(Name|GenericName|Comment|Keywords)(?:\[[^]]+\])?=')
BROWSER_ITEM = re.compile(r'\b(?:[a-z0-9_-]+\.)*pafari\.desktop\b', re.IGNORECASE)
DOCK_REPLACEMENTS = {
    'applications:pearos-calendar.desktop': 'applications:one-ui-calendar.desktop',
    'applications:pearos-todo.desktop': 'applications:one-ui-tasks.desktop',
    'applications:pearos-notes.desktop': 'applications:one-ui-notes.desktop',
    'applications:pearos-systemsettings.desktop': 'applications:one-ui-settings.desktop',
    'applications:calculator.desktop': 'applications:one-ui-calculator.desktop',
}
DOCK_ICONS = {
    'org.gnome.Nautilus.desktop': 'oneos-files',
    'org.kde.kmail2.desktop': 'oneos-mail',
    'org.gnome.Maps.desktop': 'oneos-vivid-maps',
    'org.kde.gwenview.desktop': 'oneos-photos',
    'pearos-calendar.desktop': 'oneos-calendar',
    'pearos-contacts.desktop': 'oneos-contacts',
    'pearos-todo.desktop': 'oneos-tasks',
    'pearos-notes.desktop': 'oneos-notes',
    'org.kde.elisa.desktop': 'oneos-music',
    'org.gnome.Software.desktop': 'oneos-store',
    'org.kde.kdeconnect.app.desktop': 'oneos-connect',
    'calculator.desktop': 'oneos-calculator',
}


def visible(text):
    text = PRODUCT.sub('One OS', text)
    for previous, name in DISPLAY_NAMES.items():
        text = re.sub(rf'\b{re.escape(previous)}\b', name, text, flags=re.IGNORECASE)
    return text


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


def rebrand_desktop(root):
    for directory in ('usr/share/applications', 'usr/share/wayland-sessions', 'etc/xdg/autostart',
                      'etc/skel/.config/autostart', 'home/liveuser/.config/autostart', 'home/liveuser/Desktop'):
        for path in (root / directory).glob('*.desktop'):
            if not path.is_file() or path.is_symlink():
                continue
            data = path.read_text()
            if BROWSER_ITEM.fullmatch(path.name):
                set_values(path, 'Desktop Entry', {'Hidden': 'true', 'NoDisplay': 'true'})
                continue
            if re.search(r'(?m)^Exec=pearos-welcome\b', data):
                set_values(path, 'Desktop Entry', {'Name': 'Welcome to One OS', 'Name[es]': 'Bienvenida a One OS',
                                                   'Exec': '/usr/bin/one-ui welcome', 'Icon': 'oneos', 'NoDisplay': 'true'})
                data = path.read_text()
            if path.name == 'pearos-systemsettings.desktop':
                set_values(path, 'Desktop Entry', {'Name': 'Settings', 'Name[es]': 'Ajustes',
                                                   'Exec': '/usr/bin/one-settings', 'Icon': 'oneos-settings'})
                data = path.read_text()
            if path.name in DOCK_ICONS:
                set_values(path, 'Desktop Entry', {'Icon': DOCK_ICONS[path.name]})
                data = path.read_text()
            if path.name == 'system_install.desktop':
                set_values(path, 'Desktop Entry', {'Name': 'Install One OS', 'Name[es]': 'Instalar One OS',
                                                   'Icon': 'oneos'})
                data = path.read_text()
            updated = ''.join(visible(line) if DESKTOP_FIELD.match(line) else line for line in data.splitlines(keepends=True))
            if updated != data:
                path.write_text(updated)
    for directory in ('usr/share/plasma/plasmoids', 'usr/share/plasma/look-and-feel', 'usr/share/kwin/effects'):
        for path in (root / directory).glob('*/metadata.json'):
            if path.is_symlink():
                continue
            data = json.loads(path.read_text())
            plugin = data.get('KPlugin', {})
            changed = False
            for key, value in plugin.items():
                if key.startswith(('Name', 'Description')) and isinstance(value, str) and visible(value) != value:
                    plugin[key] = visible(value)
                    changed = True
            if changed:
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def configure_menu(root):
    launcher = root / 'usr/bin/one-settings'
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text('#!/bin/sh\nexec /usr/bin/one-ui settings "$@"\n')
    launcher.chmod(0o755)
    menu = root / 'usr/share/plasma/plasmoids/xyz.pearos.pearmenu/contents/config/main.xml'
    if not menu.is_file():
        return
    contents = menu.read_text()
    for previous, name in {
        'file:///usr/share/extras/drawing.svg': 'file:///usr/share/oneos/oneos-icon.svg',
        '<default>system-overview</default>': '<default>/usr/bin/oneos-about</default>',
        '<default>systemsettings1</default>': '<default>/usr/bin/one-settings</default>',
        '<default>pamac-manager</default>': '<default>/usr/bin/gnome-software</default>',
    }.items():
        contents = contents.replace(previous, name)
    menu.write_text(contents)


def configure_dock(root):
    dock = root / 'usr/share/plasma/plasmoids/PearDock/contents/ui/integrations'
    finder = dock / 'PearFinder.qml'
    if finder.is_file():
        text = finder.read_text().replace('i18n("Pinder")', 'i18n("Files")')
        finder.write_text(text.replace('iconName: "org.gnome.files"', 'iconName: "oneos-files"'))
    launcher = dock / 'PearLauncher.qml'
    if launcher.is_file():
        text = launcher.read_text().replace('Qt.resolvedUrl("icons/appicons/launchpad_light.png")',
            '"file:///usr/share/icons/OneIconsStandard/scalable/apps/oneos-launcher.svg"')
        launcher.write_text(text)
    trash = dock / 'PearTrash.qml'
    if trash.is_file():
        text = trash.read_text().replace('hasContents ? "user-trash-full" : "user-trash"',
                                         'hasContents ? "user-trash-full" : "oneos-trash"')
        trash.write_text(text)


def configure_branding(root, brand):
    release = root / 'usr/lib/os-release'
    if release.is_file():
        text = release.read_text()
        for key, value in {'PRETTY_NAME': 'One OS 2.2 Preview', 'IMAGE_ID': 'oneos',
                           'DOCUMENTATION_URL': 'https://github.com/joseteee05/One-OS'}.items():
            text = re.sub(rf'(?m)^{key}=.*\n?', '', text).rstrip() + f'\n{key}="{value}"\n'
        release.write_text(text)
        etc_release = root / 'etc/os-release'
        if not etc_release.is_symlink():
            etc_release.write_text(text)
    grub = root / 'etc/default/grub'
    if grub.is_file():
        grub.write_text(re.sub(r'(?m)^GRUB_DISTRIBUTOR=.*$', 'GRUB_DISTRIBUTOR="One OS"', grub.read_text()))
    theme = root / 'usr/share/grub/themes/pearOS/theme.txt'
    if theme.is_file():
        text = visible(theme.read_text()).replace('desktop-image: "background.png"', 'desktop-image: "oneos.png"')
        theme.write_text(text)
        shutil.copyfile(brand / 'installer/boot-menu.png', theme.with_name('oneos.png'))
    installer = root / 'etc/calamares/branding/pearOS/branding.desc'
    if installer.is_file():
        description = installer.read_text()
        names = {'productName': 'One OS', 'shortProductName': 'One OS', 'version': '2.2',
                 'shortVersion': '2.2', 'versionedName': 'One OS 2.2 Preview', 'shortVersionedName': 'One OS',
                 'bootloaderEntryName': 'One OS', 'productLogo': 'oneos.svg', 'productIcon': 'oneos.svg',
                 'productWelcome': 'oneos-welcome.png'}
        for key, value in names.items():
            description = re.sub(rf'(?m)^(\s*{key}:).+$', rf'\1 "{value}"', description)
        installer.write_text(description)
        shutil.copyfile(brand / 'oneos-icon.svg', installer.with_name('oneos.svg'))
        shutil.copyfile(brand / 'installer/oneos-welcome.png', installer.with_name('oneos-welcome.png'))


def configure_home(home):
    config = home / '.config'
    set_values(config / 'kdeglobals', 'Icons', {'Theme': 'OneIconsStandard'})
    set_values(config / 'gtk-3.0/settings.ini', 'Settings', {'gtk-icon-theme-name': 'OneIconsStandard'})
    set_values(config / 'gtk-4.0/settings.ini', 'Settings', {'gtk-icon-theme-name': 'OneIconsStandard'})
    set_values(config / 'kscreenlockerrc', 'Greeter', {'WallpaperPlugin': 'org.kde.image'})
    set_values(config / 'kscreenlockerrc', 'Greeter][Wallpaper][org.kde.image][General',
               {'Image': '/usr/share/oneos/silver-dark.jpg', 'PreviewImage': '/usr/share/oneos/silver-dark.jpg'})
    set_values(config / 'mimeapps.list', 'Default Applications', {
        'text/html': 'com.ione.onebrowser.desktop;', 'application/xhtml+xml': 'com.ione.onebrowser.desktop;',
        'x-scheme-handler/http': 'com.ione.onebrowser.desktop;', 'x-scheme-handler/https': 'com.ione.onebrowser.desktop;',
    })
    for path in config.glob('*appletsrc'):
        text = path.read_text()
        sections = re.split(r'(?m)(?=^\[)', text)
        weather = [entry.partition('\n')[0] for entry in sections
                   if re.search(r'(?m)^plugin=PearWeather$', entry)]
        if weather:
            text = ''.join(entry for entry in sections if not any(
                entry.startswith(group + '\n') or entry.startswith(group + '[') for group in weather))
        text = BROWSER_ITEM.sub('com.ione.onebrowser.desktop', text)
        text = re.sub(r'(?m)^launchers=([^\n]*)$', lambda match: 'launchers=' + ','.join(
            DOCK_REPLACEMENTS.get(item, item) for item in match[1].split(',')), text)
        text = text.replace('file:///usr/share/extras/drawing.svg', 'file:///usr/share/oneos/oneos-icon.svg')
        text = re.sub(r'(?im)^(icon|iconName)=.*(?:pear|apple)[^\n]*$', r'\1=oneos', text)
        text = re.sub(r'(?m)^(title|label|name)=([^\n]*)$', lambda m: f'{m[1]}={visible(m[2])}', text)
        path.write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--branding', type=Path, default=Path(__file__).resolve().parents[1] / 'branding')
    args = parser.parse_args()
    root = args.root
    rebrand_desktop(root)
    configure_menu(root)
    configure_dock(root)
    configure_branding(root, args.branding)
    for home in ('etc/skel', 'home/liveuser'):
        path = root / home
        if path.is_dir():
            configure_home(path)
    for conf in (root / 'etc/sddm.conf', *sorted((root / 'etc/sddm.conf.d').glob('*.conf'))):
        if conf.is_file() and re.search(r'(?m)^Current=', conf.read_text()):
            set_values(conf, 'Theme', {'Current': 'oneos-silver-glass'})
    set_values(root / 'etc/sddm.conf.d/99-oneos-branding.conf', 'Theme', {'Current': 'oneos-silver-glass'})
    display = root / 'etc/calamares/modules/displaymanager.conf'
    if display.is_file():
        data = display.read_text().replace('"/usr/bin/one-session"', '"/usr/bin/startplasma-wayland"')
        display.write_text(data.replace('desktopFile: "oneos"', 'desktopFile: "plasma"'))


if __name__ == '__main__':
    main()

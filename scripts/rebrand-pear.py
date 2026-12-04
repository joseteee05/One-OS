#!/usr/bin/env python3
"""Apply the One OS identity to the Pear Project desktop overlay."""

import argparse
import json
from pathlib import Path
import re


PRODUCT = re.compile(r'(?<![\w/.-])pear\s*os(?![\w/.-])', re.IGNORECASE)
DISPLAY_NAMES = {
    'Pear Dock': 'One Dock', 'Pear Launcher': 'One Launcher',
    'Pear Control Center': 'Centro de control', 'Pear Settings': 'Ajustes',
    'Pinder': 'Archivos', 'Pafari': 'One Browser',
}
DESKTOP_FIELD = re.compile(r'^(Name|GenericName|Comment|Keywords)(?:\[[^]]+\])?=')


def visible(text):
    text = PRODUCT.sub('One OS', text)
    for previous, name in DISPLAY_NAMES.items():
        text = re.sub(rf'\b{re.escape(previous)}\b', name, text, flags=re.IGNORECASE)
    return text


def set_values(path, section, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text() if path.is_file() else ''
    match = re.search(rf'(?m)^\[{re.escape(section)}\]\n[^\[]*', text)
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
            if path.name.startswith(('pafari', 'pearos-welcome')):
                set_values(path, 'Desktop Entry', {'Hidden': 'true', 'NoDisplay': 'true'})
                continue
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


def configure_home(home):
    config = home / '.config'
    set_values(config / 'kdeglobals', 'Icons', {'Theme': 'OneIconsStandard'})
    set_values(config / 'gtk-3.0/settings.ini', 'Settings', {'gtk-icon-theme-name': 'OneIconsStandard'})
    set_values(config / 'gtk-4.0/settings.ini', 'Settings', {'gtk-icon-theme-name': 'OneIconsStandard'})
    set_values(config / 'kscreenlockerrc', 'Greeter', {'WallpaperPlugin': 'org.kde.image'})
    set_values(config / 'kscreenlockerrc', 'Greeter][Wallpaper][org.kde.image][General',
               {'Image': 'file:///usr/share/oneos/silver-dark.jpg'})
    set_values(config / 'mimeapps.list', 'Default Applications', {
        'text/html': 'com.ione.onebrowser.desktop;', 'application/xhtml+xml': 'com.ione.onebrowser.desktop;',
        'x-scheme-handler/http': 'com.ione.onebrowser.desktop;', 'x-scheme-handler/https': 'com.ione.onebrowser.desktop;',
    })
    for path in config.glob('plasma-org.kde.plasma.desktop-appletsrc'):
        text = path.read_text()
        text = re.sub(r'(?i)\b(?:com\.pearos\.)?pafari\.desktop\b', 'com.ione.onebrowser.desktop', text)
        text = re.sub(r'(?im)^(icon|iconName)=.*(?:pear|apple)[^\n]*$', r'\1=oneos', text)
        text = re.sub(r'(?m)^(title|label|name)=([^\n]*)$', lambda m: f'{m[1]}={visible(m[2])}', text)
        path.write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    root = args.root
    rebrand_desktop(root)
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

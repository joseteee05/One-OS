#!/usr/bin/env python3
"""Apply One OS identity using the stock Plasma and Calamares interfaces."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess

from PIL import Image, ImageOps


BRAND = Path(__file__).resolve().parents[1] / 'branding'
NAME = 'ONE OS'
VERSION = '12.0'
PROJECT = 'https://github.com/joseteee05/One-OS'
WALLPAPER = '/usr/share/wallpapers/OneOS/contents/images/1920x1080.jpg'
WALLPAPER_SOURCE = BRAND / 'oneos-12-wallpaper.jpg'
LOCK_WALLPAPER = WALLPAPER
ICON = '/usr/share/icons/hicolor/scalable/apps/oneos-logo.svg'
BROWSER = 'com.ione.onebrowser.desktop'
APP_ICONS = {
    'org.kde.dolphin.desktop': 'files', 'org.kde.kate.desktop': 'notes',
    'org.kde.konsole.desktop': 'terminal', 'org.kde.discover.desktop': 'store',
    'systemsettings.desktop': 'settings', 'org.kde.kcalc.desktop': 'calculator',
    'org.kde.gwenview.desktop': 'photos', 'org.kde.elisa.desktop': 'music',
    'org.kde.haruna.desktop': 'video', 'org.kde.spectacle.desktop': 'screenshot',
    'org.kde.ark.desktop': 'archive-manager', 'org.kde.kdeconnect.app.desktop': 'link',
    'org.kde.plasma-systemmonitor.desktop': 'activity-monitor', 'org.kde.kinfocenter.desktop': 'hardware-info',
    'org.kde.okular.desktop': 'file-pdf', 'org.kde.kclock.desktop': 'clock',
}
THEME_ICONS = {
    'categories': {
        'preferences-desktop-accessibility': 'hearing', 'preferences-desktop-display': 'display',
        'preferences-desktop-keyboard': 'keyboard', 'preferences-desktop-mouse': 'mouse',
        'preferences-desktop-notification': 'notifications', 'preferences-desktop-printer': 'printer',
        'preferences-desktop-theme': 'appearance', 'preferences-desktop-touchpad': 'touchpad',
        'preferences-desktop-wallpaper': 'wallpaper', 'preferences-system-bluetooth': 'bluetooth',
        'preferences-system-network': 'network', 'preferences-system-power-management': 'power',
        'preferences-system-time': 'clock', 'preferences-system-users': 'users',
        'system-software-update': 'updates',
    },
    'mimetypes': {
        'application-pdf': 'file-pdf', 'application-x-archive': 'file-archive',
        'audio-x-generic': 'file-audio', 'image-x-generic': 'file-image',
        'text-x-generic': 'file-text', 'video-x-generic': 'file-video',
        'x-office-document': 'file-document', 'x-office-presentation': 'file-presentation',
        'x-office-spreadsheet': 'file-spreadsheet',
    },
}
VISIBLE_FIELD = re.compile(r'^(Name|GenericName|Comment)(?:\[[^]]+\])?=')
PRODUCT = re.compile(r'(?<![\w/.-])Kubuntu(?![\w/.-])', re.I)


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.unlink(missing_ok=True)
    shutil.copyfile(source, destination)
    destination.chmod(0o644)


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def assign(text, values):
    for key, value in values.items():
        line = f'{key}={value}'
        text, count = re.subn(rf'(?m)^{re.escape(key)}=.*$', lambda _: line, text)
        if count == 0:
            text = text.rstrip('\n') + '\n' + line + '\n'
    return text


def config(root, name, groups, key, value):
    arguments = ["--group", groups] if isinstance(groups, str) else [arg for group in groups for arg in ('--group', group)]
    (root / name.lstrip('/')).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['chroot', str(root), 'kwriteconfig6', '--file', name, *arguments, '--key', key, value], check=True)


def applications(root, vivid):
    icons = root / 'usr/share/icons/hicolor/256x256/apps'
    for asset in sorted(vivid.glob('*.png')):
        copy(asset, icons / f'oneos-vivid-{asset.name}')
    icon_theme = root / 'usr/share/icons/OneVivid'
    contexts = {'apps': 'Applications', 'places': 'Places', 'categories': 'Categories', 'mimetypes': 'MimeTypes'}
    description = '[Icon Theme]\nName=One Vivid\nInherits=breeze,hicolor\nFollowsColorScheme=true\nDirectories=' + ','.join(
        '256x256/' + directory for directory in contexts) + '\n'
    for directory, context in contexts.items():
        description += f'\n[256x256/{directory}]\nSize=256\nType=Scalable\nMinSize=16\nMaxSize=512\nContext={context}\n'
    put(icon_theme / 'index.theme', description)
    for asset in sorted(vivid.glob('*.png')):
        relative = f'256x256/apps/oneos-vivid-{asset.name}'
        entry = icon_theme / relative
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.symlink_to(f'../../../hicolor/{relative}')
    for asset in sorted(vivid.glob('folder*.png')):
        copy(asset, icon_theme / '256x256/places' / asset.name)
    for directory, aliases in THEME_ICONS.items():
        for alias, asset in aliases.items():
            path = icon_theme / '256x256' / directory / (alias + '.png')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(f'../../../hicolor/256x256/apps/oneos-vivid-{asset}.png')
    paths = ['usr/share/applications', 'usr/share/wayland-sessions', 'usr/share/xsessions', 'etc/skel/Desktop']
    for directory in paths:
        for path in (root / directory).glob('*.desktop'):
            if path.name == BROWSER or path.is_symlink():
                continue
            original = path.read_text()
            renamed = ''.join(PRODUCT.sub(NAME, line) if VISIBLE_FIELD.match(line) else line
                              for line in original.splitlines(keepends=True))
            artwork = APP_ICONS.get(path.name)
            if artwork and (vivid / (artwork + '.png')).is_file():
                entry, _, actions = renamed.partition('\n[Desktop Action ')
                renamed = assign(entry, {'Icon': f'oneos-vivid-{artwork}'}) + ('\n[Desktop Action ' + actions if actions else '')
            if path.name in ('calamares.desktop', 'kubuntu-calamares.desktop'):
                renamed = assign(renamed, {'Name': f'Install {NAME} {VERSION}', 'Name[es]': f'Instalar {NAME} {VERSION}',
                                           'Icon': 'oneos-vivid-package-installer'})
                renamed = ''.join(line.replace('26.04', VERSION) if VISIBLE_FIELD.match(line) else line
                                  for line in renamed.splitlines(keepends=True))
            if path.name.startswith('org.kubuntu.web.') and 'Type=Link' in renamed:
                renamed = assign(renamed, {'URL': PROJECT, 'Icon': 'oneos-logo'})
            if path.name == 'org.kfocus.web.howtos.desktop' and 'Type=Link' in renamed:
                renamed = assign(renamed, {'Name': 'One OS documentation', 'Name[es]': 'Guía de One OS',
                                           'URL': PROJECT + '#readme', 'Icon': 'oneos-vivid-help'})
            if renamed != original:
                path.write_text(renamed)
    for filename in ('org.kfocus.web.howtos.desktop', 'org.kubuntu.web.home.desktop'):
        (root / 'etc/skel/Desktop' / filename).unlink(missing_ok=True)
    defaults = ('[Default Applications]\n' + ''.join(f'{mime}={BROWSER};\n' for mime in (
        'text/html', 'application/xhtml+xml', 'x-scheme-handler/http', 'x-scheme-handler/https')))
    for destination in ('etc/xdg/kde-mimeapps.list', 'etc/skel/.config/mimeapps.list'):
        path = root / destination
        if path.is_file():
            for mime in ('text/html', 'application/xhtml+xml', 'x-scheme-handler/http', 'x-scheme-handler/https'):
                config(root, '/' + destination, 'Default Applications', mime, BROWSER + ';')
        else:
            put(path, defaults)


def plasma(root, logo):
    copy(BRAND / 'oneos-icon.svg', root / ICON.lstrip('/'))
    copy(WALLPAPER_SOURCE, root / WALLPAPER.lstrip('/'))
    for filename in ('.face', '.face.icon'):
        copy(logo, root / 'etc/skel' / filename)
    put(root / 'usr/share/wallpapers/OneOS/metadata.json', json.dumps({'KPlugin': {
        'Id': 'OneOS', 'Name': 'One OS', 'Authors': [{'Name': 'iOne'}]}}) + '\n')
    copy(BRAND / 'OneSilver.colors', root / 'usr/share/color-schemes/OneSilver.colors')
    copy(BRAND / 'OneMidnight.colors', root / 'usr/share/color-schemes/OneMidnight.colors')
    themes = root / 'usr/share/plasma/desktoptheme'
    stock = themes / 'default'
    frost = themes / 'one-frost'
    panel_dirs = {Path('widgets'), Path('translucent/widgets')}
    for asset in stock.rglob('*'):
        relative = asset.relative_to(stock)
        if relative in (Path('metadata.json'), Path('metadata.desktop'), Path('colors')) or (
            relative.parent in panel_dirs and asset.stem == 'panel-background'
        ):
            continue
        destination = frost / relative
        if asset.is_dir() and not asset.is_symlink():
            destination.mkdir(parents=True, exist_ok=True)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.symlink_to(os.path.relpath(asset, destination.parent))
    copy(BRAND / 'plasma-theme/metadata.json', frost / 'metadata.json')
    for directory in panel_dirs:
        copy(BRAND / 'plasma-theme/panel.svg', frost / directory / 'panel-background.svg')
    theme = root / 'usr/share/plasma/look-and-feel/org.oneos.desktop'
    put(theme / 'metadata.json', json.dumps({'KPackageStructure': 'Plasma/LookAndFeel', 'KPlugin': {
        'Id': 'org.oneos.desktop', 'Name': NAME, 'Description': 'One OS Plasma desktop',
        'Authors': [{'Name': 'iOne'}], 'License': 'MIT'}}) + '\n')
    defaults = (root / 'usr/share/plasma/look-and-feel/org.kubuntu.desktop/contents/defaults').read_text()
    defaults = (defaults.replace('ColorScheme=BreezeLight', 'ColorScheme=OneSilver')
                .replace('Theme=breeze\n', 'Theme=OneVivid\n').replace('name=kubuntu', 'name=one-frost')
                .replace('Image=Kubuntu', 'Image=OneOS'))
    put(theme / 'contents/defaults', defaults)
    copy(BRAND / 'plasma-lts-layout.js', theme / 'contents/layouts/org.kde.plasma.desktop-layout.js')
    for path in ('/etc/xdg/kdeglobals', '/etc/skel/.config/kdeglobals'):
        config(root, path, 'KDE', 'LookAndFeelPackage', 'org.oneos.desktop')
        config(root, path, 'KDE', 'AnimationDurationFactor', '.75')
        config(root, path, 'General', 'ColorScheme', 'OneSilver')
        config(root, path, 'Icons', 'Theme', 'OneVivid')
    for path in ('/etc/xdg/plasmarc', '/etc/skel/.config/plasmarc'):
        config(root, path, 'Theme', 'name', 'one-frost')
    for path in ('/etc/xdg/plasma-welcomerc', '/etc/skel/.config/plasma-welcomerc'):
        config(root, path, 'General', 'LastSeenVersion', '6.6.6')
    for path in ('/etc/xdg/kscreenlockerrc', '/etc/skel/.config/kscreenlockerrc'):
        config(root, path, 'Greeter', 'WallpaperPlugin', 'org.kde.image')
        config(root, path, ('Greeter', 'Wallpaper', 'org.kde.image', 'General'), 'Image', WALLPAPER)
    for path in ('/etc/xdg/kwinrc', '/etc/skel/.config/kwinrc'):
        config(root, path, 'org.kde.kdecoration2', 'ButtonsOnLeft', 'M')
        config(root, path, 'org.kde.kdecoration2', 'ButtonsOnRight', 'IAX')
    sddm = root / 'usr/share/sddm/themes/oneos'
    for name in ('Main.qml', 'metadata.desktop'):
        copy(BRAND / 'sddm/oneos' / name, sddm / name)
    put(sddm / 'theme.conf', f'[General]\nbackground={LOCK_WALLPAPER}\nlogo={ICON}\n')
    put(root / 'etc/sddm.conf.d/90-oneos-theme.conf', '[Theme]\nCurrent=oneos\n')
    config(root, '/etc/xdg/kcm-about-distrorc', 'General', 'Name', NAME)
    config(root, '/etc/xdg/kcm-about-distrorc', 'General', 'Version', VERSION)
    config(root, '/etc/xdg/kcm-about-distrorc', 'General', 'LogoPath', ICON)
    config(root, '/etc/xdg/kcm-about-distrorc', 'General', 'Website', PROJECT)


def desktop_apps(root):
    share = root / 'usr/share/oneos/settings'
    for name in ('Main.qml', 'sections.json'):
        copy(BRAND / 'settings' / name, share / name)
    applications = root / 'usr/share/applications'
    browser = applications / BROWSER
    browser.write_text(assign(browser.read_text(), {'Exec': '/usr/lib/oneos/launch-browser %U'}))
    launcher = root / 'usr/lib/oneos/launch-browser'
    copy(BRAND / 'oneos-browser-launch.sh', launcher)
    launcher.chmod(0o755)
    put(applications / 'oneos-settings.desktop',
        '[Desktop Entry]\nType=Application\nName=One OS Settings\nName[es]=Ajustes de One OS\n'
        'Exec=/usr/bin/oneos-settings\nIcon=oneos-vivid-settings\nCategories=System;Settings;\nTerminal=false\n')
    put(applications / 'oneos-trash.desktop',
        '[Desktop Entry]\nType=Application\nName=Trash\nName[es]=Papelera\n'
        'Exec=/usr/bin/dolphin trash:/\nIcon=oneos-vivid-trash\nCategories=System;FileManager;\nTerminal=false\n')


def sounds(root):
    theme = root / 'usr/share/sounds/one-os'
    put(theme / 'index.theme', '[Sound Theme]\nName=One OS\nName[es]=One OS\nInherits=ocean,freedesktop\n'
        'Directories=stereo\n\n[stereo]\nOutputProfile=stereo\n')
    for asset in sorted((BRAND / 'sounds').glob('*.wav')):
        copy(asset, theme / 'stereo' / asset.name)
    events = {'message-new-instant': 'crystal', 'dialog-information': 'breeze',
              'complete': 'spark', 'dialog-warning': 'pulse', 'alarm-clock-elapsed': 'morning',
              'timer-elapsed': 'timer'}
    for event, asset in events.items():
        (theme / 'stereo' / f'{event}.wav').symlink_to(f'{asset}.wav')
    for path in ('/etc/xdg/kdeglobals', '/etc/skel/.config/kdeglobals'):
        config(root, path, 'Sounds', 'Theme', 'one-os')


def recovery(root):
    library = root / 'usr/lib/oneos'
    for filename in ('one_recovery.py', 'oneos-recovery-dialog.py'):
        copy(BRAND / filename, library / filename)
    put(root / 'usr/share/applications/oneos-recovery.desktop',
        '[Desktop Entry]\nType=Application\nName=One OS Recovery\nName[es]=Recuperación de One OS\n'
        'Comment=Back up and restore your personal files\nComment[es]=Guarda y restaura tus archivos personales\n'
        'Exec=/usr/bin/python3 /usr/lib/oneos/oneos-recovery-dialog.py\n'
        'Icon=oneos-vivid-backup\nCategories=System;Settings;\nTerminal=false\n')


def maintenance(root):
    library = root / 'usr/lib/oneos'
    copy(BRAND / 'one_updates.py', library / 'one_updates.py')
    for source, target in (('oneos-maintain.sh', 'maintain'), ('oneos-plasma-update-dialog.sh', 'updates-dialog')):
        destination = library / target
        copy(BRAND / source, destination)
        destination.chmod(0o755)
    copy(BRAND / 'org.oneos.maintain.policy', root / 'usr/share/polkit-1/actions/org.oneos.maintain.policy')
    put(root / 'etc/oneos-plasma-release', VERSION + '\n')
    put(root / 'usr/share/applications/oneos-updates.desktop',
        '[Desktop Entry]\nType=Application\nName=One OS Updates\nName[es]=Actualizaciones de One OS\n'
        'Comment=Install a signed update or repair an interrupted update\n'
        'Comment[es]=Instala una actualización firmada o repara una actualización interrumpida\n'
        'Exec=/usr/lib/oneos/updates-dialog\nIcon=system-software-update\nCategories=System;Settings;\nTerminal=false\n')


def installer_and_system(root, logo):
    brand = root / 'etc/calamares/branding/kubuntu'
    descriptor = brand / 'branding.desc'
    fields = {'productName': NAME, 'shortProductName': NAME, 'version': VERSION, 'shortVersion': VERSION,
              'versionedName': f'{NAME} {VERSION}', 'shortVersionedName': f'{NAME} {VERSION}',
              'bootloaderEntryName': 'OneOS',
              'productUrl': PROJECT, 'supportUrl': PROJECT + '/issues'}
    text = descriptor.read_text()
    for key, value in fields.items():
        text = re.sub(rf'(?m)^(\s*{key}:)[^\n]*$', lambda match: f'{match[1]} "{value}"', text)
    for key, color in {'SidebarBackground': '#1b2032', 'SidebarText': '#e0e7f7',
                       'SidebarTextCurrent': '#a7b9ff'}.items():
        text = re.sub(rf'(?m)^(\s*{key}:)[^\n]*$', lambda match: f'{match[1]} "{color}"', text)
    descriptor.write_text(text)
    welcome = root / 'etc/calamares/modules/welcome.conf'
    welcome.write_text(re.sub(r'(?m)^showDonateUrl:[^\n]*$', 'showDonateUrl: false', welcome.read_text()))
    for name in ('logo.png', 'icon.png'):
        copy(logo, brand / name)
    banner = brand / 'oneos-welcome.png'
    with Image.open(logo) as mark, Image.open(WALLPAPER_SOURCE) as background:
        artwork = ImageOps.fit(background, (960, 540), Image.Resampling.LANCZOS).convert('RGBA')
        artwork.alpha_composite(mark.convert('RGBA'), (112, 198))
        artwork.save(banner)
    for name in ('welcome.png', 'welcome-oem.png'):
        copy(banner, brand / name)
    copy(BRAND / 'installer/show.qml', brand / 'show.qml')
    release = root / 'usr/lib/os-release'
    release.write_text(assign(release.read_text(), {'NAME': f'"{NAME}"', 'PRETTY_NAME': f'"{NAME} {VERSION}"',
        'ONE_OS_VERSION': f'"{VERSION}"',
        'LOGO': 'oneos-logo', 'HOME_URL': f'"{PROJECT}"', 'SUPPORT_URL': f'"{PROJECT}/issues"',
        'BUG_REPORT_URL': f'"{PROJECT}/issues"'}))
    for path in ('etc/issue', 'etc/issue.net'):
        full = root / path
        full.write_text(re.sub(r'(?:Kubuntu|Ubuntu)[^\\\n]*', f'{NAME} {VERSION} ', full.read_text()))
    grub = root / 'etc/default/grub.d/60-oneos.cfg'
    put(grub, 'GRUB_DISTRIBUTOR="ONE OS"\n')


def boot_art(root, logo):
    theme = root / 'usr/share/plymouth/themes/kubuntu-logo'
    with Image.open(theme / 'watermark.png') as current:
        width, height = current.size
    subprocess.run(['rsvg-convert', '--width', str(width), '--height', str(height),
                    '--output', str(theme / 'watermark.png'), str(BRAND / 'oneos-wordmark.svg')], check=True)
    frames = sorted(theme.glob('throbber-*.png'))
    with Image.open(logo) as source:
        for index, frame in enumerate(frames):
            with Image.open(frame) as stock:
                width, height = stock.size
            mark = source.convert('RGBA')
            mark.thumbnail((width, height), Image.Resampling.LANCZOS)
            opacity = .82 + .18 * math.cos(2 * math.pi * index / len(frames))
            mark.putalpha(mark.getchannel('A').point(lambda alpha: round(alpha * opacity)))
            canvas = Image.new('RGBA', (width, height))
            canvas.alpha_composite(mark, ((width - mark.width) // 2, (height - mark.height) // 2))
            canvas.save(frame, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'vivid', 'logo'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    applications(args.root, args.vivid)
    plasma(args.root, args.logo)
    desktop_apps(args.root)
    sounds(args.root)
    recovery(args.root)
    maintenance(args.root)
    installer_and_system(args.root, args.logo)
    boot_art(args.root, args.logo)


if __name__ == '__main__':
    main()

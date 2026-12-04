#!/usr/bin/env python3
"""Build the One Icons sources and installable FreeDesktop themes."""
import argparse
import base64
from functools import lru_cache
import os
from pathlib import Path
from xml.sax.saxutils import escape


VARIANTS = ('Standard', 'Dark', 'Clear', 'Tinted', 'Monochrome')
APP_ART = Path(__file__).resolve().parents[1] / 'branding' / 'app-art'
COLORS = {
    'iris': ('#f2edfc', '#9580c5', '#462e72'),
    'blue': ('#e4f6ff', '#67aed3', '#225271'),
    'teal': ('#def9f1', '#69baaf', '#1d645c'),
    'steel': ('#f4f6f7', '#9dabb5', '#333d49'),
    'wine': ('#faeaf3', '#c57aa3', '#713c63'),
    'clay': ('#fff0ea', '#cd827a', '#793d3b'),
    'gold': ('#fff8dd', '#cca56a', '#705039'),
    'moss': ('#f0f8e6', '#99b97b', '#435d35'),
}

# Each glyph is drawn on the same 128-unit optical grid.
GLYPHS = {
    'grid': '<path d="M37 37h15v15H37zm39 0h15v15H76zM37 76h15v15H37zm39 0h15v15H76z"/>',
    'folder': '<path d="M24 49V38q0-5 5-5h28l9 9h33q5 0 5 5v8M24 54h80v32q0 7-7 7H31q-7 0-7-7z"/>',
    'bag': '<path d="M34 49h60l7 42a6 6 0 0 1-6 7H33a6 6 0 0 1-6-7zM51 53V43a13 13 0 0 1 26 0v10m-13 8v22m-9-9 9 9 9-9"/>',
    'gear': '<path d="M56 32h16l3 9 7 4 9-2 8 14-7 7v7l7 7-8 14-9-2-7 4-3 9H56l-3-9-7-4-9 2-8-14 7-7v-7l-7-7 8-14 9 2 7-4z" transform="translate(7 5) scale(.9)"/><circle cx="64" cy="65" r="13"/>',
    'note': '<path d="M40 30h43l10 10v56H35V35q0-5 5-5zm29 0v15h24M47 58h34M47 70h34M47 82h20"/>',
    'calendar': '<rect x="31" y="36" width="66" height="62" rx="8"/><path d="M31 53h66M48 29v15m32-15v15M46 66h3m13 0h3m13 0h3M46 80h3m13 0h3m13 0h3"/>',
    'calculator': '<rect x="39" y="28" width="50" height="74" rx="8"/><path d="M49 40h30v14H49zm1 26h3m10 0h3m10 0h3M50 80h3m10 0h3m10 0h3M50 91h16m10 0h3"/>',
    'wave': '<rect x="28" y="36" width="72" height="52" rx="8"/><path d="M35 64h12l8-13 10 23 9-15 6 5h13m-29 24v11m-16 0h32"/>',
    'checklist': '<rect x="36" y="29" width="56" height="70" rx="7"/><path d="m47 47 4 4 8-8m-12 21 4 4 8-8m-12 21 4 4 8-8m7-29h14M66 65h14M66 82h14"/>',
    'clock': '<circle cx="64" cy="64" r="35"/><path d="M64 43v23l16 9"/>',
    'book': '<path d="M64 43q-12-10-33-8v51q21-2 33 8 12-10 33-8V35q-21-2-33 8v51m-22-44h11m22 0h11m-44 13h11m22 0h11"/>',
    'glass': '<circle cx="56" cy="56" r="24"/><path d="m74 74 22 22"/>',
    'sliders': '<path d="M29 43h70M29 65h70M29 87h70"/><path d="M49 37v12m31 10v12M58 81v12" stroke-width="10"/>',
    'orbit': '<circle cx="64" cy="64" r="31"/><path d="M64 46a18 18 0 1 1-17 23M45 52l9-4m33 26-9 4"/><circle cx="64" cy="64" r="4" fill="currentColor" stroke="none"/>',
    'screen': '<rect x="27" y="34" width="74" height="55" rx="8"/><path d="M28 75h72M64 89v11m-19 0h38"/>',
    'bell': '<path d="M43 56a21 21 0 0 1 42 0v14l9 14H34l9-14zm12 36a9 9 0 0 0 18 0M64 33v4"/>',
    'compass': '<circle cx="64" cy="64" r="35"/><path d="m79 47-8 24-23 10 10-24zM64 30v5m0 58v5m-34-34h5m58 0h5"/>',
    'photos': '<rect x="28" y="32" width="72" height="64" rx="10"/><circle cx="75" cy="51" r="7"/><path d="m32 82 22-25 16 18 10-9 16 17"/>',
    'music': '<path d="M54 85V42l33-9v44M54 56l33-9"/><ellipse cx="46" cy="87" rx="9" ry="7"/><ellipse cx="79" cy="79" rx="9" ry="7"/>',
    'video': '<rect x="27" y="37" width="74" height="54" rx="9"/><path d="m56 50 21 14-21 14z"/>',
    'terminal': '<rect x="25" y="33" width="78" height="62" rx="7"/><path d="m38 52 13 12-13 12m21 0h20"/>',
    'trash': '<path d="M33 44h62m-53 0 4 51h36l4-51M52 44V33h24v11m-19 14v23m14-23v23"/>',
    'camera': '<path d="M30 46h18l6-9h20l6 9h18v45H30z"/><circle cx="64" cy="68" r="13"/>',
    'archive': '<rect x="32" y="34" width="64" height="61" rx="8"/><path d="M32 51h64M56 62h16v13H56z"/>',
    'disk': '<rect x="30" y="34" width="68" height="60" rx="8"/><path d="M30 76h68m-55 10h10m28 0h5"/><circle cx="65" cy="54" r="10"/>',
    'key': '<circle cx="48" cy="54" r="17"/><path d="m60 66 31 30m-20-20 8-8m1 18 8-8"/>',
    'gamepad': '<path d="M43 45h42q11 0 17 26l3 13q1 9-7 9-5 0-11-8l-9-9H50l-9 9q-8 11-14 7-5-3-3-11l4-16q5-20 15-20zM43 55v17m-8-8h16m30-5h1m8 8h1"/>',
    'wifi': '<path d="M27 50q37-30 74 0M38 63q26-21 52 0M49 77q15-13 30 0"/><circle cx="64" cy="90" r="3"/>',
    'speaker': '<path d="M31 53h15l19-15v52L46 75H31zm45-2q14 13 0 26m8-36q25 23 0 46"/>',
    'windows': '<rect x="27" y="42" width="52" height="48" rx="7"/><path d="M45 42v-9h55v47H79M27 55h52m-34-10h55"/>',
    'user': '<circle cx="64" cy="48" r="16"/><path d="M35 91v-6a29 25 0 0 1 58 0v6z"/>',
    'bluetooth': '<path d="M60 26v77l26-22-42-34m16-21 26 23-42 33"/>',
    'swatches': '<path d="m35 39 15-10 35 50-16 11zm20 0 18-6 18 58-19 6z"/><path d="M40 63h54v32H40a16 16 0 0 1 0-32z"/><circle cx="43" cy="79" r="3"/>',
    'moon': '<path d="M81 86a31 31 0 0 1-36-48q-1 35 36 48zM77 36v16m-8-8h16m7 14v10m-5-5h10"/>',
    'battery': '<rect x="28" y="46" width="65" height="37" rx="7"/><path d="M99 58v13M59 51l-9 15h13l-6 11"/>',
    'shield': '<path d="M64 30q17 8 32 10v24q0 21-32 38-32-17-32-38V40q15-2 32-10zm-13 34 9 9 17-18"/>',
    'lock': '<rect x="39" y="53" width="50" height="43" rx="8"/><path d="M50 53V43a14 14 0 0 1 28 0v10m-14 14v13"/>',
    'keyboard': '<rect x="26" y="43" width="76" height="47" rx="8"/><path d="M38 56h5m8 0h5m8 0h5m8 0h5m8 0h1M38 67h5m8 0h5m8 0h5m8 0h5m8 0h1M48 78h32"/>',
    'mouse': '<rect x="44" y="26" width="40" height="76" rx="20"/><path d="M44 55h40M64 28v21"/>',
    'person': '<circle cx="64" cy="34" r="6"/><path d="M36 51q28 13 56 0M64 54v22M49 97l15-22 15 22"/>',
    'globe': '<circle cx="64" cy="64" r="34"/><ellipse cx="64" cy="64" rx="16" ry="34"/><path d="M32 54h64M32 74h64"/>',
    'printer': '<path d="M42 43V31h44v12M40 82H28V50h72v32H88M40 72h48v24H40zM83 61h5M51 84h26"/>',
    'devices': '<rect x="25" y="34" width="67" height="50" rx="7"/><rect x="76" y="59" width="26" height="38" rx="5"/><path d="M51 84v13m-13 0h26m20-8h10"/>',
    'download': '<path d="M64 31v44m-15-16 15 16 15-16M31 72v20h66V72"/>',
    'home': '<path d="m26 57 38-29 38 29M35 51v44h58V51M56 95V72h16v23"/>',
    'mail': '<rect x="27" y="37" width="74" height="54" rx="8"/><path d="m28 45 36 26 36-26M31 87l23-21m43 21L74 66"/>',
    'capture': '<path d="M32 49V34h15m34 0h15v15m0 30v15H81m-34 0H32V79"/><circle cx="64" cy="64" r="15"/>',
    'type': '<path d="m29 91 23-56 24 56M36 72h33m16-7q13-9 15 3v23m0-16q-20-4-19 7 1 13 19 3"/>',
    'cloud': '<path d="M41 88a16 16 0 0 1-4-32 27 27 0 0 1 51-6 19 19 0 1 1 2 38z"/>',
    'link': '<path d="m54 60 14-14a15 15 0 0 1 21 21L74 82m0-14L60 82a15 15 0 0 1-21-21l15-15m-4 18 28-28"/>',
    'spark': '<path d="M60 29q4 23 28 29-24 5-28 29-5-24-29-29 24-6 29-29zm29 42q2 12 13 14-11 2-13 13-2-11-13-13 11-2 13-14z"/>',
    'restore': '<path d="M33 61a32 32 0 1 1 7 22m-7-22V42m0 19h19m11-17v21l13 8"/>',
    'clipboard': '<path d="M49 37H36v62h56V37H79M52 31h24v13H52zm-4 28h32M48 73h32M48 86h19"/>',
    'support': '<path d="M34 70v-9a30 30 0 0 1 60 0v9m-60 2h12v19H34zm48 0h12v19H82zm12 19v8H72"/>',
    'code': '<path d="m48 48-18 17 18 17m32-34 18 17-18 17m-10-45L56 98"/>',
    'mic': '<rect x="53" y="27" width="22" height="48" rx="11"/><path d="M40 62a24 24 0 0 0 48 0m-24 24v14m-12 0h24"/>',
    'sun': '<circle cx="64" cy="64" r="17"/><path d="M64 27v10m0 54v10m-37-37h10m54 0h10M38 38l7 7m38 38 7 7m0-52-7 7M45 83l-7 7"/>',
    'plug': '<path d="M49 32v18m30-18v18M43 50h42v12a21 21 0 0 1-42 0zm21 33v15"/>',
    'warning': '<path d="m64 31 38 65H26zm0 22v20m0 10h.1"/>',
    'arrow': '<path d="m72 44-21 20 21 20"/>',
    'play': '<path d="m49 37 41 27-41 27z"/>',
    'usb': '<path d="M64 29v63m-8-55 8-9 8 9M64 70l-18-15V43m18 39 18-15V52"/><circle cx="46" cy="39" r="4"/><rect x="79" y="45" width="7" height="7"/>',
    'phone': '<rect x="43" y="25" width="42" height="78" rx="9"/><path d="M58 34h12m-12 57h12"/>',
    'tablet': '<rect x="33" y="26" width="62" height="76" rx="8"/><path d="M61 91h6"/>',
    'laptop': '<rect x="33" y="34" width="62" height="47" rx="6"/><path d="m33 79-10 12h82L95 79M56 88h16"/>',
    'server': '<rect x="31" y="33" width="66" height="25" rx="5"/><rect x="31" y="70" width="66" height="25" rx="5"/><path d="M44 46h2m8 0h29M44 82h2m8 0h29"/>',
    'card': '<path d="M46 31h30l14 14v51H39V39zm6 6v14m9-14v14m9-14v14"/>',
    'scanner': '<path d="M34 68h60l7 20H27zm3 0 17-33h39l-11 33M43 80h41"/>',
}

APPS = {
    'launcher': ('grid', 'iris'), 'files': ('folder', 'blue'), 'store': ('bag', 'teal'),
    'settings': ('gear', 'steel'), 'notes': ('note', 'gold'), 'calendar': ('calendar', 'clay'),
    'calculator': ('calculator', 'steel'), 'monitor': ('wave', 'teal'), 'tasks': ('checklist', 'moss'),
    'clock': ('clock', 'steel'), 'help': ('book', 'iris'), 'search': ('glass', 'iris'),
    'controls': ('sliders', 'steel'), 'welcome': ('orbit', 'iris'), 'about': ('screen', 'steel'),
    'notifications': ('bell', 'gold'), 'browser': ('compass', 'blue'), 'photos': ('photos', 'wine'),
    'music': ('music', 'clay'), 'video': ('video', 'iris'), 'terminal': ('terminal', 'steel'),
    'trash': ('trash', 'steel'), 'camera': ('camera', 'steel'), 'documents': ('note', 'blue'),
    'archive': ('archive', 'gold'), 'disks': ('disk', 'steel'), 'preview': ('glass', 'teal'),
    'passwords': ('key', 'gold'), 'gaming': ('gamepad', 'iris'), 'network': ('wifi', 'blue'),
    'sound': ('speaker', 'wine'), 'windows': ('windows', 'iris'), 'users': ('user', 'wine'),
    'bluetooth': ('bluetooth', 'blue'), 'appearance': ('swatches', 'wine'), 'desktop': ('screen', 'blue'),
    'wallpaper': ('photos', 'iris'), 'focus': ('moon', 'iris'), 'power': ('battery', 'moss'),
    'privacy': ('shield', 'iris'), 'security': ('lock', 'steel'), 'keyboard': ('keyboard', 'steel'),
    'pointer': ('mouse', 'steel'), 'accessibility': ('person', 'teal'), 'language': ('globe', 'blue'),
    'printers': ('printer', 'steel'), 'devices': ('devices', 'steel'), 'updates': ('download', 'blue'),
    'backup': ('archive', 'moss'), 'home': ('home', 'gold'), 'text': ('note', 'steel'),
    'mail': ('mail', 'blue'), 'contacts': ('user', 'gold'), 'screenshot': ('capture', 'teal'),
    'fonts': ('type', 'wine'), 'downloads': ('download', 'blue'), 'clipboard': ('clipboard', 'gold'),
    'recovery': ('restore', 'moss'), 'cloud': ('cloud', 'blue'), 'connect': ('link', 'teal'),
    'intelligence': ('spark', 'iris'), 'developer': ('code', 'steel'), 'support': ('support', 'teal'),
    'workspace': ('windows', 'blue'), 'customization': ('swatches', 'iris'), 'microphone': ('mic', 'wine'),
    'brightness': ('sun', 'gold'), 'ethernet': ('plug', 'teal'), 'vpn': ('shield', 'blue'),
}

PLACES = {
    'folder': ('', 'blue'), 'folder-desktop': ('screen', 'steel'), 'folder-documents': ('note', 'blue'),
    'folder-download': ('download', 'blue'), 'folder-pictures': ('photos', 'wine'),
    'folder-music': ('music', 'clay'), 'folder-videos': ('video', 'iris'), 'folder-applications': ('grid', 'iris'),
    'folder-favorites': ('spark', 'gold'), 'folder-publicshare': ('user', 'teal'),
    'folder-projects': ('code', 'iris'), 'folder-private': ('lock', 'steel'), 'folder-system': ('gear', 'steel'),
    'folder-remote': ('globe', 'blue'), 'folder-sync': ('restore', 'teal'), 'folder-archive': ('archive', 'gold'),
}

# Standard freedesktop MIME names, with the type drawn on the document itself.
MIME = {
    'application-pdf': 'PDF', 'text-plain': 'TXT', 'application-msword': 'DOC',
    'application-vnd.openxmlformats-officedocument.wordprocessingml.document': 'DOCX',
    'application-vnd.ms-excel': 'XLS', 'application-vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'XLSX',
    'application-vnd.ms-powerpoint': 'PPT', 'application-vnd.openxmlformats-officedocument.presentationml.presentation': 'PPTX',
    'application-vnd.oasis.opendocument.text': 'ODT', 'text-html': 'HTML', 'text-css': 'CSS',
    'application-javascript': 'JS', 'application-json': 'JSON', 'application-xml': 'XML',
    'application-x-php': 'PHP', 'text-x-python': 'PY', 'text-x-csrc': 'C', 'text-x-c++src': 'C++',
    'application-zip': 'ZIP', 'application-vnd.rar': 'RAR', 'application-x-7z-compressed': '7Z',
    'application-x-tar': 'TAR', 'audio-mpeg': 'MP3', 'audio-x-wav': 'WAV', 'audio-flac': 'FLAC',
    'video-mp4': 'MP4', 'video-x-matroska': 'MKV', 'video-quicktime': 'MOV',
    'image-png': 'PNG', 'image-jpeg': 'JPEG', 'image-svg+xml': 'SVG', 'image-gif': 'GIF',
    'application-x-cd-image': 'ISO', 'application-vnd.debian.binary-package': 'DEB',
    'application-vnd.appimage': 'APP', 'application-x-ms-dos-executable': 'EXE',
    'application-x-msi': 'MSI', 'application-x-apple-diskimage': 'DMG',
    'text-x-generic': 'TXT', 'application-x-executable': 'APP',
}

DEVICES = {
    'computer': 'screen', 'computer-laptop': 'laptop', 'phone': 'phone', 'tablet': 'tablet',
    'video-display': 'screen', 'drive-harddisk': 'disk', 'drive-harddisk-solidstate': 'disk',
    'drive-removable-media-usb': 'usb', 'media-flash-sd-mmc': 'card', 'audio-headphones': 'support',
    'audio-speakers': 'speaker', 'audio-input-microphone': 'mic', 'camera-photo': 'camera',
    'input-keyboard': 'keyboard', 'input-mouse': 'mouse', 'input-gaming': 'gamepad',
    'network-server': 'server', 'network-wired': 'plug', 'scanner': 'scanner', 'printer': 'printer',
}
DEVICE_ART = {
    'computer': 'devices', 'computer-laptop': 'laptop', 'phone': 'phone', 'video-display': 'desktop',
    'drive-harddisk': 'disks', 'drive-harddisk-solidstate': 'disks', 'drive-removable-media-usb': 'usb',
    'audio-headphones': 'support', 'audio-speakers': 'sound', 'audio-input-microphone': 'microphone',
    'camera-photo': 'camera', 'input-keyboard': 'keyboard', 'input-mouse': 'pointer',
    'input-gaming': 'gaming', 'network-wired': 'ethernet', 'printer': 'printers',
}
VIVID_ALIASES = {
    'accessibility': 'motor-accessibility', 'archive': 'archive-manager', 'browser': 'compass',
    'connect': 'link', 'customization': 'appearance', 'desktop': 'display', 'developer': 'build-tools',
    'devices': 'hardware-info', 'intelligence': 'assistant', 'printers': 'printer', 'workspace': 'virtual-desktops',
    'drive-removable-media-usb': 'usb-hub', 'audio-headphones': 'audio-accessibility',
    'input-mouse': 'mouse', 'video-display': 'display',
}
FILE_ART_GROUPS = {
    'file-pdf': ('PDF',), 'file-text': ('TXT',), 'file-document': ('DOC', 'DOCX', 'ODT'),
    'file-spreadsheet': ('XLS', 'XLSX'), 'file-presentation': ('PPT', 'PPTX'),
    'file-code': ('HTML', 'CSS', 'JS', 'PHP', 'PY', 'C', 'C++'), 'file-config': ('JSON', 'XML'),
    'file-archive': ('ZIP', 'RAR', '7Z', 'TAR', 'DEB'), 'file-audio': ('MP3', 'WAV', 'FLAC'),
    'file-video': ('MP4', 'MKV', 'MOV'), 'file-image': ('PNG', 'JPEG', 'GIF'),
    'file-vector': ('SVG',), 'file-disk-image': ('ISO', 'DMG'), 'file-system': ('APP', 'EXE', 'MSI'),
}
FILE_ART = {extension: art for art, extensions in FILE_ART_GROUPS.items() for extension in extensions}

SYMBOLIC = {
    'network-wireless': 'wifi', 'bluetooth': 'bluetooth', 'network-wired': 'plug', 'battery': 'battery',
    'audio-volume-high': 'speaker', 'audio-input-microphone': 'mic', 'camera-video': 'camera',
    'video-display': 'screen', 'display-brightness': 'sun', 'preferences-desktop-accessibility': 'person',
    'printer': 'printer', 'scanner': 'scanner', 'drive-harddisk': 'disk', 'drive-removable-media-usb': 'usb',
    'folder-download': 'download', 'system-software-update': 'restore', 'security-high': 'shield',
    'preferences-system-firewall': 'shield', 'preferences-desktop-privacy': 'lock', 'system-users': 'user',
    'dialog-password': 'key', 'network-vpn': 'shield', 'system-shutdown': 'plug', 'system-reboot': 'restore',
    'system-suspend': 'moon', 'user-trash': 'trash', 'system-search': 'glass', 'preferences-system-notifications': 'bell',
    'dialog-information': 'book', 'dialog-warning': 'warning', 'dialog-error': 'warning', 'dialog-ok': 'checklist',
    'go-previous': 'arrow', 'go-next': 'arrow', 'media-playback-start': 'play', 'preferences-system-windows': 'windows',
    'open-menu': 'sliders', 'view-grid': 'grid', 'edit-copy': 'clipboard',
}

SQUIRCLE = 'M42 8h44c23 0 34 11 34 34v44c0 23-11 34-34 34H42C19 120 8 109 8 86V42C8 19 19 8 42 8Z'


def colors(color, variant):
    if variant == 'Dark':
        return '#655d6b', '#343039', '#f4edf9'
    if variant == 'Clear':
        return '#f9f8fd', '#ddd8ec', COLORS[color][2]
    if variant == 'Tinted':
        return '#f0eafa', '#b28ed9', '#3e275d'
    if variant == 'Monochrome':
        return '#e8e8ed', '#a8a9b0', '#282931'
    return COLORS[color]


def material(body, color, variant):
    light, shade, ink = colors(color, variant)
    opacity = '.62' if variant == 'Clear' else '1'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
<defs>
  <linearGradient id="glass" x2=".28" y2="1">
    <stop stop-color="{light}"/><stop offset=".58" stop-color="{light}"/><stop offset="1" stop-color="{shade}"/>
  </linearGradient>
  <linearGradient id="reflection" x2=".8" y2="1">
    <stop stop-color="#fff" stop-opacity=".84"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
</defs>
<path d="{SQUIRCLE}" transform="translate(0 3)" fill="{ink}" opacity=".21"/>
<path d="{SQUIRCLE}" fill="url(#glass)" fill-opacity="{opacity}" stroke="{ink}" stroke-opacity=".23"/>
<path d="M42 9h44q25 0 31 22Q76 63 9 57V42Q9 9 42 9Z" fill="url(#reflection)"/>
<path d="M9 85q42 24 110-7v8q0 33-33 33H42Q9 119 9 85Z" fill="{ink}" opacity=".11"/>
<path d="{SQUIRCLE}" transform="translate(2 2) scale(.969)" fill="none" stroke="#fff" stroke-opacity=".48"/>
<g transform="translate(0 1)" fill="none" stroke="#fff" opacity=".45" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round">{body}</g>
<g fill="none" color="{ink}" stroke="{ink}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">{body}</g>
</svg>
'''


@lru_cache(maxsize=256)
def png_art(artwork):
    data = base64.b64encode(artwork.read_bytes()).decode('ascii')
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'width="256" height="256" viewBox="0 0 256 256">'
            f'<image width="256" height="256" xlink:href="data:image/png;base64,{data}"/></svg>\n')


def painted_art(name, variant, originals=None):
    if not name or variant not in ('Standard', 'Dark'):
        return None
    if name == 'welcome':
        return (APP_ART.parent / 'oneos-icon.svg').read_text(encoding='utf-8')
    source = (originals or {}).get(name)
    artwork = source or APP_ART / f'{name}.png'
    return png_art(artwork) if artwork.is_file() else None


def app_art(glyph, color, variant, name='', originals=None):
    return painted_art(name, variant, originals) or material(GLYPHS[glyph], color, variant)


def folder_art(glyph, color, variant, name='', originals=None):
    painted = painted_art(name, variant, originals)
    if painted:
        return painted
    light, shade, ink = colors(color, variant)
    badge = f'<g transform="translate(39 46) scale(.41)" fill="none" stroke="{ink}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">{GLYPHS[glyph]}</g>' if glyph else ''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
<defs><linearGradient id="folder" x2=".2" y2="1"><stop stop-color="{light}"/><stop offset="1" stop-color="{shade}"/></linearGradient></defs>
<path d="M19 30h34l12 10h43q8 0 8 8v43q0 12-12 12H24Q12 103 12 91V38q0-8 7-8Z" fill="{ink}" opacity=".23"/>
<path d="M19 29h34l12 10h43q8 0 8 8v40H12V37q0-8 7-8Z" fill="{shade}" stroke="{ink}" stroke-opacity=".38"/>
<path d="M12 52h104v32q0 13-12 13H24Q12 97 12 84Z" fill="url(#folder)" stroke="{ink}" stroke-opacity=".42"/>
<path d="M19 55h90" opacity=".7" stroke="#fff" stroke-width="2" stroke-linecap="round"/>{badge}
</svg>
'''


def document_art(extension, variant):
    light, shade, ink = colors('blue' if extension in ('ISO', 'DEB', 'APP', 'EXE', 'MSI', 'DMG') else 'steel', variant)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
<defs><linearGradient id="page" x2=".24" y2="1"><stop stop-color="{light}"/><stop offset="1" stop-color="{shade}"/></linearGradient></defs>
<path d="M33 15h42l24 24v66q0 9-9 9H33q-9 0-9-9V24q0-9 9-9Z" fill="{ink}" opacity=".22" transform="translate(1 3)"/>
<path d="M33 15h42l24 24v66q0 9-9 9H33q-9 0-9-9V24q0-9 9-9Z" fill="url(#page)" stroke="{ink}" stroke-opacity=".28"/>
<path d="M75 15v20q0 4 4 4h20" fill="#fff" fill-opacity=".72"/>
<path d="M36 51h49m-49 10h38" stroke="{ink}" stroke-opacity=".31" stroke-width="3" stroke-linecap="round"/>
<rect x="30" y="72" width="63" height="30" rx="8" fill="{ink}"/>
<text x="61.5" y="93" fill="white" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="16">{escape(extension)}</text>
</svg>
'''


def symbolic_art(glyph):
    transform = ' transform="translate(128 0) scale(-1 1)"' if glyph == 'next' else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 128 128">'
            f'<g{transform} fill="none" color="#2e3436" stroke="#2e3436" stroke-width="8" '
            f'stroke-linecap="round" stroke-linejoin="round">{GLYPHS["arrow" if glyph == "next" else glyph]}</g></svg>\n')


def install_themes(output):
    pack = os.environ.get('ONEOS_ICON_ART')
    artwork = {image.stem: image for image in sorted(Path(pack).glob('*.png'))} if pack else {}
    originals = {**artwork, **{alias: artwork[name] for alias, name in VIVID_ALIASES.items() if name in artwork}}
    devices = {name: originals.get(name) or originals.get(art) for name, art in DEVICE_ART.items()}
    devices = {**originals, **{name: image for name, image in devices.items() if image}}
    references = {
        'apps': {f'oneos-{name}': originals[name] for name in APPS.keys() & originals.keys() if name != 'welcome'},
        'places': {name: originals[name] for name in PLACES.keys() & originals.keys()},
        'mimetypes': {name: artwork[FILE_ART[extension]] for name, extension in MIME.items() if FILE_ART[extension] in artwork},
        'devices': {name: devices[name] for name in DEVICES.keys() & devices.keys()},
    }
    for variant in VARIANTS:
        contexts = {'apps': 'Applications', 'places': 'Places', 'mimetypes': 'MimeTypes',
                    'devices': 'Devices', 'status': 'Status'}
        has_vivid = bool(artwork) and variant in ('Standard', 'Dark')
        if has_vivid:
            contexts['vivid'] = 'Applications'
        theme = output / f'OneIcons{variant}'
        index = ['[Icon Theme]', f'Name=One Icons {variant}', 'Inherits=breeze,hicolor',
                 'Directories=' + ','.join(f'scalable/{name}' for name in contexts)]
        for directory, context in contexts.items():
            path = theme / 'scalable' / directory
            path.mkdir(parents=True, exist_ok=True)
            index += ['', f'[scalable/{directory}]', 'Size=48', 'Type=Scalable', 'MinSize=16',
                      'MaxSize=1024', f'Context={context}']
        (theme / 'index.theme').write_text('\n'.join(index) + '\n', encoding='utf-8')
        collections = {
            'apps': ((f'oneos-{name}', app_art(glyph, color, variant, name, originals))
                     for name, (glyph, color) in APPS.items()),
            'places': ((name, folder_art(glyph, color, variant, name, originals)) for name, (glyph, color) in PLACES.items()),
            'mimetypes': ((name, painted_art(FILE_ART[extension], variant, originals) or document_art(extension, variant))
                          for name, extension in MIME.items()),
            'devices': ((name, painted_art(name, variant, devices) or app_art(glyph, 'steel', variant, DEVICE_ART.get(name, name)))
                        for name, glyph in DEVICES.items()),
            'status': ((f'{name}-symbolic', symbolic_art('next' if name == 'go-next' else glyph))
                       for name, glyph in SYMBOLIC.items()),
        }
        if has_vivid:
            (theme / 'vivid-icons.txt').write_text(''.join(f'{name}\n' for name in artwork), encoding='utf-8')
            collections['vivid'] = ((f'oneos-vivid-{name}', png_art(path)) for name, path in artwork.items())
        for directory, entries in collections.items():
            for name, svg in entries:
                target = theme / 'scalable' / directory / f'{name}.svg'
                reference = references.get(directory, {}).get(name) if has_vivid else None
                if target.is_symlink():
                    target.unlink()
                if reference:
                    target.unlink(missing_ok=True)
                    target.symlink_to(f'../vivid/oneos-vivid-{reference.stem}.svg')
                elif directory == 'vivid' and variant == 'Dark':
                    target.unlink(missing_ok=True)
                    target.symlink_to(f'../../../OneIconsStandard/scalable/vivid/{name}.svg')
                else:
                    target.write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    install_themes(parser.parse_args().destination)

#!/usr/bin/env python3
"""Render the One OS lock, installation and Plymouth artwork."""
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

BRAND = Path(__file__).resolve().parents[1] / 'branding'
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def word(draw, position, value, font, size, color):
    draw.text(position, value, font=ImageFont.truetype(font, size), fill=color, anchor='mm')


def emblem(image, mark, center, size):
    scaled = mark.resize((size, size), Image.Resampling.LANCZOS)
    image.paste(scaled, (center[0] - size // 2, center[1] - size // 2), scaled.getchannel('A'))


def scene(mark, width, height, title='One OS', hint=None, *, boot_menu=False):
    with Image.open(BRAND/'silver-dark.jpg') as wallpaper:
        background = ImageOps.fit(wallpaper, (width, height), Image.Resampling.LANCZOS)
    image = Image.blend(background, Image.new('RGB', background.size, '#090f30'), .42)
    draw = ImageDraw.Draw(image)
    center = width // 2
    symbol_y, title_y = (.20, .34) if boot_menu else (.35, .55)
    if hint:
        draw.rounded_rectangle((center - 240, height * .48, center + 240, height * .68), radius=30,
                               fill='#131d3c', outline='#6277ae', width=2)
    emblem(image, mark, (center, round(height * symbol_y)), round(height * .23))
    word(draw, (center, round(height * title_y)), title, BOLD, round(height * (.043 if hint else .085)), '#f7f9ff')
    if hint:
        word(draw, (center, round(height * .615)), hint, SANS, round(height * .022), '#c9d8fa')
    return image


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        mark_path = Path(directory) / 'mark.png'
        subprocess.run(['inkscape', str(BRAND/'oneos-icon.svg'), '--export-width=360',
                        f'--export-filename={mark_path}'], check=True)
        with Image.open(mark_path) as source:
            mark = source.convert('RGBA')
    for locale, title, hint in (
        ('', 'Session locked', 'Press a key to unlock'),
        ('-es', 'Sesión bloqueada', 'Pulsa una tecla para desbloquear'),
        ('-ca', 'Sessió bloquejada', 'Prem una tecla per desbloquejar'),
    ):
        scene(mark, 1600, 1000, title, hint).save(BRAND/f'lock{locale}.png', optimize=True)
    scene(mark, 960, 520).save(BRAND/'installer/oneos-welcome.png', optimize=True)
    scene(mark, 640, 480, boot_menu=True).save(BRAND/'installer/boot-menu.png', optimize=True)
    logo = Image.new('RGBA', (320, 220))
    draw = ImageDraw.Draw(logo)
    emblem(logo, mark, (160, 76), 138)
    word(draw, (160, 177), 'One OS', BOLD, 46, '#f7f9ff')
    logo.save(BRAND/'plymouth/wordmark.png')
    for name, width, color in (('track', 170, '#475f98'), ('sweep', 46, '#a9dbff')):
        bar = Image.new('RGBA', (width, 6))
        ImageDraw.Draw(bar).rounded_rectangle((0, 0, width - 1, 5), radius=3, fill=color)
        bar.save(BRAND/f'plymouth/{name}.png')

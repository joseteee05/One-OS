#!/usr/bin/env python3
"""Render the One OS lock, installation and Plymouth artwork."""
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

BRAND = Path(__file__).resolve().parents[1] / 'branding'
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def word(draw, position, value, font, size, color):
    draw.text(position, value, font=ImageFont.truetype(font, size), fill=color, anchor='mm')


def emblem(image, mark, center, size):
    scaled = mark.resize((size, size), Image.Resampling.LANCZOS)
    image.paste(scaled, (center[0] - size // 2, center[1] - size // 2), scaled.getchannel('A'))


def scene(mark, width, height, *, boot_menu=False):
    with Image.open(BRAND/'silver-dark.jpg') as wallpaper:
        background = ImageOps.fit(wallpaper, (width, height), Image.Resampling.LANCZOS)
    image = Image.blend(background, Image.new('RGB', background.size, '#090f30'), .42)
    draw = ImageDraw.Draw(image)
    center = width // 2
    symbol_y, title_y = (.20, .34) if boot_menu else (.35, .55)
    emblem(image, mark, (center, round(height * symbol_y)), round(height * .23))
    word(draw, (center, round(height * title_y)), 'One OS', BOLD, round(height * .085), '#f7f9ff')
    return image


def lock_scene(mark, title, hint):
    width, height = 1600, 1000
    with Image.open(BRAND/'silver-dark.jpg') as wallpaper:
        image = ImageOps.fit(wallpaper, (width, height), Image.Resampling.LANCZOS)
    image = Image.blend(image, Image.new('RGB', image.size, '#090e26'), .24)
    shade = Image.new('RGBA', image.size)
    shading = ImageDraw.Draw(shade)
    for y in range(height):
        alpha = round(87 * abs(2 * y / height - 1) ** 2)
        shading.line((0, y, width, y), fill=(7, 11, 33, alpha))
    image = Image.alpha_composite(image.convert('RGBA'), shade)

    center = width // 2
    bounds = (center - 276, 292, center + 276, 711)
    shadow = Image.new('RGBA', image.size)
    ImageDraw.Draw(shadow).rounded_rectangle((bounds[0], bounds[1] + 21, bounds[2], bounds[3] + 21),
                                            radius=40, fill=(0, 3, 19, 170))
    image = Image.alpha_composite(image, shadow.filter(ImageFilter.GaussianBlur(24)))
    panel = Image.new('RGBA', image.size)
    panel_draw = ImageDraw.Draw(panel)
    panel_draw.rounded_rectangle(bounds, radius=36, fill=(20, 33, 71, 223), outline='#839ad1', width=2)
    panel_draw.rounded_rectangle((bounds[0] + 4, bounds[1] + 4, bounds[2] - 4, bounds[3] - 4),
                                 radius=32, outline=(175, 197, 250, 54), width=1)
    image = Image.alpha_composite(image, panel)

    draw = ImageDraw.Draw(image)
    draw.ellipse((center - 76, 329, center + 76, 481), fill='#243969', outline='#637db5', width=2)
    emblem(image, mark, (center, 405), 119)
    word(draw, (center, 535), title, BOLD, 43, '#f7f9ff')
    hint_font = ImageFont.truetype(SANS, 22)
    half = int(hint_font.getlength(hint) / 2) + 35
    draw.rounded_rectangle((center - half, 585, center + half, 644), radius=29, fill='#284577', outline='#6284be')
    word(draw, (center, 614), hint, SANS, 22, '#e1ecff')
    return image.convert('RGB')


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
        lock_scene(mark, title, hint).save(BRAND/f'lock{locale}.png', optimize=True)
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

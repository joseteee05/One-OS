#!/usr/bin/env python3
"""Render the One OS lock, installation and Plymouth artwork."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BRAND = Path(__file__).resolve().parents[1] / 'branding'
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def word(draw, position, value, font, size, color):
    draw.text(position, value, font=ImageFont.truetype(font, size), fill=color, anchor='mm')


def orbit(draw, center, size):
    x, y = center
    for radius, color, start, end, width in (
        (size, '#7b6bad', 192, 504, max(2, size // 15)),
        (size * .80, '#a399e9', 26, 305, max(2, size // 12)),
        (size * .58, '#f2eeff', 207, 509, max(2, size // 14)),
    ):
        draw.arc((x-radius, y-radius, x+radius, y+radius), start, end, fill=color, width=width)
    dot = size * .15
    draw.ellipse((x-dot, y-dot, x+dot, y+dot), fill='#e9dcff')


def background(width, height):
    small = Image.new('RGB', (width // 4, height // 4))
    small_width, small_height = small.size
    pixels = small.load()
    for y in range(small_height):
        for x in range(small_width):
            distance = math.hypot((x / small_width - .72) / .85, (y / small_height - .54) / .94)
            amount = max(0, 1 - distance)
            pixels[x, y] = (round(17 + 42 * amount), round(19 + 34 * amount), round(37 + 66 * amount))
    return small.resize((width, height), Image.Resampling.BICUBIC)


def scene(width, height, hint=None, *, boot_menu=False):
    image = background(width, height)
    draw = ImageDraw.Draw(image)
    for position in range(3):
        offset = position * width // 18
        draw.arc((width * .3 + offset, -height * .38, width * 1.10 + offset, height * 1.54),
                 184, 333, fill=('#443665', '#66568e', '#433960')[position], width=max(2, height // 183))
    emblem_at, name_at = (.24, .39) if boot_menu else (.42, .60)
    orbit(draw, (width // 2, int(height * emblem_at)), round(height * .103))
    word(draw, (width // 2, int(height * name_at)), 'One OS', BOLD, round(height * .083), '#f7f4ff')
    if hint:
        word(draw, (width // 2, int(height * .78)), hint, SANS, round(height * .029), '#ded6ff')
    return image


if __name__ == '__main__':
    scene(1600, 1000, 'Session locked').save(BRAND/'lock.png', optimize=True)
    scene(1600, 1000, 'Sesión bloqueada').save(BRAND/'lock-es.png', optimize=True)
    scene(1600, 1000, 'Sessió bloquejada').save(BRAND/'lock-ca.png', optimize=True)
    scene(960, 520).save(BRAND/'installer/oneos-welcome.png', optimize=True)
    scene(640, 480, boot_menu=True).save(BRAND/'installer/boot-menu.png', optimize=True)
    logo = Image.new('RGBA', (288, 220))
    draw = ImageDraw.Draw(logo)
    orbit(draw, (144, 78), 57)
    word(draw, (144, 176), 'One OS', BOLD, 46, '#f7f4ff')
    logo.save(BRAND/'plymouth/wordmark.png')
    dot = Image.new('RGBA', (10, 10))
    ImageDraw.Draw(dot).ellipse((0, 0, 9, 9), fill='#d7c8ff')
    dot.save(BRAND/'plymouth/dot.png')

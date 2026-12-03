#!/usr/bin/env python3
"""Render the original One OS interface icon family as transparent PNGs."""
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter


SIZE = 384
SCALE = 3
OUTPUT = Path(__file__).resolve().parents[1] / 'branding' / 'icons'

# The colors distinguish app families when the icons are displayed at dock scale.
PALETTES = {
    'violet': ('#b186ff', '#7055f0', '#4932b4'),
    'blue': ('#65d6ff', '#159af8', '#1459cc'),
    'ocean': ('#51eed4', '#10b8bd', '#087f97'),
    'graphite': ('#8a96ad', '#464b63', '#182137'),
    'rose': ('#ffa9d0', '#f34f8e', '#c91e67'),
    'red': ('#ffac80', '#fa5248', '#bb233c'),
    'amber': ('#ffe68b', '#ffa02b', '#d46914'),
    'green': ('#c4f686', '#69da51', '#279851'),
    'plum': ('#f4a8ff', '#bc53ef', '#7332c2'),
    'slate': ('#f1f3f8', '#b6bfd2', '#6b7896'),
}

# Several closely related surfaces use the same glyph with a different color.
ICONS = {
    'launcher': ('violet', 'grid'), 'files': ('blue', 'folder'),
    'store': ('blue', 'bag'), 'settings': ('slate', 'dial'),
    'notes': ('amber', 'note'), 'calendar': ('red', 'calendar'),
    'calculator': ('graphite', 'calculator'), 'monitor': ('ocean', 'wave'),
    'tasks': ('green', 'checklist'), 'clock': ('graphite', 'clock'),
    'help': ('violet', 'book'), 'search': ('violet', 'glass'),
    'controls': ('plum', 'sliders'), 'welcome': ('violet', 'orbit'),
    'about': ('slate', 'screen'), 'notifications': ('amber', 'bell'),
    'browser': ('ocean', 'globe'), 'photos': ('rose', 'photos'),
    'music': ('red', 'music'), 'video': ('plum', 'clapper'),
    'terminal': ('graphite', 'terminal'), 'trash': ('slate', 'trash'),
    'camera': ('graphite', 'camera'), 'documents': ('blue', 'paper'),
    'archive': ('amber', 'archive'), 'disks': ('slate', 'disk'),
    'preview': ('blue', 'glass'), 'passwords': ('amber', 'key'),
    'gaming': ('violet', 'gamepad'), 'network': ('blue', 'wifi'),
    'sound': ('rose', 'speaker'), 'windows': ('violet', 'windows'),
    'users': ('plum', 'user'), 'bluetooth': ('blue', 'bluetooth'),
    'appearance': ('plum', 'swatches'), 'desktop': ('slate', 'screen'),
    'wallpaper': ('plum', 'photos'), 'focus': ('violet', 'moon'),
    'power': ('green', 'battery'), 'privacy': ('violet', 'shield'),
    'security': ('green', 'lock'), 'keyboard': ('graphite', 'keyboard'),
    'pointer': ('slate', 'mouse'), 'accessibility': ('ocean', 'person'),
    'language': ('blue', 'globe'), 'printers': ('slate', 'printer'),
    'devices': ('slate', 'devices'), 'updates': ('blue', 'download'),
    'backup': ('green', 'archive'), 'home': ('violet', 'home'),
    'text': ('slate', 'paper'), 'mail': ('blue', 'mail'),
    'contacts': ('amber', 'user'), 'screenshot': ('ocean', 'capture'),
    'fonts': ('rose', 'type'), 'downloads': ('blue', 'download'),
}


def dimensions(values):
    return tuple(round(value * SCALE) for value in values)


def box(draw, region, color, radius=7, outline=None, width=1):
    draw.rounded_rectangle(dimensions(region), radius * SCALE, fill=color, outline=outline, width=width * SCALE)


def ring(draw, region, color, outline=None, width=1):
    draw.ellipse(dimensions(region), fill=color, outline=outline, width=width * SCALE)


def stroke(draw, points, color, width=5):
    scaled = [dimensions(point) for point in points]
    draw.line(scaled, fill=color, width=width * SCALE, joint='curve')
    radius = width * SCALE // 2
    for x, y in (scaled[0], scaled[-1]):
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)


def arc(draw, region, start, end, color, width=4):
    draw.arc(dimensions(region), start, end, fill=color, width=width * SCALE)


def polygon(draw, points, color):
    draw.polygon([dimensions(point) for point in points], fill=color)


def glyph(draw, name, body, detail, highlight):
    if name == 'grid':
        for y in (42, 67):
            for x in (35, 60, 85):
                box(draw, (x - 8, y, x + 9, y + 17), highlight if (x, y) == (60, 42) else body, 5)
    elif name == 'folder':
        box(draw, (24, 42, 103, 88), detail, 9)
        box(draw, (24, 34, 61, 56), detail, 8)
        box(draw, (24, 51, 104, 91), body, 9)
        stroke(draw, [(30, 55), (97, 55)], highlight, 2)
    elif name == 'bag':
        arc(draw, (47, 30, 81, 64), 185, 355, body, 6)
        box(draw, (31, 50, 97, 94), body, 10)
        stroke(draw, [(54, 68), (64, 78), (75, 67)], detail, 5)
    elif name == 'dial':
        for angle in range(0, 360, 45):
            import math
            x, y = 64 + 34 * math.cos(math.radians(angle)), 64 + 34 * math.sin(math.radians(angle))
            ring(draw, (x - 8, y - 8, x + 8, y + 8), body)
        ring(draw, (31, 31, 97, 97), body)
        ring(draw, (45, 45, 83, 83), detail)
        ring(draw, (53, 53, 75, 75), highlight)
    elif name in ('note', 'paper', 'checklist', 'calendar', 'archive', 'printer'):
        box(draw, (33, 30, 96, 96), body, 8)
        if name == 'calendar':
            box(draw, (33, 30, 96, 52), detail, 7)
            for y in (61, 74):
                for x in (47, 62, 77):
                    box(draw, (x, y, x + 8, y + 8), detail, 2)
        elif name == 'archive':
            box(draw, (31, 34, 97, 51), detail, 5)
            box(draw, (56, 57, 73, 77), highlight, 3)
        elif name == 'printer':
            box(draw, (25, 43, 103, 77), detail, 8)
            box(draw, (43, 66, 85, 94), body, 6)
            stroke(draw, [(52, 81), (78, 81)], detail, 3)
        else:
            for y in (49, 62, 75):
                stroke(draw, [(60 if name == 'checklist' else 47, y), (81, y)], detail, 3)
            if name == 'checklist':
                stroke(draw, [(43, 48), (48, 53), (56, 43)], detail, 4)
                for y in (61, 74):
                    ring(draw, (43, y - 3, 50, y + 4), None, detail, 2)
            if name == 'note':
                polygon(draw, [(73, 96), (96, 73), (96, 96)], highlight)
    elif name in ('screen', 'wave', 'terminal', 'devices', 'windows'):
        if name in ('devices', 'windows'):
            box(draw, (48, 30, 103, 73), detail, 7)
        box(draw, (27, 36, 101, 86), body, 8)
        box(draw, (34, 43, 94, 79), detail, 4)
        if name == 'wave':
            stroke(draw, [(38, 62), (47, 62), (54, 51), (62, 71), (72, 55), (82, 63), (90, 63)], highlight, 3)
        elif name == 'terminal':
            stroke(draw, [(43, 52), (51, 59), (43, 66)], highlight, 4)
            stroke(draw, [(61, 67), (73, 67)], highlight, 3)
        elif name not in ('devices', 'windows'):
            stroke(draw, [(64, 86), (64, 96)], body, 6)
            stroke(draw, [(49, 97), (79, 97)], body, 4)
    elif name == 'calculator':
        box(draw, (37, 28, 91, 100), body, 9)
        box(draw, (46, 38, 82, 52), detail, 3)
        for y in (62, 76):
            for x in (47, 60, 73):
                box(draw, (x, y, x + 8, y + 8), detail if x != 73 else highlight, 2)
    elif name == 'clock':
        ring(draw, (28, 28, 100, 100), body)
        ring(draw, (36, 36, 92, 92), detail)
        stroke(draw, [(64, 47), (64, 64), (78, 70)], highlight, 4)
        ring(draw, (60, 60, 68, 68), body)
    elif name == 'book':
        box(draw, (27, 38, 101, 89), body, 10)
        stroke(draw, [(64, 43), (64, 85)], detail, 4)
        polygon(draw, [(76, 38), (87, 38), (87, 63), (82, 58), (76, 63)], detail)
    elif name == 'glass':
        ring(draw, (32, 31, 83, 82), highlight, body, 6)
        stroke(draw, [(76, 75), (97, 97)], body, 9)
    elif name in ('sliders', 'keyboard'):
        for y, x in ((45, 55), (66, 75), (87, 50)):
            if name == 'sliders':
                stroke(draw, [(30, y), (98, y)], detail, 6)
                ring(draw, (x - 9, y - 9, x + 9, y + 9), body)
            else:
                for key in (35, 52, 69, 86):
                    box(draw, (key, y - 4, key + 9, y + 4), body, 2)
    elif name == 'orbit':
        arc(draw, (27, 31, 99, 97), 191, 492, body, 6)
        arc(draw, (37, 42, 90, 89), 14, 265, highlight, 4)
        ring(draw, (59, 58, 69, 68), body)
    elif name == 'bell':
        ring(draw, (50, 71, 79, 101), detail)
        box(draw, (38, 37, 90, 86), body, 23)
        box(draw, (32, 73, 96, 87), body, 7)
        ring(draw, (59, 29, 69, 38), body)
    elif name in ('globe', 'photos', 'swatches', 'camera'):
        if name == 'globe':
            ring(draw, (28, 28, 100, 100), None, body, 5)
            ring(draw, (47, 28, 81, 100), None, body, 4)
            stroke(draw, [(32, 64), (96, 64)], body, 4)
        elif name in ('photos', 'swatches'):
            box(draw, (43, 29, 102, 77), detail, 7)
            box(draw, (27, 44, 92, 94), body, 7)
            polygon(draw, [(33, 85), (55, 64), (66, 76), (77, 67), (87, 85)], detail)
            ring(draw, (68, 52, 80, 64), highlight)
        else:
            box(draw, (25, 42, 103, 88), body, 10)
            box(draw, (35, 35, 57, 51), body, 5)
            ring(draw, (46, 47, 82, 83), detail, highlight, 3)
            ring(draw, (55, 55, 72, 72), highlight)
    elif name == 'music':
        stroke(draw, [(55, 84), (55, 48), (85, 38), (85, 77)], body, 6)
        ring(draw, (36, 77, 58, 94), body)
        ring(draw, (67, 69, 88, 86), body)
    elif name == 'clapper':
        box(draw, (29, 48, 99, 91), body, 7)
        polygon(draw, [(26, 41), (96, 27), (99, 40), (29, 55)], highlight)
        polygon(draw, [(57, 60), (75, 70), (57, 80)], detail)
    elif name == 'trash':
        polygon(draw, [(38, 45), (90, 45), (82, 95), (47, 95)], body)
        stroke(draw, [(33, 43), (95, 43)], body, 6)
        stroke(draw, [(53, 35), (75, 35)], body, 5)
        for x in (55, 64, 73):
            stroke(draw, [(x, 56), (x, 81)], detail, 3)
    elif name == 'disk':
        box(draw, (29, 41, 99, 88), body, 9)
        stroke(draw, [(38, 72), (91, 72)], detail, 4)
        ring(draw, (77, 58, 85, 66), detail)
    elif name in ('key', 'lock', 'shield'):
        if name == 'key':
            ring(draw, (28, 32, 72, 76), body)
            ring(draw, (40, 44, 60, 64), detail)
            stroke(draw, [(64, 65), (94, 94), (99, 89)], body, 8)
            stroke(draw, [(80, 81), (88, 72)], body, 6)
        elif name == 'lock':
            arc(draw, (44, 29, 84, 76), 180, 358, body, 6)
            box(draw, (35, 52, 93, 94), body, 9)
            ring(draw, (59, 65, 69, 76), detail)
            stroke(draw, [(64, 72), (64, 81)], detail, 4)
        else:
            polygon(draw, [(64, 28), (96, 41), (88, 77), (64, 100), (40, 77), (32, 41)], body)
            stroke(draw, [(51, 62), (60, 72), (78, 51)], detail, 5)
    elif name == 'gamepad':
        box(draw, (27, 44, 101, 85), body, 20)
        stroke(draw, [(41, 65), (55, 65)], detail, 4)
        stroke(draw, [(48, 58), (48, 72)], detail, 4)
        for x, y in ((80, 58), (88, 66), (72, 66), (80, 74)):
            ring(draw, (x - 3, y - 3, x + 3, y + 3), detail)
    elif name == 'wifi':
        for a, b, c, d in ((23, 35, 105, 108), (36, 50, 92, 104), (49, 66, 79, 102)):
            arc(draw, (a, b, c, d), 226, 314, body, 5)
        ring(draw, (58, 86, 70, 98), body)
    elif name == 'speaker':
        polygon(draw, [(31, 54), (47, 54), (67, 37), (67, 91), (47, 75), (31, 75)], body)
        arc(draw, (49, 47, 90, 82), 310, 50, highlight, 5)
        arc(draw, (49, 37, 101, 92), 310, 50, highlight, 5)
    elif name in ('user', 'person'):
        ring(draw, (51, 29, 77, 55), body)
        if name == 'user':
            box(draw, (32, 60, 96, 96), body, 20)
        else:
            stroke(draw, [(38, 66), (64, 60), (91, 66)], body, 7)
            stroke(draw, [(64, 60), (64, 77), (53, 97)], body, 7)
            stroke(draw, [(64, 77), (77, 97)], body, 7)
    elif name == 'bluetooth':
        stroke(draw, [(47, 48), (79, 76), (64, 91), (64, 35), (79, 49), (47, 79)], body, 5)
    elif name == 'moon':
        polygon(draw, [(71, 31), (50, 43), (39, 64), (48, 85), (68, 96), (90, 92), (101, 76),
                       (80, 75), (62, 58), (62, 43)], body)
        ring(draw, (88, 38, 98, 48), highlight)
    elif name == 'battery':
        box(draw, (27, 44, 94, 84), body, 8)
        box(draw, (93, 55, 101, 73), body, 3)
        box(draw, (33, 50, 78, 78), detail, 4)
    elif name == 'mouse':
        box(draw, (42, 28, 86, 97), body, 21)
        stroke(draw, [(64, 31), (64, 58)], detail, 3)
    elif name == 'download':
        stroke(draw, [(64, 29), (64, 71)], body, 7)
        stroke(draw, [(49, 57), (64, 72), (79, 57)], body, 6)
        stroke(draw, [(33, 76), (33, 92), (95, 92), (95, 76)], highlight, 5)
    elif name == 'home':
        polygon(draw, [(27, 58), (64, 28), (101, 58)], highlight)
        box(draw, (37, 53, 91, 94), body, 6)
        box(draw, (55, 70, 73, 94), detail, 4)
    elif name == 'mail':
        box(draw, (27, 41, 101, 89), body, 9)
        stroke(draw, [(32, 49), (64, 72), (96, 49)], detail, 5)
    elif name == 'capture':
        for x, y, dx, dy in ((34, 34, 1, 1), (94, 34, -1, 1), (34, 94, 1, -1), (94, 94, -1, -1)):
            stroke(draw, [(x + dx * 15, y), (x, y), (x, y + dy * 15)], body, 5)
        ring(draw, (53, 53, 75, 75), None, highlight, 4)
    elif name == 'type':
        stroke(draw, [(37, 91), (61, 35), (87, 91)], body, 7)
        stroke(draw, [(47, 72), (77, 72)], body, 5)
    else:
        raise ValueError(f'Unknown glyph {name}')


def interpolate(start, end, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(start, end))



def folder():
    canvas = Image.new('RGBA', (SIZE, SIZE))
    cast = Image.new('RGBA', canvas.size)
    box(ImageDraw.Draw(cast), (14, 43, 117, 109), '#17569392', 12)
    canvas.alpha_composite(cast.filter(ImageFilter.GaussianBlur(10)))
    draw = ImageDraw.Draw(canvas)
    box(draw, (13, 36, 115, 102), '#147cd6', 11)
    box(draw, (13, 25, 60, 53), '#147cd6', 10)
    stroke(draw, [(22, 30), (52, 30)], '#79d6ff', 2)
    mask = Image.new('L', canvas.size)
    box(ImageDraw.Draw(mask), (13, 44, 115, 103), 255, 11)
    front = Image.new('RGBA', canvas.size)
    fill = ImageDraw.Draw(front)
    for y in range(SIZE):
        advance = max(0, min(1, (y / SCALE - 44) / 59))
        fill.line((0, y, SIZE, y), fill=interpolate((111, 218, 255), (31, 135, 231), advance))
    front.putalpha(mask)
    canvas.alpha_composite(front)
    draw = ImageDraw.Draw(canvas)
    stroke(draw, [(22, 47), (106, 47)], '#a4e7ff', 1)
    return canvas.resize((256, 256), Image.Resampling.LANCZOS)

def icon(family, mark):
    if mark == 'folder':
        return folder()
    top, middle, deep = map(ImageColor.getrgb, PALETTES[family])
    canvas = Image.new('RGBA', (SIZE, SIZE))
    shadow = Image.new('RGBA', canvas.size)
    box(ImageDraw.Draw(shadow), (16, 20, 112, 120), (*deep, 145), 24)
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
    mask = Image.new('L', canvas.size)
    box(ImageDraw.Draw(mask), (13, 12, 115, 114), 255, 23)
    face = Image.new('RGBA', canvas.size)
    paint = ImageDraw.Draw(face)
    for y in range(SIZE):
        t = max(0, min(1, (y / SCALE - 12) / 102))
        color = interpolate(top, middle, t / .62) if t < .62 else interpolate(middle, deep, (t - .62) / .38)
        paint.line((0, y, SIZE, y), fill=(*color, 255))
    face.putalpha(mask)
    canvas.alpha_composite(face)
    glass = Image.new('RGBA', canvas.size)
    glaze = ImageDraw.Draw(glass)
    box(glaze, (13, 12, 115, 114), None, 23, (255, 255, 255, 142))
    arc(glaze, (14, 13, 114, 108), 196, 299, (255, 255, 255, 92), 1)
    canvas.alpha_composite(glass)
    mark_layer = Image.new('RGBA', canvas.size)
    body, detail, highlight = '#fffaff', (*deep, 255), '#e4efff'
    if family == 'slate':
        body, detail, highlight = '#384866', '#dfe9ff', '#7283a2'
    glyph(ImageDraw.Draw(mark_layer), mark, body, detail, highlight)
    cast = Image.new('RGBA', canvas.size, (*deep, 0))
    cast.putalpha(mark_layer.getchannel('A').point(lambda value: value * 3 // 10).filter(ImageFilter.GaussianBlur(6)))
    canvas.alpha_composite(cast, (0, 5))
    canvas.alpha_composite(mark_layer)
    return canvas.resize((256, 256), Image.Resampling.LANCZOS)


if __name__ == '__main__':
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, (family, mark) in ICONS.items():
        icon(family, mark).save(OUTPUT / f'{name}.png', optimize=True)
    print(f'Rendered {len(ICONS)} One OS icons.')

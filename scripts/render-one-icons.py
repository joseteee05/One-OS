#!/usr/bin/env python3
"""Render and validate the original SVGs as an inspection gallery."""
import argparse
import os
from pathlib import Path

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QApplication

from one_icons import VARIANTS, install_themes


def gallery(theme, destination):
    icons = sorted(theme.glob('scalable/apps/*.svg'))
    columns = 8
    bounds = 124
    image = QImage(columns * bounds, ((len(icons) + columns - 1) // columns) * 107 + 53,
                   QImage.Format.Format_ARGB32_Premultiplied)
    dark = theme.name.endswith('Dark')
    image.fill(QColor('#242630' if dark else '#eff1f6'))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QColor('#f2f1f6' if dark else '#242631'))
    painter.setFont(QFont('sans-serif', 19))
    painter.drawText(15, 32, 'One Icons ' + theme.name.removeprefix('OneIcons'))
    painter.setFont(QFont('sans-serif', 10))
    for index, icon in enumerate(icons):
        x, y = index % columns * bounds, index // columns * 107 + 49
        renderer = QSvgRenderer(str(icon))
        if not renderer.isValid():
            raise ValueError(f'Qt SVG cannot read {icon}')
        renderer.render(painter, QRectF(x + 24, y, 76, 76))
        painter.drawText(QRectF(x, y + 78, bounds, 21), Qt.AlignmentFlag.AlignCenter,
                         icon.stem.removeprefix('oneos-').replace('-', ' ').title())
    painter.end()
    if not image.save(str(destination)):
        raise OSError(f'Could not write {destination}')


def render_sizes(source, destination, sizes):
    for svg in source.glob('scalable/*/*.svg'):
        renderer = QSvgRenderer(str(svg))
        if not renderer.isValid():
            raise ValueError(f'Qt SVG cannot read {svg}')
        for size in sizes:
            path = destination / str(size) / svg.parent.name / svg.with_suffix('.png').name
            path.parent.mkdir(parents=True, exist_ok=True)
            image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(Qt.GlobalColor.transparent)
            painter = QPainter(image)
            renderer.render(painter)
            painter.end()
            if not image.save(str(path)):
                raise OSError(f'Could not write {path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--png', nargs='+', type=int, choices=(16, 24, 32, 48, 64, 128, 256, 512, 1024))
    args = parser.parse_args()
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    app = QApplication([])
    source = args.destination / 'sources'
    install_themes(source)
    for variant in VARIANTS:
        theme = source / f'OneIcons{variant}'
        for svg in theme.glob('scalable/*/*.svg'):
            if not QSvgRenderer(str(svg)).isValid():
                raise ValueError(f'Qt SVG cannot read {svg}')
        gallery(theme, args.destination / f'OneIcons-{variant}.png')
        if args.png:
            render_sizes(theme, args.destination / 'png' / variant, args.png)
    print(f'Validated {len(list(source.rglob("*.svg")))} SVG icons.')
    return app.exit()


if __name__ == '__main__':
    main()

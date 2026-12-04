#!/usr/bin/env python3
"""Validate the approved Vivid archive and prepare the theme's raster sources."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import tempfile
from urllib.request import Request, build_opener
from zipfile import ZipFile

from PIL import Image


SHA256 = 'd38880cfaf7bb0e2760c69a8acbb1c0837ebd473d70581592cd9a901a1de8be8'
MAX_BYTES = 48 * 1024 * 1024
ENTRY = re.compile(r'PNG/([a-z0-9][a-z0-9-]+)\.png\Z')


def download(page_url, output):
    mediafire = runpy.run_path(str(Path(__file__).with_name('fetch-one-browser.py')))
    allowed = mediafire['mediafire_url']
    if not allowed(page_url):
        raise ValueError('Expected an HTTPS MediaFire file link')
    opener = build_opener(mediafire['MediaFireRedirects']())
    headers = {'User-Agent': 'Mozilla/5.0'}
    with opener.open(Request(page_url, headers=headers), timeout=30) as response:
        page = mediafire['DownloadPage']()
        page.feed(response.read(2 * 1024 * 1024).decode('utf-8', errors='replace'))
    if not allowed(page.url):
        raise ValueError('MediaFire did not return an icon archive download link')
    with opener.open(Request(page.url, headers=headers), timeout=60) as response, output.open('wb') as file:
        for chunk in iter(lambda: response.read(1024 * 1024), b''):
            if file.tell() + len(chunk) > MAX_BYTES:
                raise ValueError('The icon archive exceeds the expected download size')
            file.write(chunk)


def prepare(archive, destination):
    with archive.open('rb') as file:
        if hashlib.file_digest(file, 'sha256').hexdigest() != SHA256:
            raise ValueError('The icon archive SHA-256 differs from the approved original')
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as source:
        icons = {match[1]: item for item in source.infolist() if (match := ENTRY.fullmatch(item.filename))}
        if len(icons) != 200:
            raise ValueError('The icon archive must contain 200 unique PNG assets')
        for name, item in sorted(icons.items()):
            with source.open(item) as file, Image.open(file) as icon:
                if icon.format != 'PNG' or icon.size != (512, 512) or icon.mode != 'RGBA':
                    raise ValueError(f'Unexpected image format for {name}')
                icon.resize((256, 256), Image.Resampling.LANCZOS).save(destination / f'{name}.png', optimize=True)
    print(f'Prepared {len(icons)} Vivid icons from the verified archive.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument('--archive', type=Path)
    sources.add_argument('--event', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    if args.archive:
        prepare(args.archive, args.destination)
        return
    try:
        url = json.loads(args.event.read_text())['inputs']['icon_url']
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / 'vivid.zip'
            download(url, archive)
            prepare(archive, args.destination)
    except (OSError, KeyError):
        raise SystemExit('Could not download the verified Vivid archive') from None


if __name__ == '__main__':
    main()

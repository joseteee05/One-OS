#!/usr/bin/env python3
"""Describe the exact public ISO parts for the future One OS website."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('repository')
parser.add_argument('tag')
parser.add_argument('checksum', type=Path)
parser.add_argument('parts', type=Path, nargs='+')
args = parser.parse_args()
sha256, filename = args.checksum.read_text().split()
base = f'https://github.com/{args.repository}/releases/download/{args.tag}'
metadata = {
    'release': args.tag,
    'architecture': 'x86_64',
    'iso': filename,
    'iso_bytes': sum(part.stat().st_size for part in args.parts),
    'sha256': sha256,
    'sha256_url': f'{base}/{args.checksum.name}',
    'parts': [{'name': part.name, 'bytes': part.stat().st_size, 'url': f'{base}/{part.name}'} for part in args.parts],
}
print(json.dumps(metadata, indent=2))

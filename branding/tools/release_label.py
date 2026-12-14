"""Synchronize the visible One OS version when its desktop package changes."""

import os
from pathlib import Path
import re
import stat
import tempfile


def update_label(path, version):
    if path.is_symlink() or not path.is_file():
        return
    original = path.read_text()
    if not re.search(r'(?m)^NAME=["\']?ONE OS["\']?$', original):
        return
    values = {'PRETTY_NAME': f'ONE OS {version}', 'VERSION': version, 'VERSION_ID': version}
    result = original.rstrip('\n')
    for key, value in values.items():
        replacement = f'{key}="{value}"'
        result, count = re.subn(rf'(?m)^{key}=.*$', replacement, result)
        if not count:
            result += '\n' + replacement
    if result + '\n' == original:
        return
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as output:
        os.fchmod(output.fileno(), stat.S_IMODE(path.stat().st_mode))
        output.write(result + '\n')
        output.flush()
        os.fsync(output.fileno())
        temporary = Path(output.name)
    temporary.replace(path)


if __name__ == '__main__':
    version = Path('/etc/oneos-plasma-release').read_text().strip()
    if not re.fullmatch(r'12\.\d+(?:\.\d+)?', version):
        raise SystemExit('Invalid One OS release number')
    update_label(Path('/usr/lib/os-release'), version)
    update_label(Path('/etc/os-release'), version)

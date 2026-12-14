#!/usr/bin/env python3
"""Package only paths owned by the One OS Plasma desktop layer."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


OWNED = (
    'etc/oneos-plasma-release',
    'etc/sddm.conf.d/90-oneos-theme.conf',
    'etc/xdg/autostart/oneos-shortcut-migration.desktop',
    'usr/bin/oneos-settings',
    'usr/lib/oneos',
    'usr/lib/systemd/system/oneos-rollback.service',
    'usr/lib/systemd/system/multi-user.target.wants/oneos-rollback.service',
    'usr/lib/systemd/user/oneos-capture-history.service',
    'usr/lib/systemd/user/oneos-capture-history.timer',
    'usr/lib/systemd/user/oneos-file-history.service',
    'usr/lib/systemd/user/oneos-file-history.timer',
    'usr/share/applications/oneos-search.desktop',
    'usr/share/applications/oneos-recovery.desktop',
    'usr/share/applications/oneos-updates.desktop',
    'usr/share/color-schemes/OneMidnight.colors',
    'usr/share/color-schemes/OneSilver.colors',
    'usr/share/oneos',
    'usr/share/polkit-1/actions/org.oneos.maintain.policy',
    'usr/share/sddm/themes/oneos',
    'usr/share/sounds/one-os',
    'usr/share/wallpapers/OneOS',
)


def build(root, output, version):
    os.umask(0o022)
    with tempfile.TemporaryDirectory(prefix='oneos-plasma-package-') as name:
        stage = Path(name)
        stage.chmod(0o755)
        paths = [root / path for path in OWNED]
        paths.extend((root / 'usr/share/icons/hicolor/256x256/apps').glob('oneos-vivid-*.png'))
        paths.append(root / 'usr/share/icons/hicolor/scalable/apps/oneos-logo.svg')
        for source in paths:
            target = stage / source.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                ignored = ['__pycache__']
                if source.relative_to(root) == Path('usr/lib/oneos'):
                    ignored.append('bix')  # Owned by the independent oneos-bix package.
                shutil.copytree(source, target, symlinks=True, ignore=shutil.ignore_patterns(*ignored))
            else:
                shutil.copy2(source, target, follow_symlinks=False)
        voice_app = stage / 'usr/lib/oneos/bix/app.py'
        voice_app.parent.mkdir()
        shutil.copy2(root / voice_app.relative_to(stage), voice_app)
        (stage / 'etc/oneos-plasma-release').write_text(version + '\n')
        control = stage / 'DEBIAN'
        control.mkdir()
        (control / 'control').write_text(f'''Package: oneos-desktop-plasma
Version: {version}
Architecture: amd64
Section: kde
Priority: optional
Maintainer: One OS <joseteee05@users.noreply.github.com>
Depends: python3, plasma-workspace, pkexec
Replaces: oneos-bix (<= 1.1.0)
Recommends: brightnessctl, gamemode, mangohud, skanpage, plasma-systemmonitor, kdeconnect
Description: ONE OS Plasma desktop identity and maintenance
 Native desktop layout, artwork, sounds, recovery and signed update tools.
''')
        postinst = control / 'postinst'
        postinst.write_text('''#!/bin/sh
set -eu
if [ "$1" = configure ]; then
    /usr/bin/python3 -I /usr/lib/oneos/release_label.py
fi
''')
        postinst.chmod(0o755)
        (control / 'conffiles').write_text('/etc/sddm.conf.d/90-oneos-theme.conf\n')
        subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(stage), str(output)], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--version', default='12.0')
    args = parser.parse_args()
    if not re.fullmatch(r'12\.\d+(?:\.\d+)?', args.version):
        parser.error('expected a version in the ONE OS 12 series')
    build(args.root, args.output, args.version)

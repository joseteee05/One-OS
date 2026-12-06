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
    'etc/default/grub.d/60-oneos.cfg',
    'etc/oneos-plasma-release',
    'etc/sddm.conf.d/90-oneos-theme.conf',
    'usr/bin/oneos-settings',
    'usr/lib/oneos',
    'usr/share/applications/oneos-recovery.desktop',
    'usr/share/applications/oneos-settings.desktop',
    'usr/share/applications/oneos-trash.desktop',
    'usr/share/applications/oneos-updates.desktop',
    'usr/share/color-schemes/OneMidnight.colors',
    'usr/share/color-schemes/OneSilver.colors',
    'usr/share/icons/OneVivid',
    'usr/share/oneos',
    'usr/share/plasma/desktoptheme/one-frost',
    'usr/share/plasma/look-and-feel/org.oneos.desktop',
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
                shutil.copytree(source, target, symlinks=True, ignore=shutil.ignore_patterns('__pycache__'))
            else:
                shutil.copy2(source, target)
        (stage / 'etc/oneos-plasma-release').write_text(version + '\n')
        control = stage / 'DEBIAN'
        control.mkdir()
        (control / 'control').write_text(f'''Package: oneos-desktop-plasma
Version: {version}
Architecture: amd64
Section: kde
Priority: optional
Maintainer: One OS <joseteee05@users.noreply.github.com>
Depends: python3, plasma-workspace, pkexec, cosign
Description: ONE OS Plasma desktop identity and maintenance
 Native desktop layout, artwork, sounds, recovery and signed update tools.
''')
        (control / 'conffiles').write_text('/etc/default/grub.d/60-oneos.cfg\n/etc/sddm.conf.d/90-oneos-theme.conf\n')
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

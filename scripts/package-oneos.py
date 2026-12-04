#!/usr/bin/env python3
"""Build a native package from the release's deterministic desktop layer."""
import argparse
import os
from pathlib import Path
import subprocess

os.umask(0o022)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('stage', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--revision', type=int)
args = parser.parse_args()
release = dict(line.split('=', 1) for line in (args.stage / 'etc/oneos-release').read_text().splitlines())
revision = args.revision if args.revision is not None else int(release.get('ONEOS_PACKAGE_REVISION', '0'))
if revision < 0:
    parser.error('revision must be non-negative')
channel = release['ONEOS_CHANNEL']
if channel == 'beta':
    series = release.get('ONEOS_PACKAGE_SERIES', release['ONEOS_VERSION'])
    version = f"{series}~beta{release['ONEOS_BUILD']}.{revision}"
elif channel == 'stable' and revision == 0:
    version = release['ONEOS_VERSION']
else:
    parser.error('use the beta channel with a revision, or the stable channel without one')
control = args.stage / 'DEBIAN'
control.mkdir(exist_ok=True)
(control / 'control').write_text(f"""Package: oneos-desktop
Version: {version}
Architecture: all
Section: x11
Priority: optional
Maintainer: One OS <joseteee05@users.noreply.github.com>
Depends: python3, python3-pyqt6, python3-pyqt6.qtsvg, python3-xlib, python3-gi, gir1.2-glib-2.0, openbox, wmctrl, x11-utils, x11-xserver-utils, x11-xkb-utils, xdotool, xsecurelock, xss-lock, cosign, curl, pkexec, rsync, mpv
Description: One OS native desktop and session settings
 One Shell, One Files, One Settings, artwork and maintenance tools.
""")
configuration = (
    '/etc/apt/sources.list.d/oneos-backports.sources',
    '/etc/default/grub.d/60-oneos-splash.cfg',
    '/etc/sddm.conf.d/99-oneos-session.conf',
    '/etc/X11/xorg.conf.d/60-oneos-touchpad.conf',
)
(control / 'conffiles').write_text(''.join(f'{path}\n' for path in configuration if (args.stage / path.lstrip('/')).is_file()))
subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(args.stage), str(args.output)], check=True)

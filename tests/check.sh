#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for f in build.sh scripts/*.sh tests/*.sh; do bash -n "$f"; done
python3 - <<'PY'
import ast,pathlib,subprocess,tempfile,hashlib,xml.etree.ElementTree as ET
for p in pathlib.Path('scripts').glob('*.py'): ast.parse(p.read_text())
for p in pathlib.Path('branding').glob('*.py'): ast.parse(p.read_text())
ET.parse('branding/openbox.xml')
for p in pathlib.Path('branding').glob('*.svg'): ET.parse(p)
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td); root=p/'root'; (root/'usr/lib').mkdir(parents=True); (root/'usr/lib/os-release').write_text('NAME="Debian"\nID=debian\nVERSION_ID="13"\nPRETTY_NAME="Debian"\n')
 layout=root/'usr/share/plasma/shells/org.kde.plasma.desktop/contents/layout.js'; layout.parent.mkdir(parents=True); layout.write_text('// original')
 app=root/'usr/share/applications/org.kde.dolphin.desktop'; app.parent.mkdir(parents=True); app.write_text('[Desktop Entry]\nName=Dolphin\nName[es]=Dolphin\nExec=dolphin %U\n')
 grub=p/'grub.cfg'; grub.write_text('menuentry "Debian Live" {\n linux /live/vmlinuz boot=live\n}\n')
 subprocess.run(['python3','scripts/customize.py',str(root),'branding',str(grub)],check=True)
 assert 'ID=debian' in (root/'usr/lib/os-release').read_text()
 assert 'One OS 1.0' in (root/'usr/lib/os-release').read_text()
 assert 'Name=One Files' in (app.parent/'one-files.desktop').read_text()
 assert 'Exec=dolphin %U' in (app.parent/'one-files.desktop').read_text()
 assert layout.read_text()=='// original'
 assert not layout.with_suffix('.js.upstream').exists()
 assert (root/'usr/share/oneos/layout.js').is_file()
 for path in ('/usr/local/bin/silver_glass.py','/usr/share/oneos/silver-orbit.svg',
              '/usr/share/oneos/silver-folder.svg','/usr/share/themes/SilverGlass/openbox-3/themerc',
              '/usr/share/applications/one-ui-welcome.desktop'):
  assert (root/path.lstrip('/')).is_file(), path
 assert not (root/'etc/xdg/kwinrc').exists()
 assert (root/'usr/local/bin/oneos-session-check').is_file()
 assert 'menuentry "One OS"' in grub.read_text() and '/live/vmlinuz boot=live' in grub.read_text()
 squash=p/'filesystem.squashfs'; squash.write_bytes(b'fixture')
 manifest=p/'md5sum.txt'; manifest.write_text('0'*32+'  ./live/filesystem.squashfs\n'+'1'*32+'  ./unchanged\n')
 subprocess.run(['python3','scripts/manifest.py',str(manifest),str(squash),str(grub)],check=True)
 assert hashlib.md5(b'fixture').hexdigest() in manifest.read_text()
 assert '1'*32+'  ./unchanged' in manifest.read_text()
 assert hashlib.md5(grub.read_bytes()).hexdigest() in manifest.read_text()
print('PASS: shell syntax, Python syntax, SVG XML, branding/manifest fixture checks.')
PY
if command -v node >/dev/null; then node --check branding/layout.js; fi

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for f in build.sh branding/oneos-release scripts/*.sh tests/*.sh; do bash -n "$f"; done
python3 - <<'PY'
import ast,pathlib,runpy,subprocess,tempfile,hashlib,xml.etree.ElementTree as ET
for p in pathlib.Path('scripts').glob('*.py'): ast.parse(p.read_text())
for p in pathlib.Path('branding').glob('*.py'): ast.parse(p.read_text())
openbox=ET.parse('branding/openbox.xml')
assert openbox.find('.//{*}titleLayout').text.endswith('IMC')
for p in pathlib.Path('branding').glob('*.svg'): ET.parse(p)
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td); root=p/'root'; (root/'usr/lib').mkdir(parents=True); (root/'usr/lib/os-release').write_text('NAME="Debian"\nID=debian\nVERSION_ID="13"\nPRETTY_NAME="Debian"\n')
 layout=root/'usr/share/plasma/shells/org.kde.plasma.desktop/contents/layout.js'; layout.parent.mkdir(parents=True); layout.write_text('// original')
 app=root/'usr/share/applications/org.kde.dolphin.desktop'; app.parent.mkdir(parents=True); app.write_text('[Desktop Entry]\nName=Dolphin\nName[es]=Dolphin\nExec=dolphin %U\n')
 installer=root/'etc/calamares/branding/debian/branding.desc'; installer.parent.mkdir(parents=True)
 installer.write_text('windowSize: 800px,580px\nwelcomeStyleCalamares: true\nimages:\n  productLogo: debian.svg\n  productIcon: debian.svg\nstyle:\n  SidebarBackground: "#000000"\n')
 installer_entry=app.parent/'calamares-install-debian.desktop'
 installer_entry.write_text('[Desktop Entry]\nName=Install Debian\nExec=calamares-install-debian\n')
 dm=root/'etc/calamares/modules/displaymanager.conf'; dm.parent.mkdir(); dm.write_text('displaymanagers: [sddm]\n')
 bootloader = dm.with_name('bootloader.conf')
 bootloader.write_text('grubInstall: "grub-install"\n# efiBootloaderId: "dirname"\ninstallEFIFallback: true\n')
 grub=p/'grub.cfg'; grub.write_text('menuentry "Debian Live" {\n linux /live/vmlinuz boot=live\n}\n')
 subprocess.run(['python3','scripts/customize.py',str(root),'branding',str(grub)],check=True)
 assert 'ID="oneos"' in (root/'usr/lib/os-release').read_text()
 assert 'ID_LIKE="debian"' in (root/'usr/lib/os-release').read_text()
 assert 'One OS 2.1 Beta 8' in (root/'usr/lib/os-release').read_text()
 assert 'One OS 2.1' in (root/'usr/share/sddm/themes/oneos-silver-glass/Main.qml').read_text()
 assert (root/'etc/oneos-release').read_text() == (pathlib.Path('branding/oneos-release').read_text() + 'ONEOS_BASE=debian-13\n')
 settings = (app.parent/'one-ui-settings.desktop').read_text()
 assert 'Name[es]=Ajustes\n' in settings and 'Exec=/usr/bin/one-ui settings\n' in settings
 assert 'Keywords=Settings;Preferences;Configuration;Ajustes;Configuración;\n' in settings
 assert 'Categories=Settings;System;\n' in settings
 assert (root/'usr/share/icons/hicolor/scalable/apps/one-settings.svg').is_file()
 assert (root/'usr/share/icons/hicolor/scalable/apps/oneos-settings.svg').is_file()
 assert 'Icon=oneos-settings\n' in settings
 assert (root/'usr/share/sddm/themes/oneos-silver-glass/orbit.svg').is_file()
 assert 'Name=One Files' in (app.parent/'one-files.desktop').read_text()
 assert 'Exec=dolphin %U' in (app.parent/'one-files.desktop').read_text()
 assert layout.read_text()=='// original'
 assert not layout.with_suffix('.js.upstream').exists()
 assert (root/'usr/share/oneos/layout.js').is_file()
 assert 'productLogo: "oneos-icon.svg"' in installer.read_text()
 assert installer.with_name('oneos-icon.svg').is_file()
 assert 'welcomeStyleCalamares: false' in installer.read_text()
 assert installer.with_name('oneos-welcome.png').is_file()
 assert (root/'usr/share/oneos/lock.png').is_file()
 assert (root/'usr/bin/one-lock').stat().st_mode & 0o111
 assert 'Theme=oneos' in (root/'etc/plymouth/plymouthd.conf').read_text()
 assert (root/'usr/share/plymouth/themes/oneos/oneos.script').is_file()
 assert installer.with_name('stylesheet.qss').is_file()
 assert 'Name[es]=Instalar One OS\nExec=calamares-install-debian\n' in installer_entry.read_text()
 assert 'desktopFile: "oneos"' in dm.read_text()
 assert 'grubInstall: "/usr/sbin/oneos-grub-install"' in bootloader.read_text()
 assert 'efiBootloaderId: "OneOS"' in bootloader.read_text()
 assert 'installEFIFallback: false' in bootloader.read_text()
 assert (root/'usr/sbin/oneos-grub-install').stat().st_mode & 0o111
 fallback = runpy.run_path('scripts/oneos-grub-install.py')['install_fallback']
 esp = p/'esp'
 vendor = esp/'EFI/OneOS'
 vendor.mkdir(parents=True)
 (vendor/'grubx64.efi').write_bytes(b'grub')
 (vendor/'shimx64.efi').write_bytes(b'shim')
 (vendor/'mmx64.efi').write_bytes(b'mok')
 (vendor/'grub.cfg').write_text('configfile /boot/grub/grub.cfg')
 boot = esp/'EFI/BOOT/BOOTX64.EFI'
 boot.parent.mkdir()
 boot.write_bytes(b'other operating system')
 assert not fallback(esp, 'x86_64-efi') and boot.read_bytes() == b'other operating system'
 boot.unlink()
 assert fallback(esp, 'x86_64-efi') and boot.read_bytes() == b'shim'
 assert all((boot.parent/file).read_bytes() == (vendor/file).read_bytes()
            for file in ('grubx64.efi', 'mmx64.efi', 'grub.cfg'))
 assert (root/'usr/share/sddm/themes/oneos-silver-glass/Main.qml').is_file()
 assert 'Current=oneos-silver-glass' in (root/'etc/sddm.conf.d/99-oneos-session.conf').read_text()
 for path in ('/usr/lib/oneos/silver_glass.py','/usr/lib/oneos/one_display.py','/usr/lib/oneos/one_file_ops.py','/usr/share/oneos/silver-orbit.svg',
              '/usr/share/oneos/silver-folder.svg','/usr/share/themes/SilverGlass/openbox-3/themerc',
              '/usr/share/applications/one-ui-welcome.desktop', '/usr/lib/oneos/one_network.py',
              '/usr/lib/oneos/one_system.py', '/usr/share/oneos/picom.conf'):
  assert (root/path.lstrip('/')).is_file(), path
 assert not (root/'etc/xdg/kwinrc').exists()
 assert (root/'usr/bin/oneos-session-check').is_file()
 assert 'menuentry "One OS"' in grub.read_text() and '/live/vmlinuz boot=live quiet splash' in grub.read_text()
 squash=p/'filesystem.squashfs'; squash.write_bytes(b'fixture')
 manifest=p/'md5sum.txt'; manifest.write_text('0'*32+'  ./live/filesystem.squashfs\n'+'1'*32+'  ./unchanged\n')
 initrd=p/'initrd.img'; initrd.write_bytes(b'boot fixture')
 subprocess.run(['python3','scripts/manifest.py',str(manifest),str(squash),str(grub),'/live/initrd.img',str(initrd)],check=True)
 assert hashlib.md5(b'boot fixture').hexdigest()+'  ./live/initrd.img' in manifest.read_text()
 assert hashlib.md5(b'fixture').hexdigest() in manifest.read_text()
 assert '1'*32+'  ./unchanged' in manifest.read_text()
 assert hashlib.md5(grub.read_bytes()).hexdigest() in manifest.read_text()
 stage = p/'stable-package'
 (stage/'etc').mkdir(parents=True)
 (stage/'etc/oneos-release').write_text('ONEOS_VERSION=1.0\nONEOS_CHANNEL=stable\nONEOS_BUILD=8\n')
 for config in ('etc/default/grub.d/60-oneos-splash.cfg','etc/sddm.conf.d/99-oneos-session.conf'):
  file = stage/config
  file.parent.mkdir(parents=True, exist_ok=True)
  file.touch()
 package = p/'oneos-desktop_1.0_all.deb'
 subprocess.run(['python3','scripts/package-oneos.py',str(stage),str(package)],check=True,stdout=subprocess.DEVNULL)
 assert subprocess.check_output(['dpkg-deb','-f',str(package),'Version'],text=True).strip() == '1.0'
print('PASS: shell syntax, Python syntax, SVG XML, branding/manifest fixture checks.')
PY
if command -v node >/dev/null; then node --check branding/layout.js; fi

#!/usr/bin/env python3
"""Apply narrowly scoped branding to an extracted official KDE live root."""
from pathlib import Path
import sys,shutil,re,json,os
from one_icons import install_themes
os.umask(0o022)
root,brand,grub=map(Path,sys.argv[1:4])
native_root=Path(sys.argv[4]) if len(sys.argv) > 4 else root
release_source = brand / 'oneos-release'
build = dict(line.split('=', 1) for line in release_source.read_text().splitlines() if line)
version_label = f"One OS {build['ONEOS_VERSION']}"
if build['ONEOS_CHANNEL'] == 'beta':
 version_label += f" Beta {build['ONEOS_BUILD']}"
def p(name): return root/name.lstrip('/')
def put(name,text):
 target=p(name); target.parent.mkdir(parents=True,exist_ok=True); target.write_text(text); return target
def copy(src,name):
 target=p(name); target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,target)
# Present the product name and retain its base in ID_LIKE for package detection.
release=p('/usr/lib/os-release')
if not release.is_file(): raise SystemExit('No os-release found')
text=release.read_text()
for key,value in {'PRETTY_NAME':version_label, 'NAME':'One OS', 'LOGO':'oneos', 'ID':'oneos', 'ID_LIKE':'debian',
                  'VERSION_ID':build['ONEOS_VERSION'], 'VERSION':version_label.removeprefix('One OS '),
                  'HOME_URL':'https://github.com/joseteee05/One-OS', 'SUPPORT_URL':'https://github.com/joseteee05/One-OS/issues',
                  'BUG_REPORT_URL':'https://github.com/joseteee05/One-OS/issues'}.items():
 line=f'{key}="{value}"'
 if re.search(rf'^{key}=.*$',text,re.M): text=re.sub(rf'^{key}=.*$',line,text,flags=re.M)
 else: text+='\n'+line+'\n'
release.write_text(text)
if not p('/etc/os-release').is_symlink(): put('/etc/os-release',text)
# Preserve actual upstream app implementations, making independent branded launchers.
apps=p('/usr/share/applications')
src=apps/'org.kde.dolphin.desktop'
if src.is_file():
 # Remove localized Name overrides and replace primary Name, leave Exec and MIME untouched.
 raw=src.read_text(); head,sep,tail=raw.partition('\n[Desktop Action ')
 head=re.sub(r'^Name\[[^\]]+\]=.*\n','',head,flags=re.M)
 head=re.sub(r'^Name=.*$','Name=One Files',head,count=1,flags=re.M)
 (apps/'one-files.desktop').write_text(head+(sep+tail if sep else ''))
# Change display strings only, preserving Calamares module behavior and Debian package attribution.
for b in list(p('/etc/calamares/branding').glob('*/branding.desc'))+list(p('/usr/share/calamares/branding').glob('*/branding.desc')):
 raw=b.read_text(); raw=re.sub(r'^(\s*)(productName|shortProductName|versionedName|shortVersionedName):.*$',lambda m:m[1]+m[2]+': "'+(version_label if 'ersioned' in m[2] else 'One OS')+'"',raw,flags=re.M); b.write_text(raw)
# Style the existing Calamares wizard while preserving its module sequence and storage logic.
installer = p('/etc/calamares/branding/debian/branding.desc')
if installer.is_file():
 raw=installer.read_text()
 overrides={'windowSize':'970px,620px','productLogo':'"oneos-icon.svg"','productIcon':'"oneos-icon.svg"',
            'productWelcome':'"oneos-welcome.png"', 'welcomeStyleCalamares':'false',
            'bootloaderEntryName':'"One OS"', 'productUrl':'https://github.com/joseteee05/One-OS',
            'supportUrl':'https://github.com/joseteee05/One-OS/issues',
            'knownIssuesUrl':'https://github.com/joseteee05/One-OS/issues',
            'releaseNotesUrl':'https://github.com/joseteee05/One-OS/releases',
            'donateUrl':'""', 'SidebarBackground':'"#ede8f8"','SidebarText':'"#302745"',
            'SidebarTextCurrent':'"#251640"','SidebarBackgroundCurrent':'"#dbcef4"'}
 for key,value in overrides.items():
  raw=re.sub(rf'(?m)^([ \t]*{key}:)[^\n]*$',lambda m:f'{m[1]} {value}',raw)
 installer.write_text(raw)
 shutil.copyfile(brand/'oneos-icon.svg', installer.with_name('oneos-icon.svg'))
 for name in ('show.qml', 'oneos-welcome.png'):
  shutil.copyfile(brand/'installer'/name, installer.with_name(name))
 stylesheet=installer.with_name('stylesheet.qss')
 previous=stylesheet.read_text() if stylesheet.is_file() else ''
 silver=(brand/'calamares-silver.qss').read_text()
 if silver not in previous:
  stylesheet.write_text((previous.rstrip()+'\n' if previous else '')+silver)
for f in apps.glob('*debian*.desktop'):
 raw=f.read_text()
 if 'calamares' in raw.lower() or 'install-debian' in raw:
  raw=re.sub(r'^Name\[[^\]]+\]=.*\n','',raw,flags=re.M)
  raw=re.sub(r'^Name=.*$', 'Name=Install One OS\nName[es]=Instalar One OS', raw, count=1, flags=re.M)
  f.write_text(raw)
desktop_installer = p('/usr/bin/add-calamares-desktop-icon')
if desktop_installer.is_file():
 desktop_installer.write_text(desktop_installer.read_text().replace('Name=Install Debian', 'Name=Install One OS'))
bootloader = p('/etc/calamares/modules/bootloader.conf')
if bootloader.is_file():
 raw = bootloader.read_text()
 for key, value in {'grubInstall': '"/usr/sbin/oneos-grub-install"',
                    'installEFIFallback': 'false', 'efiBootloaderId': '"OneOS"'}.items():
  raw = re.sub(rf'(?m)^[ \t]*#?[ \t]*{key}:[^\n]*\n?', '', raw)
  raw = raw.rstrip() + f'\n{key}: {value}\n'
 bootloader.write_text(raw)
 copy(Path(__file__).with_name('oneos-grub-install.py'), '/usr/sbin/oneos-grub-install')
 p('/usr/sbin/oneos-grub-install').chmod(0o755)
display_manager = p('/etc/calamares/modules/displaymanager.conf')
if display_manager.is_file() and not re.search(r'^defaultDesktopEnvironment:', display_manager.read_text(), re.M):
 with display_manager.open('a') as config:
  config.write('\ndefaultDesktopEnvironment:\n  executable: "/usr/bin/one-session"\n  desktopFile: "oneos"\n')
# Keep GRUB paths, recovery flags and signed boot binaries from the upstream image.
raw=grub.read_text()
raw=re.sub(r'(?m)^(\s*menuentry\s+[\'\"])([^\'\"\n]*)([\'\"])',lambda m:m[1]+m[2].replace('Debian GNU/Linux','One OS').replace('Debian Live','One OS').replace('Debian','One OS')+m[3],raw)
def live_splash(match):
 line=match[0]
 if 'boot=live' not in line or {'nosplash', 'verify-checksums'}.intersection(line.split()):
  return line
 flags=' '.join(flag for flag in ('quiet','splash') if flag not in line.split())
 if not flags:
  return line
 # GRUB's trailing separator belongs after kernel arguments.
 before, separator, after=line.partition(' ---')
 return before+' '+flags+separator+after
raw=re.sub(r'(?m)^[ \t]*linux(?:efi)?[ \t]+/live/[^\n]*',live_splash,raw)
grub.write_text(raw)
put('/etc/plymouth/plymouthd.conf','[Daemon]\nTheme=oneos\nShowDelay=0\n')
# Package this deterministic layer separately from the Live media and upstream files.
root=native_root
put('/etc/oneos-release', release_source.read_text() + 'ONEOS_BASE=debian-13\n')
# Keep old MIME associations functional without presenting the fallback as One Browser.
put('/usr/share/applications/one-browser.desktop',
    '[Desktop Entry]\nType=Application\nName=Web Browser\nName[es]=Navegador web\n'
    'NoDisplay=true\nExec=x-www-browser %u\n'
    'MimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;\n')
copy(brand/'oneos.svg','/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg')
put('/usr/share/wallpapers/OneOS/metadata.json',json.dumps({'KPlugin':{'Id':'OneOS','Name':'One OS | Silver Flow','Authors':[{'Name':'iOne'}],'License':'MIT'}},indent=2))
copy(brand/'oneos-icon.svg','/usr/share/icons/hicolor/scalable/apps/oneos.svg')
copy(brand/'oneos-icon.svg','/usr/share/oneos/oneos-icon.svg')
for asset in ('silver-orbit.svg','silver-folder.svg','oneos-dark.svg','silver-light.jpg','silver-dark.jpg'):
 copy(brand/asset,'/usr/share/oneos/'+asset)
install_themes(p('/usr/share/icons'))
for icon in sorted(p('/usr/share/icons/OneIconsStandard/scalable/apps').glob('*.svg')):
 link = p('/usr/share/icons/hicolor/scalable/apps') / icon.name
 if not link.is_symlink():
  link.symlink_to('../../../OneIconsStandard/scalable/apps/' + icon.name)
# Keep existing session launchers working while pointing them to the native apps.
for mode in ('store', 'notes', 'calendar'):
 put(f'/usr/share/applications/one-{mode}.desktop',
     f'[Desktop Entry]\nType=Application\nName=One {mode.title()}\nExec=/usr/bin/one-ui {mode}\nNoDisplay=true\n')
# Preserve Debian's original shell, global themes, KWin and session settings.
# The optional One UI layout is installed separately, never executed during first login.
copy(brand/'layout.js','/usr/share/oneos/layout.js')
copy(brand/'OneSilver.colors','/usr/share/color-schemes/OneSilver.colors')
# A ready marker is only written in the Live session after Plasma responds over D-Bus.
copy(brand/'session-check.sh','/usr/bin/oneos-session-check')
p('/usr/bin/oneos-session-check').chmod(0o755)
put('/etc/xdg/autostart/oneos-session-check.desktop','[Desktop Entry]\nType=Application\nName=One OS session check\nExec=/usr/bin/oneos-session-check\nOnlyShowIn=KDE;\nNoDisplay=true\n')
# Default configuration; avoid hard disabling users' chosen themes or capabilities.
put('/etc/xdg/oneosrc', f"[General]\nVersion={build['ONEOS_VERSION']}\n"
    f"Channel={build['ONEOS_CHANNEL'].title()}\nBuild={build['ONEOS_BUILD']}\n")
# Add a native About application with live OS/kernel data. No external service.
about = put('/usr/bin/oneos-about', '#!/bin/sh\nexec /usr/bin/one-ui about\n')
about.chmod(0o755)
# Install the native Qt suite only when the image contains its required runtime.
copy(brand/'one-ui.py','/usr/lib/oneos/one-ui')
p('/usr/lib/oneos/one-ui').chmod(0o755)
p('/usr/bin').mkdir(parents=True, exist_ok=True)
if not p('/usr/bin/one-ui').is_symlink(): p('/usr/bin/one-ui').symlink_to('../lib/oneos/one-ui')
for module in ('silver_glass.py','one_locale.py','one_notifications.py','one_display.py','one_file_ops.py','one_network.py','one_radios.py','one_system.py','one_settings_pages.py','one_productivity.py','one_recovery.py','one_maintenance_ui.py','one_file_ui.py','one_daily_ui.py','one_windows.py','one_store.py','one_clipboard.py','one_text.py','one_touchpad.py','one_alarms.py','one_sounds.py','one_link.py','one_print.py'):
 copy(brand/module,'/usr/lib/oneos/'+module)
copy(brand/'service-packages.sh','/usr/lib/oneos/service-packages.sh')
copy(brand/'setup-services.sh','/usr/lib/oneos/setup-services')
p('/usr/lib/oneos/setup-services').chmod(0o755)
copy(brand/'pipewire-airplay.conf','/usr/share/oneos/pipewire-airplay.conf')
copy(brand/'oneos-backports.sources','/etc/apt/sources.list.d/oneos-backports.sources')
for sound in sorted((brand/'sounds').glob('*.wav')):
 copy(sound, '/usr/share/oneos/sounds/'+sound.name)
put('/etc/X11/xorg.conf.d/60-oneos-touchpad.conf', '''Section "InputClass"
    Identifier "One OS touchpad defaults"
    MatchIsTouchpad "on"
    MatchDriver "libinput"
    Option "Tapping" "on"
    Option "TappingButtonMap" "lrm"
EndSection
''')
put('/usr/share/applications/one-ui-text.desktop',
    '[Desktop Entry]\nType=Application\nName=One Text\nGenericName=Text Editor\nGenericName[es]=Editor de texto\n'
    'Exec=/usr/bin/one-ui text %f\nIcon=oneos-text\nCategories=Utility;TextEditor;\n'
    'MimeType=text/plain;text/markdown;application/json;\nTerminal=false\n')
for mode,label,icon in [('welcome','Welcome to One OS','oneos'),('launcher','One Launcher','view-grid'),('files','One Files','system-file-manager'),('search','One Search','system-search'),('controls','One Control Center','preferences-system'),('settings','One Settings','one-settings'),('about','About One OS','oneos'),('dashboard','One Dashboard','oneos'),('store','One Store','system-software-install'),('notes','One Notes','accessories-text-editor'),('calculator','One Calculator','accessories-calculator'),('monitor','One Monitor','utilities-system-monitor'),('calendar','One Calendar','office-calendar'),('tasks','One Tasks','view-task'),('clock','One Clock','clock'),('help','One Help','help-contents')]:
 metadata = {
  'settings': 'Name[es]=Ajustes\nGenericName=System Settings\nGenericName[es]=Configuración del sistema\nKeywords=Settings;Preferences;Configuration;Ajustes;Configuración;\n',
  'about': 'Name[es]=Acerca de One OS\n',
  'controls': 'Name[es]=Centro de control\n',
  'welcome': 'Name[es]=Bienvenida a One OS\n',
  'store': 'GenericName=Software Center\nGenericName[es]=Centro de software\n',
  'clock': 'Name[es]=Reloj\nKeywords=Clock;Alarm;Timer;Reloj;Despertador;Alarma;Temporizador;\n',
 }.get(mode, '')
 categories = {'settings': 'Settings;System;', 'store': 'System;PackageManager;', 'monitor': 'System;Monitor;', 'calendar': 'Office;Calendar;'}.get(mode, 'Utility;')
 put(f'/usr/share/applications/one-ui-{mode}.desktop',
     f'[Desktop Entry]\nType=Application\nName={label}\n{metadata}'
     f'Exec=/usr/bin/one-ui {mode}\nIcon=oneos-{mode if mode != "dashboard" else "welcome"}\nCategories={categories}\nTerminal=false\n')
for name in ('INSTALL.md', 'CHANGELOG.md', 'RECOVERY.md', 'docs/BUILD-07.md', 'docs/GETTING-STARTED.md'):
 document = brand.parent / name
 copy(document, '/usr/share/doc/oneos-native/' + document.name)
copy(brand/'one-settings.svg','/usr/share/icons/hicolor/scalable/apps/one-settings.svg')
copy(brand/'one-settings.svg','/usr/share/oneos/one-settings.svg')
for theme in ('SilverGlass', 'SilverGlassDark'):
 copy(brand/theme/'openbox-3/themerc', f'/usr/share/themes/{theme}/openbox-3/themerc')
copy(brand/'picom.conf','/usr/share/oneos/picom.conf')
for source, target in (
 ('one_updates.py', '/usr/lib/oneos/one_updates.py'),
 ('oneos-maintain.sh', '/usr/lib/oneos/maintain'),
 ('org.oneos.maintain.policy', '/usr/share/polkit-1/actions/org.oneos.maintain.policy'),
 ('one_boot.py', '/usr/lib/oneos/one_boot.py'),
 ('41_oneos_menu', '/etc/grub.d/41_oneos_menu'),
):
 copy(brand/source, target)
 if source in ('oneos-maintain.sh', '41_oneos_menu'): p(target).chmod(0o755)

# Independent One Shell X11 session, selected by default in SDDM.
for filename,target in [('one-shell.py','/usr/lib/oneos/one-shell'),('one-session.sh','/usr/bin/one-session'),('openbox.xml','/usr/share/oneos/openbox.xml')]:
 copy(brand/filename,target)
 if filename.endswith(('.py', '.sh')):p(target).chmod(0o755)
put('/usr/share/xsessions/oneos.desktop','[Desktop Entry]\nName=One OS (Silver Glass)\nComment=One Shell native desktop\nExec=/usr/bin/one-session\nTryExec=/usr/bin/one-session\nType=Application\nDesktopNames=OneOS\n')
put('/usr/share/xsessions/oneos-diagnostic.desktop',
    '[Desktop Entry]\nName=One OS (Graphics recovery)\nName[es]=One OS (Recuperación gráfica)\n'
    'Exec=/usr/bin/env ONEOS_SAFE_GRAPHICS=1 /usr/bin/one-session\nTryExec=/usr/bin/one-session\nType=Application\nDesktopNames=OneOS\n')
copy(brand/'one-lock.sh','/usr/bin/one-lock')
p('/usr/bin/one-lock').chmod(0o755)
for name in ('lock.png', 'lock-es.png', 'lock-ca.png'):
 copy(brand/name, '/usr/share/oneos/' + name)
for path in sorted((brand/'plymouth').iterdir()):
 if path.is_file():
  copy(path, '/usr/share/plymouth/themes/oneos/' + path.name)
put('/etc/default/grub.d/60-oneos-splash.cfg',
    'case " $GRUB_CMDLINE_LINUX_DEFAULT " in\n  *" splash "*) ;;\n  *) GRUB_CMDLINE_LINUX_DEFAULT="$GRUB_CMDLINE_LINUX_DEFAULT splash" ;;\nesac\n')
# Do not auto-login installed systems. Override only the default session selection.
put('/usr/share/sddm/themes/oneos-silver-glass/Main.qml',
    (brand/'sddm'/'Main.qml').read_text().replace('@ONEOS_VERSION@', build['ONEOS_VERSION']))
copy(brand/'sddm'/'metadata.desktop','/usr/share/sddm/themes/oneos-silver-glass/metadata.desktop')
copy(brand/'silver-dark.jpg','/usr/share/sddm/themes/oneos-silver-glass/wallpaper.jpg')
copy(brand/'oneos-icon.svg','/usr/share/sddm/themes/oneos-silver-glass/orbit.svg')
put('/etc/sddm.conf.d/99-oneos-session.conf','[General]\nInputMethod=\n\n[Autologin]\nSession=oneos.desktop\n[Users]\nRememberLastSession=true\n[Theme]\nCurrent=oneos-silver-glass\n')
# Force the One OS session only after Live configuration has generated its login.
# Installed systems keep normal password authentication and the KDE recovery choice.
copy(brand/'live-session.py','/usr/lib/oneos/oneos-live-session')
p('/usr/lib/oneos/oneos-live-session').chmod(0o755)
put('/etc/systemd/system/oneos-live-session.service','[Unit]\nDescription=Select One OS desktop in Live mode\nConditionKernelCommandLine=boot=live\nAfter=live-config.service\nBefore=sddm.service display-manager.service\n[Service]\nType=oneshot\nExecStart=/usr/lib/oneos/oneos-live-session\nRemainAfterExit=yes\n[Install]\nWantedBy=graphical.target\n')
# Explicit dependency prevents SDDM racing the Live session configuration.
put('/etc/systemd/system/sddm.service.d/oneos-live.conf','[Unit]\nWants=oneos-live-session.service\nAfter=oneos-live-session.service\n')
wants=p('/etc/systemd/system/graphical.target.wants/oneos-live-session.service')
wants.parent.mkdir(parents=True,exist_ok=True)
if not wants.is_symlink(): wants.symlink_to('../oneos-live-session.service')
print('One OS overlay applied.')

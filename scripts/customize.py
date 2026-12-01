#!/usr/bin/env python3
"""Apply narrowly scoped branding to an extracted official KDE live root."""
from pathlib import Path
import sys,shutil,re,json
root,brand,grub=map(Path,sys.argv[1:])
def p(name): return root/name.lstrip('/')
def put(name,text):
 target=p(name); target.parent.mkdir(parents=True,exist_ok=True); target.write_text(text); return target
def copy(src,name):
 target=p(name); target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,target)
# Keep ID=debian and the upstream distribution version for apt, installer and compatibility.
release=p('/usr/lib/os-release')
if not release.is_file(): raise SystemExit('No os-release found')
text=release.read_text()
for key,value in {'PRETTY_NAME':'One OS 1.0 Developer Preview (Debian 13)', 'NAME':'One OS', 'LOGO':'oneos'}.items():
 line=f'{key}="{value}"'
 if re.search(rf'^{key}=.*$',text,re.M): text=re.sub(rf'^{key}=.*$',line,text,flags=re.M)
 else: text+='\n'+line+'\n'
release.write_text(text)
if not p('/etc/os-release').is_symlink(): put('/etc/os-release',text)
put('/etc/oneos-release','ONEOS_VERSION=1.0\nONEOS_CHANNEL=developer-preview\nONEOS_BASE=debian-13\n')
copy(brand/'oneos.svg','/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg')
put('/usr/share/wallpapers/OneOS/metadata.json',json.dumps({'KPlugin':{'Id':'OneOS','Name':'One OS | Silver Flow','Authors':[{'Name':'iOne'}],'License':'MIT'}},indent=2))
copy(brand/'oneos-icon.svg','/usr/share/icons/hicolor/scalable/apps/oneos.svg')
# Preserve actual upstream app implementations, making independent branded launchers.
apps=p('/usr/share/applications')
for alias,name,candidates in [
 ('one-files','One Files',['org.kde.dolphin.desktop']),
 ('one-browser','One Browser',['firefox-esr.desktop','firefox.desktop','chromium.desktop']),
 ('one-settings','One Settings',['systemsettings.desktop','org.kde.systemsettings.desktop']),
 ('one-store','One Store',['org.kde.discover.desktop']),
 ('one-notes','One Notes',['org.kde.kate.desktop','org.kde.kwrite.desktop']),
 ('one-calendar','One Calendar',['org.kde.korganizer.desktop','org.kde.merkuro.calendar.desktop'])]:
 src=next((apps/x for x in candidates if (apps/x).is_file()),None)
 if src is None:
  print('WARNING: launcher not found:',alias); continue
 # Remove localized Name overrides and replace primary Name, leave Exec and MIME untouched.
 raw=src.read_text(); head,sep,tail=raw.partition('\n[Desktop Action ')
 head=re.sub(r'^Name\[[^\]]+\]=.*\n','',head,flags=re.M)
 head=re.sub(r'^Name=.*$',f'Name={name}',head,count=1,flags=re.M)
 (apps/(alias+'.desktop')).write_text(head+(sep+tail if sep else ''))
# KDE Plasma 5/6: find existing shell and global-theme layouts.
layouts = [p('/usr/share/plasma/shells/org.kde.plasma.desktop/contents/layout.js')]
layouts += [p('/usr/share/plasma/look-and-feel') / theme / 'contents/layouts/org.kde.plasma.desktop-layout.js' for theme in ('org.debian.desktop', 'org.kde.breeze.desktop', 'org.kde.breezedark.desktop', 'org.kde.breezetwilight.desktop')]
layouts += sorted(p('/usr/share/plasma/look-and-feel').glob('*/contents/layouts/org.kde.plasma.desktop-layout.js'))
layouts = list(dict.fromkeys(layouts))
updated = 0
for layout in layouts:
 if not layout.is_file() or layout.is_symlink():
  continue
 backup = layout.with_suffix('.js.upstream')
 if not backup.exists(): shutil.copyfile(layout, backup)
 shutil.copyfile(brand/'layout.js', layout)
 print('One UI layout updated:', layout.relative_to(root))
 updated += 1
if not updated:
 print('WARNING: No supported Plasma layout found; retaining upstream desktop.')
# Ship a KDE color scheme and session defaults without replacing the compositor.
copy(brand/'OneSilver.colors','/usr/share/color-schemes/OneSilver.colors')
put('/etc/xdg/kdeglobals.d/60-oneos.conf','[General]\nColorScheme=OneSilver\n[Icons]\nTheme=breeze\n')
# KConfig reads system defaults from /etc/xdg; preserve existing unrelated keys.
def merge_defaults(name,groups):
 import configparser
 target=p(name)
 if target.is_symlink(): return
 c=configparser.ConfigParser(interpolation=None,strict=False)
 c.optionxform=str
 if target.is_file():
  try: c.read(target)
  except configparser.Error:
   print('WARNING: cannot merge',name); return
 for section,values in groups.items():
  if not c.has_section(section): c.add_section(section)
  for key,val in values.items(): c.set(section,key,val)
 target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('w') as stream: c.write(stream,space_around_delimiters=False)
merge_defaults('/etc/xdg/kdeglobals',{'General':{'ColorScheme':'OneSilver'},'Icons':{'Theme':'breeze'}})
merge_defaults('/etc/xdg/kwinrc',{'Plugins':{'blurEnabled':'true','contrastEnabled':'true'},'org.kde.kdecoration2':{'ButtonsOnLeft':'XIA','ButtonsOnRight':'','BorderSize':'None'}})
# Default configuration; avoid hard disabling users' chosen themes or capabilities.
put('/etc/xdg/oneosrc','[General]\nVersion=1.0\nChannel=Developer Preview\n')
# Add a native About application with live OS/kernel data. No external service.
about=put('/usr/local/bin/oneos-about','''#!/bin/sh
msg="One OS 1.0 Developer Preview\nDesarrollado para iOne\nBase: Debian GNU/Linux 13\nKernel: $(uname -r)\nArquitectura: $(uname -m)"
if command -v kdialog >/dev/null; then kdialog --title 'Acerca de One OS' --msgbox "$msg"; else printf '%s\\n' "$msg"; fi
'''); about.chmod(0o755)
put('/usr/share/applications/one-about.desktop','[Desktop Entry]\nType=Application\nName=Acerca de One OS\nName[en]=About One OS\nExec=/usr/local/bin/oneos-about\nIcon=oneos\nCategories=System;\n')
# Change display strings only, preserving Calamares module behavior and Debian package attribution.
for b in list(p('/etc/calamares/branding').glob('*/branding.desc'))+list(p('/usr/share/calamares/branding').glob('*/branding.desc')):
 raw=b.read_text(); raw=re.sub(r'^(\s*)(productName|shortProductName|versionedName|shortVersionedName):.*$',lambda m:m[1]+m[2]+': "'+('One OS 1.0' if 'ersioned' in m[2] else 'One OS')+'"',raw,flags=re.M); b.write_text(raw)
for f in apps.glob('*debian*.desktop'):
 raw=f.read_text()
 if 'calamares' in raw.lower() or 'install-debian' in raw:
  raw=re.sub(r'^Name(?:\[[^\]]+\])?=.*$', 'Name=Install One OS',raw, count=1,flags=re.M); raw=re.sub(r'^Name\[[^\]]+\]=.*\n','',raw,flags=re.M); f.write_text(raw)
# Do not change GRUB paths, live label, kernel options or any signed boot binaries.
raw=grub.read_text()
raw=re.sub(r'(?m)^(\s*menuentry\s+[\'\"])([^\'\"\n]*)([\'\"])',lambda m:m[1]+m[2].replace('Debian GNU/Linux','One OS').replace('Debian Live','One OS').replace('Debian','One OS')+m[3],raw)
grub.write_text(raw)
# Install the native Qt suite only when the image contains its required runtime.
copy(brand/'one-ui.py','/usr/local/bin/one-ui')
p('/usr/local/bin/one-ui').chmod(0o755)
for mode,label,icon in [('files','One Files','system-file-manager'),('search','One Search','system-search'),('controls','One Control Center','preferences-system'),('settings','One Settings','preferences-system'),('about','Acerca de One OS','oneos'),('dashboard','One Dashboard','oneos')]:
 put('/usr/share/applications/one-ui-'+mode+'.desktop','[Desktop Entry]\nType=Application\nName='+label+'\nExec=/usr/local/bin/one-ui '+mode+'\nIcon='+icon+'\nCategories=Utility;\nTerminal=false\n')
print('One OS overlay applied.')

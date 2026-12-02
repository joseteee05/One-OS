#!/usr/bin/python3
"""Select the native X11 session after live-config; never enable installed autologin."""
import configparser, pathlib, pwd, os, sys
P=pathlib.Path
if 'boot=live' not in P('/proc/cmdline').read_text().split(): sys.exit(0)
if not P('/usr/share/xsessions/oneos.desktop').is_file(): raise SystemExit('One OS session missing')
cfg=configparser.ConfigParser(interpolation=None,strict=False)
cfg.optionxform=str
paths=sorted(P('/usr/lib/sddm/sddm.conf.d').glob('*.conf'))+sorted(P('/etc/sddm.conf.d').glob('*.conf'))+[P('/etc/sddm.conf')]
cfg.read([str(x) for x in paths if x.is_file()])
user=cfg.get('Autologin','User',fallback='').strip()
try: account=pwd.getpwnam(user)
except KeyError: account=pwd.getpwuid(1000)
if account.pw_uid<1000 or account.pw_uid>=60000: raise SystemExit('Refusing to autologin privileged account')
main=configparser.ConfigParser(interpolation=None,strict=False)
main.optionxform=str
main.read('/etc/sddm.conf')
for section,values in {'Autologin':{'User':account.pw_name,'Session':'oneos.desktop','Relogin':'false'},'General':{'DisplayServer':'x11'}}.items():
 if not main.has_section(section):main.add_section(section)
 for key,value in values.items():main.set(section,key,value)
temp=P('/etc/sddm.conf.oneos.tmp')
with temp.open('w') as stream:main.write(stream,space_around_delimiters=False)
os.chmod(temp,0o644);os.replace(temp,'/etc/sddm.conf')
print('One OS Live session configured:',account.pw_name,'oneos.desktop',flush=True)

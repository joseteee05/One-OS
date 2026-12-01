#!/usr/bin/env python3
"""Replace checksums for changed files, preserving original manifest entries."""
import hashlib,re,sys
from pathlib import Path
manifest, squash, grub = map(Path,sys.argv[1:])
changes={'live/filesystem.squashfs':squash,'boot/grub/grub.cfg':grub}
def md5(p):
 h=hashlib.md5(usedforsecurity=False)
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
 return h.hexdigest()
seen=set(); lines=[]
for line in manifest.read_text().splitlines():
 m=re.match(r'^([0-9a-fA-F]{32})( [ *])(.+)$',line)
 if m:
  name=m[3].removeprefix('./')
  if name in changes:
   line=md5(changes[name])+m[2]+m[3]; seen.add(name)
 lines.append(line)
for name,p in changes.items():
 if name not in seen: lines.append(f'{md5(p)}  ./{name}')
manifest.write_text('\n'.join(lines)+'\n')

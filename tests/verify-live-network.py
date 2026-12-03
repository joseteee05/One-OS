"""Verify real networking and Firefox in One OS Live using a disposable VM."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import time


spec = importlib.util.spec_from_file_location('oneos_qemu', Path(__file__).with_name('install-in-qemu.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.EVIDENCE.mkdir(exist_ok=True)
iso = Path(sys.argv[1]).resolve(strict=True)

with tempfile.TemporaryDirectory(prefix='oneos-network-') as scratch:
    path = Path(scratch)
    disk = path / 'test.qcow2'
    module.run('qemu-img', 'create', '-f', 'qcow2', str(disk), '16G')
    with module.Qemu(path, disk, '-cdrom', str(iso), '-boot', 'order=d', network=True) as guest:
        first = guest.wait_text([r'Welcome to One OS', r'Boot menu', r'Press ENTER to boot', r'Live system'],
                                timeout=120, stage='network-boot')
        if 'welcome to one os' not in ' '.join(word['text'].lower() for word in first):
            guest.key('ret')
            guest.wait_text([r'Welcome to One OS'], timeout=240, stage='network-live')
        guest.key('alt', 'f4')
        time.sleep(1)
        guest.key('meta_l', 'spc')
        guest.wait_text([r'Search applications|One Search'], timeout=30, stage='network-search')
        guest.text('firefox')
        guest.wait_text([r'One Browser|Firefox ESR|Firefox Web Browser'], timeout=30, stage='network-browser-result')
        guest.key('ret')
        guest.wait_text([r'Welcome to Firefox', r'Search with', r'Search or enter address', r'New Tab'], timeout=120, stage='network-firefox')
        guest.key('ctrl', 'l')
        for character in 'https://www.debian.org':
            mapped = {':': ('shift', 'semicolon'), '/': ('slash',), '.': ('dot',)}
            guest.key(*mapped.get(character, (character,)))
        guest.key('ret')
        guest.wait_text([r'Debian is a complete Free Operating System', r'Debian is a Community of People'],
                        timeout=100, stage='network-debian-online')
        address = [' '.join(word['text'] for word in line) for line in guest.screen_text()]
        if not any('debian.org' in line.lower() for line in address):
            raise RuntimeError(f'Firefox address bar did not show debian.org: {address}')
        guest.command('quit')
print('PASS: GitHub QEMU booted One OS Live, opened Firefox from One Search and reached debian.org over NAT.')

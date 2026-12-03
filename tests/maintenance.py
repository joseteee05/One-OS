"""Regression checks for maintenance data, archive integrity and conservative boot policy."""
from pathlib import Path
import tempfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'branding'))
from one_boot import one_system
from one_recovery import INVENTORY, create_backup, restore, verify_backup
from one_updates import ASSET, accepts_upgrade, copy_regular, is_newer, select_release

root = {'path': '/dev/vda1', 'type': 'part', 'fstype': 'ext4', 'parttype': ''}
efi = {'path': '/dev/vda2', 'type': 'part', 'fstype': 'vfat', 'parttype': 'efi'}
disk = {'path': '/dev/vda', 'type': 'disk', 'children': [root, efi]}
assert one_system([disk], root['path'], efi['path'])
assert not one_system([disk, {'path': '/dev/vdb', 'type': 'disk'}], root['path'], efi['path'])
assert not one_system([dict(disk, children=[root, dict(efi, fstype='ntfs')])], root['path'], efi['path'])
assert not one_system([dict(disk, children=[dict(root, fstype='crypto_LUKS'), efi])], root['path'], efi['path'])
assert ASSET.fullmatch('oneos-desktop_beta8.1_all.deb')
assert not ASSET.fullmatch('other_1.0~beta8.1_all.deb')
assert is_newer('1.0~beta8.1', '1.0~beta7.12')
assert not is_newer('1.0~beta7.1', '1.0~beta7.2')
assert accepts_upgrade('oneos-desktop', '1.0~beta8.0', '1.0~beta7.1', 'beta')
assert accepts_upgrade('oneos-desktop', '1.0', '1.0~beta8.0', 'stable')
assert not accepts_upgrade('oneos-desktop', '1.0', '1.0~beta8.0', 'beta')
assert not accepts_upgrade('oneos-desktop', '1.0~beta8.0', '1.0~beta7.1', 'stable')
assert not accepts_upgrade('oneos-desktop', '1.0~beta8.0', '1.0', 'beta')
assert not accepts_upgrade('other-desktop', '1.0', '1.0~beta8.0', 'stable')


def release(tag, name, *, prerelease=False, draft=False, signature=True):
    assets = [{'name': name, 'state': 'uploaded'}]
    if signature:
        assets.append({'name': name + '.sigstore.json', 'state': 'uploaded'})
    return {'tag_name': tag, 'draft': draft, 'prerelease': prerelease, 'assets': assets}


beta_asset = 'oneos-desktop_beta8.0_all.deb'
stable_asset = 'oneos-desktop_1.0_all.deb'
catalog = [release('v1.0-b09', beta_asset), release('v1.0-b08', beta_asset, prerelease=True),
           release('v1.0', stable_asset, draft=True), release('v1.0', stable_asset, prerelease=True),
           release('v1.0', stable_asset, signature=False)]
assert select_release(catalog, '1.0~beta7.0', 'beta') == ('v1.0-b08', beta_asset, '1.0~beta8.0')
assert select_release(catalog, '1.0~beta8.0', 'stable') is None
catalog.append(release('v1.0', stable_asset))
assert select_release(catalog, '1.0~beta8.0', 'stable') == ('v1.0', stable_asset, '1.0')
assert select_release(catalog, '1.0', 'beta') is None

with tempfile.TemporaryDirectory() as folder:
    base = Path(folder)
    home, external = base / 'home', base / 'external'
    for folder in (external, home / 'Documents', home / '.config', home / '.cache'):
        folder.mkdir(parents=True)
    (home / 'Documents/laptop.txt').write_text('Saved on the laptop')
    (home / '.config/settings').write_text('custom')
    (home / '.cache/volatile').write_text('discard')
    (home / 'short-link').symlink_to('Documents/laptop.txt')
    (home / 'external-link').symlink_to('/etc/hostname')
    backup, metadata = create_backup(home, external)
    assert metadata['files'] == 2 and metadata['excluded_count'] == 2
    assert verify_backup(backup)['sha256'] == metadata['sha256']
    selected, selected_metadata = create_backup(home, external, home / 'Documents')
    assert selected_metadata['files'] == 1
    assert (restore(selected, home) / 'Documents/laptop.txt').read_text() == 'Saved on the laptop'
    assert not (restore(selected, home) / '.config').exists()
    with (selected / INVENTORY).open('ab') as inventory:
        inventory.write(b'corruption')
    try:
        verify_backup(selected)
    except ValueError:
        pass
    else:
        raise AssertionError('The corrupted application inventory passed verification')
    (home / 'Documents/laptop.txt').write_text('Current version')
    recovered = restore(backup, home)
    assert (recovered / 'Documents/laptop.txt').read_text() == 'Saved on the laptop'
    assert (home / 'Documents/laptop.txt').read_text() == 'Current version'
    assert (recovered / 'short-link').read_text() == 'Saved on the laptop'
    assert not (recovered / 'external-link').is_symlink()
    assert (recovered / '.config/settings').read_text() == 'custom'
    with (backup / 'personal.tar.gz').open('ab') as archive:
        archive.write(b'corruption')
    try:
        verify_backup(backup)
    except ValueError:
        pass
    else:
        raise AssertionError('The corrupted backup passed verification')
    copy_regular(home / 'Documents/laptop.txt', base / 'secured', 200)
    try:
        copy_regular(home / 'short-link', base / 'unsafe', 200)
    except OSError:
        pass
    else:
        raise AssertionError('The update intake followed a symbolic link')

print('PASS: update version order, symlink rejection, recovery integrity and single-system GRUB policy.')

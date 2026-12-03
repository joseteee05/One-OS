"""Portable, verified personal backup and non-overwriting recovery."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tarfile
import tempfile

MANIFEST = 'oneos-backup.json'
PAYLOAD = 'personal.tar.gz'
EXCLUDED = {'.cache', '.local/share/Trash', '.local/state/oneos/session.log'}


def physical_disks(path):
    def parents(device):
        if not device.exists():
            return set()
        device = device.resolve()
        leaves = list((device / 'slaves').glob('*'))
        if leaves:
            return set().union(*(parents(leaf) for leaf in leaves))
        return {device.parent if (device / 'partition').exists() else device}

    number = path.stat().st_dev
    return parents(Path('/sys/dev/block') / f'{os.major(number)}:{os.minor(number)}')


def verify_external(home, destination):
    destination_disks = physical_disks(destination)
    source_disks = physical_disks(home) | physical_disks(Path('/'))
    if not destination_disks or not source_disks or destination_disks & source_disks:
        raise ValueError('Choose a mounted backup drive on a different physical disk')


def sha256(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def personal_files(home, skipped):
    device = home.stat().st_dev

    def scan(directory):
        for source in sorted(directory.iterdir()):
            name = source.relative_to(home)
            info = source.lstat()
            if str(name) in EXCLUDED or info.st_dev != device:
                skipped.append(str(name))
                continue
            if stat.S_ISDIR(info.st_mode):
                yield source, info
                yield from scan(source)
            elif stat.S_ISREG(info.st_mode):
                yield source, info
            elif stat.S_ISLNK(info.st_mode) and not Path(source.readlink()).is_absolute():
                if source.resolve(strict=False).is_relative_to(home):
                    yield source, info
                else:
                    skipped.append(str(name))
            else:
                skipped.append(str(name))

    yield from scan(home)


def create_backup(home, destination):
    skipped = []
    folder = Path(tempfile.mkdtemp(prefix='.OneOS-', dir=destination))
    final = destination / (folder.name[1:] + '-Backup')
    try:
        count = 0
        with tarfile.open(folder / PAYLOAD, 'w:gz', compresslevel=1) as archive:
            for path, before in personal_files(home, skipped):
                archive.add(path, arcname=str(path.relative_to(home)), recursive=False)
                after = path.lstat()
                if stat.S_ISREG(before.st_mode) and (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise ValueError(f'File changed during backup: {path.name}')
                count += int(stat.S_ISREG(before.st_mode))
        payload = folder / PAYLOAD
        metadata = {'format': 1, 'user': home.name, 'files': count, 'bytes': payload.stat().st_size,
                    'created': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    'sha256': sha256(payload), 'excluded_count': len(skipped)}
        (folder / MANIFEST).write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
        with payload.open('rb') as handle:
            os.fsync(handle.fileno())
        with (folder / MANIFEST).open('rb') as handle:
            os.fsync(handle.fileno())
        folder.rename(final)
        directory = os.open(destination, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        return final, metadata
    finally:
        if folder.is_dir():
            shutil.rmtree(folder)


def verify_backup(folder):
    with (folder / MANIFEST).open('rb') as file:
        raw = file.read(4097)
    if len(raw) > 4096:
        raise ValueError('Invalid One OS backup manifest')
    metadata = json.loads(raw)
    payload = folder / PAYLOAD
    if (not isinstance(metadata, dict) or metadata.get('format') != 1 or payload.stat().st_size != metadata.get('bytes') or
            sha256(payload) != metadata.get('sha256')):
        raise ValueError('The backup checksum does not match')
    return metadata


def restore(folder, home):
    verify_backup(folder)
    destination = Path(tempfile.mkdtemp(prefix='.OneOS-', dir=home))
    final = home / (destination.name[1:] + '-Restored')
    try:
        with tarfile.open(folder / PAYLOAD, 'r|gz') as archive:
            free = shutil.disk_usage(home).free
            size = 0
            for entry in archive:
                if entry.isdev() or not (entry.isfile() or entry.isdir() or entry.issym() or entry.islnk()):
                    raise ValueError('The backup contains an unsupported file')
                size += entry.size
                if size > free:
                    raise ValueError('The destination does not have enough free space')
                archive.extract(entry, path=destination, filter='data')
        destination.rename(final)
        return final
    finally:
        if destination.is_dir():
            shutil.rmtree(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('backup', 'verify', 'restore'))
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        home = Path.home().resolve()
        target = args.directory.resolve(strict=True)
        if args.action == 'backup':
            verify_external(home, target)
            result, metadata = create_backup(home, target)
            print(json.dumps({'directory': str(result), **metadata}))
        elif args.action == 'verify':
            print(json.dumps(verify_backup(target)))
        else:
            print(str(restore(target, home)))
    except (OSError, ValueError, tarfile.TarError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

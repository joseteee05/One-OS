"""Version copies for files explicitly added by the signed-in user."""

import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

DATA = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share') / 'oneos/file-history'
MAX_FILE = 16 * 1024 * 1024
MAX_FILES = 32
MAX_VERSIONS = 8


def state():
    try:
        index = json.loads((DATA / 'index.json').read_text())
    except FileNotFoundError:
        return {}
    if not isinstance(index, dict):
        raise ValueError('Invalid file history index')
    return index


def save(index):
    with tempfile.NamedTemporaryFile(mode='w', dir=DATA, delete=False) as output:
        json.dump(index, output, ensure_ascii=False)
        temporary = Path(output.name)
    temporary.replace(DATA / 'index.json')


def checked_path(value):
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.is_symlink() or not path.resolve().is_relative_to(Path.home().resolve()):
        raise ValueError('Select a regular file in your home folder')
    path = path.resolve()
    if path.is_relative_to(DATA.resolve()):
        raise ValueError('The history archive cannot track itself')
    return path


def checkpoint(path, known=None):
    stamp = datetime.now(timezone.utc).isoformat(timespec='microseconds').replace(':', '')
    folder = DATA / hashlib.sha256(os.fsencode(path)).hexdigest()
    folder.mkdir(mode=0o700, exist_ok=True)
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as source, tempfile.NamedTemporaryFile(dir=folder) as output:
        before = os.fstat(source.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE:
            raise ValueError('Only regular files up to 16 MiB can be tracked')
        identity = [before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns]
        if identity == known:
            return identity
        data = source.read(MAX_FILE + 1)
        after = os.fstat(source.fileno())
        if len(data) != before.st_size or before.st_ctime_ns != after.st_ctime_ns:
            return known
        digest = hashlib.sha256(data).hexdigest()
        versions = sorted(folder.glob('*.version'))
        if versions and versions[-1].stem.endswith(digest):
            return identity
        output.write(data)
        output.flush()
        target = folder / f'{stamp}-{digest}.version'
        os.link(output.name, target)
        for old in versions[:max(0, len(versions) + 1 - MAX_VERSIONS)]:
            old.unlink()
        return identity


def versions_for(path):
    folder = DATA / hashlib.sha256(os.fsencode(path)).hexdigest()
    return sorted(folder.glob('*.version'), reverse=True)


def restore(path, number):
    versions = versions_for(path)
    if not 1 <= number <= len(versions):
        raise ValueError('Select a version from file history')
    source = versions[number - 1]
    recovered = path.with_name(f'{path.stem}.restored-{source.stem.split("-")[0]}{path.suffix}')
    with source.open('rb') as original, recovered.open('xb') as copy:
        shutil.copyfileobj(original, copy)
    return recovered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('track', 'update', 'list', 'restore', 'tracked', 'untrack'))
    parser.add_argument('path', nargs='?')
    parser.add_argument('version', nargs='?', type=int)
    args = parser.parse_args()
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (DATA / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        index = state()
        if args.action == 'tracked':
            print(json.dumps(list(index), ensure_ascii=False))
            return
        if args.action == 'update':
            changed = False
            for value, known in index.items():
                try:
                    identity = checkpoint(checked_path(value), known)
                except (OSError, ValueError):
                    continue
                if known != identity:
                    index[value] = identity
                    changed = True
            if changed:
                save(index)
            return
        if args.path is None:
            parser.error('a file path is required')
        path = checked_path(args.path)
        if args.action == 'track':
            if str(path) not in index and len(index) >= MAX_FILES:
                raise ValueError('Stop tracking an existing file before adding another')
            index[str(path)] = checkpoint(path)
            save(index)
        elif args.action == 'untrack':
            index.pop(str(path), None)
            save(index)
        elif args.action == 'list':
            print(json.dumps([item.name.rsplit('-', 1)[0] for item in versions_for(path)]))
        else:
            print(restore(path, args.version or 0))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))

"""File operations for One Files, run outside the Qt interface process."""

from pathlib import Path
import json
import os
import signal
import time
import shutil
import stat
import sys
import tempfile
import unicodedata

from gi.repository import Gio, GLib


def gio_file(path):
    return Gio.File.new_for_path(str(path))


def copy_regular_file(source, destination, progress=None):
    if not stat.S_ISREG(os.lstat(source).st_mode):
        raise OSError('Only regular files, folders and symbolic links can be copied.')
    if progress is None:
        return shutil.copy2(source, destination, follow_symlinks=False)
    with open(source, 'rb') as original, open(destination, 'xb') as copied:
        while chunk := original.read(1024 * 1024):
            copied.write(chunk)
            progress(len(chunk))
    shutil.copystat(source, destination, follow_symlinks=False)
    return destination


def copy(source, destination, progress=None):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination.name)
    if source.is_dir() and not source.is_symlink() and destination.is_relative_to(source.resolve()):
        raise ValueError('A folder cannot be copied into itself.')

    # Stage beside the destination so a failed copy never exposes a partial file or folder.
    with tempfile.TemporaryDirectory(prefix='.oneos-copy-', dir=destination.parent) as directory:
        staged = Path(directory) / source.name
        if source.is_symlink():
            staged.symlink_to(os.readlink(source))
        elif source.is_dir():
            shutil.copytree(source, staged, symlinks=True,
                            copy_function=lambda a, b: copy_regular_file(a, b, progress))
        else:
            copy_regular_file(source, staged, progress)
        gio_file(staged).move(gio_file(destination), Gio.FileCopyFlags.NONE)


def perform(action, source, argument=None):
    if action == 'rename':
        gio_file(source).set_display_name(argument)
    elif action == 'trash':
        gio_file(source).trash()
    elif action in ('copy', 'move'):
        destination = Path(argument).resolve() / source.name
        if action == 'copy':
            copy(source, destination)
        else:
            gio_file(source).move(gio_file(destination), Gio.FileCopyFlags.NONE)
    else:
        raise ValueError(action)


def size(path):
    if path.is_symlink():
        return 0
    if path.is_dir():
        return sum(size(item) for item in path.iterdir())
    return path.stat().st_size


def transfer(source, destination, mode):
    if mode not in ('move', 'copy'):
        raise ValueError(mode)

    def stop(*_):
        raise InterruptedError('Cancelled')

    signal.signal(signal.SIGTERM, stop)
    if mode == 'move' and source.lstat().st_dev == destination.parent.stat().st_dev:
        gio_file(source).move(gio_file(destination), Gio.FileCopyFlags.NO_FALLBACK_FOR_MOVE)
        return
    total = size(source)
    transferred = 0
    last = 0.0

    def progress(amount):
        nonlocal transferred, last
        transferred += amount
        moment = time.monotonic()
        if moment - last > .10 or transferred == total:
            print(json.dumps([transferred, total]), flush=True)
            last = moment

    progress(0)
    copy(source, destination, progress)
    if mode == 'move':
        # The destination has been committed. Finish removing the source even if cancel is pressed now.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        if source.is_dir() and not source.is_symlink():
            shutil.rmtree(source)
        else:
            source.unlink()


def search(directory, query, *, limit=250, deadline=None):
    results = []
    def normalized(text):
        return ''.join(char for char in unicodedata.normalize('NFKD', text.casefold())
                       if not unicodedata.combining(char))

    query = normalized(query)
    for root, folders, files in os.walk(directory, followlinks=False):
        if deadline is not None and time.monotonic() > deadline:
            break
        folders[:] = sorted(folder for folder in folders if not folder.startswith('.')
                            and (deadline is None or not os.path.ismount(Path(root) / folder)))
        for name in (*folders, *sorted(files)):
            if not name.startswith('.') and query in normalized(name):
                results.append(str(Path(root) / name))
                if len(results) >= limit:
                    return results
    return results


def rename_targets(paths, prefix):
    prefix = prefix.strip()
    paths = sorted(set(paths), key=lambda path: (path.name.casefold(), path.name))
    if not 2 <= len(paths) <= 500 or len({path.parent for path in paths}) != 1:
        raise ValueError('Select between 2 and 500 items in the same folder.')
    if not prefix or prefix in ('.', '..') or '/' in prefix or any(ord(char) < 32 for char in prefix):
        raise ValueError('Enter a valid filename prefix.')
    width = max(2, len(str(len(paths))))
    pairs = []
    for index, source in enumerate(paths, 1):
        suffix = '' if source.is_dir() and not source.is_symlink() else ''.join(source.suffixes)
        destination = source.with_name(f'{prefix} {index:0{width}d}{suffix}')
        if source != destination and (destination.exists() or destination.is_symlink()):
            raise FileExistsError(destination.name)
        pairs.append((source, destination))
    return pairs


def rename_batch(paths, prefix):
    moved = []
    try:
        for source, destination in rename_targets(paths, prefix):
            if source != destination:
                gio_file(source).move(gio_file(destination), Gio.FileCopyFlags.NO_FALLBACK_FOR_MOVE)
                moved.append((source, destination))
    except (GLib.Error, OSError) as error:
        remaining = []
        for source, destination in reversed(moved):
            try:
                gio_file(destination).move(gio_file(source), Gio.FileCopyFlags.NO_FALLBACK_FOR_MOVE)
            except GLib.Error:
                remaining.append(destination.name)
        if remaining:
            raise OSError(f"{error}\nNames already changed: {', '.join(remaining)}") from error
        raise


if __name__ == '__main__':
    try:
        action, source, *arguments = sys.argv[1:]
        if action == 'transfer':
            transfer(Path(source), Path(arguments[0]), arguments[1])
        elif action == 'search':
            print(json.dumps(search(Path(source), arguments[0])))
        elif action == 'search-home':
            print(json.dumps(search(Path(source), arguments[0], limit=40, deadline=time.monotonic() + 2.5)))
        elif action == 'rename-batch':
            rename_batch([Path(value) for value in json.load(sys.stdin)], source)
        else:
            perform(action, Path(source), *arguments)
    except (GLib.Error, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

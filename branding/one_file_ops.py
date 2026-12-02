"""File operations for One Files, run outside the Qt interface process."""

from pathlib import Path
import os
import shutil
import stat
import sys
import tempfile

from gi.repository import Gio, GLib


def gio_file(path):
    return Gio.File.new_for_path(str(path))


def copy_regular_file(source, destination):
    if not stat.S_ISREG(os.lstat(source).st_mode):
        raise OSError('Only regular files, folders and symbolic links can be copied.')
    return shutil.copy2(source, destination, follow_symlinks=False)


def copy(source, destination):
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
            shutil.copytree(source, staged, symlinks=True, copy_function=copy_regular_file)
        else:
            copy_regular_file(source, staged)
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


if __name__ == '__main__':
    try:
        action, source, *arguments = sys.argv[1:]
        perform(action, Path(source), *arguments)
    except (GLib.Error, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

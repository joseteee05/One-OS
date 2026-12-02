"""Start the real shell in the offscreen build configuration without procfs."""
import os
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch


def check_proc_path(path):
    if path.is_relative_to('/proc'):
        raise FileNotFoundError(path)


read_text = Path.read_text
open_file = Path.open


def without_proc_read_text(path, *args, **kwargs):
    check_proc_path(path)
    return read_text(path, *args, **kwargs)


def without_proc_open(path, *args, **kwargs):
    check_proc_path(path)
    return open_file(path, *args, **kwargs)


with tempfile.TemporaryDirectory() as directory:
    installer = Path(directory) / 'calamares'
    installer.touch(mode=0o755)
    environment = {
        'PATH': os.pathsep.join((directory, os.environ['PATH'])),
        'XDG_CONFIG_HOME': directory,
        'XDG_CACHE_HOME': directory,
        'QT_QPA_PLATFORM': 'offscreen',
        'ONEOS_PREFLIGHT': '0',
        'ONEOS_SMOKE_TEST': '1',
    }
    script = Path(__file__).resolve().parents[1] / 'branding' / 'one-shell.py'
    sys.path.insert(0, str(script.parent))
    with patch.dict(os.environ, environment), patch.object(Path, 'read_text', without_proc_read_text), \
            patch.object(Path, 'open', without_proc_open):
        try:
            runpy.run_path(str(script), run_name='__main__')
        except SystemExit as exc:
            if exc.code != 0:
                raise
        else:
            raise AssertionError('The shell entry point did not run')

print('PASS: One Shell offscreen startup with Calamares present and procfs absent.')

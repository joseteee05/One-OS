#!/usr/bin/env python3
"""Exercise APT or a per-user Flatpak transaction in a disposable guest."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch

from PyQt6 import QtWidgets as W
from PyQt6.QtTest import QTest


flatpak = '--flatpak' in sys.argv


def installed(package):
    if flatpak:
        return subprocess.run(('flatpak', 'info', '--user', package), capture_output=True).returncode == 0
    result = subprocess.run(('dpkg-query', '-W', '-f=${db:Status-Abbrev}', package), capture_output=True)
    return result.returncode == 0 and result.stdout.startswith(b'ii')


def wait_for(condition, message, timeout=20):
    deadline = time.monotonic() + timeout
    while not condition() and time.monotonic() < deadline:
        QTest.qWait(50)
    if not condition():
        raise AssertionError(message)


if os.environ.get('ONEOS_TEST_DISPOSABLE_APT') != '1' or (os.geteuid() == 0) == flatpak:
    sys.exit('Use a disposable guest. The Flatpak fixture needs an ordinary user and APT needs root.')

if flatpak:
    PACKAGE = 'org.gnome.Calculator'
else:
    PACKAGE = next((name for name in ('xterm', 'zim', 'filelight') if not installed(name)), None)
    assert PACKAGE, 'At least one desktop package fixture must be absent before the test'
sys.path.insert(0, os.environ.get('ONEOS_STORE_MODULES', str(Path(__file__).resolve().parents[1] / 'branding')))

# Flatpak runtimes need the installed disk rather than the guest's limited /tmp.
with TemporaryDirectory(prefix='oneos-store-test-', dir=Path.home() if flatpak else None) as directory:
    os.environ['XDG_DATA_HOME'] = directory
    if flatpak:
        os.environ['TMPDIR'] = directory
        assert not installed(PACKAGE), f'{PACKAGE} must be absent before the test'
        subprocess.run(('flatpak', 'remote-add', '--user', '--if-not-exists', 'flathub',
                        'https://flathub.org/repo/flathub.flatpakrepo'), check=True, timeout=100)
    from one_store import Store
    from silver_glass import apply_palette

    app = W.QApplication([])
    apply_palette(app, False)
    store = Store()
    store.resize(900, 620)
    store.show()
    if flatpak:
        store.source.setCurrentIndex(store.source.findData('flatpak'))
    store.view.setCurrentIndex(store.view.findData('search'))
    store.query.setText(PACKAGE)
    wait_for(lambda: any(store.results.item(i).toolTip() == PACKAGE for i in range(store.results.count())),
             f'{PACKAGE} was not found in the configured catalog', timeout=45)

    def select_fixture(expected_installed):
        row = next(i for i in range(store.results.count()) if store.results.item(i).toolTip() == PACKAGE)
        store.results.setCurrentRow(row)
        wait_for(lambda: store.selected and store.selected[1] == PACKAGE and store.selected[3] == expected_installed,
                 'One Store did not read the expected installed state', timeout=35)

    def transact(action):
        with patch.object(W.QMessageBox, 'question', return_value=W.QMessageBox.StandardButton.Yes):
            history_length = len(store.history)
            store.activate(action)
            wait_for(lambda: len(store.history) > history_length, store.status.text() + f' · {action}',
                     timeout=600 if flatpak else 180)
        print(store.history[-1]['result'], flush=True)
        assert store.history[-1]['result'].startswith('Completed'), store.history[-1]['result']

    select_fixture(False)
    assert ('Flatpak' if flatpak else 'Maintainer') in store.detail.toPlainText()
    transact('install')
    assert installed(PACKAGE)
    store.view.setCurrentIndex(store.view.findData('search'))
    wait_for(lambda: any(store.results.item(i).toolTip() == PACKAGE for i in range(store.results.count())),
             f'{PACKAGE} was not found after installing', timeout=45)
    select_fixture(True)
    if flatpak:
        transact('update')
        assert installed(PACKAGE)
        store.view.setCurrentIndex(store.view.findData('search'))
        wait_for(lambda: any(store.results.item(i).toolTip() == PACKAGE for i in range(store.results.count())),
                 f'{PACKAGE} was not found after updating', timeout=45)
        select_fixture(True)
    transact('remove')
    assert not installed(PACKAGE)
    print(f'PASS: One Store installed and removed {PACKAGE} with {"Flatpak" if flatpak else "PackageKit"}.')

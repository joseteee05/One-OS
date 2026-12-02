#!/usr/bin/env python3
"""Install and remove XTerm using One Store on an explicitly disposable APT system."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch

from PyQt6 import QtWidgets as W
from PyQt6.QtTest import QTest


def installed(package):
    result = subprocess.run(('dpkg-query', '-W', '-f=${db:Status-Abbrev}', package), capture_output=True)
    return result.returncode == 0 and result.stdout.startswith(b'ii')


def wait_for(condition, message, timeout=20):
    deadline = time.monotonic() + timeout
    while not condition() and time.monotonic() < deadline:
        QTest.qWait(50)
    if not condition():
        raise AssertionError(message)


if os.environ.get('ONEOS_TEST_DISPOSABLE_APT') != '1' or os.geteuid() != 0:
    sys.exit('Run as root only in a disposable package-test environment.')

PACKAGE = 'xterm'
assert not installed(PACKAGE), f'{PACKAGE} must be absent before the test'
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'branding'))

with TemporaryDirectory() as directory:
    os.environ['XDG_DATA_HOME'] = directory
    from one_store import Store
    from silver_glass import apply_palette

    app = W.QApplication([])
    apply_palette(app, False)
    store = Store()
    store.resize(900, 620)
    store.show()
    store.view.setCurrentIndex(store.view.findData('search'))
    store.query.setText(PACKAGE)
    wait_for(lambda: any(store.results.item(i).toolTip() == PACKAGE for i in range(store.results.count())),
             'XTerm was not found in the real APT catalog')

    def select_xterm(expected_installed):
        row = next(i for i in range(store.results.count()) if store.results.item(i).toolTip() == PACKAGE)
        store.results.setCurrentRow(row)
        wait_for(lambda: store.selected and store.selected[1] == PACKAGE and store.selected[3] == expected_installed,
                 'One Store did not read the expected dpkg status')

    def transact(action):
        with patch.object(W.QMessageBox, 'question', return_value=W.QMessageBox.StandardButton.Yes):
            history_length = len(store.history)
            store.activate(action)
            wait_for(lambda: len(store.history) > history_length, store.status.text() + f' · {action}', timeout=180)
        print(store.history[-1]['result'], flush=True)
        assert store.history[-1]['result'].startswith('Completed'), store.history[-1]['result']

    select_xterm(False)
    assert 'Maintainer' in store.detail.toPlainText()
    transact('install')
    assert installed(PACKAGE)
    app.primaryScreen().grabWindow(0).save('preflight/store-install-result.png')
    store.view.setCurrentIndex(store.view.findData('search'))
    wait_for(lambda: any(store.results.item(i).toolTip() == PACKAGE for i in range(store.results.count())),
             'XTerm was not found after installing')
    select_xterm(True)
    transact('remove')
    assert not installed(PACKAGE)
    app.primaryScreen().grabWindow(0).save('preflight/store-removal-result.png')
    print('PASS: One Store installed and removed XTerm with PackageKit and verified dpkg state.')

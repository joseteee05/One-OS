"""Exercise One Store with a signed Flathub remote in an isolated user installation."""
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

from PyQt6 import QtWidgets as W
from PyQt6.QtTest import QTest


def wait_for(condition, status, timeout=30):
    deadline = time.monotonic() + timeout
    while not condition() and time.monotonic() < deadline:
        QTest.qWait(50)
    if not condition():
        raise AssertionError(status())


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'branding'))
from one_store import Store
from silver_glass import apply_palette

app = W.QApplication([])
apply_palette(app, False)
store = Store()
store.resize(900, 620)
store.show()
package = 'org.gnome.Calculator'

store.start('Flathub', 'remote-add', ('flatpak', 'remote-add', '--user', '--if-not-exists', 'flathub',
                                     'https://flathub.org/repo/flathub.flatpakrepo'))
wait_for(lambda: len(store.history) == 1, store.status.text, 180)
print(store.history[-1]['result'], flush=True)
assert store.history[-1]['result'].startswith('Completed'), store.history[-1]
subprocess.run(('flatpak', 'update', '--user', '--appstream', '--noninteractive'), check=True, timeout=120)
store.source.setCurrentIndex(store.source.findData('flatpak'))
store.view.setCurrentIndex(store.view.findData('search'))
store.query.setText(package)
wait_for(lambda: store.selected and store.selected[1] == package and not store.selected[3], store.status.text, 90)
assert store.selected[2] == 'flathub', store.selected
print(store.detail.toPlainText(), flush=True)

def operate(action):
    before = len(store.history)
    with patch.object(W.QMessageBox, 'question', return_value=W.QMessageBox.StandardButton.Yes):
        store.activate(action)
    wait_for(lambda: len(store.history) == before + 1, store.status.text, 600)
    print(store.history[-1]['result'], flush=True)
    assert store.history[-1]['result'].startswith('Completed'), store.history[-1]
    app.primaryScreen().grabWindow(0).save(f'evidence/flatpak-{action}.png')

operate('install')
subprocess.run(('flatpak', 'info', '--user', package), check=True, timeout=15)
store.view.setCurrentIndex(store.view.findData('library'))
wait_for(lambda: store.selected and store.selected[1] == package and store.selected[3], store.status.text)
assert store.selected[2] == 'flathub\tuser', store.selected
operate('remove')
result = subprocess.run(('flatpak', 'info', '--user', package), capture_output=True, timeout=15)
assert result.returncode != 0, result.stdout
print('PASS: One Store added Flathub, searched its real catalog, installed and removed GNOME Calculator.')

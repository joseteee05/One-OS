"""Exercise the actual Qt windows and GIO application launch."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import tempfile
import time

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest


def load_ui():
    path = Path(__file__).resolve().parents[1] / 'branding' / 'one-ui.py'
    loader = importlib.machinery.SourceFileLoader('one_ui', str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    ui = importlib.util.module_from_spec(spec)
    loader.exec_module(ui)
    return ui


def wait_for_file(path):
    deadline = time.monotonic() + 5
    while not path.is_file() and time.monotonic() < deadline:
        QTest.qWait(20)
    assert path.is_file(), f'Application did not create its marker: {path}'


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    os.environ['HOME'] = directory
    os.environ['XDG_DATA_HOME'] = str(root / 'data')
    os.environ['XDG_DATA_DIRS'] = str(root / 'system-data')
    applications = root / 'data' / 'applications'
    applications.mkdir(parents=True)
    marker = root / 'launched'
    (applications / 'oneos-fixture.desktop').write_text(
        '[Desktop Entry]\nType=Application\nName=Northstar Fixture\n'
        f'Exec=/usr/bin/touch {marker}\nTerminal=false\n'
    )
    (applications / 'oneos-private.desktop').write_text(
        '[Desktop Entry]\nType=Application\nName=Northstar Hidden\n'
        'NoDisplay=true\nExec=/usr/bin/true\n'
    )
    (root / 'Northstar Document.txt').touch()
    ui = load_ui()

    launcher = ui.Launcher()
    launcher.show()
    QTest.keyClicks(launcher.query, 'northstar')
    assert launcher.grid.count() == 1
    assert launcher.grid.item(0).text() == 'Northstar Fixture'
    QTest.keyClick(launcher.query, Qt.Key.Key_Return)
    wait_for_file(marker)
    marker.unlink()

    search = ui.Search()
    search.show()
    QTest.keyClicks(search.query, 'northstar')
    assert search.results.count() == 2
    assert search.results.item(1).text() == 'File  ·  Northstar Document.txt'
    QTest.keyClick(search.query, Qt.Key.Key_Down)
    assert search.results.currentRow() == 1
    QTest.keyClick(search.query, Qt.Key.Key_Up)
    assert search.results.currentRow() == 0
    QTest.keyClick(search.query, Qt.Key.Key_Return)
    wait_for_file(marker)

    search.query.clear()
    QTest.keyClicks(search.query, '-2*(3+4)')
    QTest.keyClick(search.query, Qt.Key.Key_Return)
    assert ui.app.clipboard().text() == '-14'
    assert ui.calculation('1/0') is None
    assert ui.calculation('len([1])') is None
    assert ui.calculation('2**100000') is None
    search.close()
    launcher.close()

print('PASS: XDG visibility, filters, keyboard navigation, GIO launches and calculator.')

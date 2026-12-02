"""Exercise the actual Qt windows and GIO application launch."""
import importlib.machinery
import importlib.util
import os
import sys
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest


def load_ui():
    path = Path(__file__).resolve().parents[1] / 'branding' / 'one-ui.py'
    loader = importlib.machinery.SourceFileLoader('one_ui', str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    ui = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    loader.exec_module(ui)
    return ui


def wait_for(condition, message):
    deadline = time.monotonic() + 5
    while not condition() and time.monotonic() < deadline:
        QTest.qWait(20)
    assert condition(), message


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    os.environ['HOME'] = directory
    os.environ['XDG_CONFIG_HOME'] = str(root / 'config')
    os.environ['XDG_DATA_HOME'] = str(root / 'data')
    system_data = root / 'system-data'
    system_data.mkdir()
    # Keep Qt's file-type database while isolating the installed application catalog.
    (system_data / 'mime').symlink_to('/usr/share/mime', target_is_directory=True)
    os.environ['XDG_DATA_DIRS'] = str(system_data)
    applications = root / 'data' / 'applications'
    applications.mkdir(parents=True)
    marker = root / 'launched'
    (applications / 'oneos-fixture.desktop').write_text(
        '[Desktop Entry]\nType=Application\nName=Northstar Fixture\n'
        f'Exec=/usr/bin/touch {marker}\nTerminal=false\nCategories=Utility;\n'
    )
    (applications / 'oneos-private.desktop').write_text(
        '[Desktop Entry]\nType=Application\nName=Northstar Hidden\n'
        'NoDisplay=true\nExec=/usr/bin/true\n'
    )
    (applications / 'one-ui-settings.desktop').write_text(
        '[Desktop Entry]\nType=Application\nName=One Settings\n'
        'Name[es]=Ajustes\nKeywords=Settings;Ajustes;Configuración;\n'
        'Exec=/usr/bin/true\nCategories=Settings;System;\n'
    )
    (root / 'Northstar Document.txt').touch()
    ui = load_ui()

    launcher = ui.Launcher()
    launcher.show()
    QTest.keyClicks(launcher.query, 'northstar')
    assert launcher.grid.count() == 1
    assert launcher.grid.item(0).text() == 'Northstar Fixture'
    launcher.categories.setCurrentText('Media')
    assert launcher.grid.count() == 0
    launcher.categories.setCurrentText('Productivity')
    assert launcher.grid.count() == 1
    QTest.keyClick(launcher.query, Qt.Key.Key_Return)
    wait_for(marker.is_file, 'Desktop entry did not launch its program')
    marker.unlink()
    launcher.categories.setCurrentText('System')
    launcher.query.setText('configuracion')
    assert launcher.grid.count() == 1
    assert launcher.grid.item(0).text() in ('One Settings', 'Ajustes')

    search = ui.Search()
    search.show()
    QTest.keyClicks(search.query, 'northstar')
    wait_for(lambda: search.results.count() == 2, 'Search did not show application and file matches')
    assert search.results.item(1).text() == 'File  ·  Northstar Document.txt'
    QTest.keyClick(search.query, Qt.Key.Key_Down)
    assert search.results.currentRow() == 1
    QTest.keyClick(search.query, Qt.Key.Key_Up)
    assert search.results.currentRow() == 0
    QTest.keyClick(search.query, Qt.Key.Key_Return)
    wait_for(marker.is_file, 'Desktop entry did not launch its program')

    search.query.clear()
    QTest.keyClicks(search.query, '-2*(3+4)')
    QTest.keyClick(search.query, Qt.Key.Key_Return)
    assert ui.app.clipboard().text() == '-14'
    assert ui.calculation('1/0') is None
    assert ui.calculation('len([1])') is None
    assert ui.calculation('2**100000') is None
    search.query.setText('512 GiB to TiB')
    search.filters.setCurrentRow(search.groups.index('Conversions'))
    wait_for(lambda: search.results.count() == 1, 'Search did not show the conversion')
    assert search.results.item(0).text() == 'Conversion  ·  0.5 TIB'
    search.query.setText('display')
    search.filters.setCurrentRow(search.groups.index('Settings'))
    wait_for(lambda: search.results.count() == 1, 'Search did not show the settings section')
    assert search.results.item(0).text() == 'Display Settings'
    settings = ui.Settings('Accessibility')
    assert settings.navigation.currentItem().text() == 'Accessibility'
    settings.save('reduce_motion', True)
    assert ui.appearance().value('appearance/reduce_motion', False, type=bool)
    assert all(check.isChecked() for check in settings.preference_widgets['reduce_motion'])
    settings.save('lightweight', True)
    assert ui.appearance().value('appearance/lightweight', False, type=bool)
    settings.query.setText('pantalla')
    assert settings.navigation.currentRow() == ui.Settings.sections.index('Display')
    settings.query.setText('no-such-setting')
    assert not settings.empty.isHidden() and settings.stack.isHidden()
    settings.close()
    files = ui.Files()
    files.show()
    with patch.object(ui.W.QInputDialog, 'getText', return_value=('Documents', True)):
        files.mkdir()
    folder = root / 'Documents'
    assert folder.is_dir()
    assert files.go(folder)
    files.travel(-1)
    assert files.path == root
    files.search.setText('northstar')
    wait_for(lambda: files.filter.rowCount(files.grid.rootIndex()) == 1,
             'Filter did not isolate the matching document')
    files.switch_view(1)
    index = files.filter.index(0, 0, files.view.rootIndex())
    assert files.file_path(index) == root / 'Northstar Document.txt'
    image = ui.G.QImage(45, 28, ui.G.QImage.Format.Format_RGB32)
    image.fill(ui.G.QColor('#8498c7'))
    picture = root / 'test.png'
    assert image.save(str(picture))
    files.search.setText('test.png')
    wait_for(lambda: files.filter.rowCount(files.grid.rootIndex()) == 1,
             'A new file did not appear after navigating away from Home and returning')
    file_index = files.filter.index(0, 0, files.grid.rootIndex())
    files.inspect(file_index)
    assert files.detail_title.text() == 'test.png'
    assert '45 × 28 px' in files.details.text()
    assert not files.preview.pixmap().isNull()
    files.search.setText('northstar')
    index = files.filter.index(0, 0, files.view.rootIndex())
    with patch.object(ui, 'openfile', return_value=True):
        files.activate(index)
    assert files.recent_list.item(0).text() == 'Northstar Document.txt'
    assert ui.appearance().value('files/recent', [], type=list) == [str(files.file_path(index))]
    files.travel(1)
    assert files.path == folder
    files.close()
    search.close()
    launcher.close()

print('PASS: XDG visibility, filters, keyboard navigation, GIO launches, calculator and Files navigation and filtering.')

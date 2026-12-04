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
    runtime = root / 'runtime'
    runtime.mkdir(mode=0o700)
    os.environ['XDG_RUNTIME_DIR'] = str(runtime)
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
    (applications / 'com.ione.onebrowser.desktop').write_text(
        '[Desktop Entry]\nType=Application\nName=One Browser\n'
        'Exec=/usr/bin/true\nIcon=com.ione.onebrowser\n'
    )
    (root / 'Northstar Document.txt').touch()
    ui = load_ui()
    from one_clipboard import ClipboardHistory
    from one_file_ops import rename_batch
    from one_text import TextEditor

    browser_pixmaps = applications.parent / 'pixmaps'
    browser_pixmaps.mkdir()
    browser_png = ui.G.QImage(48, 48, ui.G.QImage.Format.Format_ARGB32)
    browser_png.fill(ui.G.QColor('#ee4874'))
    assert browser_png.save(str(browser_pixmaps / 'com.ione.onebrowser.png'))
    browser = ui.Gio.DesktopAppInfo.new(ui.ONE_BROWSER_DESKTOP)
    original = ui.application_icon(browser)
    assert original.pixmap(48, 48).toImage().pixelColor(0, 0) == ui.G.QColor('#ee4874')

    settings_window = ui.Settings()
    settings_window.select_section('Linked devices')
    settings_window.select_section('Printers')
    settings_window.back.click()
    assert settings_window.history[settings_window.history_index] == 'Linked devices'
    settings_window.forward.click()
    assert settings_window.history[settings_window.history_index] == 'Printers'
    settings_window.query.setText('AirPlay')
    assert settings_window.history[settings_window.history_index] == 'Linked devices'
    settings_window.close()

    clipboard = ClipboardHistory(ui.app)
    ui.app.clipboard().setText('Unrecorded clipboard fixture')
    assert not clipboard.items
    clipboard.enable(True)
    ui.app.clipboard().setText('Local clipboard fixture')
    assert clipboard.items[0].value == 'Local clipboard fixture'
    secret = ui.C.QMimeData()
    secret.setText('Fixture secret')
    secret.setData('x-kde-passwordManagerHint', b'secret')
    ui.app.clipboard().setMimeData(secret)
    assert len(clipboard.items) == 1
    clipboard.items[0].copied -= 3601
    clipboard.expire()
    assert not clipboard.items
    clipboard.enable(False)
    ui.app.clipboard().clear()

    editor = TextEditor()
    source = root / 'UTF-8.txt'
    source.write_bytes(b'\xef\xbb\xbfOne Text\r\n')
    editor.open_file(str(source))
    editor.edit.moveCursor(ui.G.QTextCursor.MoveOperation.End)
    editor.edit.insertPlainText('à, ñ')
    assert editor.save()
    assert source.read_bytes() == '\ufeffOne Text\r\nà, ñ'.encode('utf-8')
    editor.close()

    batch = root / 'batch'
    batch.mkdir()
    alpha, beta = batch / 'Àudio.txt', batch / 'Bravo.txt'
    alpha.write_text('audio')
    beta.write_text('bravo')
    conflicting = batch / 'Prova 01.txt'
    conflicting.write_text('keep')
    try:
        rename_batch([alpha, beta], 'Prova')
    except FileExistsError:
        assert alpha.exists() and beta.exists() and conflicting.read_text() == 'keep'
    else:
        raise AssertionError('Bulk rename accepted an existing destination')
    rename_batch([alpha, beta], 'Épreuve')
    assert (batch / 'Épreuve 01.txt').read_text() == 'bravo'
    assert (batch / 'Épreuve 02.txt').read_text() == 'audio'

    dialog = ui.W.QWidget()
    callbacks = []
    ui.run_command(dialog, ('sleep', '10'), lambda *args: callbacks.append(args))
    dialog.deleteLater()
    QTest.qWait(100)
    assert not callbacks, 'A command callback ran after its widget was destroyed'
    from one_network import NetworkPanel, parse_scan
    wifi_scan = '\n'.join((
        r':Office\:5G:11\:22\:33\:44\:55\:66:92:WPA2',
        r'*:Office\:5G:AA\:BB\:CC\:DD\:EE\:FF:70:WPA2',
        r':Guest:00\:11\:22\:33\:44\:55:45:--',
        'invalid',
    ))
    networks = parse_scan(wifi_scan)
    assert [network.ssid for network in networks] == ['Office:5G', 'Guest']
    assert networks[0].active and networks[0].signal == 70 and networks[0].secured
    network_panel = NetworkPanel()
    network_panel.show_scan(wifi_scan.replace('*:', ':'), '')
    with patch('one_network.run_command') as command, patch.object(ui.W.QInputDialog, 'getText', return_value=('fixture-secret', True)):
        network_panel.connect_selected()
        assert command.call_args.args[1][-1] == '11:22:33:44:55:66'
        assert '--ask' in command.call_args.args[1]
        assert 'fixture-secret' not in command.call_args.args[1]
        assert command.call_args.kwargs['input_data'] == b'fixture-secret\n'
    welcome = ui.Welcome(first_run=True)
    welcome.show()
    assert ui.appearance().value('startup/welcomed', False, type=bool)
    welcome.close()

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
    settings.show()
    settings.query.setText('pantalla')
    panel = settings.display_panel
    wait_for(lambda: panel.outputs.count() > 0, 'Settings did not detect the active X11 display')
    assert not panel.apply.isEnabled()
    modes = '''Screen 0: minimum 8 x 8, current 1280 x 720, maximum 4096 x 4096
HDMI-1 connected primary 1280x720+0+0 (normal left inverted right x axis y axis)
   1280x720      60.00*+  50.00
   1024x768      60.00
DP-1 disconnected (normal left inverted right x axis y axis)
'''
    applied = []

    def apply_mode(output, mode, finish):
        applied.append((output.name, mode.resolution, mode.rate))
        finish(True)

    with patch.object(panel, 'change_mode', side_effect=apply_mode), patch.object(panel, 'refresh') as refresh:
        panel.load_outputs(modes, '')
        panel.preview_seconds = 1
        panel.modes.setCurrentIndex(2)
        panel.apply.click()
        assert panel.busy and panel.lock.isLocked()
        wait_for(lambda: not panel.busy, 'Unconfirmed resolution was not restored')
        assert applied == [('HDMI-1', '1024x768', '60.00'), ('HDMI-1', '1280x720', '60.00')]
        assert 'restored' in refresh.call_args.args[0]
        assert not panel.lock.isLocked()
        panel.load_outputs(modes, '')
        panel.modes.setCurrentIndex(2)
        panel.apply.click()
        prompt = next(box for box in panel.findChildren(ui.W.QMessageBox) if box.isVisible())
        keep = next(button for button in prompt.buttons()
                    if prompt.buttonRole(button) == ui.W.QMessageBox.ButtonRole.AcceptRole)
        keep.click()
        assert len(applied) == 3 and not panel.busy
        assert 'kept' in refresh.call_args.args[0]
    settings.close()
    keyboard = ui.KeyboardPanel()
    keyboard.show()
    wait_for(lambda: keyboard.status.text().startswith('Current layout'), 'X11 keyboard layout was not detected')
    original_layout = keyboard.layouts.currentData()
    keyboard.layouts.setCurrentIndex(keyboard.layouts.findData('es'))
    keyboard.apply.click()
    wait_for(lambda: ui.appearance().value('keyboard/layout') == 'es', 'Keyboard setting was not applied or persisted')
    if original_layout and original_layout != 'es':
        keyboard.layouts.setCurrentIndex(keyboard.layouts.findData(original_layout))
        keyboard.apply.click()
        wait_for(lambda: ui.appearance().value('keyboard/layout') == original_layout, 'Keyboard layout was not restored')
    keyboard.close()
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

    files.search.setText('test.png')
    selection = files.filter.index(0, 0, files.view.rootIndex())
    files.view.setCurrentIndex(selection)
    with patch.object(ui.W.QInputDialog, 'getText', return_value=('renamed.png', True)):
        files.rename_selection()
    renamed = root / 'renamed.png'
    wait_for(lambda: renamed.is_file() and files.operation is None, 'File rename failed')
    files.search.setText('renamed.png')
    wait_for(lambda: files.filter.rowCount(files.view.rootIndex()) == 1, 'Renamed file is missing from Files')
    files.view.setCurrentIndex(files.filter.index(0, 0, files.view.rootIndex()))
    files.stage_selection(False)
    files.travel(1)
    assert files.path == folder
    files.paste_selection()
    copied = folder / renamed.name
    wait_for(lambda: copied.is_file() and not files.transfers.busy, 'File copy failed')
    assert renamed.read_bytes() == copied.read_bytes()
    with patch.object(files.transfers, 'conflict', return_value=(False, False)) as conflict:
        files.paste_selection()
        conflict.assert_called_once()
        assert not files.transfers.busy and copied.read_bytes() == renamed.read_bytes()
    with patch.object(files.transfers, 'conflict', return_value=(True, False)):
        files.paste_selection()
        wait_for(lambda: not files.transfers.busy, 'Copy conflict resolution did not finish')
        assert (folder / f'{renamed.stem} (2){renamed.suffix}').read_bytes() == copied.read_bytes()
    files.travel(-1)
    files.search.setText('renamed.png')
    wait_for(lambda: files.filter.rowCount(files.view.rootIndex()) == 1, 'Original is missing from Files')
    files.view.setCurrentIndex(files.filter.index(0, 0, files.view.rootIndex()))
    with patch.object(ui.W.QMessageBox, 'question', return_value=ui.W.QMessageBox.StandardButton.Yes):
        files.trash_selection()
    trashed = root / 'data' / 'Trash' / 'files' / renamed.name
    wait_for(lambda: files.operation is None, 'Move to Trash did not finish')
    assert trashed.read_bytes() == copied.read_bytes() and not renamed.exists()
    files.travel(1)
    files.search.setText('renamed.png')
    wait_for(lambda: files.filter.rowCount(files.view.rootIndex()) == 1, 'Copied file is missing from Files')
    files.view.setCurrentIndex(files.filter.index(0, 0, files.view.rootIndex()))
    files.stage_selection(True)
    files.travel(-1)
    files.paste_selection()
    wait_for(lambda: not files.transfers.busy, 'Cut and paste did not finish')
    assert renamed.read_bytes() == trashed.read_bytes() and not copied.exists()
    assert files.clipboard_path() is None
    files.close()
    search.close()
    launcher.close()

print('PASS: app discovery, search, display confirmation and rollback, and native file operations.')

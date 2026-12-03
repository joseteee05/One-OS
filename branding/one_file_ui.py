"""Nonblocking transfers and removable drives for One Files."""
from collections import deque
import json
from pathlib import Path
import re
import sys
import time

from PyQt6 import QtCore as C, QtWidgets as W
from silver_glass import label, run_command, settings_text as tr

MODULES = Path(__file__).resolve().parent


class FileTransfers(W.QDialog):
    moved = C.pyqtSignal(object)

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr('File transfers', 'Transferencias de archivos'))
        self.resize(540, 300)
        layout = W.QVBoxLayout(self)
        self.rows = W.QListWidget()
        self.rows.setAccessibleName(self.windowTitle())
        layout.addWidget(self.rows, 1)
        self.status = label(role='sub')
        self.status.setTextFormat(C.Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.progress = W.QProgressBar()
        self.progress.hide()
        layout.addWidget(self.progress)
        self.cancel = W.QPushButton(tr('Cancel selected transfer', 'Cancelar transferencia seleccionada'))
        self.cancel.clicked.connect(self.cancel_selected)
        self.rows.currentItemChanged.connect(lambda *_: self.sync_cancel())
        layout.addWidget(self.cancel)
        self.queue = deque()
        self.active = None
        self.process = None
        self.cancel_requested = False
        self.sync_cancel()

    @property
    def busy(self):
        return self.process is not None or bool(self.queue)

    def sync_cancel(self):
        item = self.rows.currentItem()
        self.cancel.setEnabled(
            (bool(self.active) and item is self.active[0] and not self.cancel_requested) or any(item is pending[0] for pending in self.queue))

    def conflict(self, target):
        box = W.QMessageBox(self)
        box.setWindowTitle(tr('A file already exists', 'Ya existe un archivo'))
        box.setTextFormat(C.Qt.TextFormat.PlainText)
        box.setText(tr(f'{target.name} already exists. Keep both or skip this item?',
                       f'Ya existe {target.name}. ¿Conservar ambos u omitir este elemento?'))
        keep = box.addButton(tr('Keep both', 'Conservar ambos'), W.QMessageBox.ButtonRole.AcceptRole)
        skip = box.addButton(tr('Skip', 'Omitir'), W.QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(skip)
        box.setEscapeButton(skip)
        checkbox = W.QCheckBox(tr('Apply to the remaining conflicts', 'Aplicar al resto de conflictos'))
        box.setCheckBox(checkbox)
        box.exec()
        return box.clickedButton() is keep, checkbox.isChecked()

    def enqueue(self, sources, directory, move):
        choice = None
        added = False
        reserved = {job[2] for job in self.queue}
        if self.active:
            reserved.add(self.active[2])
        for source in sources:
            target = directory / source.name
            if target == source and move:
                continue
            if target in reserved or target.exists() or target.is_symlink():
                keep, apply_all = self.conflict(target) if choice is None else (choice, True)
                if apply_all:
                    choice = keep
                if not keep:
                    continue
                suffix = '' if source.is_dir() else source.suffix
                stem = source.name[:-len(suffix)] if suffix else source.name
                number = 2
                while target in reserved or target.exists() or target.is_symlink():
                    target = directory / f'{stem} ({number}){suffix}'
                    number += 1
            reserved.add(target)
            item = W.QListWidgetItem(f'{source.name}  ·  {tr("Queued", "En cola")}', self.rows)
            self.queue.append((item, source, target, move))
            added = True
        if added:
            self.show()
            if self.process is None:
                self.next()
        return added

    def next(self):
        if self.process is not None:
            return
        if not self.queue:
            self.progress.hide()
            self.sync_cancel()
            return
        self.active = self.queue.popleft()
        self.cancel_requested = False
        item, source, target, move = self.active
        self.rows.setCurrentItem(item)
        self.progress.show()
        self.progress.setRange(0, 0)
        self.status.setText(str(target.parent))
        self.buffer = b''
        self.started = time.monotonic()
        process = C.QProcess(self)
        self.process = process
        process.readyReadStandardOutput.connect(self.on_progress)
        process.finished.connect(lambda code, status: self.complete(code == 0 and status == C.QProcess.ExitStatus.NormalExit))
        process.errorOccurred.connect(
            lambda error: self.complete(False) if error == C.QProcess.ProcessError.FailedToStart else None)
        process.start(sys.executable, (str(MODULES / 'one_file_ops.py'), 'transfer',
                                      str(source), str(target), 'move' if move else 'copy'))
        self.sync_cancel()

    def on_progress(self):
        self.buffer += bytes(self.process.readAllStandardOutput())
        while b'\n' in self.buffer:
            line, self.buffer = self.buffer.split(b'\n', 1)
            done, total = json.loads(line)
            if total:
                self.progress.setRange(0, 1000)
                self.progress.setValue(min(1000, done * 1000 // total))
            speed = done / max(time.monotonic() - self.started, .1)
            self.status.setText(f'{C.QLocale().formattedDataSize(done)} · {C.QLocale().formattedDataSize(int(speed))}/s')

    def complete(self, success):
        if not self.process:
            return
        item, source, _, move = self.active
        error = bytes(self.process.readAllStandardError()).decode(errors='replace').strip()
        self.process.deleteLater()
        self.process = self.active = None
        if success:
            outcome = tr('Done', 'Completada')
            if move:
                self.moved.emit(source)
        elif self.cancel_requested:
            outcome = tr('Cancelled', 'Cancelada')
        else:
            outcome = tr('Failed', 'Falló')
            item.setToolTip(error)
        item.setText(f'{source.name}  ·  {outcome}')
        self.status.setText(error if not success and not self.cancel_requested else outcome)
        C.QTimer.singleShot(0, self.next)

    def cancel_selected(self):
        item = self.rows.currentItem()
        if self.active and item is self.active[0]:
            self.cancel_requested = True
            self.process.terminate()
            self.cancel.setEnabled(False)
            return
        for pending in tuple(self.queue):
            if item is pending[0]:
                self.queue.remove(pending)
                item.setText(f'{pending[1].name}  ·  {tr("Cancelled", "Cancelada")}')
                break
        self.sync_cancel()


def removable_volumes(data):
    for disk in data.get('blockdevices', ()):
        if disk['type'] != 'disk' or not (disk.get('rm') or disk.get('tran') == 'usb'):
            continue
        for volume in disk.get('children') or [disk]:
            mounts = [path for path in volume.get('mountpoints', ()) if path]
            if (not volume.get('fstype') or volume.get('fstype') in ('swap', 'crypto_LUKS')
                    or any(not path.startswith(('/media/', '/run/media/')) for path in mounts)):
                continue
            yield volume, disk, mounts


class DrivesDialog(W.QDialog):
    def __init__(self, parent, go):
        super().__init__(parent)
        self.go = go
        self.setWindowTitle(tr('External drives', 'Unidades externas'))
        self.resize(555, 310)
        layout = W.QVBoxLayout(self)
        self.drives = W.QListWidget()
        self.drives.setAccessibleName(self.windowTitle())
        layout.addWidget(self.drives, 1)
        row = W.QHBoxLayout()
        layout.addLayout(row)
        self.open_button = W.QPushButton(tr('Open', 'Abrir'))
        self.open_button.clicked.connect(self.open_drive)
        row.addWidget(self.open_button)
        self.detach = W.QPushButton(tr('Eject safely', 'Expulsar de forma segura'))
        self.detach.clicked.connect(self.eject)
        row.addWidget(self.detach)
        refresh = W.QPushButton(tr('Refresh', 'Actualizar'))
        refresh.clicked.connect(self.refresh)
        row.addWidget(refresh)
        self.info = label(role='sub')
        self.info.setTextFormat(C.Qt.TextFormat.PlainText)
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.drives.currentItemChanged.connect(lambda *_: self.sync())
        self.working = False
        self.refresh()

    def sync(self):
        item = self.drives.currentItem()
        self.open_button.setEnabled(bool(item) and not self.working)
        self.detach.setEnabled(bool(item) and not self.working and bool(item.data(C.Qt.ItemDataRole.UserRole)[2]))

    def refresh(self):
        if self.working:
            return
        self.working = True
        self.sync()

        def done(data, ok):
            self.working = False
            self.drives.clear()
            for volume, disk, mounts in removable_volumes(json.loads(data)) if ok else ():
                name = volume.get('label') or volume['path']
                description = mounts[0] if mounts else tr('Unmounted', 'Desmontada')
                item = W.QListWidgetItem(f'{name}  ·  {volume["size"]}  ·  {description}', self.drives)
                item.setData(C.Qt.ItemDataRole.UserRole, (volume['path'], disk['path'], mounts))
            self.drives.setCurrentRow(0)
            self.info.setText('' if self.drives.count() else tr('No compatible drives found.', 'No se encontraron unidades compatibles.'))
            self.sync()

        run_command(self, ('lsblk', '--json', '--paths', '-o', 'PATH,TYPE,RM,TRAN,SIZE,LABEL,FSTYPE,MOUNTPOINTS'),
                    done, timeout=8000)

    def open_drive(self):
        volume, _, mounts = self.drives.currentItem().data(C.Qt.ItemDataRole.UserRole)
        if mounts:
            if self.go(Path(mounts[0])):
                self.accept()
            return

        def mounted(text, success):
            match = re.search(r' at (/.+?)\.?$', text)
            if success and match and self.go(Path(match[1])):
                self.accept()
            else:
                self.info.setText(text)
                self.sync()

        self.command('mount', volume, mounted)

    def eject(self):
        volume, _, _ = self.drives.currentItem().data(C.Qt.ItemDataRole.UserRole)

        def unmounted(text, success):
            if success:
                self.go(Path.home())
                self.refresh()
            else:
                self.info.setText(text or tr('The volume may be in use.', 'La unidad puede estar en uso.'))
                self.sync()

        self.command('unmount', volume, unmounted)

    def command(self, operation, device, callback):
        self.working = True
        self.sync()

        def done(text, success):
            self.working = False
            callback(text, success)

        run_command(self, ('udisksctl', operation, '-b', device, '--no-user-interaction'), done, timeout=20000)

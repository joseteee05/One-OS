"""One OS print queue and direct printing through the local CUPS service."""

from pathlib import Path
import re
import shutil

from PyQt6 import QtCore as C, QtWidgets as W
from one_maintenance_ui import action, message
from silver_glass import run_command, settings_text as tr


PRINTABLE = frozenset({'.pdf', '.txt', '.png', '.jpeg', '.jpg', '.ps'})


def can_print(path):
    return bool(path and path.suffix.casefold() in PRINTABLE and path.is_file())


def printers_from(output):
    return re.findall(r'^printer (\S+) ', output, re.MULTILINE)


def install_printing():
    setup = '/usr/lib/oneos/setup-services'
    C.QProcess.startDetached('pkexec', [setup, 'printing'])


def print_file(parent, path):
    path = Path(path).absolute()
    if not can_print(path):
        return
    dialog = W.QDialog(parent)
    dialog.setWindowTitle(tr('Print document', 'Imprimir documento'))
    form = W.QFormLayout(dialog)
    filename = W.QLabel(path.name)
    filename.setTextFormat(C.Qt.TextFormat.PlainText)
    form.addRow(filename)
    destination = W.QComboBox()
    form.addRow(tr('Printer', 'Impresora'), destination)
    copies = W.QSpinBox(minimum=1, maximum=99)
    form.addRow(tr('Copies', 'Copias'), copies)
    status = message(form, tr('Looking for printers…', 'Buscando impresoras…'))
    buttons = W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Cancel)
    send = buttons.addButton(tr('Print', 'Imprimir'), W.QDialogButtonBox.ButtonRole.ActionRole)
    send.setObjectName('primary')
    send.setEnabled(False)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)

    def loaded(output, success):
        names = printers_from(output) if success else []
        destination.addItems(names)
        default = re.search(r'^system default destination: (\S+)', output, re.MULTILINE)
        if default and default[1] in names:
            destination.setCurrentText(default[1])
        status.setText('' if names else tr('Add a printer in Settings → Printers & Scanners.',
                                           'Añade una impresora en Ajustes → Impresoras y escáneres.'))
        send.setEnabled(bool(names))

    def completed(output, success):
        if success:
            dialog.accept()
        else:
            status.setText(output or tr('CUPS did not accept the job.', 'CUPS no aceptó el trabajo.'))
            send.setEnabled(True)
            buttons.button(W.QDialogButtonBox.StandardButton.Cancel).setEnabled(True)

    def submit():
        send.setEnabled(False)
        buttons.button(W.QDialogButtonBox.StandardButton.Cancel).setEnabled(False)
        status.setText(tr('Sending document…', 'Enviando documento…'))
        run_command(dialog, ('lp', '-d', destination.currentText(), '-n', str(copies.value()), '--', str(path)),
                    completed, timeout=30000)

    send.clicked.connect(submit)
    run_command(dialog, ('lpstat', '-p', '-d'), loaded, timeout=5000)
    dialog.exec()


class PrinterQueue(W.QWidget):
    def __init__(self):
        super().__init__()
        layout = W.QVBoxLayout(self)
        self.status = message(layout, '')
        self.devices = W.QComboBox()
        self.devices.setAccessibleName(tr('Configured printers', 'Impresoras configuradas'))
        layout.addWidget(self.devices)
        device_actions = W.QHBoxLayout()
        self.default = action(device_actions, tr('Set as default', 'Usar como predeterminada'), self.set_default)
        self.manage = action(device_actions, tr('Add or manage printers…', 'Añadir o gestionar impresoras…'), self.manage_printers)
        self.manage.setEnabled(bool(shutil.which('system-config-printer')))
        layout.addLayout(device_actions)
        self.jobs = W.QListWidget()
        self.jobs.setAccessibleName(tr('Active print queue', 'Cola de impresión activa'))
        self.jobs.setMaximumHeight(150)
        self.jobs.currentRowChanged.connect(lambda _: self.cancel.setEnabled(self.jobs.currentItem() is not None))
        layout.addWidget(self.jobs)
        job_actions = W.QHBoxLayout()
        action(job_actions, tr('Refresh queue', 'Actualizar cola'), self.refresh)
        self.cancel = action(job_actions, tr('Cancel selected job', 'Cancelar trabajo seleccionado'), self.cancel_job)
        layout.addLayout(job_actions)
        self.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        run_command(self, ('lpstat', '-p', '-d', '-o'), self.loaded, timeout=5000)

    def loaded(self, output, success):
        self.manage.setEnabled(bool(shutil.which('system-config-printer')))
        if not success and not output:
            self.status.setText(tr('Printing service is unavailable.', 'El servicio de impresión no está disponible.'))
            return
        current = self.devices.currentText()
        self.devices.clear()
        self.devices.addItems(printers_from(output))
        if self.devices.findText(current) >= 0:
            self.devices.setCurrentText(current)
        self.default.setEnabled(self.devices.count() > 0)
        default = re.search(r'^system default destination: (\S+)', output, re.MULTILINE)
        self.status.setText(tr(f'Default printer · {default[1]}', f'Impresora predeterminada · {default[1]}')
                            if default else tr('Select a printer or add one.', 'Selecciona una impresora o añade una.'))
        self.jobs.clear()
        for line in output.splitlines():
            fields = line.split()
            if fields and re.fullmatch(r'\S+-\d+', fields[0]):
                item = W.QListWidgetItem(' · '.join(fields[:3]), self.jobs)
                item.setData(C.Qt.ItemDataRole.UserRole, fields[0])
        self.cancel.setEnabled(False)

    def maintain(self, command):
        def result(output, success):
            if success:
                self.refresh()
            else:
                self.status.setText(output or tr('CUPS did not apply the change.', 'CUPS no aplicó el cambio.'))
        run_command(self, command, result, timeout=5000)

    def set_default(self):
        if self.devices.currentText():
            self.maintain(('lpoptions', '-d', self.devices.currentText()))

    def cancel_job(self):
        item = self.jobs.currentItem()
        if item:
            self.maintain(('cancel', item.data(C.Qt.ItemDataRole.UserRole)))

    def manage_printers(self):
        C.QProcess.startDetached('system-config-printer', [])

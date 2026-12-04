"""Qt storefront for configured Debian and Flatpak sources."""
from html import escape
import json
from pathlib import Path
import re
import shutil

from gi.repository import Gio, GLib
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

from one_system import store_command
from silver_glass import feature_banner, label, one_icon, run_command, settings_text as tr


COLLECTIONS = {
    ('Productivity', 'Productividad'): ('libreoffice', 'thunderbird', 'keepassxc'),
    ('Web & communication', 'Internet y comunicación'): ('firefox-esr', 'chromium', 'telegram-desktop'),
    ('Design & photography', 'Diseño y fotografía'): ('gimp', 'krita', 'inkscape', 'blender'),
    ('Audio & video', 'Audio y vídeo'): ('vlc', 'audacity', 'obs-studio', 'kdenlive', 'handbrake'),
    ('Development', 'Desarrollo'): ('geany', 'git-cola', 'meld'),
    ('Learning & games', 'Educación y juegos'): ('stellarium', 'gcompris-qt', '0ad', 'lutris'),
    ('Utilities', 'Herramientas'): ('filelight', 'kdeconnect', 'gparted'),
}
APP_TITLES = {
    'libreoffice': ('LibreOffice', 'x-office-document'),
    'thunderbird': ('Thunderbird', 'internet-mail'),
    'keepassxc': ('KeePassXC', 'dialog-password'),
    'firefox-esr': ('Firefox ESR', 'internet-web-browser'),
    'chromium': ('Chromium', 'internet-web-browser'),
    'telegram-desktop': ('Telegram Desktop', 'internet-chat'),
    'gimp': ('GIMP', 'applications-graphics'),
    'krita': ('Krita', 'applications-graphics'),
    'inkscape': ('Inkscape', 'applications-graphics'),
    'blender': ('Blender', 'applications-graphics'),
    'vlc': ('VLC', 'multimedia-player'),
    'audacity': ('Audacity', 'audio-x-generic'),
    'obs-studio': ('OBS Studio', 'video-display'),
    'kdenlive': ('Kdenlive', 'video-x-generic'),
    'handbrake': ('HandBrake', 'video-x-generic'),
    'geany': ('Geany', 'applications-development'),
    'git-cola': ('Git Cola', 'applications-development'),
    'meld': ('Meld', 'applications-development'),
    'stellarium': ('Stellarium', 'applications-science'),
    'gcompris-qt': ('GCompris', 'applications-education'),
    '0ad': ('0 A.D.', 'applications-games'),
    'lutris': ('Lutris', 'applications-games'),
    'filelight': ('Filelight', 'drive-harddisk'),
    'kdeconnect': ('KDE Connect', 'phone'),
    'gparted': ('GParted', 'drive-harddisk'),
}
APT_ID = re.compile(r'[a-z0-9][a-z0-9+.-]+(?::[a-z0-9-]+)?')
FLATPAK_ID = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]*\.[A-Za-z0-9_-]+')
REMOTE_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*')


def deb_records(output):
    for paragraph in output.split('\n\n'):
        fields = {}
        key = None
        for line in paragraph.splitlines():
            if line.startswith(' ') and key:
                value = line[1:]
                fields[key] += '\n' + ('' if value == '.' else value)
            else:
                key, sep, value = line.partition(': ')
                if sep:
                    fields[key] = value
        if APT_ID.fullmatch(fields.get('Package', '')):
            yield fields


def size_label(value, multiple=1):
    if value and value.isdecimal():
        return C.QLocale().formattedDataSize(int(value) * multiple)
    return tr('Unavailable from this source', 'No disponible en esta fuente')


class Store(W.QWidget):
    def __init__(self):
        super().__init__()
        self.selected = None
        self.process = None
        self.revision = 0
        self.detail_revision = 0

        data = Path(C.QStandardPaths.writableLocation(C.QStandardPaths.StandardLocation.AppLocalDataLocation))
        self.history_path = data / 'one-store-history.json'
        self.lock = C.QLockFile(str(data / 'one-store.lock'))
        self.lock.setStaleLockTime(0)
        self.history = self.load_history()

        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(feature_banner('One Store', 'store', tr('System packages and Flatpak',
                                                               'Paquetes del sistema y Flatpak')))

        toolbar = W.QFrame(objectName='toolbarSurface')
        bar = W.QHBoxLayout(toolbar)
        bar.setContentsMargins(8, 6, 8, 6)
        self.view = W.QComboBox()
        for title, key in ((tr('Discover', 'Explorar'), 'catalog'), (tr('Search', 'Buscar'), 'search'),
                           (tr('Library', 'Biblioteca'), 'library'), (tr('Activity', 'Actividad'), 'activity')):
            self.view.addItem(title, key)
        self.source = W.QComboBox()
        self.source.addItem(tr('System packages', 'Paquetes del sistema'), 'apt')
        self.source.addItem('Flatpak', 'flatpak')
        self.category = W.QComboBox()
        for names, packages in COLLECTIONS.items():
            self.category.addItem(tr(*names), packages)
        self.query = W.QLineEdit(placeholderText=tr('Find a package or application', 'Buscar un paquete o aplicación'))
        self.query.setClearButtonEnabled(True)
        self.sources_button = W.QPushButton(tr('Sources', 'Fuentes'))
        self.sources_button.clicked.connect(self.sources)
        bar.addWidget(self.view)
        bar.addWidget(self.source)
        bar.addWidget(self.category, 1)
        bar.addWidget(self.query, 1)
        bar.addWidget(self.sources_button)
        layout.addWidget(toolbar)

        split = W.QSplitter()
        split.setChildrenCollapsible(False)
        self.results = W.QListWidget(objectName='storeList')
        self.results.setAccessibleName(tr('Applications', 'Aplicaciones'))
        self.results.setMinimumWidth(238)
        self.results.setIconSize(C.QSize(33, 33))
        result_panel = W.QFrame(objectName='contentWell')
        result_box = W.QVBoxLayout(result_panel)
        result_box.setContentsMargins(9, 9, 9, 9)
        result_box.addWidget(label(tr('Applications', 'Aplicaciones'), 'widgetTitle'))
        result_box.addWidget(self.results, 1)
        split.addWidget(result_panel)
        self.detail = W.QTextBrowser()
        self.detail.setOpenExternalLinks(False)
        self.detail.setPlaceholderText(tr('Select an application to see its details.',
                                          'Selecciona una aplicación para ver sus detalles.'))
        self.detail.document().setDocumentMargin(14)
        split.addWidget(self.detail)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 2)
        layout.addWidget(split, 1)

        footer = W.QFrame(objectName='footerSurface')
        buttons = W.QHBoxLayout(footer)
        buttons.setContentsMargins(8, 6, 8, 6)
        for key, title in (
            ('install', tr('Install', 'Instalar')), ('open', tr('Open', 'Abrir')),
            ('update', tr('Update', 'Actualizar')), ('remove', tr('Uninstall', 'Desinstalar')),
        ):
            button = W.QPushButton(title)
            button.setObjectName('primary' if key == 'install' else key)
            button.setProperty('operation', key)
            button.clicked.connect(lambda _checked=False, action=key: self.activate(action))
            button.hide()
            buttons.addWidget(button)
        buttons.addStretch()
        importer = W.QPushButton(tr('Open package file…', 'Abrir archivo de paquete…'))
        importer.clicked.connect(self.import_file)
        buttons.addWidget(importer)
        discover = store_command()
        if discover:
            alternative = W.QPushButton('KDE Discover')
            alternative.clicked.connect(lambda: C.QProcess.startDetached(discover[0], []))
            buttons.addWidget(alternative)
        layout.addWidget(footer)

        self.progress = W.QProgressBar()
        self.progress.hide()
        progress_row = W.QHBoxLayout()
        progress_row.addWidget(self.progress, 1)
        self.cancel = W.QPushButton(tr('Cancel', 'Cancelar'))
        self.cancel.hide()
        self.cancel.clicked.connect(self.cancel_download)
        progress_row.addWidget(self.cancel)
        layout.addLayout(progress_row)
        self.status = label(role='sub')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.debounce = C.QTimer(self, interval=300, singleShot=True)
        self.debounce.timeout.connect(self.refresh)
        self.query.textChanged.connect(self.search_changed)
        self.query.returnPressed.connect(self.refresh)
        self.view.currentIndexChanged.connect(self.refresh)
        self.source.currentIndexChanged.connect(self.refresh)
        self.category.currentIndexChanged.connect(self.refresh)
        self.results.currentItemChanged.connect(self.show_details)
        self.refresh()

    def search_changed(self, value):
        if value.strip() and self.view.currentData() != 'search':
            with C.QSignalBlocker(self.view):
                self.view.setCurrentIndex(self.view.findData('search'))
            self.sync_navigation()
        self.debounce.start()

    def sync_navigation(self):
        view = self.view.currentData()
        self.category.setVisible(view == 'catalog' and self.source.currentData() == 'apt')
        self.source.setVisible(view != 'activity')
        self.query.setVisible(view in ('search', 'catalog'))

    def refresh(self):
        self.debounce.stop()
        self.sync_navigation()
        self.revision += 1
        revision = self.revision
        self.results.clear()
        self.detail.clear()
        self.actions()
        source, view = self.source.currentData(), self.view.currentData()
        if view == 'activity':
            for item in reversed(self.history):
                row = W.QListWidgetItem(f"{item['package']} · {item['action']}")
                row.setData(C.Qt.ItemDataRole.UserRole, item)
                self.results.addItem(row)
            if not self.history:
                self.detail.setPlainText(tr('Store transactions will appear here.', 'Aquí aparecerán las operaciones de la tienda.'))
            return
        self.set_status(tr('Reading source…', 'Consultando fuente…'))
        if view == 'catalog' and source == 'apt':
            command = ('apt-cache', 'show', '--no-all-versions', *self.category.currentData())
            parse = lambda output: [(record['Package'], record['Package'], '') for record in deb_records(output)]
        elif view == 'library' and source == 'apt':
            command = ('dpkg-query', '-W', '-f=${db:Status-Abbrev}\t${binary:Package}\n')
            parse = lambda output: [(name, name, '') for state, name in tsv(output, 2) if state.startswith('ii')]
        elif source == 'apt':
            query = self.query.text().strip()
            if not query:
                self.set_status('')
                self.describe(tr('Find a system package', 'Busca un paquete del sistema'),
                              tr('Enter a package or application name above.', 'Escribe arriba el nombre de un paquete o una aplicación.'))
                return
            command = ('apt-cache', 'search', '--names-only', '--', re.escape(query[:120]))
            parse = lambda output: [(name, name, '') for name, sep, _ in (line.partition(' - ') for line in output.splitlines()) if sep]
        elif view == 'library':
            command = ('flatpak', 'list', '--app', '--columns=application,name,origin,installation')
            parse = lambda output: [(app, name, f'{remote}\t{scope}') for app, name, remote, scope in tsv(output, 4)]
        elif view == 'catalog':
            self.set_status('')
            self.describe(tr('Explore Flatpak', 'Explora Flatpak'),
                          tr('Enter an application name or choose Search.', 'Escribe el nombre de una aplicación o elige Buscar.'))
            return
        else:
            query = self.query.text().strip()
            if not query:
                self.set_status('')
                self.describe(tr('Find a Flatpak application', 'Busca una aplicación de Flatpak'),
                              tr('Enter an application name in the search field.', 'Escribe el nombre de una aplicación en el buscador.'))
                return
            command = ('flatpak', 'search', '--user', '--columns=application,name,remotes', '--', query[:120])
            parse = lambda output: [(app, name, remote) for app, name, remotes in tsv(output, 3) for remote in remotes.split(',')]

        def displayed(output, success):
            if revision != self.revision:
                return
            valid = APT_ID if source == 'apt' else FLATPAK_ID
            seen = set()
            for package, name, origin in parse(output) if success else ():
                if len(seen) == 300:
                    break
                if not valid.fullmatch(package) or (package, origin) in seen:
                    continue
                seen.add((package, origin))
                title, fallback = APP_TITLES.get(package, (name, 'application-x-executable'))
                icon = G.QIcon.fromTheme(package, one_icon(fallback))
                remote = origin.split(maxsplit=1)[0] if origin.strip() else ''
                row = W.QListWidgetItem(icon, title + (f'   ·   {remote}' if remote else ''))
                row.setToolTip(package)
                row.setData(C.Qt.ItemDataRole.UserRole, (source, package, origin))
                self.results.addItem(row)
            if seen:
                self.set_status(tr(f'{len(seen)} displayed', f'{len(seen)} resultados visibles'))
                self.results.setCurrentRow(0)
            elif success:
                self.set_status('')
                if view == 'catalog':
                    self.describe(tr('Empty collection', 'Colección vacía'),
                                  tr('Try a different collection or check the available sources.',
                                     'Prueba otra colección o consulta las fuentes disponibles.'))
                elif view == 'library':
                    self.describe(tr('Empty library', 'Biblioteca vacía'),
                                  tr('Applications installed from this source appear here.',
                                     'Aquí aparecen las aplicaciones instaladas desde esta fuente.'))
                else:
                    self.describe(tr('No matches', 'Sin resultados'),
                                  tr('Try a different term or source.', 'Prueba otro término u otra fuente.'))
            else:
                self.set_status('')
                self.describe(tr('Source unavailable', 'Fuente no disponible'), output or
                              tr('Check the configuration from Sources.', 'Comprueba la configuración desde Fuentes.'))
        run_command(self, command, displayed, 30000)

    def show_details(self, current, _previous):
        self.selected = None
        self.detail_revision += 1
        revision = self.detail_revision
        self.actions()
        self.detail.clear()
        if not current:
            return
        item = current.data(C.Qt.ItemDataRole.UserRole)
        if isinstance(item, dict):
            self.detail.setPlainText(f"{item['time']}\n{item['package']} · {item['action']}\n{item['result']}")
            return
        source, package, origin = item
        self.describe(package)
        if source == 'apt':
            def apt_details(output, success):
                if revision != self.detail_revision:
                    return
                record = next(deb_records(output), {}) if success else {}
                overview = [
                    tr('Source   Configured APT repositories', 'Fuente   Repositorios APT configurados'),
                    tr('Version   ', 'Versión   ') + record.get('Version', '—'),
                    tr('Maintainer   ', 'Responsable   ') + record.get('Maintainer', '—'),
                    tr('Download   ', 'Descarga   ') + size_label(record.get('Size')),
                    tr('Installed size   ', 'Tamaño instalado   ') + size_label(record.get('Installed-Size'), 1024),
                    tr('Architecture   ', 'Arquitectura   ') + record.get('Architecture', '—'),
                    record.get('Homepage', ''),
                    record.get('Description', record.get('Description-en', '')),
                ]
                self.describe(APP_TITLES.get(package, (package,))[0], *overview)

                def installed(status, present):
                    if revision != self.detail_revision:
                        return
                    is_installed = present and status.startswith('ii')
                    protected = status.split('\t')[1:] if is_installed else ()
                    can_manage = (package.split(':')[0] != 'oneos-desktop' and bool(record) and record.get('Essential') != 'yes'
                                  and record.get('Protected') != 'yes'
                                  and record.get('Priority') == 'optional'
                                  and not any(value in ('yes', 'required', 'important') for value in protected))
                    self.selected = (source, package, '', is_installed, can_manage)
                    self.actions()
                run_command(self, ('dpkg-query', '-W', '-f=${db:Status-Abbrev}\t${Essential}\t${Protected}\t${Priority}', '--', package), installed)
            run_command(self, ('apt-cache', 'show', '--no-all-versions', '--', package), apt_details)
            return

        remote, _, scope = origin.partition('\t')
        if not REMOTE_ID.fullmatch(remote) or scope not in ('', 'user', 'system'):
            return
        flag = '--system' if scope == 'system' else '--user'

        def flatpak_details(output, success):
            if revision != self.detail_revision:
                return
            installed = bool(scope)
            self.describe(package, f'Flatpak · {remote}', output or
                          ('' if success else tr('Metadata unavailable.', 'Metadatos no disponibles.')))
            self.selected = (source, package, origin, installed, True)
            self.actions()

        def identify(install_output, present):
            if revision != self.detail_revision:
                return
            if present:
                self.selected = (source, package, f'{remote}\tuser', True, True)
                self.describe(package, install_output)
                self.actions()
            else:
                run_command(self, ('flatpak', 'remote-info', '--', remote, package), flatpak_details, 20000)

        if scope:
            run_command(self, ('flatpak', 'info', flag, '--', package), flatpak_details)
        else:
            run_command(self, ('flatpak', 'info', '--user', '--', package), identify)

    def describe(self, title, *paragraphs):
        details = ''.join('<p>' + escape(text).replace('\n', '<br>') + '</p>' for text in paragraphs if text)
        self.detail.setHtml(f'<h2>{escape(title)}</h2>{details}')

    def actions(self):
        for button in self.findChildren(W.QPushButton):
            action = button.property('operation')
            if not action:
                continue
            visible = False
            if self.selected and self.process is None:
                source, _, _, installed, manageable = self.selected
                backend = shutil.which('pkcon' if source == 'apt' else 'flatpak')
                visible = bool(installed and action == 'open' or backend and manageable
                               and (action == 'install' and not installed or action in ('update', 'remove') and installed))
            button.setVisible(visible)

    def activate(self, action):
        if not self.selected:
            return
        source, package, origin, installed, manageable = self.selected
        if action == 'open':
            self.open_app(source, package, origin)
            return
        if not manageable or (action == 'install') == installed:
            return
        if source == 'apt':
            if action == 'remove':
                def checked(output, success):
                    removals = re.findall(r'^Remv (\S+)', output, re.M)
                    if not success or removals != [package]:
                        self.set_status(tr('Removal would affect other packages or could not be verified.',
                                           'La desinstalación afectaría a otros paquetes o no pudo verificarse.'))
                        return
                    self.confirm_and_start(package, action, ('pkcon', '--plain', '--noninteractive', 'remove', package))

                def desktop_package(output, success):
                    if success and any(path.startswith('/usr/share/applications/') and path.endswith('.desktop')
                                       for path in output.splitlines()):
                        run_command(self, ('apt-get', '--simulate', 'remove', '--', package), checked, 15000)
                    else:
                        self.set_status(tr('Remove only desktop application packages from One Store.',
                                           'One Store solo desinstala paquetes de aplicaciones de escritorio.'))
                run_command(self, ('dpkg-query', '-L', '--', package), desktop_package)
                return
            command = ('pkcon', '--plain', '--noninteractive', action, package)
        else:
            remote, _, scope = origin.partition('\t')
            flag = '--system' if scope == 'system' else '--user'
            if action == 'install':
                command = ('flatpak', 'install', '--user', '--noninteractive', '--or-update', '--', remote, package)
            else:
                verb = 'uninstall' if action == 'remove' else action
                command = ('flatpak', verb, flag, '--noninteractive', '--', package)
        self.confirm_and_start(package, action, command)

    def open_app(self, source, package, origin):
        if source == 'flatpak':
            flag = '--system' if origin.endswith('\tsystem') else '--user'
            launched = C.QProcess.startDetached('flatpak', ['run', flag, '--', package])[0]
            if not launched:
                self.set_status(tr('The application could not start.', 'La aplicación no pudo abrirse.'))
            return

        def files(output, success):
            if success:
                for path in output.splitlines():
                    if path.startswith('/usr/share/applications/') and path.endswith('.desktop'):
                        app = Gio.DesktopAppInfo.new_from_filename(path)
                        if app and app.should_show():
                            try:
                                app.launch([], None)
                                return
                            except GLib.Error as error:
                                self.set_status(str(error))
                                return
            self.set_status(tr('This package has no launchable desktop application.',
                               'Este paquete no tiene una aplicación de escritorio para abrir.'))
        run_command(self, ('dpkg-query', '-L', '--', package), files)

    def sources(self):
        dialog = W.QDialog(self)
        dialog.setWindowTitle(tr('Software sources', 'Fuentes de software'))
        dialog.resize(580, 380)
        body = W.QVBoxLayout(dialog)
        body.addWidget(label(tr('Configured sources', 'Fuentes configuradas'), 'heading'))
        output = W.QPlainTextEdit(readOnly=True)
        body.addWidget(output)
        if shutil.which('pkcon'):
            refresh = W.QPushButton(tr('Refresh system package index', 'Actualizar el índice de paquetes del sistema'))
            body.addWidget(refresh)

            def update_index():
                dialog.accept()
                self.confirm_and_start(tr('System packages', 'Paquetes del sistema'), 'refresh', ('pkcon', '--plain', '--noninteractive', 'refresh', 'force'))
            refresh.clicked.connect(update_index)
        if shutil.which('apt-cache'):
            run_command(output, ('apt-cache', 'policy'), lambda value, _ok: output.appendPlainText('APT\n' + value))

        def flatpak_sources(value, _ok):
            output.appendPlainText('Flatpak\n' + (value or tr('No remotes', 'Sin fuentes')))
        run_command(output, ('flatpak', 'remotes', '--show-details'), flatpak_sources)
        if shutil.which('flatpak'):
            add = W.QPushButton(tr('Enable Flathub for this user', 'Activar Flathub para este usuario'))
            body.addWidget(add)
            def enable():
                dialog.accept()
                self.confirm_and_start('Flathub', 'remote-add',
                                       ('flatpak', 'remote-add', '--user', '--if-not-exists', 'flathub',
                                        'https://flathub.org/repo/flathub.flatpakrepo'))
            add.clicked.connect(enable)
        dialog.exec()

    def import_file(self):
        filters = []
        if shutil.which('pkcon'):
            filters.append(tr('System packages (*.deb)', 'Paquetes del sistema (*.deb)'))
        if shutil.which('flatpak'):
            filters.append('Flatpak (*.flatpak *.flatpakref)')
        if not filters:
            self.set_status(tr('No compatible package service is available.', 'No hay un servicio de paquetes compatible.'))
            return
        path, _ = W.QFileDialog.getOpenFileName(self, tr('Open package file', 'Abrir paquete'), '', ';;'.join(filters))
        if not path:
            return
        path = str(Path(path).resolve())
        suffix = Path(path).suffix.lower()
        if suffix == '.deb' and shutil.which('pkcon'):
            command = ('pkcon', '--plain', '--noninteractive', 'install-local', path)
        elif suffix in ('.flatpak', '.flatpakref') and shutil.which('flatpak'):
            kind = '--bundle' if suffix == '.flatpak' else '--from'
            command = ('flatpak', 'install', '--user', '--noninteractive', kind, '--', path)
        else:
            return
        self.confirm_and_start(Path(path).name, 'install', command, local=True)

    def confirm_and_start(self, package, action, command, local=False):
        if self.process is not None:
            self.set_status(tr('A transaction is already running.', 'Ya hay una operación en curso.'))
            return
        titles = {'install': tr('Install', 'Instalar'), 'remove': tr('Uninstall', 'Desinstalar'),
                  'update': tr('Update', 'Actualizar'), 'remote-add': tr('Enable', 'Activar'),
                  'refresh': tr('Refresh package index', 'Actualizar índice de paquetes')}
        title = f'{titles[action]} · {package}'
        message = tr('Your package service will check permissions and dependencies.',
                     'El servicio de paquetes comprobará los permisos y las dependencias.')
        if local:
            message = tr('Continue only if you trust the source of this file.',
                         'Continúa solo si confías en el origen de este archivo.')
        if W.QMessageBox.question(self, title, message) == W.QMessageBox.StandardButton.Yes:
            self.start(package, action, command)

    def start(self, package, action, command):
        try:
            self.history_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            self.set_status(str(error))
            return
        if not self.lock.tryLock():
            self.set_status(tr('One Store is already changing software in another window.',
                               'One Store ya está cambiando software en otra ventana.'))
            return
        self.history = self.load_history()
        self.process = C.QProcess(self)
        self.process.setProcessChannelMode(C.QProcess.ProcessChannelMode.MergedChannels)
        environment = C.QProcessEnvironment.systemEnvironment()
        environment.insert('LC_ALL', 'C.UTF-8')
        self.process.setProcessEnvironment(environment)
        self.tail = ''
        self.cancelled = False
        self.cancel.setEnabled(True)
        self.cancel.setVisible(command[0] == 'flatpak' and action in ('install', 'update'))
        self.progress.setRange(0, 0)
        self.progress.show()
        self.status.setText(f'{package} · {action}')
        self.actions()

        def read():
            chunk = bytes(self.process.readAll()).decode(errors='replace')
            self.tail = (self.tail + chunk)[-8192:]
            matches = re.findall(r'(?:Percentage:\s*(\d{1,3})|\b(\d{1,3})%)', self.tail)
            if matches:
                value = int(next(number for number in matches[-1] if number))
                if 0 <= value <= 100:
                    self.progress.setRange(0, 100)
                    self.progress.setValue(value)

        def finish(success):
            if self.process is None:
                return
            read()
            result = self.tail.strip() or ('' if success else self.process.errorString())
            self.process.deleteLater()
            self.process = None
            self.progress.hide()
            self.cancel.hide()
            state = (tr('Completed', 'Completado') if success else
                     tr('Interrupted', 'Interrumpido') if self.cancelled else tr('Failed', 'Error'))
            self.history.append({'time': C.QDateTime.currentDateTime().toString(C.Qt.DateFormat.ISODate),
                                 'package': package, 'action': action, 'result': f'{state}\n\n{result}'})
            record = C.QSaveFile(str(self.history_path))
            if record.open(C.QIODevice.OpenModeFlag.WriteOnly):
                record.write(json.dumps(self.history[-80:], ensure_ascii=False).encode())
                record.commit()
            self.lock.unlock()
            summary = f'{package} · {state}'
            self.view.setCurrentIndex(self.view.findData('activity'))
            self.refresh()
            self.results.setCurrentRow(0)
            self.status.setText(summary)
            self.actions()

        self.process.readyRead.connect(read)
        self.process.finished.connect(lambda code, status: finish(code == 0 and status == C.QProcess.ExitStatus.NormalExit))
        self.process.errorOccurred.connect(
            lambda error: finish(False) if error == C.QProcess.ProcessError.FailedToStart else None)
        self.process.start(command[0], list(command[1:]))

    def cancel_download(self):
        if self.process is not None and not self.cancel.isHidden():
            self.cancelled = True
            self.cancel.setEnabled(False)
            self.status.setText(tr('Requesting cancellation…', 'Solicitando cancelación…'))
            self.process.terminate()

    def set_status(self, value):
        if self.process is None:
            self.status.setText(value[:520])

    def load_history(self):
        try:
            data = json.loads(self.history_path.read_text())
            keys = ('time', 'package', 'action', 'result')
            return [item for item in data if isinstance(item, dict) and
                    all(isinstance(item.get(key), str) for key in keys)][-80:]
        except (OSError, ValueError, TypeError):
            return []


def tsv(output, columns):
    for line in output.splitlines():
        fields = [field.strip() for field in line.split('\t')]
        if len(fields) == columns:
            yield fields

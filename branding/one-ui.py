#!/usr/bin/env python3
"""One UI native applications using Qt Widgets, with real local system operations."""
import sys, os, shutil, subprocess, pathlib, datetime, platform, ast, operator, re, stat
import json, unicodedata
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from gi.repository import Gio, GLib
from one_daily_ui import WifiProfiles, application_volume, preferences_combo
from one_display import DisplayPanel
from one_maintenance_ui import RecoveryPanel, UpdatePanel, portable_preferences
from one_file_ui import DrivesDialog, FileTransfers
from one_network import NetworkPanel
from one_productivity import Calculator, Calendar, Clock, Help, Monitor, Notes, Tasks
from one_settings_pages import SECTIONS, SystemPages, audio_devices, brightness_panel, pending_button, system_output
from one_radios import RadioToggle
from one_print import can_print, print_file
from one_sounds import NOTIFICATION_CHOICES, SoundPlayer
from one_text import TextEditor
from one_system import KeyboardPanel, installer_command, launch_installer
from silver_glass import (GlassArtwork, ONE_BROWSER_DESKTOP, ToggleSwitch, appearance, appearance_mode, apply_palette,
                          asset, build_label, dark_appearance, feature_banner, graphics_profile, icon_variant,
                          label, one_browser_icon, one_icon, read_command,
                          run_command, settings_text, tile_icon, wallpaper_path, watch_palette, watch_settings)
P=pathlib.Path
home=P.home()
def run(*args):
 if shutil.which(args[0]): return subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def output(*args):
 try: return subprocess.check_output(args,stderr=subprocess.DEVNULL,timeout=2,text=True).strip()
 except (OSError,subprocess.SubprocessError): return ''
def openfile(path): return G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(str(path)))
def kcm(name): run('systemsettings',name)
app=W.QApplication(sys.argv)
app.setApplicationName('One UI')
watch_palette(app)
class Window(W.QMainWindow):
 def __init__(self, title, size=(960, 650), glass=False, heading=True):
  super().__init__()
  self.setWindowTitle(title)
  frame = W.QFrame(objectName='windowSurface') if glass else W.QWidget()
  self.setCentralWidget(frame)
  self.outer = W.QVBoxLayout(frame)
  self.outer.setContentsMargins(16, 11, 16, 13)
  self.outer.setSpacing(9)
  if heading:
   self.outer.addWidget(label(title, 'heading'))
  self.resize(*size)

 def button(self,layout,text,fn):
  b=W.QPushButton(text);b.clicked.connect(fn);layout.addWidget(b);return b
 def card(self,layout,title):
  f=W.QFrame();f.setObjectName('card');v=W.QVBoxLayout(f);v.setContentsMargins(18,16,18,16);v.addWidget(label(title, 'widgetTitle'));layout.addWidget(f);return v
class DirectoryFilter(C.QSortFilterProxyModel):
 def __init__(self, model):
  super().__init__(model)
  self.setSourceModel(model)
  self.setFilterCaseSensitivity(C.Qt.CaseSensitivity.CaseInsensitive)
  self.directory = C.QPersistentModelIndex()
  self.mime = C.QMimeDatabase()
  locations = C.QStandardPaths.StandardLocation
  self.standard_folders = {
   C.QStandardPaths.writableLocation(location): icon for location, icon in (
    (locations.DesktopLocation, 'folder-desktop'), (locations.DocumentsLocation, 'folder-documents'),
    (locations.DownloadLocation, 'folder-download'), (locations.PicturesLocation, 'folder-pictures'),
    (locations.MusicLocation, 'folder-music'), (locations.MoviesLocation, 'folder-videos'),
   )
  }

 def data(self, index, role=C.Qt.ItemDataRole.DisplayRole):
  if role == C.Qt.ItemDataRole.DecorationRole and index.isValid() and index.column() == 0:
   source = self.mapToSource(index)
   path = self.sourceModel().filePath(source)
   if self.sourceModel().isDir(source):
    return G.QIcon.fromTheme(self.standard_folders.get(path, 'folder'), one_icon('files', 'folder'))
   kind = self.mime.mimeTypeForFile(path, C.QMimeDatabase.MatchMode.MatchExtension)
   icon = G.QIcon.fromTheme(kind.iconName())
   if not icon.isNull():
    return icon
  return super().data(index, role)

 def filterAcceptsRow(self, row, parent):
  if parent != self.directory:
   return True
  return super().filterAcceptsRow(row, parent)

class Files(Window):
 cut_mime = 'application/x-kde-cutselection'

 def __init__(self):
  super().__init__('One Files', (760, 510), glass=True, heading=False)
  self.history = []
  self.history_position = -1
  self.operation = None
  self.settings = appearance()
  body = W.QHBoxLayout()
  self.outer.addLayout(body, 1)
  sidebar = W.QFrame(objectName='sidebar')
  sidebar.setFixedWidth(150)
  places = W.QVBoxLayout(sidebar)
  places.setContentsMargins(8, 10, 8, 8)
  places.addWidget(label(settings_text('Places', 'Ubicaciones'), 'widgetTitle'))
  self.sidebar = W.QListWidget(objectName='places')
  self.sidebar.setIconSize(C.QSize(24, 24))
  places.addWidget(self.sidebar, 1)
  self.favorites = W.QListWidget(objectName='places')
  self.favorites.setAccessibleName(settings_text('Favorite folders', 'Carpetas favoritas'))
  self.favorites.setMaximumHeight(108)
  self.favorites.setDragDropMode(W.QAbstractItemView.DragDropMode.InternalMove)
  self.favorites.model().rowsMoved.connect(self.save_favorites)
  self.favorites.itemActivated.connect(lambda item: self.go(P(item.data(C.Qt.ItemDataRole.UserRole))))
  self.favorites.setContextMenuPolicy(C.Qt.ContextMenuPolicy.CustomContextMenu)
  self.favorites.customContextMenuRequested.connect(self.favorite_menu)
  places.addWidget(self.favorites)
  self.load_favorites()
  self.button(places, settings_text('External drives…', 'Unidades externas…'), self.open_drives)
  body.addWidget(sidebar)
  content = W.QVBoxLayout()
  body.addLayout(content, 1)
  navigation = W.QFrame(objectName='toolbarSurface')
  toolbar = W.QHBoxLayout(navigation)
  toolbar.setContentsMargins(8, 6, 8, 6)
  toolbar.setSpacing(6)
  content.addWidget(navigation)
  tabs_row = W.QHBoxLayout()
  self.tabs = W.QTabBar(objectName='fileTabs')
  self.tabs.setAccessibleName(settings_text('Folder tabs', 'Pestañas de carpetas'))
  self.tabs.setExpanding(False)
  self.tabs.setTabsClosable(True)
  self.tabs.setUsesScrollButtons(True)
  self.tabs.setMovable(False)
  tabs_row.addWidget(self.tabs, 1)
  add_tab = self.button(tabs_row, '+', self.new_tab)
  add_tab.setAccessibleName(settings_text('New tab', 'Nueva pestaña'))
  add_tab.setToolTip(add_tab.accessibleName())
  content.addLayout(tabs_row)
  self.active_tab = -1
  self.tab_history = []
  self.back = self.button(toolbar, '‹', lambda: self.travel(-1))
  self.back.setAccessibleName(settings_text('Back', 'Atrás'))
  self.back.setToolTip(self.back.accessibleName())
  self.forward = self.button(toolbar, '›', lambda: self.travel(1))
  self.forward.setAccessibleName(settings_text('Forward', 'Adelante'))
  self.forward.setToolTip(self.forward.accessibleName())
  self.address = W.QLineEdit()
  toolbar.addWidget(self.address, 1)
  self.address.setAccessibleName(settings_text('Folder path', 'Ruta de la carpeta'))
  self.address.returnPressed.connect(self.enter_path)
  paths = G.QFileSystemModel(self.address)
  paths.setFilter(C.QDir.Filter.AllDirs | C.QDir.Filter.NoDotAndDotDot)
  paths.setRootPath('/')
  completer = W.QCompleter(paths, self.address)
  completer.setCompletionMode(W.QCompleter.CompletionMode.PopupCompletion)
  self.address.setCompleter(completer)
  for sequence, action in (('Ctrl+L', self.focus_address), ('Ctrl+T', self.new_tab), ('Ctrl+W', self.close_active_tab)):
   G.QShortcut(G.QKeySequence(sequence), self).activated.connect(action)
  self.search = W.QLineEdit(placeholderText=settings_text('Filter files', 'Filtrar archivos'))
  self.search.setMaximumWidth(145)
  self.search.setClearButtonEnabled(True)
  toolbar.addWidget(self.search)
  self.search.setToolTip(settings_text('Filter this folder. Enter searches subfolders.', 'Filtra aquí. Intro busca en subcarpetas.'))
  self.search.returnPressed.connect(self.find_recursive)

  locations = [(settings_text('Home', 'Inicio'), home, 'user-home')]
  for name, spanish, folder, icon in (
   ('Desktop', 'Escritorio', GLib.UserDirectory.DIRECTORY_DESKTOP, 'folder-desktop'),
   ('Documents', 'Documentos', GLib.UserDirectory.DIRECTORY_DOCUMENTS, 'folder-documents'),
   ('Downloads', 'Descargas', GLib.UserDirectory.DIRECTORY_DOWNLOAD, 'folder-download'),
   ('Pictures', 'Imágenes', GLib.UserDirectory.DIRECTORY_PICTURES, 'folder-pictures'),
   ('Music', 'Música', GLib.UserDirectory.DIRECTORY_MUSIC, 'folder-music'),
   ('Videos', 'Vídeos', GLib.UserDirectory.DIRECTORY_VIDEOS, 'folder-videos'),
  ):
   location = GLib.get_user_special_dir(folder)
   path = P(location) if location else home / name
   if path != home and path.is_dir():
    locations.append((settings_text(name, spanish), path, icon))
  locations.extend([(settings_text('Devices', 'Dispositivos'), P('/media'), 'drive-removable-media-usb'),
                    (settings_text('File System', 'Sistema de archivos'), P('/'), 'drive-harddisk')])
  for name, location, icon in locations:
   item = W.QListWidgetItem(G.QIcon.fromTheme(icon, one_icon(icon, 'folder')), name, self.sidebar)
   item.setData(C.Qt.ItemDataRole.UserRole, str(location))
  self.sidebar.itemClicked.connect(lambda item: self.go(P(item.data(C.Qt.ItemDataRole.UserRole))))

  actions = W.QHBoxLayout()
  content.addLayout(actions)
  self.folder_name = label(role='widgetTitle')
  actions.addWidget(self.folder_name, 1)
  favorite = self.button(actions, '☆', self.add_favorite)
  favorite.setAccessibleName(settings_text('Save this folder as favorite', 'Guardar esta carpeta como favorita'))
  favorite.setToolTip(favorite.accessibleName())
  self.button(actions, settings_text('New folder', 'Nueva carpeta'), self.mkdir)
  self.button(actions, settings_text('Grid', 'Cuadrícula'), lambda: self.switch_view(0))
  self.button(actions, settings_text('List', 'Lista'), lambda: self.switch_view(1))
  more = self.button(actions, '⋯', lambda: self.show_file_actions(more))
  more.setAccessibleName(settings_text('File actions', 'Acciones de archivo'))
  more.setToolTip(more.accessibleName())
  details = self.button(actions, settings_text('Info', 'Detalles'), lambda: self.inspector.setVisible(not self.inspector.isVisible()))
  details.setAccessibleName(settings_text('Show or hide file information', 'Mostrar u ocultar los detalles del archivo'))
  well = W.QFrame(objectName='contentWell')
  well_layout = W.QVBoxLayout(well)
  well_layout.setContentsMargins(3, 3, 3, 3)
  self.views = W.QStackedWidget()
  well_layout.addWidget(self.views)
  content.addWidget(well, 1)
  self.model = G.QFileSystemModel(self)
  self.model.setRootPath(str(home))
  self.filter = DirectoryFilter(self.model)
  self.search.textChanged.connect(self.filter.setFilterFixedString)
  self.grid = W.QListView(objectName='fileGrid')
  self.grid.setViewMode(W.QListView.ViewMode.IconMode)
  self.grid.setResizeMode(W.QListView.ResizeMode.Adjust)
  self.grid.setMovement(W.QListView.Movement.Static)
  self.grid.setWrapping(True)
  self.grid.setGridSize(C.QSize(100, 91))
  self.grid.setLayoutMode(W.QListView.LayoutMode.Batched)
  self.grid.setIconSize(C.QSize(47, 47))
  self.grid.setWordWrap(True)
  self.view = W.QTreeView()
  self.view.setRootIsDecorated(False)
  self.view.setItemsExpandable(False)
  self.view.setUniformRowHeights(True)
  self.view.setAlternatingRowColors(True)
  self.view.setSortingEnabled(True)
  self.view.sortByColumn(0, C.Qt.SortOrder.AscendingOrder)
  for view in (self.grid, self.view):
   view.setModel(self.filter)
   view.setSelectionMode(W.QAbstractItemView.SelectionMode.ExtendedSelection)
   view.activated.connect(self.activate)
   view.clicked.connect(self.inspect)
   view.setContextMenuPolicy(C.Qt.ContextMenuPolicy.CustomContextMenu)
   view.customContextMenuRequested.connect(lambda point, view=view: self.file_menu(view, point))
   for sequence, action in (
    ('Ctrl+C', lambda: self.stage_selection(False)), ('Ctrl+X', lambda: self.stage_selection(True)),
    ('Ctrl+V', self.paste_selection), ('F2', self.rename_selection), ('Delete', self.trash_selection),
    ('Space', self.quick_view),
   ):
    shortcut = G.QShortcut(G.QKeySequence(sequence), view)
    shortcut.setContext(C.Qt.ShortcutContext.WidgetWithChildrenShortcut)
    shortcut.activated.connect(action)
   self.views.addWidget(view)
  self.view.setColumnWidth(0, 205)
  self.build_inspector(body)
  self.clear_inspector()
  self.recent_panel = W.QFrame(objectName='card')
  recent_layout = W.QVBoxLayout(self.recent_panel)
  recent_layout.setContentsMargins(10, 7, 10, 7)
  recent_layout.addWidget(label(settings_text('Recent Files', 'Archivos recientes'), 'widgetTitle'))
  self.recent_empty = label(settings_text('Files you open here will appear in this list.',
                                         'Los archivos que abras aquí aparecerán en esta lista.'), 'sub')
  recent_layout.addWidget(self.recent_empty)
  self.recent_list = W.QListWidget()
  self.recent_list.setMaximumHeight(93)
  self.recent_list.itemClicked.connect(lambda item: self.inspect(self.filter.mapFromSource(self.model.index(str(item.data(C.Qt.ItemDataRole.UserRole))))))
  self.recent_list.itemActivated.connect(
   lambda item: self.open_document(P(item.data(C.Qt.ItemDataRole.UserRole)))
  )
  recent_layout.addWidget(self.recent_list)
  content.addWidget(self.recent_panel)
  self.info = label(role='sub')
  action_row = W.QHBoxLayout()
  action_row.addWidget(self.info, 1)
  action_row.addSpacing(12)
  if shutil.which('dolphin'):
   self.button(action_row, 'Open in Dolphin', lambda: run('dolphin', str(self.path)))
  content.addLayout(action_row)
  self.transfers = FileTransfers(self)
  self.transfers.moved.connect(self.update_cut_clipboard)
  transfers = self.button(action_row, settings_text('Transfers', 'Transferencias'), self.transfers.show)
  transfers.setAccessibleName(transfers.text())
  self.tabs.currentChanged.connect(self.change_tab)
  self.tabs.tabCloseRequested.connect(self.close_tab)
  self.new_tab(home)

 def focus_address(self):
  self.address.setFocus()
  self.address.selectAll()

 def new_tab(self, path=None):
  folder = path if isinstance(path, P) else getattr(self, 'path', home)
  self.tab_history.append(([folder], 0))
  index = self.tabs.addTab(folder.name or '/')
  self.tabs.setCurrentIndex(index)

 def change_tab(self, index):
  if index < 0:
   return
  if self.active_tab >= 0:
   self.tab_history[self.active_tab] = (self.history, self.history_position)
  self.active_tab = index
  self.history, self.history_position = self.tab_history[index]
  if not self.go(self.history[self.history_position], remember=False):
   self.history, self.history_position = [], -1
   self.go(home)

 def close_active_tab(self):
  self.close_tab(self.tabs.currentIndex())

 def close_tab(self, index):
  if self.tabs.count() == 1:
   self.close()
   return
  self.tab_history[self.active_tab] = (self.history, self.history_position)
  self.active_tab = -1
  with C.QSignalBlocker(self.tabs):
   self.tabs.removeTab(index)
   self.tab_history.pop(index)
  self.change_tab(self.tabs.currentIndex())

 def load_favorites(self):
  self.favorites.clear()
  for path in self.settings.value('files/favorites', [], type=list):
   item = W.QListWidgetItem(one_icon('files', 'folder'), P(path).name or '/', self.favorites)
   item.setData(C.Qt.ItemDataRole.UserRole, path)
   item.setToolTip(path)
  self.favorites.setVisible(bool(self.favorites.count()))

 def save_favorites(self, *_):
  self.settings.setValue('files/favorites', [
   self.favorites.item(index).data(C.Qt.ItemDataRole.UserRole) for index in range(self.favorites.count())])
  self.settings.sync()

 def add_favorite(self):
  saved = self.settings.value('files/favorites', [], type=list)
  if str(self.path) not in saved:
   self.settings.setValue('files/favorites', saved + [str(self.path)])
   self.load_favorites()

 def favorite_menu(self, point):
  item = self.favorites.itemAt(point)
  if item is None:
   return
  menu = W.QMenu(self.favorites)
  remove = menu.addAction(settings_text('Remove favorite', 'Quitar favorito'))
  if menu.exec(self.favorites.mapToGlobal(point)) == remove:
   self.favorites.takeItem(self.favorites.row(item))
   self.favorites.setVisible(bool(self.favorites.count()))
   self.save_favorites()

 def open_drives(self):
  drives = DrivesDialog(self, self.go)
  drives.exec()

 def find_recursive(self):
  term = self.search.text().strip()
  if not term:
   return
  dialog = W.QDialog(self)
  dialog.setWindowTitle(settings_text('Search in folders', 'Buscar en carpetas'))
  dialog.resize(640, 430)
  content = W.QVBoxLayout(dialog)
  status = label(settings_text('Searching…', 'Buscando…'), 'sub')
  content.addWidget(status)
  results = W.QListWidget()
  content.addWidget(results, 1)
  directory = self.path

  def display(raw, ok):
   if not ok:
    status.setText(settings_text('Search is unavailable.', 'La búsqueda no está disponible.'))
    return
   paths = json.loads(raw)
   for entry in paths:
    item = W.QListWidgetItem(str(P(entry).relative_to(directory)), results)
    item.setData(C.Qt.ItemDataRole.UserRole, entry)
   status.setText(settings_text(f'{len(paths)} results (up to 250)', f'{len(paths)} resultados (hasta 250)'))

  def choose(item):
   path = P(item.data(C.Qt.ItemDataRole.UserRole))
   if path.is_dir():
    self.go(path)
   else:
    self.open_document(path)
   dialog.accept()

  results.itemActivated.connect(choose)
  helper = P(__file__).resolve().with_name('one_file_ops.py')
  run_command(dialog, (sys.executable, str(helper), 'search', str(directory), term), display, timeout=30000)
  dialog.exec()
  dialog.deleteLater()

 def quick_view(self):
  path = self.selected_path()
  if not path or not path.is_file():
   return
  dialog = W.QDialog(self)
  dialog.setWindowTitle(path.name)
  dialog.resize(680, 460)
  content = W.QVBoxLayout(dialog)
  image = G.QImageReader(str(path))
  size = image.size()
  if size.isValid() and size.width() * size.height() <= 60_000_000:
   image.setAutoTransform(True)
   image.setScaledSize(size.scaled(640, 395, C.Qt.AspectRatioMode.KeepAspectRatio))
   preview = W.QLabel(alignment=C.Qt.AlignmentFlag.AlignCenter)
   preview.setPixmap(G.QPixmap.fromImage(image.read()))
   content.addWidget(preview, 1)
  else:
   try:
    with path.open('rb') as file:
     raw = file.read(65536)
    text = raw.decode('utf-8')
    if '\0' in text:
     raise ValueError('binary')
    content.addWidget(W.QPlainTextEdit(text, readOnly=True), 1)
   except (OSError, ValueError):
    content.addWidget(label(settings_text('Use the default app to preview this file.',
                                          'Abre el archivo en la aplicación predeterminada.'), 'sub'))
  self.button(content, settings_text('Open', 'Abrir'), lambda: (self.open_document(path), dialog.accept()))
  dialog.exec()

 def switch_view(self, index):
  self.views.setCurrentIndex(index)

 def enter_path(self):
  if not self.go(P(self.address.text()).expanduser()):
   self.address.setText(str(self.path))

 def travel(self, step):
  position = self.history_position + step
  if 0 <= position < len(self.history) and self.go(self.history[position], remember=False):
   self.history_position = position
   self.update_history_buttons()

 def update_history_buttons(self):
  self.back.setEnabled(self.history_position > 0)
  self.forward.setEnabled(self.history_position + 1 < len(self.history))

 def go(self, path, remember=True):
  try:
   path = path.resolve()
   if not path.is_dir():
    return False
  except (OSError, RuntimeError):
   return False
  # Keep the model's root stable so Qt keeps watching previously loaded folders.
  index = self.model.index(str(path))
  if not index.isValid():
   return False
  if remember and (self.history_position < 0 or self.history[self.history_position] != path):
   self.history = self.history[:self.history_position + 1] + [path]
   self.history_position = len(self.history) - 1
  self.path = path
  if self.active_tab >= 0:
   self.tabs.setTabText(self.active_tab, path.name or '/')
   self.tabs.setTabToolTip(self.active_tab, str(path))
  self.address.setText(str(path))
  self.folder_name.setText('My Files' if path == home else path.name or '/')
  self.info.setText('')
  self.clear_inspector()
  self.search.clear()
  self.filter.directory = C.QPersistentModelIndex(index)
  self.filter.invalidateFilter()
  root = self.filter.mapFromSource(index)
  self.grid.setRootIndex(root)
  self.view.setRootIndex(root)
  if self.model.canFetchMore(index):
   self.model.fetchMore(index)
  self.update_history_buttons()
  self.recent_panel.setVisible(path == home)
  if path == home:
   self.update_recent()
  return True

 def file_path(self, index):
  return P(self.model.filePath(self.filter.mapToSource(index)))

 def selected_path(self):
  index = self.views.currentWidget().currentIndex()
  return self.file_path(index) if index.isValid() else None

 def file_menu(self, view, point):
  view.setCurrentIndex(view.indexAt(point))
  self.selection_menu().exec(view.viewport().mapToGlobal(point))

 def show_file_actions(self, button):
  self.selection_menu().exec(button.mapToGlobal(C.QPoint(0, button.height())))

 def selection_menu(self):
  selected = self.selected_path()
  available = selected is not None and self.operation is None
  menu = W.QMenu()
  for title, action in (
   (settings_text('Copy', 'Copiar'), lambda: self.stage_selection(False)),
   (settings_text('Cut', 'Cortar'), lambda: self.stage_selection(True)),
   (settings_text('Rename…', 'Cambiar nombre…'), self.rename_selection),
   (settings_text('Move to Trash', 'Mover a la papelera'), self.trash_selection),
  ):
   item = menu.addAction(title)
   item.setEnabled(available)
   item.triggered.connect(action)
  if available and can_print(selected):
   menu.addAction(settings_text('Print…', 'Imprimir…'), lambda: print_file(self, selected))
  menu.addSeparator()
  paste = menu.addAction(settings_text('Paste here', 'Pegar aquí'))
  mime = app.clipboard().mimeData()
  paste.setEnabled(self.operation is None and bool(mime and any(url.isLocalFile() for url in mime.urls())))
  paste.triggered.connect(self.paste_selection)
  return menu

 def stage_selection(self, move):
  paths = [self.file_path(index) for index in self.views.currentWidget().selectionModel().selectedIndexes()
           if index.column() == 0]
  if not paths:
   return
  mime = C.QMimeData()
  mime.setUrls([C.QUrl.fromLocalFile(str(path)) for path in paths])
  mime.setData(self.cut_mime, b'1' if move else b'0')
  app.clipboard().setMimeData(mime)
  self.info.setText(settings_text('Ready to paste', 'Listo para pegar'))

 def clipboard_path(self):
  mime = app.clipboard().mimeData()
  urls = mime.urls() if mime else []
  if len(urls) == 1 and urls[0].isLocalFile():
   return P(urls[0].toLocalFile())
  return None

 def paste_selection(self):
  mime = app.clipboard().mimeData()
  paths = [P(url.toLocalFile()) for url in (mime.urls() if mime else ()) if url.isLocalFile()]
  if not paths or self.operation:
   return
  cut = mime.data(self.cut_mime) == b'1'
  if self.transfers.enqueue(paths, self.path, cut):
   self.info.setText(settings_text('Added to Transfers', 'Añadido a Transferencias'))

 def update_cut_clipboard(self, source):
  mime = app.clipboard().mimeData()
  if not mime or mime.data(self.cut_mime) != b'1':
   return
  paths = mime.urls()
  remaining = [url for url in paths if not url.isLocalFile() or P(url.toLocalFile()) != source]
  if len(remaining) == len(paths):
   return
  if not remaining:
   app.clipboard().clear()
   return
  replacement = C.QMimeData()
  replacement.setUrls(remaining)
  replacement.setData(self.cut_mime, b'1')
  app.clipboard().setMimeData(replacement)

 def rename_selection(self):
  paths = [self.file_path(index) for index in self.views.currentWidget().selectionModel().selectedIndexes()
           if index.column() == 0]
  if len(paths) > 1 and self.operation is None:
   self.rename_multiple(paths)
   return
  path = self.selected_path()
  if path is None or self.operation:
   return
  name, confirmed = W.QInputDialog.getText(self, settings_text('Rename', 'Cambiar nombre'),
                                           settings_text('New name', 'Nuevo nombre'), text=path.name)
  if confirmed and name and name != path.name:
   self.file_operation('rename', path, name)

 def rename_multiple(self, paths):
  from one_file_ops import rename_targets
  title = settings_text('Rename selected items', 'Cambiar nombre a la selección')
  prefix, confirmed = W.QInputDialog.getText(self, title, settings_text('Name prefix', 'Prefijo del nombre'))
  if not confirmed:
   return
  try:
   pairs = rename_targets(paths, prefix)
  except (OSError, ValueError) as error:
   W.QMessageBox.warning(self, title, str(error))
   return
  summary = settings_text(f'Rename {len(pairs)} items?', f'¿Cambiar el nombre de {len(pairs)} elementos?')
  preview = f'{pairs[0][1].name}\n…\n{pairs[-1][1].name}'
  if W.QMessageBox.question(self, title, f'{summary}\n\n{preview}', defaultButton=W.QMessageBox.StandardButton.No) == W.QMessageBox.StandardButton.Yes:
   self.file_operation('rename-batch', prefix, input_data=json.dumps([str(path) for path in paths]).encode())

 def trash_selection(self):
  path = self.selected_path()
  if path is None or self.operation:
   return
  title = settings_text('Move to Trash', 'Mover a la papelera')
  question = settings_text(f'Move {path.name} to the Trash?', f'¿Mover {path.name} a la papelera?')
  response = W.QMessageBox.question(self, title, question, defaultButton=W.QMessageBox.StandardButton.No)
  if response == W.QMessageBox.StandardButton.Yes:
   self.file_operation('trash', path)

 def file_operation(self, action, source, *arguments, completed=None, input_data=None):
  self.info.setText(settings_text('Working…', 'Procesando…'))
  executor = P(__file__).resolve().with_name('one_file_ops.py')

  def finish(text, success):
   self.operation = None
   if success:
    self.info.setText(settings_text('Done', 'Listo'))
    self.clear_inspector()
    self.update_recent()
    if completed:
     completed()
   else:
    self.info.setText(settings_text('File operation failed', 'La operación falló'))
    W.QMessageBox.warning(self, self.windowTitle(), text or self.info.text())

  self.operation = run_command(self, (sys.executable, str(executor), action, str(source), *arguments), finish,
                               timeout=0, input_data=input_data)

 def closeEvent(self, event):
  if self.operation or self.transfers.busy:
   if self.transfers.busy:
    self.transfers.show()
   event.ignore()
   return
  super().closeEvent(event)

 def activate(self, index):
  path = self.file_path(index)
  if path.is_dir():
   self.go(path)
  else:
   self.open_document(path)

 def open_document(self, path):
  if path.suffix.casefold() in ('.deb', '.flatpak', '.flatpakref') and shutil.which('plasma-discover'):
   run('plasma-discover', '--local-filename', str(path))
   return
  if not openfile(path):
   W.QMessageBox.warning(self, 'One Files', 'This file could not be opened.')
   return
  paths = self.settings.value('files/recent', [], type=list)
  name = str(path)
  self.settings.setValue('files/recent', [name] + [item for item in paths if item != name][:19])
  self.update_recent()

 def update_recent(self):
  self.recent_list.clear()
  paths = self.settings.value('files/recent', [], type=list)
  for location in paths:
   path = P(location)
   if path.is_file():
    item = W.QListWidgetItem(one_icon('text-x-generic'), path.name, self.recent_list)
    item.setToolTip(location)
    item.setData(C.Qt.ItemDataRole.UserRole, location)
   if self.recent_list.count() == 3:
    break
  found = self.recent_list.count() > 0
  self.recent_list.setVisible(found)
  self.recent_empty.setVisible(not found)

 def inspect(self, index):
  if not index.isValid():
   return
  path = self.file_path(index)
  try:
   info = path.stat()
   folder = path.is_dir()
   regular = stat.S_ISREG(info.st_mode)
   kind = 'Folder' if folder else 'Special file'
   if regular:
    kind = C.QMimeDatabase().mimeTypeForFile(str(path), C.QMimeDatabase.MatchMode.MatchExtension).comment()
   detail = kind if folder else f'{kind} · {info.st_size:,} bytes'
   date = C.QLocale().toString(C.QDateTime.fromSecsSinceEpoch(int(info.st_mtime)), C.QLocale.FormatType.ShortFormat)
   self.info.setText(detail)
   self.update_inspector(path, f'{detail}\nModified {date}\n{path.parent}', regular)
  except OSError:
   self.info.clear()
   self.clear_inspector()

 def build_inspector(self, body):
  self.inspector = W.QFrame(objectName='sidebar')
  self.inspector.setFixedWidth(236)
  info = W.QVBoxLayout(self.inspector)
  info.addWidget(label('Information', 'widgetTitle'))
  self.preview = label()
  self.preview.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
  self.preview.setFixedHeight(132)
  self.preview.setObjectName('filePreview')
  info.addWidget(self.preview)
  self.detail_title = label(role='widgetTitle')
  self.detail_title.setWordWrap(True)
  info.addWidget(self.detail_title)
  self.details = label(role='sub')
  self.details.setWordWrap(True)
  self.details.setTextInteractionFlags(C.Qt.TextInteractionFlag.TextSelectableByMouse)
  info.addWidget(self.details)
  self.open_selected = self.button(info, 'Open', self.activate_selected)
  info.addStretch()
  body.addWidget(self.inspector)
  self.inspector.hide()

 def clear_inspector(self):
  self.selected = None
  self.preview.clear()
  self.detail_title.setText('Select a file')
  self.details.clear()
  self.open_selected.setEnabled(False)

 def activate_selected(self):
  if self.selected is None:
   return
  if self.selected.is_dir():
   self.go(self.selected)
  else:
   self.open_document(self.selected)

 def update_inspector(self, path, details, regular):
  self.selected = path
  self.detail_title.setText(path.name)
  self.details.setText(details)
  self.open_selected.setEnabled(True)
  reader = G.QImageReader(str(path))
  reader.setAutoTransform(True)
  size = reader.size() if regular else C.QSize()
  if size.isValid() and size.width() * size.height() <= 60_000_000:
   reader.setScaledSize(size.scaled(208, 124, C.Qt.AspectRatioMode.KeepAspectRatio))
   image = reader.read()
   if not image.isNull():
    self.preview.setPixmap(G.QPixmap.fromImage(image))
    self.details.setText(details + f'\n{size.width()} × {size.height()} px')
    return
  icon = self.filter.folder_icon if path.is_dir() else one_icon('text-x-generic')
  self.preview.setPixmap(icon.pixmap(72, 72))

 def mkdir(self):
  name, ok = W.QInputDialog.getText(self, 'New folder', 'Name')
  if ok and name and name not in ('.', '..') and '/' not in name:
   try:
    (self.path / name).mkdir()
   except (OSError, ValueError) as error:
    W.QMessageBox.warning(self, 'One Files', str(error))

def applications():
 return sorted(
  (entry for entry in Gio.AppInfo.get_all() if entry.should_show()),
  key=lambda entry: entry.get_display_name().casefold(),
 )

def search_text(text):
 return ''.join(char for char in unicodedata.normalize('NFKD', text.casefold())
                if not unicodedata.combining(char))

def app_search_text(entry):
 keywords = entry.get_keywords() if isinstance(entry, Gio.DesktopAppInfo) else ()
 return search_text(' '.join((entry.get_display_name(), *(keywords or ()))))

def launch_application(parent, entry):
 try:
  entry.launch([], None)
 except GLib.Error as error:
  W.QMessageBox.warning(parent, entry.get_display_name(), str(error))

def application_icon(entry):
 desktop_id = entry.get_id() or ''
 if desktop_id.startswith('one-ui-') and desktop_id.endswith('.desktop'):
  return one_icon(desktop_id[7:-8], 'application-x-executable')
 if desktop_id == ONE_BROWSER_DESKTOP:
  original = one_browser_icon(entry)
  if not original.isNull():
   return original
 icon = entry.get_icon()
 if isinstance(icon, Gio.FileIcon):
  return G.QIcon(icon.get_file().get_path() or '')
 if isinstance(icon, Gio.ThemedIcon):
  for name in icon.get_names():
   themed = G.QIcon.fromTheme(name)
   if not themed.isNull():
    return themed
 return one_icon('application-x-executable')

class Launcher(Window):
 def __init__(self):
  super().__init__('One Launcher', (790, 500), glass=True, heading=False)
  self.entries = applications()
  self.entry_search = [app_search_text(entry) for entry in self.entries]
  self.icons = {}
  self.outer.addWidget(feature_banner(settings_text('Applications', 'Aplicaciones'), 'launcher'))
  self.query = W.QLineEdit(placeholderText=settings_text('Find an installed application', 'Buscar una aplicación instalada'))
  self.query.setClearButtonEnabled(True)
  toolbar = W.QFrame(objectName='toolbarSurface')
  navigation = W.QHBoxLayout(toolbar)
  navigation.setContentsMargins(8, 6, 8, 6)
  self.categories = W.QComboBox()
  self.categories.setAccessibleName(settings_text('Application category', 'Categoría de aplicaciones'))
  for english, spanish, categories in (
   ('All apps', 'Todas', ()),
   ('Productivity', 'Productividad', ('Office', 'Utility')),
   ('Creative', 'Creatividad', ('Graphics', 'Development')),
   ('Media', 'Multimedia', ('AudioVideo', 'Audio', 'Video')),
   ('System', 'Sistema', ('System', 'Settings')),
  ):
   self.categories.addItem(settings_text(english, spanish), categories)
  navigation.addWidget(self.query, 1)
  navigation.addWidget(self.categories)
  self.outer.addWidget(toolbar)
  library = W.QFrame(objectName='contentWell')
  library_layout = W.QVBoxLayout(library)
  library_layout.setContentsMargins(8, 5, 8, 8)
  self.grid = W.QListWidget(objectName='appGrid')
  self.grid.setViewMode(W.QListView.ViewMode.IconMode)
  self.grid.setResizeMode(W.QListView.ResizeMode.Adjust)
  self.grid.setMovement(W.QListView.Movement.Static)
  self.grid.setGridSize(C.QSize(96, 95))
  self.grid.setLayoutMode(W.QListView.LayoutMode.Batched)
  self.grid.setIconSize(C.QSize(52, 52))
  self.grid.setWordWrap(True)
  library_layout.addWidget(self.grid, 1)
  self.empty = label(settings_text('No applications found', 'No se encontraron aplicaciones'), 'sub')
  self.empty.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
  library_layout.addWidget(self.empty, 1)
  self.outer.addWidget(library, 1)
  self.matches_count = label(role='status')
  self.outer.addWidget(self.matches_count)
  self.query.textChanged.connect(self.filter)
  self.categories.currentTextChanged.connect(lambda _: self.filter(self.query.text()))
  self.query.returnPressed.connect(self.activate_current)
  self.grid.itemActivated.connect(self.activate)
  self.grid.setContextMenuPolicy(C.Qt.ContextMenuPolicy.CustomContextMenu)
  self.grid.customContextMenuRequested.connect(self.application_menu)
  self.filter('')
  self.query.setFocus()

 def filter(self, text):
  self.grid.clear()
  group = self.categories.currentData()
  term = search_text(text.strip())
  self.visible_entries = [
   entry for entry, keywords in zip(self.entries, self.entry_search)
   if term in keywords
   and (not group or set(group).intersection((entry.get_categories() or '').split(';')))
  ]
  for entry in self.visible_entries:
   name = entry.get_display_name()
   identity = entry.get_id() or name
   if identity not in self.icons:
    icon = application_icon(entry)
    if identity.startswith('one-ui-') or identity == ONE_BROWSER_DESKTOP:
     self.icons[identity] = icon
    else:
     self.icons[identity] = tile_icon(icon, 48, dark_appearance(appearance()))
   item = W.QListWidgetItem(self.icons[identity], name, self.grid)
   item.setToolTip(name)
  count = len(self.visible_entries)
  self.grid.setVisible(count > 0)
  self.empty.setVisible(count == 0)
  self.matches_count.setText(settings_text(f'{count} applications', f'{count} aplicaciones'))
  if self.visible_entries:
   self.grid.setCurrentRow(0)

 def application_menu(self, point):
  item = self.grid.itemAt(point)
  if not item:
   return
  entry = self.visible_entries[self.grid.row(item)]
  identity = entry.get_id() or ''
  menu = W.QMenu(self.grid)
  action = menu.addAction(settings_text('Open in Discover', 'Abrir en Discover'))
  action.setEnabled(bool(identity and shutil.which('plasma-discover')))
  pin = menu.addAction(settings_text('Pin to Dock', 'Fijar en el Dock'))
  pin.setEnabled(bool(identity))
  selected = menu.exec(self.grid.viewport().mapToGlobal(point))
  if selected == action:
   run('plasma-discover', '--application', identity)
  if selected == pin:
   prefs = appearance()
   key = identity[7:-8] if identity.startswith('one-ui-') else identity
   fixed = {'launcher', 'files', 'store', 'settings', 'notes', 'calendar', 'monitor'}
   if key not in fixed:
    dock = prefs.value('dock/custom', [], type=list)
    if identity not in dock:
     prefs.setValue('dock/custom', dock + [identity])
    key = identity
   prefs.setValue('dock/hidden', [item for item in prefs.value('dock/hidden', [], type=list) if item != key])
   prefs.sync()

 def activate_current(self):
  if self.grid.currentItem():
   self.activate(self.grid.currentItem())

 def activate(self, item):
  launch_application(self, self.visible_entries[self.grid.row(item)])

class Search(Window):
 def __init__(self):
  super().__init__('One Search', (860, 565), glass=True, heading=False)
  self.entries = applications()
  self.entry_search = [app_search_text(entry) for entry in self.entries]
  self.query = W.QLineEdit(placeholderText=settings_text('Search applications, files or calculations',
                                                        'Buscar aplicaciones, archivos o cálculos'))
  self.query.setMinimumHeight(40)
  self.query.setClearButtonEnabled(True)
  self.outer.addWidget(feature_banner(settings_text('Search One OS', 'Buscar en One OS'), 'search'))
  self.outer.addWidget(self.query)
  body = W.QHBoxLayout()
  self.outer.addLayout(body, 1)
  sidebar = W.QFrame(objectName='sidebar')
  sidebar.setFixedWidth(178)
  filters = W.QVBoxLayout(sidebar)
  filters.addWidget(label(settings_text('Filters', 'Filtros'), 'widgetTitle'))
  self.filters = W.QListWidget(objectName='sections')
  self.groups = ('All Results', 'Apps', 'Files', 'Settings', 'Calculations', 'Conversions')
  self.filters.addItems([settings_text(name, spanish) for name, spanish in zip(self.groups,
                       ('Todos los resultados', 'Aplicaciones', 'Archivos', 'Ajustes', 'Cálculos', 'Conversiones'))])
  self.filters.setCurrentRow(0)
  filters.addWidget(self.filters)
  body.addWidget(sidebar)
  content = W.QVBoxLayout()
  self.result_heading = label(settings_text('Results', 'Resultados'), 'widgetTitle')
  content.addWidget(self.result_heading)
  self.results = W.QListWidget()
  self.results.setIconSize(C.QSize(29, 29))
  content.addWidget(self.results, 1)
  body.addLayout(content, 1)
  self.actions = []
  self.matches = []
  self.file_matches = set()
  self.lookup = None
  self.revision = 0
  self.filters.currentRowChanged.connect(self.render_results)
  self.query_timer = C.QTimer(self)
  self.query_timer.setSingleShot(True)
  self.query_timer.setInterval(110)
  self.query_timer.timeout.connect(self.refresh_query)
  self.query.textChanged.connect(lambda _: self.query_timer.start())
  self.query.returnPressed.connect(self.activate_current)
  self.results.itemActivated.connect(self.activate)
  self.query.installEventFilter(self)
  self.query.setFocus()

 def eventFilter(self, source, event):
  if source is self.query and event.type() == C.QEvent.Type.KeyPress:
   if event.key() in (C.Qt.Key.Key_Up, C.Qt.Key.Key_Down):
    self.flush_query()
    if self.actions:
     step = -1 if event.key() == C.Qt.Key.Key_Up else 1
     row = min(max(self.results.currentRow() + step, 0), len(self.actions) - 1)
     self.results.setCurrentRow(row)
     return True
  return super().eventFilter(source, event)

 def activate_current(self):
  self.flush_query()
  if self.results.currentItem():
   self.activate(self.results.currentItem())

 def activate(self, item):
  self.actions[self.results.row(item)]()

 def add(self, group, title, icon, action):
  self.matches.append((group, title, icon, action))

 def flush_query(self):
  if self.query_timer.isActive():
   self.query_timer.stop()
   self.refresh_query()

 def refresh_query(self):
  self.search(self.query.text())

 def render_results(self):
  self.results.clear()
  self.actions.clear()
  selected = max(0, self.filters.currentRow())
  group = self.groups[selected]
  for category, title, icon, action in self.matches:
   if selected == 0 or category == group:
    item = W.QListWidgetItem(icon, title, self.results)
    item.setSizeHint(C.QSize(0, 40))
    self.actions.append(action)
  if self.actions:
   self.results.setCurrentRow(0)
  if self.query.text().strip():
   self.result_heading.setText(f'{self.filters.item(selected).text()} · {len(self.actions)}')
  else:
   self.result_heading.setText(settings_text('Results', 'Resultados'))

 def search(self, query):
  self.revision += 1
  revision = self.revision
  if self.lookup is not None:
   self.lookup.kill()
   self.lookup = None
  self.matches.clear()
  self.file_matches.clear()
  query = query.strip()
  if not query:
   self.render_results()
   return
  term = search_text(query)
  prefix, _, web_query = query.partition(' ')
  if prefix.casefold() == 'web' and web_query.strip():
   url = C.QUrl('https://duckduckgo.com/')
   parameters = C.QUrlQuery()
   parameters.addQueryItem('q', web_query.strip())
   url.setQuery(parameters)
   title = settings_text('Search the web', 'Buscar en la web') + ' · ' + web_query.strip()
   self.add('Apps', title, one_icon('internet-web-browser'), lambda: G.QDesktopServices.openUrl(url))
  for entry, keywords in zip(self.entries, self.entry_search):
   name = entry.get_display_name()
   if term in keywords:
    self.add('Apps', 'Application  ·  ' + name, application_icon(entry),
             lambda entry=entry: launch_application(self, entry))
  try:
   with os.scandir(home) as entries:
    for entry in entries:
     if not entry.name.startswith('.') and term in search_text(entry.name):
      self.add_file(P(entry.path))
      if len(self.matches) >= 100:
       break
  except OSError:
   pass
  for section, spanish, _icon, keywords in SECTIONS:
   if term in search_text(f'{section} settings ajustes {spanish} {keywords}'):
    title = settings_text(section + ' Settings', 'Ajustes de ' + spanish)
    self.add('Settings', title, one_icon('settings'),
             lambda section=section: application_mode('settings', section))
  result = calculation(query)
  if result is not None:
   self.add('Calculations', 'Calculation  ·  ' + result, one_icon('accessories-calculator'),
            lambda: app.clipboard().setText(result))
  converted = storage_conversion(query)
  if converted is not None:
   self.add('Conversions', 'Conversion  ·  ' + converted, one_icon('drive-harddisk'),
            lambda: app.clipboard().setText(converted))
  self.render_results()
  if len(term) >= 3 and result is None and converted is None and prefix.casefold() != 'web':
   executor = P(__file__).resolve().with_name('one_file_ops.py')
   def ready(output, ok):
    if revision != self.revision:
     return
    self.lookup = None
    if ok:
     for filename in json.loads(output):
      self.add_file(P(filename))
     self.render_results()
   self.lookup = run_command(self, (sys.executable, str(executor), 'search-home', str(home), query),
                             ready, timeout=3300)

 def add_file(self, path):
  if path in self.file_matches:
   return
  self.file_matches.add(path)
  icon = one_icon('folder' if path.is_dir() else 'text-x-generic')
  title = settings_text('File', 'Archivo') + '  ·  ' + str(path.relative_to(home))
  self.add('Files', title, icon, lambda: openfile(path))


def storage_conversion(query):
 symbols = ('B', 'KB', 'MB', 'GB', 'TB', 'KIB', 'MIB', 'GIB', 'TIB')
 conversion = re.fullmatch(r'(\d{1,15}(?:\.\d{1,8})?)\s*([a-z]+)\s+(?:to|in)\s+([a-z]+)',
                           query, re.IGNORECASE)
 if conversion is None:
  return None
 value, source, target = conversion.groups()
 source, target = source.upper(), target.upper()
 if source not in symbols or target not in symbols:
  return None
 factors = dict(zip(symbols, (1, 1000, 1000**2, 1000**3, 1000**4, 1024, 1024**2, 1024**3, 1024**4)))
 return f'{float(value) * factors[source] / factors[target]:.8g} {target}'

def calculation(query):
 if len(query) > 79:
  return None
 binary = {ast.Add: operator.add, ast.Sub: operator.sub,
           ast.Mult: operator.mul, ast.Div: operator.truediv}
 unary = {ast.UAdd: operator.pos, ast.USub: operator.neg}

 def evaluate(node):
  if isinstance(node, ast.Constant) and type(node.value) in (int, float):
   return node.value
  if isinstance(node, ast.BinOp) and type(node.op) in binary:
   return binary[type(node.op)](evaluate(node.left), evaluate(node.right))
  if isinstance(node, ast.UnaryOp) and type(node.op) in unary:
   return unary[type(node.op)](evaluate(node.operand))
  raise ValueError('Unsupported expression')

 try:
  return str(evaluate(ast.parse(query, mode='eval').body))
 except (ValueError, SyntaxError, ArithmeticError):
  return None

def application_mode(mode, *arguments):
 return run(sys.executable, __file__, mode, *arguments)


def command_button(window, layout, title, command):
 if shutil.which(command[0]):
  return window.button(layout, title, lambda: run(*command))
 return None


def volume_slider(layout, *, microphone=False):
 row = W.QHBoxLayout()
 slider = W.QSlider(C.Qt.Orientation.Horizontal)
 target = '@DEFAULT_AUDIO_SOURCE@' if microphone else '@DEFAULT_AUDIO_SINK@'
 slider.setAccessibleName(settings_text('Microphone level', 'Nivel del micrófono') if microphone
                          else settings_text('Output volume', 'Volumen de salida'))
 slider.setRange(0, 100)
 display = label(settings_text('Checking…', 'Comprobando…'), 'sub')
 slider.setEnabled(False)
 mute = W.QPushButton(settings_text('Mute', 'Silenciar'))
 mute.setEnabled(False)
 apply_volume = C.QTimer(slider)
 apply_volume.setInterval(140)
 apply_volume.setSingleShot(True)

 def show_volume(result):
  match = re.search(r'Volume:\s+(\d+(?:\.\d+)?)', result)
  if not match:
   display.setText(settings_text('No microphone available', 'Micrófono no disponible') if microphone
                   else settings_text('No audio output', 'Sin salida de audio'))
   return
  volume = round(float(match[1]) * 100)
  with C.QSignalBlocker(slider):
   slider.setValue(min(100, volume))
  slider.setEnabled(True)
  muted = '[MUTED]' in result
  display.setText(settings_text('Muted', 'Silenciado') if muted else f'{volume}%')
  mute.setText(settings_text('Unmute', 'Activar sonido') if muted else settings_text('Mute', 'Silenciar'))
  mute.setEnabled(True)

 def refresh_volume():
  read_command(slider, ('wpctl', 'get-volume', target), show_volume)

 def toggle_mute():
  slider.setEnabled(False)
  mute.setEnabled(False)
  read_command(slider, ('wpctl', 'set-mute', target, 'toggle'), lambda _: refresh_volume())

 def change_volume(value):
  if display.text().endswith('%'):
   display.setText(f'{value}%')
  apply_volume.start()

 apply_volume.timeout.connect(lambda: run('wpctl', 'set-volume', target, f'{slider.value()}%'))
 slider.valueChanged.connect(change_volume)
 mute.clicked.connect(toggle_mute)
 row.addWidget(slider, 1)
 row.addWidget(display)
 row.addWidget(mute)
 layout.addLayout(row)
 refresh_volume()
 return slider


class Controls(Window):
 def __init__(self):
  title = settings_text('Control Center', 'Centro de control')
  super().__init__(title, (690, 590), glass=True, heading=False)
  self.settings = appearance()
  self.outer.addWidget(feature_banner(title, 'controls'))
  scroll = W.QScrollArea()
  scroll.setWidgetResizable(True)
  scroll.setFrameShape(W.QFrame.Shape.NoFrame)
  surface = W.QWidget()
  self.outer.addWidget(scroll)
  scroll.setWidget(surface)
  contents = W.QVBoxLayout(surface)
  contents.setContentsMargins(0, 0, 6, 0)
  columns = W.QBoxLayout(W.QBoxLayout.Direction.LeftToRight)
  self.columns = columns
  columns.setSpacing(11)
  contents.addLayout(columns)
  connected = W.QVBoxLayout()
  desktop = W.QVBoxLayout()
  columns.addLayout(connected, 1)
  columns.addLayout(desktop, 1)
  connectivity = self.card(connected, settings_text('Connectivity', 'Conectividad'))
  connectivity.addWidget(RadioToggle('wifi'))
  connectivity.addWidget(RadioToggle('bluetooth'))
  appearance_card = self.card(desktop, settings_text('Appearance', 'Apariencia'))
  self.dark_switch = self.toggle_row(appearance_card, settings_text('Dark mode', 'Modo oscuro'))
  self.dark_switch.toggled.connect(self.set_dark)
  self.lightweight_switch = self.toggle_row(appearance_card, settings_text('Lightweight mode', 'Modo ligero'))
  self.lightweight_switch.toggled.connect(self.set_lightweight)
  self.quiet_switch = self.toggle_row(appearance_card, settings_text('Do not disturb', 'No molestar'))
  self.quiet_switch.toggled.connect(self.set_quiet)
  watch_settings(self, self.settings, self.sync_switches)
  sound = self.card(connected, settings_text('Output volume', 'Volumen de salida'))
  volume_slider(sound)
  volume_slider(self.card(desktop, settings_text('Microphone', 'Micrófono')), microphone=True)
  connected.addStretch()
  desktop.addStretch()
  brightness_panel(self.card(contents, settings_text('Internal display brightness', 'Brillo de la pantalla interna')))
  actions = W.QHBoxLayout()
  self.button(actions, settings_text('Display', 'Pantalla'), lambda: application_mode('settings', 'Display'))
  self.button(actions, settings_text('Settings', 'Ajustes'), lambda: application_mode('settings'))
  command_button(self, actions, settings_text('Capture', 'Captura'), ('spectacle',))
  contents.addLayout(actions)
  contents.addStretch()

 def resizeEvent(self, event):
  super().resizeEvent(event)
  minimum = sum(self.columns.itemAt(index).minimumSize().width() for index in range(self.columns.count()))
  direction = (W.QBoxLayout.Direction.LeftToRight if self.width() >= minimum + 70
               else W.QBoxLayout.Direction.TopToBottom)
  self.columns.setDirection(direction)

 def toggle_row(self, parent, title):
  row = W.QHBoxLayout()
  caption = label(title, 'widgetTitle')
  caption.setWordWrap(True)
  row.addWidget(caption, 1)
  toggle = ToggleSwitch(title)
  row.addWidget(toggle)
  parent.addLayout(row)
  return toggle

 def sync_switches(self):
  self.settings.sync()
  for switch, enabled in (
   (self.dark_switch, dark_appearance(self.settings)),
   (self.lightweight_switch, graphics_profile(self.settings) == 'essential'),
   (self.quiet_switch, self.settings.value('notifications/quiet', False, type=bool)),
  ):
   with C.QSignalBlocker(switch):
    switch.setChecked(enabled)

 def set_dark(self, checked):
  self.settings.setValue('appearance/mode', 'dark' if checked else 'light')
  self.settings.sync()
  apply_palette(app, checked, self.settings.value('appearance/accent', '#6879df'),
                self.settings.value('appearance/text_scale', 100, type=int), icon_variant(self.settings))

 def set_lightweight(self, checked):
  self.settings.setValue('appearance/graphics_profile', 'essential' if checked else 'silver')
  self.settings.sync()

 def set_quiet(self, checked):
  self.settings.setValue('notifications/quiet', checked)
  self.settings.sync()


class Settings(Window):
 sections = tuple(item[0] for item in SECTIONS)
 accents = ('#6879df', '#647e69', '#a66365', '#9d694a', '#9b853e', '#3c8586', '#5680a3', '#8767a5')
 groups = (
  ('All settings', 'Todos los ajustes', ()),
  ('Connections', 'Conexiones', ('Network', 'Bluetooth', 'Linked devices', 'Internet')),
  ('Desktop and sound', 'Escritorio y sonido', ('Display', 'Personalization', 'Desktop', 'Wallpaper',
                                              'Sound', 'Notifications', 'Focus')),
  ('Device and input', 'Equipo y entrada', ('Users', 'Power', 'Storage', 'Keyboard', 'Pointer',
                                           'Accessibility', 'Language', 'Date and time', 'Printers', 'Devices', 'About')),
  ('Apps and maintenance', 'Apps y mantenimiento', ('Applications', 'Startup', 'Gaming', 'Privacy', 'Security',
                                                    'Updates', 'Recovery', 'Backup')),
 )

 def __init__(self, initial='Home'):
  super().__init__(settings_text('One Settings', 'Ajustes'), (1020, 675), glass=True, heading=False)
  self.settings = appearance()
  self.preference_widgets = {}
  self.display_panel = None
  self.backup_panel = None
  self.recovery_panel = None
  self.system_pages = SystemPages(self, application_mode, command_button)
  self.pages = {}
  self.history = []
  self.history_index = -1
  self.replaying_history = False
  body = W.QHBoxLayout()
  body.setSpacing(13)
  self.outer.addLayout(body, 1)
  sidebar = W.QFrame(objectName='sidebar')
  sidebar.setFixedWidth(232)
  rail = W.QVBoxLayout(sidebar)
  rail.setContentsMargins(10, 12, 10, 12)
  rail.setSpacing(9)
  profile = W.QFrame(objectName='settingsProfile')
  profile_row = W.QHBoxLayout(profile)
  profile_row.setContentsMargins(9, 7, 9, 7)
  avatar = W.QLabel()
  avatar.setPixmap(one_icon('settings').pixmap(35, 35))
  profile_row.addWidget(avatar)
  profile_text = W.QVBoxLayout()
  profile_text.setSpacing(1)
  profile_text.addWidget(label(settings_text('Settings', 'Ajustes'), 'widgetTitle'))
  profile_text.addWidget(label(build_label(), 'status'))
  profile_row.addLayout(profile_text, 1)
  rail.addWidget(profile)
  navigation_row = W.QHBoxLayout()
  self.back = W.QToolButton()
  self.forward = W.QToolButton()
  for button, caption, icon, key, step in (
   (self.back, settings_text('Back', 'Atrás'), '‹', 'Alt+Left', -1),
   (self.forward, settings_text('Forward', 'Adelante'), '›', 'Alt+Right', 1),
  ):
   button.setText(icon)
   button.setObjectName('settingsNavArrow')
   button.setAccessibleName(caption)
   button.setToolTip(caption)
   button.setShortcut(G.QKeySequence(key))
   button.clicked.connect(lambda _, step=step: self.navigate_history(step))
   navigation_row.addWidget(button)
  navigation_row.addStretch()
  rail.addLayout(navigation_row)
  self.query = W.QLineEdit(placeholderText=settings_text('Search settings', 'Buscar en Ajustes'))
  self.query.setClearButtonEnabled(True)
  self.query.addAction(one_icon('search'), W.QLineEdit.ActionPosition.LeadingPosition)
  rail.addWidget(self.query)
  self.category = W.QComboBox()
  self.category.setAccessibleName(settings_text('Settings category', 'Categoría de ajustes'))
  for english, spanish, sections in self.groups:
   self.category.addItem(settings_text(english, spanish), sections)
  rail.addWidget(self.category)
  self.navigation = W.QListWidget(objectName='sections')
  self.navigation.setIconSize(C.QSize(23, 23))
  self.navigation.setHorizontalScrollBarPolicy(C.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
  self.navigation.setTextElideMode(C.Qt.TextElideMode.ElideRight)
  for name, spanish, icon, _keywords in SECTIONS:
   title = settings_text(name, spanish)
   item = W.QListWidgetItem(one_icon(icon), title, self.navigation)
   item.setToolTip(title)
  rail.addWidget(self.navigation, 1)
  body.addWidget(sidebar)
  self.stack = W.QStackedWidget()
  self.stack.setMinimumSize(0, 0)
  self.stack.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Ignored)
  self.empty = label(settings_text('No settings found', 'No se encontraron ajustes'), 'heading')
  self.empty.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
  self.empty.hide()
  body.addWidget(self.stack, 1)
  body.addWidget(self.empty, 1)
  self.navigation.currentRowChanged.connect(self.show_section)
  self.select_section(initial if initial in self.sections else 'Home')
  self.query.textChanged.connect(self.filter_sections)
  self.category.currentIndexChanged.connect(lambda _: self.filter_sections(self.query.text()))
  self.resize(self.size().boundedTo(self.screen().availableGeometry().size()))

 @staticmethod
 def section_title(section):
  name, spanish, _icon, _keywords = SECTIONS[Settings.sections.index(section)]
  return settings_text(name, spanish)

 def select_section(self, section):
  with C.QSignalBlocker(self.query), C.QSignalBlocker(self.category):
   self.query.clear()
   if self.category.currentData() and section not in self.category.currentData():
    self.category.setCurrentIndex(0)
  with C.QSignalBlocker(self.navigation):
   self.filter_sections('')
   self.navigation.setCurrentRow(self.sections.index(section))
  self.show_section(self.sections.index(section))

 def navigate_history(self, step):
  index = self.history_index + step
  if 0 <= index < len(self.history):
   self.history_index = index
   self.replaying_history = True
   try:
    self.select_section(self.history[index])
   finally:
    self.replaying_history = False

 def show_section(self, index):
  if index < 0:
   return
  section = self.sections[index]
  if not self.replaying_history and (self.history_index < 0 or self.history[self.history_index] != section):
   self.history[self.history_index + 1:] = [section]
   self.history_index = len(self.history) - 1
  self.back.setEnabled(self.history_index > 0)
  self.forward.setEnabled(self.history_index < len(self.history) - 1)
  if section not in self.pages:
   scroll, layout = self.page(section)
   native = {
    'Personalization': self.build_personalization, 'Wallpaper': self.build_wallpaper,
    'Desktop': self.build_desktop, 'Display': self.build_display, 'Sound': self.build_sound,
    'Network': self.build_network, 'Keyboard': self.build_keyboard, 'Storage': self.build_storage,
    'Accessibility': self.build_accessibility, 'Updates': self.build_updates, 'About': self.build_about,
    'Recovery': self.build_recovery,
    'Notifications': self.build_notifications, 'Focus': self.build_focus, 'Startup': self.build_startup,
   }
   if section in native:
    native[section](layout)
   else:
    self.system_pages.build(section, layout)
   layout.addStretch()
   self.pages[section] = scroll
  self.stack.setCurrentWidget(self.pages[section])

 def filter_sections(self, query):
  first = None
  term = search_text(query.strip())
  group = self.category.currentData()
  for index, (name, spanish, _icon, keywords) in enumerate(SECTIONS):
   haystack = search_text(f'{name} {spanish} {keywords}')
   matches = all(word in haystack for word in term.split()) if term else not group or name in group
   self.navigation.item(index).setHidden(not matches)
   if matches and first is None:
    first = index
  self.empty.setVisible(first is None)
  self.stack.setVisible(first is not None)
  current = self.navigation.currentItem()
  if first is not None and (current is None or current.isHidden()):
   self.navigation.setCurrentRow(first)

 def page(self, title):
  scroll = W.QScrollArea(objectName='settingsScroll')
  scroll.setWidgetResizable(True)
  page = W.QWidget(objectName='settingsPage')
  scroll.viewport().setAutoFillBackground(False)
  layout = W.QVBoxLayout(page)
  layout.setContentsMargins(5, 1, 5, 5)
  layout.setSpacing(10)
  if title != 'Home':
   header = W.QFrame(objectName='settingsHeader')
   header_layout = W.QHBoxLayout(header)
   header_layout.setContentsMargins(17, 13, 17, 13)
   icon = W.QLabel()
   icon.setPixmap(one_icon(SECTIONS[self.sections.index(title)][2]).pixmap(45, 45))
   header_layout.addWidget(icon)
   header_layout.addWidget(label(self.section_title(title), 'heading'), 1)
   layout.addWidget(header)
  scroll.setWidget(page)
  self.stack.addWidget(scroll)
  return scroll, layout

 def build_personalization(self, page):
  body = W.QHBoxLayout()
  page.addLayout(body)
  main = W.QVBoxLayout()
  body.addLayout(main, 2)
  side = W.QVBoxLayout()
  body.addLayout(side, 1)
  modes = self.card(main, settings_text('Appearance', 'Apariencia'))
  choices = W.QHBoxLayout()
  modes.addLayout(choices)
  self.mode_buttons = W.QButtonGroup(self)
  original = wallpaper_path(self.settings, False, custom=False)
  dark_path = wallpaper_path(self.settings, True, custom=False)
  previews = (('light', settings_text('Light', 'Claro'), original),
              ('dark', settings_text('Dark', 'Oscuro'), dark_path),
              ('auto', settings_text('Auto', 'Automático'), original))
  for mode, title, path in previews:
   button = W.QToolButton(text=title)
   button.setCheckable(True)
   button.setToolButtonStyle(C.Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
   preview = G.QPixmap(path).scaled(166, 88, C.Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                   C.Qt.TransformationMode.SmoothTransformation)
   if mode == 'auto' and not preview.isNull():
    alternate = G.QPixmap(dark_path).scaled(preview.size())
    painter = G.QPainter(preview)
    half = preview.width() // 2
    painter.drawPixmap(half, 0, alternate.copy(half, 0, preview.width() - half, preview.height()))
    painter.end()
   button.setIcon(G.QIcon(preview))
   button.setIconSize(C.QSize(112, 64))
   button.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Fixed)
   button.setChecked(mode == appearance_mode(self.settings))
   self.mode_buttons.addButton(button)
   button.clicked.connect(lambda checked=False, value=mode: self.save('mode', value))
   choices.addWidget(button, 1)
  row = W.QHBoxLayout()
  row.addWidget(label(settings_text('Accent color', 'Color de acento'), 'widgetTitle'))
  modes.addLayout(row)
  row = W.QHBoxLayout()
  self.accents_group = W.QButtonGroup(self)
  chosen = self.settings.value('appearance/accent', self.accents[0])
  for color in self.accents:
   button = W.QToolButton()
   button.setAccessibleName(f'Accent {color}')
   button.setCheckable(True)
   button.setChecked(color == chosen)
   button.setFixedSize(20, 20)
   button.setStyleSheet(f'QToolButton {{background:{color}; border-radius:10px; padding:0; border: 2px solid white;}}'
                        'QToolButton:checked {border: 2px solid #293447;}')
   self.accents_group.addButton(button)
   button.clicked.connect(lambda checked=False, value=color: self.save('accent', value))
   row.addWidget(button)
  row.addStretch()
  modes.addLayout(row)
  forms = W.QFormLayout()
  icon_choices = W.QComboBox()
  icon_choices.addItem(settings_text('Match appearance', 'Según la apariencia'), '')
  for style in ('Standard', 'Dark', 'Clear', 'Tinted', 'Monochrome'):
   icon_choices.addItem(f'One Icons {style}', style)
  icon_choices.setCurrentIndex(max(0, icon_choices.findData(self.settings.value('appearance/icons', ''))))
  icon_choices.currentIndexChanged.connect(lambda: self.save('icons', icon_choices.currentData()))
  forms.addRow(settings_text('Icon style', 'Estilo de iconos'), icon_choices)
  modes.addLayout(forms)
  for directory in G.QIcon.themeSearchPaths():
   manifest = P(directory) / 'OneIconsStandard/vivid-icons.txt'
   if manifest.is_file():
    self.button(modes, settings_text('Browse Vivid icons', 'Ver catálogo de iconos Vivid'),
                lambda manifest=manifest: self.show_vivid_icons(manifest))
    break

  destinations = self.card(main, settings_text('Personalize your workspace', 'Personaliza tu espacio de trabajo'))
  self.button(destinations, self.section_title('Wallpaper'), lambda: self.select_section('Wallpaper'))
  self.button(destinations, self.section_title('Desktop'), lambda: self.select_section('Desktop'))
  main.addStretch()

  device = self.card(side, settings_text('This device', 'Este equipo'))
  device.addWidget(label(platform.node(), 'widgetTitle'))
  artwork = GlassArtwork(asset('oneos-icon.svg'))
  artwork.setMinimumHeight(98)
  device.addWidget(artwork)
  device.addWidget(label(f'{platform.machine()} · Linux {platform.release().split("-")[0]}', 'sub'))
  quick = self.card(side, settings_text('Performance', 'Rendimiento'))
  profiles = W.QComboBox()
  descriptions = {
   'essential': settings_text('Opaque panels and reduced animation. The compositor stops at next sign-in.',
                              'Paneles opacos y menos animación. El compositor se desactiva al volver a iniciar sesión.'),
   'silver': settings_text('Adaptive translucent panels and dock animation.', 'Paneles translúcidos y animación del dock.'),
   'ultra': settings_text('Stronger glass reflections with compatible graphics.', 'Reflejos más marcados con gráficos compatibles.')
  }
  for key, title in (('essential', 'Essential'), ('silver', 'Silver Glass'), ('ultra', 'Ultra Glass')):
   profiles.addItem(title, key)
  profiles.setCurrentIndex(profiles.findData(graphics_profile(self.settings)))
  quick.addWidget(profiles)
  info = label(descriptions[profiles.currentData()], 'sub')
  def select_profile():
   value = profiles.currentData()
   self.save('graphics_profile', value)
   info.setText(descriptions[value])
  profiles.currentIndexChanged.connect(select_profile)
  info.setWordWrap(True)
  quick.addWidget(info)
  side.addStretch()

 def show_vivid_icons(self, manifest):
  catalog = W.QDialog(self)
  title = settings_text('Vivid icons', 'Iconos Vivid')
  catalog.setWindowTitle(title)
  catalog.resize(820, 600)
  layout = W.QVBoxLayout(catalog)
  names = manifest.read_text(encoding='utf-8').splitlines()
  layout.addWidget(feature_banner(title, 'appearance', settings_text(f'{len(names)} designs', f'{len(names)} diseños')))
  query = W.QLineEdit(placeholderText=settings_text('Filter by icon name', 'Filtrar por nombre de icono'))
  query.setClearButtonEnabled(True)
  layout.addWidget(query)
  gallery = W.QListWidget(objectName='appGrid')
  gallery.setViewMode(W.QListView.ViewMode.IconMode)
  gallery.setResizeMode(W.QListView.ResizeMode.Adjust)
  gallery.setMovement(W.QListView.Movement.Static)
  gallery.setIconSize(C.QSize(55, 55))
  gallery.setGridSize(C.QSize(104, 100))
  gallery.setLayoutMode(W.QListView.LayoutMode.Batched)
  gallery.setWordWrap(True)
  for name in names:
   icon = manifest.parent / 'scalable/vivid' / f'oneos-vivid-{name}.svg'
   title = name.replace('-', ' ').title()
   item = W.QListWidgetItem(G.QIcon(str(icon)), title, gallery)
   item.setToolTip(name)
  layout.addWidget(gallery, 1)
  def filter_icons(value):
   term = search_text(value.strip())
   for index in range(gallery.count()):
    item = gallery.item(index)
    item.setHidden(term not in search_text(item.text()))
  query.textChanged.connect(filter_icons)
  catalog.exec()

 def build_startup(self, page):
  panel = self.card(page, settings_text('Apps to start after sign-in', 'Aplicaciones al iniciar sesión'))
  choices = W.QListWidget()
  choices.setAccessibleName(settings_text('Startup applications', 'Aplicaciones de inicio'))
  choices.setMinimumHeight(190)
  enabled = set(self.settings.value('desktop/startup_apps', [], type=list))
  for entry in applications():
   identity = entry.get_id()
   if not identity:
    continue
   item = W.QListWidgetItem(application_icon(entry), entry.get_display_name(), choices)
   item.setData(C.Qt.ItemDataRole.UserRole, identity)
   item.setFlags(item.flags() | C.Qt.ItemFlag.ItemIsUserCheckable)
   item.setCheckState(C.Qt.CheckState.Checked if identity in enabled else C.Qt.CheckState.Unchecked)

  def changed():
   selected = [choices.item(index).data(C.Qt.ItemDataRole.UserRole) for index in range(choices.count())
               if choices.item(index).checkState() == C.Qt.CheckState.Checked]
   self.settings.setValue('desktop/startup_apps', selected)
   self.settings.sync()

  choices.itemChanged.connect(changed)
  panel.addWidget(choices)

 def build_wallpaper(self, page):
  wallpaper = self.card(page, settings_text('Wallpaper', 'Fondo de pantalla'))
  self.wallpaper_preview = W.QLabel()
  self.wallpaper_preview.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
  self.wallpaper_preview.setFixedHeight(184)
  wallpaper.addWidget(self.wallpaper_preview)
  self.wallpaper_label = label(role='sub')
  wallpaper.addWidget(self.wallpaper_label)
  actions = W.QHBoxLayout()
  self.button(actions, settings_text('Choose image…', 'Elegir imagen…'), self.choose_wallpaper)
  self.button(actions, settings_text('Use Silver Flow', 'Usar Silver Flow'), lambda: self.save('wallpaper', ''))
  wallpaper.addLayout(actions)
  self.update_wallpaper_label()

 def build_desktop(self, page):
  placement = self.card(page, settings_text('Desktop navigation', 'Navegación del escritorio'))
  style = W.QComboBox()
  style.setAccessibleName(settings_text('Panel layout', 'Distribución de barras'))
  style.addItem(settings_text('Bottom taskbar', 'Barra de tareas inferior'), 'taskbar')
  style.addItem(settings_text('Top bar and floating dock', 'Barra superior y dock flotante'), 'classic')
  style.setCurrentIndex(1 if self.settings.value('desktop/layout', 'classic') == 'classic' else 0)
  placement.addWidget(style)

  def change_layout():
   self.settings.setValue('desktop/layout', style.currentData())
   self.settings.sync()
   dock_frame.setVisible(style.currentData() == 'classic')
  style.currentIndexChanged.connect(change_layout)
  self.option(placement, settings_text('Show desktop widgets', 'Mostrar widgets del escritorio'), 'desktop/widgets', False)
  dock_frame = W.QFrame(objectName='card')
  dock = W.QVBoxLayout(dock_frame)
  dock.setContentsMargins(18, 16, 18, 16)
  dock.addWidget(label('One Dock', 'widgetTitle'))
  dock_frame.setVisible(style.currentData() == 'classic')
  page.addWidget(dock_frame)
  alignment = W.QComboBox()
  for key, english, spanish in (('left', 'Left', 'Izquierda'), ('center', 'Center', 'Centro'),
                                 ('right', 'Right', 'Derecha')):
   alignment.addItem(settings_text(english, spanish), key)
  align_index = alignment.findData(self.settings.value('dock/alignment', 'center', type=str))
  alignment.setCurrentIndex(align_index if align_index >= 0 else 1)
  alignment.setAccessibleName(settings_text('Dock position', 'Posición del dock'))
  alignment.currentIndexChanged.connect(lambda _: self.save_dock('alignment', alignment.currentData()))
  dock.addWidget(alignment)
  hide = W.QCheckBox(settings_text('Hide automatically', 'Ocultar automáticamente'))
  hide.setChecked(self.settings.value('dock/auto_hide', False, type=bool))
  hide.toggled.connect(lambda checked: self.save_dock('auto_hide', checked))
  dock.addWidget(hide)
  self.option(dock, settings_text('Hide when a window is maximized', 'Ocultar al maximizar una ventana'),
              'dock/hide_maximized', False)
  screens = [('', settings_text('Primary monitor', 'Monitor principal'))]
  screens += [(screen.name(), screen.name()) for screen in app.screens() if screen.name()]
  dock.addWidget(label(settings_text('Monitor for desktop panels', 'Monitor de las barras del escritorio'), 'sub'))
  preferences_combo(dock, settings_text('Monitor for desktop panels', 'Monitor de las barras del escritorio'),
                    'desktop/panel_monitor', screens, '')
  self.option(dock, settings_text('Animate dock icons', 'Animar iconos del dock'), 'dock/hover_motion', True)

 def build_display(self, page):
  self.display_panel = DisplayPanel()
  self.card(page, settings_text('Active displays', 'Pantallas activas')).addWidget(self.display_panel)
  brightness_panel(self.card(page, settings_text('Internal display brightness', 'Brillo de la pantalla interna')))

 def build_sound(self, page):
  volume_slider(self.card(page, settings_text('Output volume', 'Volumen de salida')))
  panel = self.card(page, settings_text('Default devices', 'Dispositivos predeterminados'))
  audio_devices(panel, 'sink')
  audio_devices(panel, 'source')
  application_volume(self.card(page, settings_text('Per-app volume', 'Volumen por aplicación')))
  command_button(self, page, settings_text('Advanced mixer', 'Mezclador avanzado'), ('systemsettings', 'kcm_pulseaudio'))

 def build_network(self, page):
  self.card(page, settings_text('Wi-Fi networks', 'Redes Wi-Fi')).addWidget(NetworkPanel())
  self.card(page, settings_text('Saved Wi-Fi networks', 'Redes Wi-Fi guardadas')).addWidget(WifiProfiles())
  command_button(self, page, settings_text('Advanced connections', 'Conexiones avanzadas'), ('nm-connection-editor',))

 def build_keyboard(self, page):
  self.card(page, settings_text('Keyboard layout', 'Distribución del teclado')).addWidget(KeyboardPanel())

 def build_storage(self, page):
  usage = shutil.disk_usage(home)
  title = settings_text('Home filesystem', 'Sistema de archivos personal')
  storage = self.card(page, title)
  amount = C.QLocale().formattedDataSize
  storage.addWidget(label(settings_text(f'{amount(usage.free)} free of {amount(usage.total)}',
                                       f'{amount(usage.free)} libres de {amount(usage.total)}'), 'metric'))
  bar = W.QProgressBar()
  bar.setValue(round(100 * usage.used / usage.total))
  storage.addWidget(bar)
  self.button(storage, settings_text('Open One Files', 'Abrir One Files'), lambda: application_mode('files'))
  system_output(self.card(page, settings_text('Volumes', 'Volúmenes')), 'lsblk',
                ('lsblk', '-o', 'NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS'))

 def build_accessibility(self, page):
  preferences = self.card(page, settings_text('Visual effects', 'Efectos visuales'))
  self.add_preference(preferences, settings_text('Reduce transparency', 'Reducir transparencia'), 'reduce_transparency')
  self.add_preference(preferences, settings_text('Reduce motion', 'Reducir movimiento'), 'reduce_motion')
  size = self.card(page, settings_text('Text size', 'Tamaño del texto'))
  preferences_combo(size, settings_text('Text size', 'Tamaño del texto'), 'appearance/text_scale',
                    [(100, '100 %'), (110, '110 %'), (125, '125 %'), (140, '140 %')], 100)

 def build_recovery(self, page):
  self.recovery_panel = RecoveryPanel()
  self.card(page, settings_text('Reset this PC', 'Restablecer este equipo')).addWidget(self.recovery_panel)
  portable_preferences(self.card(page, settings_text('Portable preferences', 'Preferencias portátiles')))

 def build_updates(self, page):
  self.card(page, settings_text('One OS update channel', 'Canal de actualizaciones de One OS')).addWidget(UpdatePanel())
  packages = self.card(page, settings_text('System packages', 'Paquetes del sistema'))
  pending_button(packages, settings_text('List available updates', 'Consultar actualizaciones disponibles'),
                 ('pkcon', '--plain', 'get-updates'), settings_text('PackageKit unavailable', 'PackageKit no disponible'))
  command_button(self, packages, settings_text('Manage system updates', 'Gestionar actualizaciones del sistema'),
                 ('plasma-discover', '--mode', 'update'))
  self.button(page, settings_text('Open One Store', 'Abrir One Store'), lambda: application_mode('store'))

 def build_about(self, page):
  info = self.card(page, build_label())
  info.addWidget(label(f'Linux {platform.release()} · {platform.machine()}', 'metric'))
  system_output(info, 'CPU', ('lscpu',))
  self.button(page, settings_text('About One OS', 'Acerca de One OS'), lambda: application_mode('about'))

 def build_notifications(self, page):
  preferences = self.card(page, settings_text('Notification delivery', 'Entrega de notificaciones'))
  self.option(preferences, settings_text('Show banners', 'Mostrar avisos emergentes'), 'notifications/banners', True)
  self.option(preferences, settings_text('Application update notices', 'Avisos de actualizaciones de apps'),
              'notifications/app_updates', True)
  preferences.addWidget(label(settings_text('The notification center keeps the current session’s history.',
                                            'El centro conserva el historial de la sesión actual.'), 'sub'))
  sounds = self.card(page, settings_text('Notification sound', 'Sonido de notificaciones'))
  self.option(sounds, settings_text('Play a sound for notifications', 'Reproducir sonido con las notificaciones'),
              'notifications/sounds', True)
  row = W.QHBoxLayout()
  tone = W.QComboBox()
  tone.setAccessibleName(settings_text('Notification tone', 'Tono de notificación'))
  for value, english, spanish in NOTIFICATION_CHOICES:
   tone.addItem(settings_text(english, spanish), value)
  tone.setCurrentIndex(max(0, tone.findData(self.settings.value('notifications/tone', 'crystal'))))
  def save_tone():
   self.settings.setValue('notifications/tone', tone.currentData())
   self.settings.sync()
  tone.currentIndexChanged.connect(save_tone)
  row.addWidget(tone, 1)
  player = SoundPlayer(self)
  self.button(row, settings_text('Test sound', 'Probar sonido'), lambda: player.play(tone.currentData()))
  sounds.addLayout(row)
  self.button(page, self.section_title('Focus'), lambda: self.select_section('Focus'))

 def build_focus(self, page):
  panel = self.card(page, settings_text('Do not disturb', 'No molestar'))
  self.option(panel, settings_text('Silence notification sounds and banners', 'Silenciar sonidos y avisos emergentes'),
              'notifications/quiet', False)

 def option(self, layout, title, key, fallback):
  toggle = W.QCheckBox(title)
  toggle.setChecked(self.settings.value(key, fallback, type=bool))
  def save(value):
   self.settings.setValue(key, value)
   self.settings.sync()
  toggle.toggled.connect(save)
  layout.addWidget(toggle)

 def closeEvent(self, event):
  if ((self.display_panel and self.display_panel.busy) or (self.backup_panel and self.backup_panel.process)
          or (self.recovery_panel and self.recovery_panel.busy)):
   event.ignore()
   return
  super().closeEvent(event)

 def add_preference(self, layout, title, key):
  check = W.QCheckBox(title)
  check.setChecked(self.settings.value('appearance/' + key, False, type=bool))
  check.toggled.connect(lambda checked: self.save(key, checked))
  self.preference_widgets.setdefault(key, []).append(check)
  layout.addWidget(check)

 def save(self, key, value):
  self.settings.setValue('appearance/' + key, value)
  self.settings.sync()
  if key in ('mode', 'accent', 'icons'):
   apply_palette(app, dark_appearance(self.settings),
                 self.settings.value('appearance/accent', self.accents[0]),
                 self.settings.value('appearance/text_scale', 100, type=int), icon_variant(self.settings))
   if hasattr(self, 'wallpaper_label'):
    self.update_wallpaper_label()
  elif key == 'wallpaper':
   self.update_wallpaper_label()
  for check in self.preference_widgets.get(key, ()):
   with C.QSignalBlocker(check):
    check.setChecked(value)

 def save_dock(self, key, value):
  self.settings.setValue('dock/' + key, value)
  self.settings.sync()

 def update_wallpaper_label(self):
  path = self.settings.value('appearance/wallpaper', '')
  self.wallpaper_label.setText(P(path).name if path else 'Silver Flow')
  original = asset('oneos-dark.svg') if dark_appearance(self.settings) else asset('oneos.svg')
  if not original.is_file():
   original = '/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg'
  reader = G.QImageReader(path or str(original))
  dimensions = reader.size()
  if dimensions.isValid():
   reader.setScaledSize(dimensions.scaled(C.QSize(460, 180), C.Qt.AspectRatioMode.KeepAspectRatio))
  self.wallpaper_preview.setPixmap(G.QPixmap.fromImage(reader.read()))

 def choose_wallpaper(self):
  path, _ = W.QFileDialog.getOpenFileName(self, settings_text('Choose wallpaper', 'Elegir fondo de pantalla'),
                                         str(home), 'Images (*.png *.jpg *.jpeg *.webp *.svg)')
  if path and not G.QImageReader(path).canRead():
   W.QMessageBox.warning(self, settings_text('Wallpaper', 'Fondo de pantalla'),
                         settings_text('This image could not be opened.', 'No se pudo abrir esta imagen.'))
  elif path:
   self.save('wallpaper', path)


class About(Window):
 def __init__(self):
  super().__init__('One OS by iOne', (365, 470), glass=True, heading=False)
  v = self.card(self.outer, 'One OS by iOne')
  orbit = GlassArtwork(asset('oneos-icon.svg'))
  orbit.setMinimumHeight(135)
  v.addWidget(orbit)
  title = label('One OS', 'heroTitle')
  title.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
  v.addWidget(title)
  version = label(build_label(), 'sub')
  version.setAlignment(C.Qt.AlignmentFlag.AlignCenter)
  v.addWidget(version)
  v.addWidget(W.QLabel('Linux '+platform.release()+'\nArchitecture: '+platform.machine()))
  cpu=output('lscpu');model=next((x.split(':',1)[1].strip() for x in cpu.splitlines() if x.startswith('Model name:')),platform.processor())
  v.addWidget(W.QLabel(model));v.addWidget(W.QLabel('RAM: '+str(round(os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')/2**30,1))+' GiB'))
  v.addWidget(W.QLabel('Home storage: '+str(round(shutil.disk_usage(home).total/2**30,1))+' GiB'));self.outer.addStretch()
class Welcome(Window):
 def __init__(self, *, first_run=False):
  super().__init__(settings_text('Welcome to One OS', 'Bienvenida a One OS'), (750, 450), glass=True, heading=False)
  self.first_run = first_run
  live = bool(installer_command())
  panel = W.QFrame(objectName='contentWell')
  content = W.QVBoxLayout(panel)
  content.setContentsMargins(10, 10, 10, 10)
  content.setSpacing(10)
  scene = W.QFrame(objectName='featureSurface')
  hero = W.QHBoxLayout(scene)
  hero.setContentsMargins(20, 15, 20, 15)
  message = W.QVBoxLayout()
  message.addStretch()
  message.addWidget(label('One OS', 'featureTitle'))
  message.addWidget(label(build_label(), 'featureDetail'))
  if live:
   introduction = label(settings_text('Try the system from the Live session or install it on a drive.',
                                      'Prueba el sistema en modo Live o instálalo en un disco.'), 'featureDetail')
   introduction.setWordWrap(True)
   message.addWidget(introduction)
   install = self.button(message, settings_text('Install One OS', 'Instalar One OS'), lambda: launch_installer(self))
   install.setObjectName('primary')
  start = self.button(message, settings_text('Explore the desktop', 'Explorar el escritorio'), self.close)
  if not live:
   start.setObjectName('primary')
  message.addStretch()
  hero.addLayout(message, 1)

  hero.addWidget(GlassArtwork(asset('oneos-icon.svg')), 1)
  content.addWidget(scene, 1)
  shortcuts = W.QHBoxLayout()
  for name, icon_name, target in (
   ('Wi-Fi', 'network-wireless', ('settings', 'Network')),
   (settings_text('Keyboard', 'Teclado'), 'input-keyboard', ('settings', 'Keyboard')),
   (settings_text('Appearance', 'Apariencia'), 'appearance', ('settings', 'Personalization')),
   (settings_text('Language', 'Idioma'), 'language', ('settings', 'Language')),
   (settings_text('Files', 'Archivos'), 'system-file-manager', ('files',)),
  ):
   button = W.QToolButton(text=name, objectName='welcomeShortcut')
   button.setToolButtonStyle(C.Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
   button.setIcon(one_icon(icon_name))
   button.setIconSize(C.QSize(33, 33))
   button.setMinimumHeight(75)
   button.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Fixed)
   button.clicked.connect(lambda checked=False, target=target: application_mode(*target))
   shortcuts.addWidget(button)
  content.addLayout(shortcuts)
  self.outer.addWidget(panel, 1)

 def showEvent(self, event):
  super().showEvent(event)
  if self.first_run:
   preferences = appearance()
   preferences.setValue('startup/welcomed', True)
   preferences.sync()
   self.first_run = False

class ProductivityWindow(Window):
 def __init__(self, title, panel, size):
  super().__init__(title, size, glass=True, heading=False)
  self.panel = panel
  self.outer.addWidget(panel, 1)

 def closeEvent(self, event):
  if ((isinstance(self.panel, Notes) and not self.panel.confirm_draft())
          or (isinstance(self.panel, TextEditor) and not self.panel.discard())):
   event.ignore()
   return
  super().closeEvent(event)


class Dashboard(Window):
 def __init__(self):
  super().__init__('One Dashboard',(370,600));v=self.card(self.outer,'Welcome to One OS');self.clock=W.QLabel();self.clock.setObjectName('heading');v.addWidget(self.clock)
  self.timer=C.QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(1000);self.tick()
  v=self.card(self.outer,'Today');cal=W.QCalendarWidget();v.addWidget(cal)
  v=self.card(self.outer,'Quick access')
  for label,mode in [('One Files','files'),('One Search','search'),('Control Center','controls'),('About One OS','about')]:self.button(v,label,lambda mode=mode:run('one-ui',mode))
 def tick(self):self.clock.setText(datetime.datetime.now().strftime('%H:%M\n%A, %d %B'))
class StoreWindow(Window):
 def __init__(self):
  super().__init__('One Store', (970, 655), glass=True, heading=False)
  from one_store import Store
  self.store = Store()
  self.outer.addWidget(self.store, 1)

 def closeEvent(self, event):
  if self.store.process is not None:
   event.ignore()
   return
  super().closeEvent(event)


if __name__ == '__main__':
 mode = sys.argv[1] if len(sys.argv) > 1 else 'dashboard'
 windows = {'files': Files, 'launcher': Launcher, 'search': Search, 'controls': Controls,
            'settings': Settings, 'about': About, 'dashboard': Dashboard, 'welcome': Welcome, 'store': StoreWindow,
            'notes': lambda: ProductivityWindow('One Notes', Notes(), (720, 505)),
            'calculator': lambda: ProductivityWindow('One Calculator', Calculator(calculation), (380, 390)),
            'monitor': lambda: ProductivityWindow('One Monitor', Monitor(), (730, 560)),
            'calendar': lambda: ProductivityWindow('One Calendar', Calendar(), (620, 510)),
            'tasks': lambda: ProductivityWindow('One Tasks', Tasks(), (600, 500)),
            'clock': lambda: ProductivityWindow('One Clock', Clock(), (540, 550)),
            'help': lambda: ProductivityWindow('One Help', Help(), (790, 605)),
            'text': lambda: ProductivityWindow('One Text', TextEditor(), (760, 550))}
 app.setDesktopFileName('one-ui-' + mode)
 app.setWindowIcon(one_icon(mode, 'application-x-executable'))
 if mode == 'settings' and len(sys.argv) > 2:
  window = Settings(sys.argv[2])
 elif mode == 'welcome':
  window = Welcome(first_run='--first-run' in sys.argv[2:])
 else:
  window = windows.get(mode, Dashboard)()
  if mode == 'text' and len(sys.argv) > 2:
   window.panel.open_file(sys.argv[2])
 window.show()
 if os.environ.get('ONEOS_SMOKE_TEST') == '1':
  C.QTimer.singleShot(200, app.quit)
 sys.exit(app.exec())

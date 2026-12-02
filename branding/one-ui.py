#!/usr/bin/env python3
"""One UI native applications using Qt Widgets, with real local system operations."""
import sys, os, shutil, subprocess, pathlib, datetime, platform, ast, operator
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from gi.repository import Gio, GLib
from silver_glass import GlassArtwork, GlassTitleBar, appearance, apply_palette, asset, label, tile_icon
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
dark = appearance().value('dark', False, type=bool)
apply_palette(app, dark)
class Window(W.QMainWindow):
 def __init__(self, title, size=(960, 650), glass=False, heading=True):
  super().__init__()
  self.glass = False
  self.setWindowTitle(title)
  frame = W.QFrame(objectName='windowSurface') if glass else W.QWidget()
  self.setCentralWidget(frame)
  self.outer = W.QVBoxLayout(frame)
  self.outer.setContentsMargins(16, 11, 16, 13)
  self.outer.setSpacing(9)
  if glass:
   self.setWindowFlag(C.Qt.WindowType.FramelessWindowHint)
   self.outer.addWidget(GlassTitleBar(self, title))
   self.grip = W.QSizeGrip(self)
   self.grip.setFixedSize(14, 14)
   self.grip.raise_()
  if heading:
   at = 1 if glass else 0
   self.outer.insertWidget(at, label(title, 'heading'))
  self.glass = glass
  self.resize(*size)

 def resizeEvent(self, event):
  super().resizeEvent(event)
  if self.glass:
   self.adjust_outline()
   self.grip.move(self.width() - 18, self.height() - 18)

 def changeEvent(self, event):
  super().changeEvent(event)
  if getattr(self, 'glass', False) and event.type() == C.QEvent.Type.WindowStateChange:
   self.adjust_outline()

 def adjust_outline(self):
  if self.isMaximized() or self.isFullScreen():
   self.clearMask()
  else:
   outline = G.QPainterPath()
   outline.addRoundedRect(C.QRectF(self.rect()), 17, 17)
   self.setMask(G.QRegion(outline.toFillPolygon().toPolygon()))

 def button(self,layout,text,fn):
  b=W.QPushButton(text);b.clicked.connect(fn);layout.addWidget(b);return b
 def card(self,layout,title):
  f=W.QFrame();f.setObjectName('card');v=W.QVBoxLayout(f);v.setContentsMargins(18,16,18,16);v.addWidget(W.QLabel(title));layout.addWidget(f);return v
class DirectoryFilter(C.QSortFilterProxyModel):
 def __init__(self, model):
  super().__init__(model)
  self.setSourceModel(model)
  self.setFilterCaseSensitivity(C.Qt.CaseSensitivity.CaseInsensitive)
  self.directory = C.QPersistentModelIndex()
  self.folder_icon = G.QIcon(str(asset('silver-folder.svg')))

 def data(self, index, role=C.Qt.ItemDataRole.DisplayRole):
  if role == C.Qt.ItemDataRole.DecorationRole and index.column() == 0:
   if self.sourceModel().isDir(self.mapToSource(index)):
    return self.folder_icon
  return super().data(index, role)

 def filterAcceptsRow(self, row, parent):
  if parent != self.directory:
   return True
  return super().filterAcceptsRow(row, parent)

class Files(Window):
 def __init__(self):
  super().__init__('One Files', (760, 510), glass=True, heading=False)
  self.history = []
  self.history_position = -1
  self.settings = appearance()
  body = W.QHBoxLayout()
  self.outer.addLayout(body, 1)
  sidebar = W.QFrame(objectName='sidebar')
  sidebar.setFixedWidth(150)
  places = W.QVBoxLayout(sidebar)
  places.setContentsMargins(8, 10, 8, 8)
  places.addWidget(label('Places', 'widgetTitle'))
  self.sidebar = W.QListWidget(objectName='places')
  places.addWidget(self.sidebar)
  body.addWidget(sidebar)
  content = W.QVBoxLayout()
  body.addLayout(content, 1)
  toolbar = W.QHBoxLayout()
  content.addLayout(toolbar)
  self.back = self.button(toolbar, '‹', lambda: self.travel(-1))
  self.back.setAccessibleName('Back')
  self.forward = self.button(toolbar, '›', lambda: self.travel(1))
  self.forward.setAccessibleName('Forward')
  self.address = W.QLineEdit()
  toolbar.addWidget(self.address, 1)
  self.address.setAccessibleName('Folder path')
  self.address.returnPressed.connect(self.enter_path)
  self.search = W.QLineEdit(placeholderText='Filter files')
  self.search.setMaximumWidth(145)
  toolbar.addWidget(self.search)

  locations = [('Home', home, 'user-home')]
  for name, folder, icon in (
   ('Desktop', GLib.UserDirectory.DIRECTORY_DESKTOP, 'user-desktop'),
   ('Documents', GLib.UserDirectory.DIRECTORY_DOCUMENTS, 'folder-documents'),
   ('Downloads', GLib.UserDirectory.DIRECTORY_DOWNLOAD, 'folder-download'),
   ('Pictures', GLib.UserDirectory.DIRECTORY_PICTURES, 'folder-pictures'),
   ('Music', GLib.UserDirectory.DIRECTORY_MUSIC, 'folder-music'),
   ('Videos', GLib.UserDirectory.DIRECTORY_VIDEOS, 'folder-videos'),
  ):
   location = GLib.get_user_special_dir(folder)
   path = P(location) if location else home / name
   if path != home and path.is_dir():
    locations.append((name, path, icon))
  locations.extend([('Devices', P('/media'), 'drive-removable-media'),
                    ('File System', P('/'), 'drive-harddisk')])
  for name, location, icon in locations:
   item = W.QListWidgetItem(G.QIcon.fromTheme(icon), name, self.sidebar)
   item.setData(C.Qt.ItemDataRole.UserRole, str(location))
  self.sidebar.itemClicked.connect(lambda item: self.go(P(item.data(C.Qt.ItemDataRole.UserRole))))

  actions = W.QHBoxLayout()
  content.addLayout(actions)
  self.folder_name = label(role='widgetTitle')
  actions.addWidget(self.folder_name, 1)
  self.button(actions, 'New folder', self.mkdir)
  self.button(actions, 'Grid', lambda: self.switch_view(0))
  self.button(actions, 'List', lambda: self.switch_view(1))
  self.views = W.QStackedWidget()
  content.addWidget(self.views, 1)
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
  self.grid.setIconSize(C.QSize(47, 47))
  self.grid.setWordWrap(True)
  self.view = W.QTreeView()
  self.view.setRootIsDecorated(False)
  self.view.setItemsExpandable(False)
  self.view.setSortingEnabled(True)
  self.view.sortByColumn(0, C.Qt.SortOrder.AscendingOrder)
  for view in (self.grid, self.view):
   view.setModel(self.filter)
   view.activated.connect(self.activate)
   view.clicked.connect(self.inspect)
   self.views.addWidget(view)
  self.view.setColumnWidth(0, 205)
  self.recent_panel = W.QFrame(objectName='card')
  recent_layout = W.QVBoxLayout(self.recent_panel)
  recent_layout.setContentsMargins(10, 7, 10, 7)
  recent_layout.addWidget(label('Recent Files', 'widgetTitle'))
  self.recent_empty = label('Files you open here will appear in this list.', 'sub')
  recent_layout.addWidget(self.recent_empty)
  self.recent_list = W.QListWidget()
  self.recent_list.setMaximumHeight(93)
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
  self.go(home)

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
  if remember and (self.history_position < 0 or self.history[self.history_position] != path):
   self.history = self.history[:self.history_position + 1] + [path]
   self.history_position = len(self.history) - 1
  self.path = path
  self.address.setText(str(path))
  self.folder_name.setText('My Files' if path == home else path.name or '/')
  self.info.setText('')
  self.search.clear()
  index = self.model.setRootPath(str(path))
  self.filter.directory = C.QPersistentModelIndex(index)
  self.filter.invalidateFilter()
  root = self.filter.mapFromSource(index)
  self.grid.setRootIndex(root)
  self.view.setRootIndex(root)
  self.update_history_buttons()
  self.recent_panel.setVisible(path == home)
  if path == home:
   self.update_recent()
  return True

 def file_path(self, index):
  return P(self.model.filePath(self.filter.mapToSource(index)))

 def activate(self, index):
  path = self.file_path(index)
  if path.is_dir():
   self.go(path)
  else:
   self.open_document(path)

 def open_document(self, path):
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
    item = W.QListWidgetItem(G.QIcon.fromTheme('text-x-generic'), path.name, self.recent_list)
    item.setToolTip(location)
    item.setData(C.Qt.ItemDataRole.UserRole, location)
   if self.recent_list.count() == 3:
    break
  found = self.recent_list.count() > 0
  self.recent_list.setVisible(found)
  self.recent_empty.setVisible(not found)

 def inspect(self, index):
  path = self.file_path(index)
  try:
   self.info.setText('Folder' if path.is_dir() else f'{path.stat().st_size:,} bytes')
  except OSError:
   self.info.clear()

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

def launch_application(parent, entry):
 try:
  entry.launch([], None)
 except GLib.Error as error:
  W.QMessageBox.warning(parent, entry.get_display_name(), str(error))

def application_icon(entry):
 icon = entry.get_icon()
 if isinstance(icon, Gio.FileIcon):
  return G.QIcon(icon.get_file().get_path() or '')
 if isinstance(icon, Gio.ThemedIcon):
  for name in icon.get_names():
   themed = G.QIcon.fromTheme(name)
   if not themed.isNull():
    return themed
 return G.QIcon.fromTheme('application-x-executable')

class Launcher(Window):
 def __init__(self):
  super().__init__('One Launcher', (750, 385), glass=True, heading=False)
  self.entries = applications()
  self.query = W.QLineEdit(placeholderText='Find an installed application')
  navigation = W.QHBoxLayout()
  navigation.addWidget(label('One OS Apps', 'widgetTitle'))
  self.categories = W.QComboBox()
  self.groups = {
   'All apps': (),
   'Productivity': ('Office', 'Utility'),
   'Creative': ('Graphics', 'Development'),
   'Media': ('AudioVideo', 'Audio', 'Video'),
   'System': ('System', 'Settings'),
  }
  self.categories.addItems(self.groups)
  navigation.addWidget(self.categories)
  navigation.addWidget(self.query, 1)
  self.outer.addLayout(navigation)
  self.grid = W.QListWidget(objectName='appGrid')
  self.grid.setViewMode(W.QListView.ViewMode.IconMode)
  self.grid.setResizeMode(W.QListView.ResizeMode.Adjust)
  self.grid.setMovement(W.QListView.Movement.Static)
  self.grid.setGridSize(C.QSize(81, 76))
  self.grid.setIconSize(C.QSize(48, 48))
  self.grid.setWordWrap(True)
  self.outer.addWidget(self.grid, 1)
  self.query.textChanged.connect(self.filter)
  self.categories.currentTextChanged.connect(lambda _: self.filter(self.query.text()))
  self.query.returnPressed.connect(self.activate_current)
  self.grid.itemActivated.connect(self.activate)
  self.filter('')
  self.query.setFocus()

 def filter(self, text):
  self.grid.clear()
  group = self.groups[self.categories.currentText()]
  self.visible_entries = [
   entry for entry in self.entries
   if text.strip().casefold() in entry.get_display_name().casefold()
   and (not group or set(group).intersection((entry.get_categories() or '').split(';')))
  ]
  for entry in self.visible_entries:
   name = entry.get_display_name()
   item = W.QListWidgetItem(tile_icon(application_icon(entry), 48, dark), name, self.grid)
   item.setToolTip(name)
  if self.visible_entries:
   self.grid.setCurrentRow(0)

 def activate_current(self):
  if self.grid.currentItem():
   self.activate(self.grid.currentItem())

 def activate(self, item):
  launch_application(self, self.visible_entries[self.grid.row(item)])

class Search(Window):
 def __init__(self):
  super().__init__('One Search',(790,530))
  self.entries = applications()
  self.query = W.QLineEdit(placeholderText='Search applications, files or calculations')
  self.outer.addWidget(self.query)
  self.results = W.QListWidget()
  self.outer.addWidget(self.results, 1)
  self.actions = []
  self.query.textChanged.connect(self.search)
  self.query.returnPressed.connect(self.activate_current)
  self.results.itemActivated.connect(self.activate)
  self.query.installEventFilter(self)
  self.query.setFocus()

 def eventFilter(self, source, event):
  if source is self.query and event.type() == C.QEvent.Type.KeyPress:
   if event.key() in (C.Qt.Key.Key_Up, C.Qt.Key.Key_Down) and self.actions:
    step = -1 if event.key() == C.Qt.Key.Key_Up else 1
    row = min(max(self.results.currentRow() + step, 0), len(self.actions) - 1)
    self.results.setCurrentRow(row)
    return True
  return super().eventFilter(source, event)

 def activate_current(self):
  if self.results.currentItem():
   self.activate(self.results.currentItem())

 def activate(self, item):
  self.actions[self.results.row(item)]()

 def add(self, label, action):
  self.results.addItem(label)
  self.actions.append(action)

 def search(self, query):
  self.results.clear()
  self.actions.clear()
  query = query.strip()
  if not query:
   return
  term = query.casefold()
  for entry in self.entries:
   name = entry.get_display_name()
   if term in name.casefold():
    self.add('Application  ·  ' + name, lambda entry=entry: launch_application(self, entry))
  try:
   with os.scandir(home) as entries:
    for entry in entries:
     if not entry.name.startswith('.') and term in entry.name.casefold():
      self.add('File  ·  ' + entry.name, lambda path=entry.path: openfile(path))
      if len(self.actions) >= 100:
       break
  except OSError:
   pass
  result = calculation(query)
  if result is not None:
   self.add('Calculation  ·  ' + result, lambda: app.clipboard().setText(result))
  if self.actions:
   self.results.setCurrentRow(0)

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

class Controls(Window):
 def __init__(self):
  super().__init__('One Control Center',(460,620))
  v=self.card(self.outer,'Connectivity')
  self.button(v,'Wi-Fi settings',lambda:kcm('kcm_networkmanagement'));self.button(v,'Bluetooth settings',lambda:kcm('kcm_bluetooth'))
  v=self.card(self.outer,'Sound')
  s=W.QSlider(C.Qt.Orientation.Horizontal if hasattr(C.Qt,'Orientation') else C.Qt.Horizontal);s.setRange(0,100)
  raw=output('wpctl','get-volume','@DEFAULT_AUDIO_SINK@')
  try:s.setValue(round(float(raw.split()[1])*100))
  except (IndexError,ValueError):s.setEnabled(False)
  s.sliderReleased.connect(lambda:run('wpctl','set-volume','@DEFAULT_AUDIO_SINK@',str(s.value()/100)));v.addWidget(s)
  self.button(v,'Audio devices',lambda:kcm('kcm_pulseaudio'))
  v=self.card(self.outer,'Appearance and display')
  self.button(v,'Light appearance',lambda:run('plasma-apply-colorscheme','OneSilver'));self.button(v,'Dark appearance',lambda:run('plasma-apply-colorscheme','BreezeDark'));self.button(v,'Display settings',lambda:kcm('kcm_kscreen'))
  self.button(v,'Capture screen',lambda:run('spectacle'))
  self.outer.addStretch()
class Settings(Window):
 def __init__(self):
  super().__init__('One Settings',(950,650));v=self.card(self.outer,'Personalization')
  self.button(v,'Silver Light',lambda:run('plasma-apply-colorscheme','OneSilver'));self.button(v,'Dark',lambda:run('plasma-apply-colorscheme','BreezeDark'))
  self.button(v,'Wallpaper',lambda:run('plasma-apply-wallpaperimage','/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg'))
  row=W.QHBoxLayout();self.outer.addLayout(row)
  for title,items in [('System',[('Display','kcm_kscreen'),('Sound','kcm_pulseaudio'),('Network','kcm_networkmanagement')]),('Experience',[('Shortcuts','kcm_keys'),('Accessibility','kcm_access'),('Window effects','kcm_kwin_effects')])]:
   v=self.card(row,title)
   for label,key in items:self.button(v,label,lambda key=key:kcm(key))
  self.button(self.outer,'All system settings',lambda:run('systemsettings'));self.outer.addStretch()
class About(Window):
 def __init__(self):
  super().__init__('One OS by iOne',(420,510));v=self.card(self.outer,'One OS 1.0 · Silver Glass')
  logo=W.QLabel();logo.setPixmap(G.QPixmap('/usr/share/icons/hicolor/scalable/apps/oneos.svg').scaled(128,128));v.addWidget(logo)
  v.addWidget(W.QLabel('Developer Preview\nLinux '+platform.release()+'\nArchitecture: '+platform.machine()))
  cpu=output('lscpu');model=next((x.split(':',1)[1].strip() for x in cpu.splitlines() if x.startswith('Model name:')),platform.processor())
  v.addWidget(W.QLabel(model));v.addWidget(W.QLabel('RAM: '+str(round(os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')/2**30,1))+' GiB'))
  v.addWidget(W.QLabel('Home storage: '+str(round(shutil.disk_usage(home).total/2**30,1))+' GiB'));self.outer.addStretch()
class Welcome(Window):
 def __init__(self):
  super().__init__('Welcome to One OS', (735, 460), glass=True, heading=False)
  body = W.QHBoxLayout()
  self.outer.addLayout(body, 1)
  sidebar = W.QFrame(objectName='sidebar')
  shortcuts = W.QVBoxLayout(sidebar)
  shortcuts.addWidget(label('One OS', 'widgetTitle'))
  for name, mode in [('Files', 'files'), ('Apps', 'launcher'), ('Settings', 'settings'),
                     ('About One OS', 'about')]:
   self.button(shortcuts, name, lambda mode=mode: self.open_mode(mode))
  shortcuts.addStretch()
  body.addWidget(sidebar)

  panel = W.QFrame(objectName='card')
  content = W.QVBoxLayout(panel)
  content.setContentsMargins(19, 16, 19, 16)
  hero = W.QHBoxLayout()
  message = W.QVBoxLayout()
  message.addStretch()
  message.addWidget(label('Welcome to', 'widgetTitle'))
  message.addWidget(label('One OS', 'heroTitle'))
  heading = label('Do More, Flow Better', 'sub')
  message.addWidget(heading)
  start = self.button(message, 'Explore apps', lambda: self.open_mode('launcher'))
  start.setObjectName('primary')
  message.addStretch()
  hero.addLayout(message, 1)

  hero.addWidget(GlassArtwork(asset('silver-orbit.svg')), 1)
  content.addLayout(hero, 1)
  shortcuts = W.QHBoxLayout()
  for name, icon_name, mode in (
   ('Organize', 'system-file-manager', 'files'),
   ('Find', 'system-search', 'search'),
   ('Personalize', 'preferences-system', 'settings'),
  ):
   button = W.QToolButton(text=name)
   button.setToolButtonStyle(C.Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
   button.setIcon(G.QIcon.fromTheme(icon_name))
   button.setIconSize(C.QSize(27, 27))
   button.setMinimumHeight(75)
   button.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Fixed)
   button.clicked.connect(lambda checked=False, mode=mode: self.open_mode(mode))
   shortcuts.addWidget(button)
  content.addLayout(shortcuts)
  body.addWidget(panel, 1)

 def open_mode(self, mode):
  run(sys.executable, __file__, mode)

class Dashboard(Window):
 def __init__(self):
  super().__init__('One Dashboard',(370,600));v=self.card(self.outer,'Welcome to One OS');self.clock=W.QLabel();self.clock.setObjectName('heading');v.addWidget(self.clock)
  self.timer=C.QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(1000);self.tick()
  v=self.card(self.outer,'Today');cal=W.QCalendarWidget();v.addWidget(cal)
  v=self.card(self.outer,'Quick access')
  for label,mode in [('One Files','files'),('One Search','search'),('Control Center','controls'),('About One OS','about')]:self.button(v,label,lambda mode=mode:run('one-ui',mode))
 def tick(self):self.clock.setText(datetime.datetime.now().strftime('%H:%M\n%A, %d %B'))
if __name__ == '__main__':
 mode = sys.argv[1] if len(sys.argv) > 1 else 'dashboard'
 windows = {'files': Files, 'launcher': Launcher, 'search': Search, 'controls': Controls,
            'settings': Settings, 'about': About, 'dashboard': Dashboard, 'welcome': Welcome}
 app.setDesktopFileName('one-ui-' + mode)
 window = windows.get(mode, Dashboard)()
 window.show()
 if os.environ.get('ONEOS_SMOKE_TEST') == '1':
  C.QTimer.singleShot(200, app.quit)
 sys.exit(app.exec())

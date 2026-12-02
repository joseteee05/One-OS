#!/usr/bin/env python3
"""One UI native applications using Qt Widgets, with real local system operations."""
import sys, os, shutil, subprocess, pathlib, datetime, platform, ast, operator
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from gi.repository import Gio, GLib
P=pathlib.Path
home=P.home()
def run(*args):
 if shutil.which(args[0]): return subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def output(*args):
 try: return subprocess.check_output(args,stderr=subprocess.DEVNULL,timeout=2,text=True).strip()
 except (OSError,subprocess.SubprocessError): return ''
def openfile(path): G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(str(path)))
def kcm(name): run('systemsettings',name)
app=W.QApplication(sys.argv)
app.setApplicationName('One UI')
app.setStyle('Fusion')
app.setStyleSheet("""
QWidget {font-family: sans-serif; font-size: 13px; color:#222733;}
QMainWindow {background:#e2e6ef;}
QFrame#card {background:#f3f5fa;border:1px solid white;border-radius:20px;}
QLabel#heading {font-size:27px;font-weight:600;}
QLabel#sub {color:#626b7e;}
QPushButton {background:#f4f6fb;border:1px solid #fff;border-radius:12px;padding:10px 15px;}
QPushButton:hover {background:#dbe5f9;}
QPushButton:pressed {background:#c9d6f1;}
QLineEdit,QTextEdit,QListWidget,QTreeView {background:#f8f9fc;border:1px solid #d5dbe7;border-radius:12px;padding:7px;selection-background-color:#c3d4ff;selection-color:#18233a;}
QListWidget::item {padding:8px;}
QSlider::groove:horizontal {height:7px;background:#ccd3e0;border-radius:3px;}
QSlider::handle:horizontal {background:white;border:1px solid #bcc4d4;width:19px;margin:-6px 0;border-radius:9px;}
""")
class Window(W.QMainWindow):
 def __init__(self,title,size=(960,650)):
  super().__init__();self.setWindowTitle(title);self.resize(*size)
  body=W.QWidget();self.setCentralWidget(body);self.outer=W.QVBoxLayout(body);self.outer.setContentsMargins(22,20,22,22);self.outer.setSpacing(14)
  h=W.QLabel(title);h.setObjectName('heading');self.outer.addWidget(h)
 def button(self,layout,text,fn):
  b=W.QPushButton(text);b.clicked.connect(fn);layout.addWidget(b);return b
 def card(self,layout,title):
  f=W.QFrame();f.setObjectName('card');v=W.QVBoxLayout(f);v.setContentsMargins(18,16,18,16);v.addWidget(W.QLabel(title));layout.addWidget(f);return v
class Files(Window):
 def __init__(self):
  super().__init__('One Files',(1120,700))
  bar=W.QHBoxLayout();self.outer.addLayout(bar)
  self.button(bar,'←',lambda:self.go(self.path.parent));self.button(bar,'Home',lambda:self.go(home))
  self.address=W.QLineEdit();bar.addWidget(self.address,1);self.address.returnPressed.connect(lambda:self.go(P(self.address.text()).expanduser()))
  self.button(bar,'New folder',self.mkdir);self.button(bar,'Open in Dolphin',lambda:run('dolphin',str(self.path)))
  split=W.QSplitter();self.outer.addWidget(split,1)
  sidebar=W.QListWidget();split.addWidget(sidebar)
  self.places=[home,home/'Desktop',home/'Documents',home/'Downloads',home/'Pictures',home/'Music',home/'Videos',P('/media'),P('/mnt')]
  for p in self.places:sidebar.addItem(p.name if p!=home else 'Home')
  sidebar.currentRowChanged.connect(lambda i:self.go(self.places[i]) if i>=0 else None)
  self.model=(getattr(G,'QFileSystemModel',None) or W.QFileSystemModel)();self.model.setRootPath(str(home))
  self.view=W.QTreeView();self.view.setModel(self.model);self.view.setSortingEnabled(True);self.view.setColumnWidth(0,320);split.addWidget(self.view)
  self.info=W.QLabel('Select a file');self.info.setWordWrap(True);self.info.setMinimumWidth(170);split.addWidget(self.info);split.setSizes([170,700,220])
  self.view.doubleClicked.connect(self.activate);self.view.clicked.connect(self.inspect);self.go(home)
 def go(self,path):
  if path.is_dir():self.path=path;self.address.setText(str(path));self.view.setRootIndex(self.model.index(str(path)))
 def activate(self,i):
  p=P(self.model.filePath(i));self.go(p) if p.is_dir() else openfile(p)
 def inspect(self,i):
  p=P(self.model.filePath(i))
  try:self.info.setText(p.name+'\n\n'+('Folder' if p.is_dir() else f'{p.stat().st_size:,} bytes')+'\n'+str(p))
  except OSError:pass
 def mkdir(self):
  name,ok=W.QInputDialog.getText(self,'New folder','Name')
  if ok and name and name not in ('.','..') and '/' not in name:
   try:(self.path/name).mkdir()
   except OSError as e:W.QMessageBox.warning(self,'One Files',str(e))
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
  super().__init__('One Launcher', (850, 580))
  self.entries = applications()
  self.query = W.QLineEdit(placeholderText='Find an installed application')
  self.outer.addWidget(self.query)
  self.grid = W.QListWidget()
  self.grid.setViewMode(W.QListView.ViewMode.IconMode)
  self.grid.setResizeMode(W.QListView.ResizeMode.Adjust)
  self.grid.setMovement(W.QListView.Movement.Static)
  self.grid.setGridSize(C.QSize(140, 90))
  self.grid.setIconSize(C.QSize(36, 36))
  self.grid.setWordWrap(True)
  self.outer.addWidget(self.grid, 1)
  self.query.textChanged.connect(self.filter)
  self.query.returnPressed.connect(self.activate_current)
  self.grid.itemActivated.connect(self.activate)
  self.filter('')
  self.query.setFocus()

 def filter(self, text):
  self.grid.clear()
  self.visible_entries = [
   entry for entry in self.entries
   if text.strip().casefold() in entry.get_display_name().casefold()
  ]
  for entry in self.visible_entries:
   name = entry.get_display_name()
   item = W.QListWidgetItem(application_icon(entry), name, self.grid)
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
            'settings': Settings, 'about': About, 'dashboard': Dashboard}
 app.setDesktopFileName('one-ui-' + mode)
 window = windows.get(mode, Dashboard)()
 window.show()
 if os.environ.get('ONEOS_SMOKE_TEST') == '1':
  C.QTimer.singleShot(200, app.quit)
 sys.exit(app.exec())

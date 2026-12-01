#!/usr/bin/env python3
"""One UI native applications using Qt Widgets, with real local system operations."""
import sys, os, shutil, subprocess, pathlib, datetime, platform, ast, operator
try:
 from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
except ImportError:
 from PyQt5 import QtCore as C, QtGui as G, QtWidgets as W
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
class Search(Window):
 def __init__(self):
  super().__init__('One Search',(790,530));self.query=W.QLineEdit();self.query.setPlaceholderText('Search applications, files or calculations');self.outer.addWidget(self.query)
  self.results=W.QListWidget();self.outer.addWidget(self.results,1);self.actions=[]
  self.query.textChanged.connect(self.search);self.results.itemActivated.connect(lambda item:self.actions[self.results.row(item)]())
  self.query.setFocus()
 def add(self,label,fn):self.results.addItem(label);self.actions.append(fn)
 def search(self,q):
  self.results.clear();self.actions=[];q=q.strip()
  if not q:return
  for d in [P('/usr/share/applications'),home/'.local/share/applications']:
   for p in sorted(d.glob('*.desktop')):
    if q.casefold() in p.stem.casefold(): self.add('Application  ·  '+p.stem,lambda p=p:run('gio','launch',str(p)))
  for p in home.iterdir():
   if not p.name.startswith('.') and q.casefold() in p.name.casefold():self.add('File  ·  '+p.name,lambda p=p:openfile(p))
  try:
   ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
   def calc(n):
    if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
    if isinstance(n,ast.BinOp) and type(n.op) in ops:return ops[type(n.op)](calc(n.left),calc(n.right))
    raise ValueError()
   if len(q)<80:
    result=str(calc(ast.parse(q,mode='eval').body));self.add('Calculation  ·  '+result,lambda:app.clipboard().setText(result))
  except (ValueError,SyntaxError,ArithmeticError):pass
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
mode=sys.argv[1] if len(sys.argv)>1 else 'dashboard'
win={'files':Files,'search':Search,'controls':Controls,'settings':Settings,'about':About,'dashboard':Dashboard}.get(mode,Dashboard)()
win.show()
if os.environ.get('ONEOS_SMOKE_TEST') == '1': C.QTimer.singleShot(200, app.quit)
sys.exit(app.exec() if hasattr(app,'exec') else app.exec_())

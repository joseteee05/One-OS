#!/usr/bin/python3
"""One Shell: independent Qt/X11 desktop with real window manager and local apps."""
import os,sys,datetime,subprocess,shutil,pathlib
from PyQt6 import QtCore as C,QtGui as G,QtWidgets as W
app=W.QApplication(sys.argv);app.setQuitOnLastWindowClosed(False)
Qt=C.Qt
P=pathlib.Path
def run(*a):
 if shutil.which(a[0]):return subprocess.Popen(a,start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def output(*a):
 try:return subprocess.check_output(a,text=True,stderr=subprocess.DEVNULL,timeout=2).strip()
 except (OSError,subprocess.SubprocessError):return ''
def native(mode):run('/usr/local/bin/one-ui',mode)
def launch_browser():
 for name in ('firefox-esr','firefox','chromium'):
  if shutil.which(name):run(name);return
 run('xdg-open','about:blank')
wall=os.environ.get('ONEOS_WALLPAPER','/usr/share/wallpapers/OneOS/contents/images/3840x2160.svg')
G.QIcon.setThemeName('breeze')
G.QIcon.setFallbackThemeName('hicolor')
dark=False
panels=[]
def style():
 global dark
 bg='#303541' if dark else '#e5e9f2';fg='#f3f5fa' if dark else '#202633';edge='#697181' if dark else '#ffffff'
 app.setStyleSheet(f"""QWidget {{color:{fg};font-family:sans-serif;font-size:13px;}} QFrame#glass {{background:{bg};border:1px solid {edge};border-radius:22px;}} QLabel#big {{font-size:26px;font-weight:600;}} QLabel#small {{font-size:11px;}} QPushButton {{background:{bg};border:1px solid {edge};border-radius:13px;padding:8px;}} QPushButton:hover {{background:#aebfe2;color:#18233a;}} QMenu {{background:{bg};border:1px solid {edge};padding:8px;}} QMenu::item {{padding:8px 18px;}} QMenu::item:selected {{background:#aebfe2;color:#18233a;}}""")
style()
def button(text,action,icon=None):
 b=W.QPushButton(text);b.clicked.connect(action)
 if icon:b.setIcon(G.QIcon.fromTheme(icon));b.setIconSize(C.QSize(24,24))
 return b
class Desktop(W.QWidget):
 def __init__(self):
  super().__init__(flags=Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnBottomHint|Qt.WindowType.Tool)
  self.pix=G.QPixmap(wall)
 def paintEvent(self,e):
  p=G.QPainter(self);p.fillRect(self.rect(),G.QColor('#c2c8d5'))
  if not self.pix.isNull():p.drawPixmap(self.rect(),self.pix)
class Panel(W.QWidget):
 def __init__(self,above=True):
  super().__init__(flags=Qt.WindowType.FramelessWindowHint|Qt.WindowType.Tool|(Qt.WindowType.WindowStaysOnTopHint if above else Qt.WindowType.WindowStaysOnBottomHint))
  self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
  outer=W.QVBoxLayout(self);outer.setContentsMargins(0,0,0,0)
  self.frame=W.QFrame();self.frame.setObjectName('glass');outer.addWidget(self.frame)
  panels.append(self)
def card(parent,title,subtitle):
 f=W.QFrame();f.setObjectName('glass');v=W.QVBoxLayout(f);v.setContentsMargins(16,12,16,12)
 h=W.QLabel(title);h.setObjectName('big');v.addWidget(h);s=W.QLabel(subtitle);s.setWordWrap(True);v.addWidget(s);parent.addWidget(f);return v
desktop=Desktop();desktop.setWindowTitle('One Shell Desktop')
top=Panel();top.setWindowTitle('One Shell Top Bar');t=W.QHBoxLayout(top.frame);t.setContentsMargins(16,3,16,3);t.setSpacing(6)
menu=W.QMenu(top)
for name,fn in [('About One OS',lambda:native('about')),('One Settings',lambda:native('settings')),('Install One OS',lambda:run('calamares')),('Lock session',lambda:run('loginctl','lock-session')),('Log out',app.quit)]:
 a=menu.addAction(name);a.triggered.connect(fn)
brand=button('iOne',lambda:None);brand.setMenu(menu);t.addWidget(brand)
for label,fn in [('One OS',lambda:native('about')),('Files',lambda:native('files')),('Search',lambda:native('search')),('Window',lambda:window_menu())]:t.addWidget(button(label,fn))
t.addStretch();t.addWidget(button('⌕',lambda:native('search')));t.addWidget(button('Controls',lambda:native('controls'),'preferences-system'));t.addWidget(button('◐',lambda:toggle()))
clock=W.QLabel();t.addWidget(clock)
dock=Panel();dock.setWindowTitle('One Shell Dock');d=W.QHBoxLayout(dock.frame);d.setContentsMargins(12,9,12,9);d.setSpacing(10)
for label,ic,fn in [('Apps','view-grid',lambda:native('launcher')),('Files','system-file-manager',lambda:native('files')),('Web','internet-web-browser',launch_browser),('Notes','accessories-text-editor',lambda:run('kate')),('Calendar','office-calendar',lambda:native('dashboard')),('Photos','image-x-generic',lambda:run('gwenview')),('Music','multimedia-player',lambda:run('vlc')),('One OS','oneos',lambda:native('about')),('Settings','preferences-system',lambda:native('settings')),('Terminal','utilities-terminal',lambda:run('konsole'))]:
 b=button('',fn,ic);b.setToolTip(label);b.setAccessibleName(label);b.setFixedSize(52,52);b.setIconSize(C.QSize(32,32));d.addWidget(b)
widgets=Panel(False);v=W.QVBoxLayout(widgets.frame);v.setContentsMargins(10,10,10,10);v.setSpacing(12)
greet=card(v,'Good Morning','One OS  •  One UI')
date=W.QLabel();greet.addWidget(date)
today=card(v,'Today','Local calendar');today.addWidget(button('Open calendar',lambda:native('dashboard')))
device=card(v,'Your device','Local system information');device.addWidget(button('About One OS',lambda:native('about'),'oneos'))
quick=card(v,'Quick access','Real files and settings');quick.addWidget(button('One Files',lambda:native('files')));quick.addWidget(button('Control Center',lambda:native('controls')))
def window_menu():
 menu=W.QMenu(top)
 for line in output('wmctrl','-l').splitlines():
  parts=line.split(None,3)
  if len(parts)<4 or parts[3].startswith('One Shell'):continue
  a=menu.addAction(parts[3]);a.triggered.connect(lambda checked=False,wid=parts[0]:run('wmctrl','-ia',wid))
 menu.addSeparator()
 for index,name in enumerate(('Work','Design','Research','Personal')):
  a=menu.addAction(name);a.triggered.connect(lambda checked=False,i=index:run('wmctrl','-s',str(i)))
 menu.exec(G.QCursor.pos())
def toggle():
 global dark
 dark=not dark;style()
def place():
 g=app.primaryScreen().geometry();x,y,w,h=g.x(),g.y(),g.width(),g.height()
 desktop.setGeometry(g);top.setGeometry(x+5,y+4,w-10,46)
 dw=min(w-24,650);dock.setGeometry(x+(w-dw)//2,y+h-84,dw,72)
 widgets.setGeometry(x+22,y+76,min(280,w//4),min(h-180,560))
def tick():
 now=datetime.datetime.now();clock.setText(now.strftime('%a, %d %b  %H:%M'));date.setText(now.strftime('%A, %d %B'));greet.itemAt(0).widget().setText('Good Morning' if now.hour<12 else 'Good Afternoon' if now.hour<19 else 'Good Evening')
place();desktop.show();desktop.lower();widgets.show();top.show();dock.show()
app.primaryScreen().geometryChanged.connect(lambda _:place())
timer=C.QTimer();timer.timeout.connect(tick);timer.start(1000);tick()
def ready():
 if os.environ.get('ONEOS_PREFLIGHT')=='1' or 'oneos-ci' in P('/proc/cmdline').read_text().split():
  tree=output('xwininfo','-root','-tree')
  names=('One Shell Desktop','One Shell Top Bar','One Shell Dock')
  if desktop.isVisible() and top.isVisible() and dock.isVisible() and output('wmctrl','-m') and all(name in tree and 'IsViewable' in output('xwininfo','-name',name) for name in names):
   (P.home()/'.oneos-shell-ready').touch()
health_timer=C.QTimer();health_timer.timeout.connect(ready);health_timer.start(3000)
if os.environ.get('ONEOS_SMOKE_TEST')=='1':C.QTimer.singleShot(300,app.quit)
sys.exit(app.exec())

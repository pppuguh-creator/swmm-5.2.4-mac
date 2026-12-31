"""helpers for GUI tests: app() returns (QApplication, MainWindow); shot(widget,name)"""
import sys, os, pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(ROOT)); os.environ.setdefault('QT_QPA_PLATFORM','offscreen'); OUT=pathlib.Path(os.environ.get('SHOTS','/tmp/swmmshots')); OUT.mkdir(parents=True,exist_ok=True); os.environ.setdefault('SWMM5MAC_CONFIG',str(OUT/'cfg'))
from PySide6.QtWidgets import *; from PySide6.QtCore import *; from PySide6.QtGui import *; from PySide6.QtTest import QTest
from swmmgui import dfm, mainwin; from swmmgui.project import *
def app(f=None,size=(1180,760)):
    a=QApplication.instance() or QApplication(sys.argv[:1]); a.setStyle(dfm.WinStyle()); a.setPalette(mainwin.palette()); a.setStyleSheet(dfm.QSS); w=mainwin.MainWindow(); w.resize(*size); w.show(); pump(60)
    if f: w.open_file(str(ROOT/'tests'/f)); pump(30)
    return a,w
def pump(ms=20): QTest.qWait(ms)
def shot(w,n): pump(); w.grab().save(str(OUT/f'{n}.png')); return OUT/f'{n}.png'

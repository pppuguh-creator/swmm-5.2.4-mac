"""trigger every menu command in several states; every dialog that opens is closed automatically (Cancel or OK)"""
import sys, traceback, re; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import simulate
import threading; threading.Timer(80,lambda:(print('TIMEOUT',cur,errs[:20],flush=True),os._exit(9))).start()
mode=sys.argv[1] if len(sys.argv)>1 else 'cancel'; f=sys.argv[2] if len(sys.argv)>2 else None
errs=[]; cur=['']; seen=set(); off=set()
def hook(t,v,tb): errs.append((cur[0],repr(v)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(tb)][-4:]))
sys.excepthook=hook
from PySide6.QtPrintSupport import QPrintDialog, QPageSetupDialog
QFileDialog.getOpenFileName=staticmethod(lambda *a,**k:('','')); QFileDialog.getSaveFileName=staticmethod(lambda *a,**k:('','')); dfm.FileDialog._run=classmethod(lambda *a:('','')); QPrintDialog.exec=lambda s:0; QFontDialog.getFont=staticmethod(lambda *a,**k:(False,QFont())); QColorDialog.getColor=staticmethod(lambda *a,**k:QColor())
a,w=app(f); n=[0]
def closer():
    m=a.activeModalWidget() or a.activePopupWidget()
    if m is None: n[0]=0; return
    n[0]+=1; seen.add(type(m).__name__)
    if isinstance(m,QMenu): m.close()
    elif isinstance(m,QMessageBox): b=m.buttons(); (b[-1] if b else m).click() if b else m.reject()
    elif mode=='ok' and n[0]%8==1 and n[0]<20 and hasattr(m,'ok'): QTimer.singleShot(0,m.ok)
    elif mode=='ok' and n[0]<20: pass
    else: m.reject() if isinstance(m,QDialog) else m.close()
T=QTimer(); T.timeout.connect(closer); T.start(15)
def allmenus(tag):
    for h in sorted(x for x in dir(w) if x.startswith('on_Mnu') and x not in('on_MnuExit','on_MnuNew','on_MnuOpen')):
        w.sync_menus(); q=w.act.get(h[3:])
        if q is not None and not q.isEnabled(): off.add(tag+' '+h[6:]); continue
        cur[0]=tag+' '+h
        try: getattr(w,h)()
        except Exception: hook(*sys.exc_info())
        pump(20)
        w.canvas.cancel()
allmenus('empty' if not f else 'norun')
if f:
    w.open_file(str(ROOT/'tests'/f)); cur[0]='run'; r=simulate.RunForm(w); r.show()
    while not r.over_: pump(20)
    r.accept(); w.after_run(); allmenus('results')
    for c,d in list(w.proj.lists.items()) if hasattr(w.proj,'lists') else []:
        for o in list(d.values())[:1]:
            cur[0]=f'edit {c}'
            try: w.select(o); w.edit_object(); pump(30); w.delete_object(); pump(10)
            except Exception: hook(*sys.exc_info())
print('disabled',sorted(off)); print(mode,f,'dialogs',len(seen),'errors',len(errs)); [print('  ',e) for e in errs[:25]]; sys.stdout.flush(); os._exit(0)

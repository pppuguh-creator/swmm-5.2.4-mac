"""press every control of every dialog and window with the mouse, then Cancel: no exception may occur and the project may not change"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
import faulthandler; faulthandler.dump_traceback_later(int(os.environ.get('LIMIT','400')),exit=True)
from swmmgui import simulate, dialogs as D, tools as X, reportsel as R, views as V
errs=[]; cur=['']; stat={}; only=sys.argv[1:]
def hook(t,v,tb): errs.append(1); print('EXC',cur[0],'|',t.__name__,str(v)[:160],[(q.name,q.lineno) for q in traceback.extract_tb(tb)][-4:],flush=True)
sys.excepthook=hook
from PySide6.QtPrintSupport import QPrintDialog
for n in('getOpenFileName','getSaveFileName'): setattr(QFileDialog,n,staticmethod(lambda *a,**k:('','')))
dfm.FileDialog._run=classmethod(lambda *a:('','')); QPrintDialog.exec=lambda s:0; QFontDialog.getFont=staticmethod(lambda *a,**k:(False,QFont())); QColorDialog.getColor=staticmethod(lambda *a,**k:QColor()); QDesktopServices.openUrl=staticmethod(lambda *a:True)
a,w=app('m_full.inp'); r=simulate.RunForm(w); r.show()
while not r.over_: pump(10)
r.accept(); w.after_run(); w.prefs['confirm']=True; P=w.proj; BASE=P.dumps(); w.changed=False
END={'ok','cancel','close','help','&ok','&cancel','&close','&help'}
DEAD=set()
def ctl(m):
    L=[]
    for x in m.findChildren(QWidget):
        if x.isVisibleTo(m) and isinstance(x,(QPushButton,QToolButton)) and not x.menu() and not x.isCheckable() and type(m).__name__ not in('QMessageBox','FileDialog') and x.metaObject().className() in('QPushButton','QToolButton') and not (x.receivers(SIGNAL('clicked(bool)'))+x.receivers(SIGNAL('clicked()'))+x.receivers(SIGNAL('pressed()'))):
            z=(type(m).__name__,label(x))
            if z not in DEAD: DEAD.add(z); errs.append(1); print('DEAD BUTTON',*z,flush=True)
        if x.isVisibleTo(m) and x.isEnabled() and isinstance(x,(QAbstractButton,QComboBox,QTabBar,QSpinBox,QListWidget,QTableView,QLineEdit)) and x.window() is m: L.append(x)
    return L
def label(x): return (x.objectName() or type(x).__name__)+':'+(x.text()[:20] if isinstance(x,(QAbstractButton,QLineEdit)) else '')
def press(m,x):
    if isinstance(x,QTabBar):
        for i in range(x.count()): QTest.mouseClick(x,Qt.LeftButton,Qt.NoModifier,x.tabRect(i).center()); pump(2)
    elif isinstance(x,QComboBox):
        n=x.count(); k=x.currentIndex()
        for i in list(range(min(n,8)))+[n-1]:
            if i>=0: x.setCurrentIndex(i); x.activated.emit(i); pump(1)
        k>=0 and (x.setCurrentIndex(k),x.activated.emit(k))
    elif isinstance(x,QSpinBox): v=x.value(); x.stepUp(); x.stepDown(); x.setValue(v)
    elif isinstance(x,QListWidget):
        if x.count(): QTest.mouseClick(x.viewport(),Qt.LeftButton,Qt.NoModifier,x.visualItemRect(x.item(0)).center()); pump(1); QTest.mouseDClick(x.viewport(),Qt.LeftButton,Qt.NoModifier,x.visualItemRect(x.item(x.count()-1)).center())
    elif isinstance(x,QTableView):
        mm=x.model()
        if mm and mm.rowCount():
            for i in(0,mm.rowCount()-1):
                c=mm.columnCount()-1; ix=mm.index(i,c); x.scrollTo(ix); p=x.visualRect(ix).center(); QTest.mouseClick(x.viewport(),Qt.LeftButton,Qt.NoModifier,p); pump(1); QTest.mouseDClick(x.viewport(),Qt.LeftButton,Qt.NoModifier,p); pump(1)
    elif isinstance(x,QLineEdit): QTest.mouseClick(x,Qt.LeftButton)
    else: QTest.mouseClick(x,Qt.LeftButton)
st=dict(target=None,todo=None,busy=False,mode='',run=False,nested=0)
def tick():
    if not st['run']: return
    QTimer.singleShot(4,tick); p=a.activePopupWidget(); m=a.activeModalWidget()
    if p: p.close(); return
    if m is None: return
    if st['target'] is None: st['target']=m; st['todo']=None; stat.setdefault(cur[0],[type(m).__name__,0])
    if m is not st['target']:
        st['nested']+=1; b=m.buttons() if isinstance(m,QMessageBox) else []
        (b[-1].click() if b else m.reject() if isinstance(m,QDialog) else m.close()); return
    if st['busy']: return
    st['busy']=True; root=cur[0]
    try:
        if st['mode']=='click':
            seen=set(); 
            for rnd in range(3):
                for x in ctl(m):
                    try:
                        if id(x) in seen or not x.isVisibleTo(m) or not x.isEnabled(): continue
                        seen.add(id(x)); t=x.text().lower().strip() if isinstance(x,QAbstractButton) else ''
                        if t in END and t not in('help','&help'): continue
                        cur[0]=root+' > '+label(x); press(m,x); stat[root][1]+=1; pump(3)
                    except RuntimeError: pass
                    if not m.isVisible(): break
                if not m.isVisible(): break
    finally: cur[0]=root; st['busy']=False
    if m.isVisible():
        if st['mode']=='ok' and hasattr(m,'ok') : m.ok(); st['mode']='x'
        else: m.reject() if isinstance(m,QDialog) else m.close()
def diff(n,x):
    import difflib; global P
    if n=='edit Options 5': return          # the reporting window applies its changes at once, as in the original
    if P.dumps()!=x: errs.append(1); print('CHANGED',n,[l[:90] for l in difflib.unified_diff(x.splitlines(),P.dumps().splitlines(),lineterm='',n=0) if not l.startswith(('---','+++','@@'))][:6],flush=True)
def do(n,f,modes=('click','ok')):
    global P
    if only and not any(o.lower() in n.lower() for o in only): return
    for mode in modes:
        cur[0]=n+(' [OK]' if mode=='ok' else ''); x=P.dumps(); st.update(target=None,busy=False,mode=mode,run=True); tick()
        try: f(); pump(10)
        except Exception: hook(*sys.exc_info())
        for t in [t for t in a.topLevelWidgets() if t.isVisible() and t is not w and isinstance(t,QWidget) and not isinstance(t,QMenu)]:      # modeless windows
            if mode=='click':
                base=cur[0]; stat.setdefault(base,[type(t).__name__,0])
                for c in ctl(t):
                    try:
                        s=c.text().lower().strip() if isinstance(c,QAbstractButton) else ''
                        if s in END or not t.isVisible() or not c.isEnabled(): continue
                        cur[0]=base+' > '+label(c); st['target']=object(); press(t,c); stat[base][1]+=1; pump(3)
                    except RuntimeError: pass
                    except Exception: hook(*sys.exc_info())
                cur[0]=base
            t.close()
        st['run']=False; pump(6); w.proj is P or print('PROJECT REPLACED',n); diff(cur[0],x)
        if P.dumps()!=x: w.open_file(str(ROOT/'tests/m_full.inp')); P=w.proj; r=simulate.RunForm(w); r.show(); [pump(10) for _ in iter(lambda:r.over_,True)]; r.accept(); w.after_run()
w.act; first=lambda c:next(iter(w.proj[c].values()),None)
for n in sorted(x[3:] for x in dir(w) if x.startswith('on_Mnu') and x not in('on_MnuExit','on_MnuNew','on_MnuOpen','on_MnuGroupDelete','on_MnuDeleteObject','on_MnuPrint','on_MnuPrintPreview','on_MnuPageSetup')):
    q=w.act.get(n)
    if n in('MnuGroupEdit',): w.canvas.select_all()
    if n=='MnuEditObject': w.select(first(CONDUIT))
    w.sync_menus()
    if q is not None and not q.isEnabled(): print('disabled',n); continue
    do('menu '+n[3:],getattr(w,'on_'+n))
from swmmgui.mainwin import TREE, VIS
for c in list(w.node):
    if c in VIS: continue
    def op(c=c,i=0): w.tree.setCurrentItem(w.node[c]); w.items.count() and w.items.setCurrentRow(i); w.edit_object()
    nn=w.node[c].text(0); w.tree.setCurrentItem(w.node[c]); 
    for i in range(w.items.count() if c in(OPTION,CLIMATE,CONTROL) else 1): do(f'edit {nn} {i}',lambda i=i,op=op:op(i=i))
    if c not in(NOTES,OPTION,CLIMATE,CONTROL): do('new '+nn,lambda c=c:(w.tree.setCurrentItem(w.node[c]),w.new_object()),('click',))
# the ... button of every property
for c in VIS:
    if c<0 or first(c) is None: continue
    w.select(first(c)); w.edit_object(); pr=w.prop; nr=pr.ed.rowCount()
    for i in range(nr):
        w.select(first(c)); w.edit_object(); e=w.prop.ed; e.setCurrentCell(i,1); pump(2); q=e.ed; bt=q.findChild(QAbstractButton) if q is not None else None
        if bt is None: w.prop.hide(); continue
        nm=e.props[i]['Name']
        def op(c=c,i=i): w.select(first(c)); w.edit_object(); e=w.prop.ed; e.setCurrentCell(i,1); pump(2); b=e.ed.findChild(QAbstractButton); QTest.mouseClick(b,Qt.LeftButton); pump(5); w.prop.hide()
        w.prop.hide(); do(f'prop {w.node[c].text(0)}.{nm}',op,('click','ok'))
print('dialogs',len(stat),'controls pressed',sum(v[1] for v in stat.values()),'nested',st['nested'],'errors',len(errs))
print('few controls:',[(k,v) for k,v in stat.items() if v[1]==0][:30]); sys.stdout.flush(); os._exit(1 if errs else 0)

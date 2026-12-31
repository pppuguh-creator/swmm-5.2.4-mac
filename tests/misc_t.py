"""context menus, browser buttons, animator, shortcuts, clipboard, find and query, driven by mouse and keyboard"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
import faulthandler; faulthandler.dump_traceback_later(110,exit=True)
import swmmgui.mapview as MV; from swmmgui import simulate, reportsel as R, views as V
bad=0; W=[]
for k in('critical','information','question','warning'): setattr(QMessageBox,k,staticmethod(lambda *a,**k:(W.append(a[2]),QMessageBox.Yes)[1]))
sys.excepthook=lambda t,v,b:(globals().__setitem__('bad',bad+1),print('EXC',repr(v)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(b)][-4:],flush=True))
a,w=app('m_full.inp'); c=w.canvas; P=lambda:w.proj; first=lambda k:next(iter(P()[k].values()))
def step(n,f):
    global bad; W.clear()
    try: f(); print('ok ',n,str(W)[:160] if W else '',flush=True)
    except Exception as e: bad+=1; print('BAD',n,type(e).__name__,repr(e)[:260],[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-3:],str(W)[:200],flush=True)
    m=a.activePopupWidget(); m and m.close()
def lc(x,p=None,b=Qt.LeftButton): QTest.mouseClick(x,b,Qt.NoModifier,p or x.rect().center()); pump(8)
def at(o): return QPoint(int(c.X(o.x)),int(c.Y(o.y))) if o.x is not None else QPoint(int(c.X((o.n1.x+o.n2.x)/2)),int(c.Y((o.n1.y+o.n2.y)/2)))
def popup(opener,*names):
    """opener shows a context menu; click the named item"""
    R_=[]
    def go():
        m=a.activePopupWidget()
        if not isinstance(m,QMenu): R_.append(AssertionError('no menu')); return
        for i,n in enumerate(names):
            q=next((q for q in m.actions() if q.text().replace('&','').startswith(n)),None)
            if q is None or not q.isEnabled(): R_.append(AssertionError((n,'missing or disabled',[(z.text(),z.isEnabled()) for z in m.actions()]))); m.close(); return
            if i<len(names)-1: m.setActiveAction(q); pump(30); m=q.menu()
            else: QTest.mouseClick(m,Qt.LeftButton,Qt.NoModifier,m.actionGeometry(q).center())
    QTimer.singleShot(60,go); opener(); pump(80)
    if R_: raise R_[0]
def rc(o): return lambda:lc(c,at(o),Qt.RightButton)
def modal(opener,f):
    E_=[]
    def go():
        m=a.activeModalWidget()
        if m is None: E_.append(AssertionError('no dialog')); return
        try: f(m)
        except Exception as e: E_.append(e)
        m.isVisible() and m.reject()
    QTimer.singleShot(120,go); opener(); pump(10)
    if E_: raise E_[0]
def key(k,mod=Qt.NoModifier,x=None): QTest.keyClick(x or w,k,mod); pump(10)
def ctx():
    j=first(JUNCTION); popup(rc(j),'Copy'); k=list(P()[JUNCTION].values())[1]; popup(rc(k),'Paste'); assert k.data[5:]==j.data[5:]
    n=len(P()[STORAGE]); popup(rc(k),'Convert to','Storage'); assert len(P()[STORAGE])==n+1
    popup(rc(first(JUNCTION)),'Properties'); assert w.prop.isVisible(); w.prop.hide()
step('node context menu: copy, paste, convert, properties',ctx)
def ctxl():
    l=next(l for l in P()[CONDUIT].values() if not l.verts); x=l.n1.id; popup(rc(l),'Reverse'); assert l.n2.id==x,(x,l.n2.id); popup(rc(l),'Reverse'); popup(rc(l),'Vertices'); assert c.tool==MV.VERTEX; m=at(l); popup(lambda:lc(c,m,Qt.RightButton),'Add Vertex'); assert len(l.verts)==1,l.verts; key(Qt.Key_Delete,x=c); assert len(l.verts)==0,l.verts; key(Qt.Key_Escape,x=c); assert c.tool==MV.SELECT
step('link context menu: reverse, vertices',ctxl)
def browser():
    def cat(k): i=w.node[k]; q=i.parent(); q and q.setExpanded(True); q and q.parent() and q.parent().setExpanded(True); w.tree.scrollToItem(i); lc(w.tree.viewport(),w.tree.visualItemRect(i).center())
    cat(JUNCTION); w.items.setCurrentRow(0); a0=list(P()[JUNCTION]); lc(w.bb['down']); a1=list(P()[JUNCTION]); assert a1[:2]==a0[:2][::-1],(a0,a1); lc(w.bb['up']); assert list(P()[JUNCTION])==a0; lc(w.bb['sort']); assert list(P()[JUNCTION])==sorted(a0) or len(a0)<3
    lc(w.bb['new']); n=len(a0); lc(c,QPoint(int(c.width()*.7),int(c.height()*.9))); assert len(P()[JUNCTION])==n+1; lc(w.bb['del']); assert len(P()[JUNCTION])==n,(W,); assert any('Delete' in m for m in W)
    c.settool(MV.SELECT); cat(TIMESERIES); QTest.mouseDClick(w.items.viewport(),Qt.LeftButton) if 0 else modal(lambda:w.items.itemDoubleClicked.emit(w.items.item(0)),lambda m:None)
    k=len(P()[TIMESERIES]); key(Qt.Key_Delete,x=w.items); assert len(P()[TIMESERIES])==k-1
step('project browser buttons',browser)
w.open_file(str(ROOT/'tests/m_full.inp'))
def run():
    r=simulate.RunForm(w); r.show()
    while not r.over_: pump(5)
    r.accept(); w.after_run()
def f9():
    def f(m):
        while not m.over_: pump(5)
        lc(next(b for b in m.findChildren(QAbstractButton) if b.text()=='OK' and b.isVisibleTo(m)))
    s=w.act['MnuProjectRunSimulation'].shortcuts(); print('   run shortcut',[q.toString() for q in s]); modal(w.act['MnuProjectRunSimulation'].trigger,f); assert w.res
step('run with its shortcut',f9)
def anim():
    lc(w.pages.tabBar(),w.pages.tabBar().tabRect(1).center()); B=w.animbox.findChildren(QToolButton) or w.animbox.findChildren(QAbstractButton); assert len(B)==4,len(B); w.set_period(1); p=w.period; lc(B[3]); pump(900); p2=w.period; lc(B[2]); pump(50); p3=w.period; pump(500); assert p2>p and w.period==p3,(p,p2,p3,w.period); lc(B[1]); pump(900); lc(B[2]); assert w.period<p3; lc(B[0]); assert w.period in(0,1),w.period
step('animator: play, stop, back, rewind',anim)
def spin():
    p=w.period; e=w.timebox.findChildren(QAbstractButton); s=w.timebox.findChildren(QAbstractSpinBox); s and (s[0].stepUp(),pump(10)); assert not s or w.period!=p,(p,w.period,[type(x).__name__ for x in w.timebox.findChildren(QWidget)])
step('elapsed time up',spin)
def find(): lc(w.act['TBFind']); f=[x for x in a.topLevelWidgets() if type(x).__name__=='FindForm'][0]; QTest.keyClicks(f.Edit1,'j3'); QTest.keyClick(f.Edit1,Qt.Key_Return); pump(10); f.ComboBox1.setCurrentIndex(1); lc(f.Button1); assert w.cur and w.cur.id.lower()=='j3',(w.cur and w.cur.id,W); f.close()
step('map finder',find)
def query(): lc(w.act['TBQuery']); f=[x for x in a.topLevelWidgets() if type(x).__name__=='QueryForm'][0]; f.ComboBox1.setCurrentIndex(1); f.ComboBox2.setCurrentIndex(1); f.ComboBox3.setCurrentIndex(2); QTest.keyClicks(f.Edit1,'0'); lc(next(b for b in f.findChildren(QAbstractButton) if b.text().replace('&','')=='Go')); pump(20); assert w.query is not None; f.close(); pump(10); assert w.query is None
step('map query',query)
def graph():
    f=R.open(w,'graph'); f.items=[dict(kind=1,id='J3',v=0,right=False,legend='')]; f.accept_all(); pump(30); v=w.views[-1]; ch=v.chart; r0=repr(vars(ch).get('zoom')); p1,p2=QPoint(ch.width()//3,ch.height()//3),QPoint(ch.width()//3*2,ch.height()//3*2); i0=ch.grab().toImage(); QTest.mousePress(ch,Qt.LeftButton,Qt.NoModifier,p1); QTest.mouseMove(ch,p1+QPoint(20,20)); a.sendEvent(ch,QMouseEvent(QEvent.MouseMove,QPointF(p2),ch.mapToGlobal(QPointF(p2)),Qt.NoButton,Qt.LeftButton,Qt.NoModifier)); QTest.mouseRelease(ch,Qt.LeftButton,Qt.NoModifier,p2); pump(20); assert ch.grab().toImage()!=i0,'zoom had no effect'
    print('   chart buttons',[(b.toolTip(),b.isVisible()) for b in v.findChildren(QAbstractButton)]); 
step('graph zoom with the mouse',graph)
def copyview():
    w.on_MnuReportSummary(); pump(20); v=w.views[-1]; g=v.findChildren(QTableView)[-1]; m=g.model(); lc(g.viewport(),g.visualRect(m.index(0,1)).center()); g.setFocus(); a.clipboard().clear(); modal(lambda:key(Qt.Key_C,Qt.ControlModifier,g),lambda m:lc(m.BtnOK)); t=a.clipboard().text(); print('   clipboard',repr(t[:60])); assert t
step('Ctrl+C on a table opens Copy To, as in the original',copyview)
def savepath():
    import tempfile,os; d=tempfile.mkdtemp(); A,B=d+'/a.inp',d+'/b.inp'; old=w.save_name; ask=[]; w.save_name=lambda *q,**k:(ask.append(1),A if len(ask)==1 else B)[1]
    try:
        w.on_MnuSaveAs(); assert 'a.inp' in w.windowTitle(),w.windowTitle(); w.on_MnuSaveAs(); a0=open(A).read(); w.proj.title=['UBAH']; w.touch(); w.on_MnuSave()
        assert len(ask)==2,'Save asked for a name again'; assert open(A).read()==a0,'Save overwrote the old file'; assert 'UBAH' in open(B).read() and w.windowTitle().endswith('b.inp'),w.windowTitle()
    finally: w.save_name=old
step('Save after Save As writes to the new file',savepath)
def grid():
    from swmmgui import dialogs as D
    d=D.SeriesForm(w,first(TIMESERIES)); d.show(); pump(10); g=max(d.findChildren(QTableWidget),key=lambda x:x.width()*x.height()); a.clipboard().setText('\t0:00\t1\n\t1:00\t2\n\t2:00\t3'); n=g.rowCount(); g.setCurrentCell(0,0); g.setFocus(); key(Qt.Key_V,Qt.ControlModifier,g); assert [g.get(i,2) for i in range(3)]==['1','2','3'],[g.get(i,2) for i in range(4)]; key(Qt.Key_C,Qt.ControlModifier,g); d.reject()
step('paste into a grid with Ctrl+V',grid)
def shortcuts():
    s={}
    for n,q in w.act.items():
        if isinstance(q,QAction):
            for k in q.shortcuts(): s.setdefault(k.toString(),[]).append(n)
    dup={k:v for k,v in s.items() if len(v)>1}; print('   shortcuts',s); assert not dup,dup
step('no shortcut is used twice',shortcuts)
def keys():
    w.mdi.setActiveSubWindow(w.mapwin); w.select(first(JUNCTION)); c.setFocus(); n=len(P()[JUNCTION]); key(Qt.Key_Return,x=c); assert w.prop.isVisible(); w.prop.hide(); W.clear(); key(Qt.Key_Backspace,x=c); assert len(P()[JUNCTION])==n-1
step('Enter edits, Backspace deletes',keys)
def region():
    w.open_file(str(ROOT/'tests/m_full.inp')); b=w.mapform.btn[MV.REGION]; lc(b)
    for p in((.02,.02),(.98,.02),(.98,.98),(.02,.98)): lc(c,QPoint(int(c.width()*p[0]),int(c.height()*p[1])))
    lc(c,QPoint(int(c.width()*.02),int(c.height()*.98)),Qt.RightButton); assert len(c.region_objs())>5,(c.region,c.tool); W.clear(); modal(w.on_MnuGroupEdit,lambda m:lc(next(x for x in m.findChildren(QPushButton) if x.text()=='Cancel')))
step('select a region and open group edit',region)
def ruler():
    lc(w.mapform.btn[MV.RULER]); lc(c,QPoint(100,100)); lc(c,QPoint(200,100)); QTest.mouseDClick(c,Qt.LeftButton,Qt.NoModifier,QPoint(200,200)); pump(10); assert W and any('istance' in m or 'ength' in m for m in W),W
step('ruler',ruler)
def label():
    c.settool(MV.SELECT); lc(w.mapform.btn[MAPLABEL]) if MAPLABEL in w.mapform.btn else w.start_add(MAPLABEL); lc(c,QPoint(300,400)); QTest.keyClicks(c.edit,'Catatan'); QTest.keyClick(c.edit,Qt.Key_Return); pump(10); assert any(l.extra['text']=='Catatan' for l in P()[MAPLABEL].values())
step('map label',label)
print('bad',bad,flush=True); os._exit(1 if bad else 0)

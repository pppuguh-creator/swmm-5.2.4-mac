"""a virtual user: everything goes through mouse clicks and key presses on visible, enabled controls (never through the program's own functions)"""
import sys, traceback; from gui import *
import swmmgui.mapview as MV
from swmmgui.propedit import *
bad=[0]; W=[]
def note(kind): return staticmethod(lambda *a,**k:(W.append(a[2]),QMessageBox.Yes)[1])
for k in('critical','information','warning','question'): setattr(QMessageBox,k,note(k))
def hook(t,v,b): bad[0]+=1; print('EXC',repr(v)[:300],[(q.name,q.lineno) for q in traceback.extract_tb(b)][-5:],flush=True)
sys.excepthook=hook
a,w=app(size=(1280,820)); c=w.canvas; P=lambda:w.proj
def step(n,f):
    W.clear()
    try: f(); print('ok ',n,('| '+str(W)[:260]) if W else '',flush=True)
    except Exception as e: bad[0]+=1; print('BAD',n,repr(e)[:420],[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-5:],str(W)[:300],flush=True); shot(w,'BAD_'+''.join(ch if ch.isalnum() else '_' for ch in n)[:40])
    for _ in range(4):
        m=a.activePopupWidget() or a.activeModalWidget()
        if not m: break
        m.close(); pump(5)
def usable(x): assert x.isVisible(),('hidden',x.objectName(),type(x).__name__); assert x.isEnabled(),('disabled',type(x).__name__,getattr(x,'text',str)())
def under(x,p):
    q=x.childAt(p); return (q,q.mapFrom(x,p)) if q is not None and q.isEnabled() else (x,p)
def lc(x,p=None,b=Qt.LeftButton,mod=Qt.NoModifier): usable(x); x,p=under(x,p or x.rect().center()); QTest.mouseClick(x,b,mod,p); pump(8)
def dc(x,p): QTest.mouseClick(x,Qt.LeftButton,Qt.NoModifier,p); QTest.mouseDClick(x,Qt.LeftButton,Qt.NoModifier,p); pump(15)
def drag(x,p,q,n=6):
    QTest.mousePress(x,Qt.LeftButton,Qt.NoModifier,p)
    for i in range(1,n+1): r=QPointF(p)+(QPointF(q)-QPointF(p))*i/n; a.sendEvent(x,QMouseEvent(QEvent.MouseMove,r,x.mapToGlobal(r),Qt.NoButton,Qt.LeftButton,Qt.NoModifier)); pump(3)
    QTest.mouseRelease(x,Qt.LeftButton,Qt.NoModifier,q); pump(15)
strip=lambda t:t.replace('&','').replace('...','').strip()
def menu(top,*names):
    mb=w.menuBar(); A=next(q for q in mb.actions() if strip(q.text())==top); lc(mb,mb.actionGeometry(A).center()); m=A.menu()
    for i,n in enumerate(names):
        q=next((q for q in m.actions() if strip(q.text())==n),None); assert q is not None,(n,[strip(z.text()) for z in m.actions()]); assert q.isEnabled(),(names,'menu item disabled')
        if i<len(names)-1: m.setActiveAction(q); pump(40); m=q.menu(); assert m.isVisible(),(n,'submenu closed')
        else: lc(m,m.actionGeometry(q).center())
def dlg(opener,f,name=''):
    """opener shows a modal dialog; f(dialog) uses it and must close it with one of its buttons"""
    R=[]
    def go():
        m=a.activeModalWidget()
        if m is None: R.append(AssertionError('no dialog opened')); return
        try: f(m)
        except Exception as e: R.append(e); print('   in dialog',type(m).__name__,[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-5:],flush=True)
        if m.isVisible(): shot(m,'OPEN_'+type(m).__name__); R or R.append(AssertionError(('dialog did not close',type(m).__name__,list(W)))); m.reject()
    QTimer.singleShot(150,go); opener(); pump(15)
    if R: raise R[0]
def but(m,t): b=next((b for b in m.findChildren(QAbstractButton) if b.isVisibleTo(m) and strip(b.text())==t),None); assert b is not None,(t,[strip(b.text()) for b in m.findChildren(QAbstractButton) if b.isVisibleTo(m)]); lc(b)
def ok(m,name=None): name and shot(m,name); but(m,'OK')
def write(e,v):
    """click a text field, select all, type"""
    if isinstance(e,(QComboBox,QAbstractSpinBox)): e=e.lineEdit()
    lc(e); QTest.keyClick(e,Qt.Key_A,Qt.ControlModifier); QTest.keyClick(e,Qt.Key_Backspace); QTest.keyClicks(e,v); pump(3); assert e.text().strip()==v or not v,('typed',v,'field shows',e.text())
def pick(b,v):
    """open a drop-down list and click an item"""
    usable(b); lc(b,QPoint(b.width()-8,b.height()//2)); pump(a.doubleClickInterval()+20); i=next((k for k in range(b.count()) if b.itemText(k).strip()==v),-1); assert i>=0,(v,[b.itemText(k) for k in range(b.count())]); V=b.view(); assert V.isVisible(),'list did not open'; x=b.model().index(i,b.modelColumn()); V.scrollTo(x); lc(V.viewport(),V.visualRect(x).center()); pump(15)
    try:
        if V.isVisible(): pump(a.doubleClickInterval()); lc(V.viewport(),V.visualRect(x).center()); pump(15)      # a click within the double click time after opening is ignored by Qt
        a.activeWindow() or b.window().activateWindow(); pump(5)          # the offscreen platform does not hand the focus back when a list closes
    except RuntimeError: return                  # the program rebuilt the editor after the choice
    assert b.currentText().strip()==v,('picked',v,'shows',b.currentText())
def when(e,v):
    """type a date (m/d/y) or a time (h:m:s) into a picker: click its first part, type, move on with the arrow key"""
    l=e.lineEdit(); lc(l,QPoint(6,l.height()//2)); pump(10)
    for i,x in enumerate(v.replace('/',':').split(':')):
        s=e.currentSectionIndex(); QTest.keyClicks(e,x); pump(3)
        if e.currentSectionIndex()==i and i<e.sectionCount()-1: QTest.keyClick(e,Qt.Key_Right)
    pump(5); assert e.text()==v,('typed',v,'shows',e.text())
def cell(g,r,k,v):
    x=g.model().index(r,k); g.scrollTo(x); lc(g.viewport(),g.visualRect(x).center()); f=a.focusWidget() or g; QTest.keyClicks(f,v); f=a.focusWidget() or g; QTest.keyClick(f,Qt.Key_Return); pump(2)
def grid(m,rows,col0=0,g=None):
    g=g or max((x for x in m.findChildren(QTableView) if x.isVisibleTo(m)),key=lambda x:x.width()*x.height())
    for r,l in enumerate(rows):
        for k,v in enumerate(l): v!='' and cell(g,r,k+col0,v)
    return g
def row(e,n,nth=0): L=[i for i,p in enumerate(e.props) if p['Name'].strip(' -')==n]; assert L,(n,[p['Name'] for p in e.props]); return L[nth]
def prop(e,n,v,nth=0):
    """set one line of a property editor"""
    r=n if isinstance(n,int) else row(e,n,nth); i=e.model().index(r,1); e.scrollTo(i); lc(e.viewport(),e.visualRect(i).center()); q=e.ed.edit if e.ed else None; assert q is not None,(n,'no editor')
    if isinstance(q,QComboBox) and not q.isEditable():
        if q.currentText().strip()!=v: pick(q,v)
    else: q=q.lineEdit() if isinstance(q,QComboBox) else q; QTest.keyClicks(q,v); assert q.text()==v,(n,'typed',v,'cell shows',q.text()); QTest.keyClick(q,Qt.Key_Return)
    pump(3)
def dots(e,n):
    """press the ... button of a property"""
    r=row(e,n); i=e.model().index(r,1); e.scrollTo(i); lc(e.viewport(),e.visualRect(i).center()); b=next(b for b in e.viewport().findChildren(QAbstractButton) if b.isVisible()) ; lc(b)
def scr(o):
    if o.cat==RAINGAGE: return QPoint(int(c.X(o.x))+8,int(c.Y(o.y))+8)
    if o.cat==SUBCATCH: v=o.verts; return QPoint(int(c.X(sum(q[0] for q in v)/len(v)))+12,int(c.Y(sum(q[1] for q in v)/len(v)))+12)
    if getattr(o,'x',None) is not None: return QPoint(int(c.X(o.x)),int(c.Y(o.y)))
    if hasattr(o,'n1'):
        p=[(o.n1.x,o.n1.y),*[tuple(v)[:2] for v in o.verts],(o.n2.x,o.n2.y)]; k=(len(p)-1)//2; (x,y),(u,v)=p[k],p[k+1]; return QPoint(int(c.X(x+(u-x)*.42)),int(c.Y(y+(v-y)*.42)))
def click(o):
    w.mdi.setActiveSubWindow(w.mapwin); lc(w.mapform.btn[MV.SELECT]); p=scr(o); lc(c,p); assert w.cur is o,('clicked',o.id,'selected',w.cur and w.cur.id)
def edit(o,**d):
    """double click on the map, then fill in the property editor; names use _ for blanks"""
    w.mdi.setActiveSubWindow(w.mapwin); lc(w.mapform.btn[MV.SELECT]); dc(c,scr(o)); assert w.prop and w.prop.isVisible() and w.prop.o is o,('property editor of',o.id,'shows',w.prop and w.prop.o and w.prop.o.id); return w.prop.ed
def fill(o,d): 
    e=edit(o)
    for n,v in d.items(): prop(e,n,v); e=w.prop.ed
    return e
def tree(k):
    lc(w.pages.tabBar(),w.pages.tabBar().tabRect(0).center()); i=w.node[k]; q=i.parent(); L=[]
    while q: L.insert(0,q); q=q.parent()
    for q in L:
        if not q.isExpanded(): w.tree.scrollToItem(q); r=w.tree.visualItemRect(q); lc(w.tree.viewport(),QPoint(r.left()-9,r.center().y())); q.isExpanded() or dc(w.tree.viewport(),r.center()); assert q.isExpanded(),(q.text(0),'does not expand')
    w.tree.scrollToItem(i); lc(w.tree.viewport(),w.tree.visualItemRect(i).center()); assert w.curcat==k,(w.curcat,k)
def item(t):
    i=next(w.items.item(k) for k in range(w.items.count()) if w.items.item(k).text().strip().startswith(t)); w.items.scrollToItem(i); lc(w.items.viewport(),w.items.visualItemRect(i).center())
def new(k,f): tree(k); dlg(lambda:lc(w.bb['new']),f)
def tool(k): b=w.mapform.btn[k]; lc(b)
def pt(x,y): return QPoint(int(c.width()*x),int(c.height()*y))
def runsim(name='run',expect=('success','warning')):
    R={}
    def f(m):
        for _ in range(4000):
            if m.over_: break
            pump(15)
        pump(30); shot(m,name); R['kind']=m.kind; R['err']=[m.reg[f'ErrLabel{i}'].text().strip() for i in(1,2,3)]; but(m,'OK')
    dlg(lambda:lc(w.act['TBRun']),f); assert R['kind'] in expect,(R,open(w.rpt).read()[-1500:] if w.rpt else ''); print('   run',R); return R
def finish(): print('bad',bad[0],flush=True); os._exit(1 if bad[0] else 0)

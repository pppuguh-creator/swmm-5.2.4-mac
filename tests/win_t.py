"""child windows and toolbar, driven by real mouse events"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import simulate, views as V, reportsel as R
import faulthandler; faulthandler.dump_traceback_later(40,exit=True)
bad=0; a=None
def ck(n,ok,info=''):
    global bad; bad+=not ok; print('ok ' if ok else 'BAD',n,info,flush=True)
sys.excepthook=lambda t,v,b:(ck('exception',False,repr(v)[:200]+str([(q.name,q.lineno) for q in traceback.extract_tb(b)][-3:])))
a,w=app('m_full.inp',(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (1180,760)); f=simulate.RunForm(w); f.show()
while not f.over_: pump(5)
f.accept(); w.after_run()
def area(): return w.mdi.viewport().rect()
def inside(q): g=q.geometry(); return area().contains(g) or (q.isMaximized())
def tb(q,k):
    o=QStyleOptionTitleBar(); q.initStyleOption(o) if hasattr(q,'initStyleOption') else None; o.initFrom(q); h=q.style().pixelMetric(QStyle.PM_TitleBarHeight,o,q); b=q.style().pixelMetric(QStyle.PM_MdiSubWindowFrameWidth,None,q); o.rect=QRect(b,b,q.width()-2*b,h) if not q.isMaximized() else QRect(0,0,q.width(),h); o.titleBarFlags=q.windowFlags(); o.subControls=QStyle.SC_All; o.titleBarState=int(q.windowState().value)|int(QStyle.State_Active.value); o.text=q.windowTitle(); return q.style().subControlRect(QStyle.CC_TitleBar,o,k,q)
def send(q,t,p,b=Qt.LeftButton,bs=Qt.LeftButton): a.sendEvent(q,QMouseEvent(t,QPointF(p),q.mapToGlobal(QPointF(p)),b,bs,Qt.NoModifier))
def click(q,p): send(q,QEvent.MouseMove,p,Qt.NoButton,Qt.NoButton); send(q,QEvent.MouseButtonPress,p); send(q,QEvent.MouseButtonRelease,p,bs=Qt.NoButton); pump(30)
def tool(n):
    A=w.act[n]; L=[b for b in w.tb.findChildren(QToolButton) if b.defaultAction() is A or b.text()==A.text() and b.toolTip()==A.toolTip()]; return L[0] if L else None
def profile():
    q=R.find_path(w.proj,w.proj.node('J1'),w.proj.node('J3')); w.addview(V.ProfileView(w,q)); pump(40); return w.mdi.activeSubWindow()
print('toolbar',[ (n,bool(tool(n))) for n in w.act if n.startswith('TB')])
seen=[]; T=QTimer(); T.timeout.connect(lambda:(lambda m:(seen.append((type(m).__name__,m.windowTitle())),m.close()) if m else None)(a.activeModalWidget() or a.activePopupWidget())); T.start(40)
extra=lambda:[(type(x).__name__,x.windowTitle()) for x in a.topLevelWidgets() if x.isVisible() and x is not w]
for n in [n for n in w.act if n.startswith('TB') and n not in('TBPrint','TBNew','TBRun','TBSave','TBArrange')]:
    b=tool(n)
    if b is None: continue
    seen.clear(); V0=len(w.views); QTest.mouseClick(b,Qt.LeftButton); pump(150); ck('toolbar '+n,bool(seen or extra() or len(w.views)>V0),str(seen+extra())+f' views {len(w.views)-V0}'); [x.close() for x in a.topLevelWidgets() if x.isVisible() and x is not w]
w.on_MnuWindowCloseAll(); pump(30)
w.on_MnuReportStatus(); pump(40); q=w.mdi.activeSubWindow(); ck('status inside',inside(q),(q.geometry().getRect(),area().getRect())); r=tb(q,QStyle.SC_TitleBarCloseButton); print('close rect',r.getRect()); n=len(w.views); click(q,r.center()); ck('status X closes',len(w.views)==n-1)
q=profile(); ck('profile inside',inside(q),(q.geometry().getRect(),area().getRect())); p=QPoint(q.width()//2,14); g=q.pos(); send(q,QEvent.MouseMove,p,Qt.NoButton,Qt.NoButton); send(q,QEvent.MouseButtonPress,p)
for i in range(1,6): send(q,QEvent.MouseMove,q.mapFromGlobal(q.mapToGlobal(p))-QPoint(8,-4),Qt.NoButton)
send(q,QEvent.MouseButtonRelease,p,bs=Qt.NoButton); pump(20); ck('drag title',q.pos()!=g,(g.toTuple(),q.pos().toTuple()))
send(q,QEvent.MouseButtonDblClick,p); send(q,QEvent.MouseButtonRelease,p,bs=Qt.NoButton); pump(30); ck('double click maximizes',q.isMaximized()); q.showNormal(); pump(20)
def dragged(b):
    '''drag a new window by its title bar, then click a button of it once'''
    v=profile(); v.move(60,40); p=QPoint(v.width()//2,14); send(v,QEvent.MouseMove,p,Qt.NoButton,Qt.NoButton); send(v,QEvent.MouseButtonPress,p)
    for i in range(1,6): send(v,QEvent.MouseMove,p+QPoint(3,3),Qt.NoButton)
    send(v,QEvent.MouseButtonRelease,p,bs=Qt.NoButton); pump(20); click(v,QPoint(v.width()-{'close':16,'max':38,'min':60}[b],14)); pump(60); return v
n=len(w.views); dragged('close'); ck('X after a drag',len(w.views)==n); v=dragged('max'); ck('maximize after a drag',v.isMaximized()); v.showNormal(); v.close(); v=dragged('min'); ck('minimize after a drag',v.isMinimized()); v.close(); pump(40); w.mdi.setActiveSubWindow(q)
def press(t0,y=14):
    for t,bs in((QEvent.MouseButtonPress,Qt.LeftButton),(QEvent.MouseButtonRelease,Qt.NoButton)): e=QMouseEvent(t,QPointF(200,y),q.mapToGlobal(QPointF(200,y)),Qt.LeftButton,bs,Qt.NoModifier); e.setTimestamp(t0); a.sendEvent(q,e)
press(5000); press(9000); pump(30); ck('two slow presses do nothing',not q.isMaximized()); press(20000); press(20100); pump(30); ck('two quick presses maximize',q.isMaximized()); q.showNormal(); pump(20)
w.on_MnuReportStatus(); w.on_MnuReportSummary(); w.on_MnuWindowTile(); pump(40); L=[x for x in w.mdi.subWindowList() if x.isVisible() and not x.isMinimized()]; ck('map icon free',all(not x.geometry().intersects(w.mapwin.geometry()) for x in L) and inside(w.mapwin)); G=[x.geometry().getRect() for x in L]; print('tile',G); A=area().width()*area().height(); ck('tile fills evenly',min(x[2]*x[3] for x in G)>.6*A/len(G) and all(inside(x) for x in L)); ck('tile no overlap',all(not x.geometry().adjusted(2,2,-2,-2).intersects(y.geometry()) for x in L for y in L if x is not y))
w.on_MnuWindowCascade(); pump(40); ck('cascade inside',all(inside(x) for x in L),[x.geometry().getRect() for x in L])
for i in range(8): profile()
ck('many windows inside',all(inside(x) for x in w.mdi.subWindowList()),[x.geometry().getRect() for x in w.mdi.subWindowList()][-3:])
w.on_MnuWindowCloseAll(); pump(30); q=profile(); q.move(area().width()-q.width(),area().height()-q.height()); w.resize(900,560); pump(250); ck('reachable after main window shrinks',all(inside(x) for x in w.mdi.subWindowList()),[x.geometry().getRect() for x in w.mdi.subWindowList()]+[area().getRect()])
from swmmgui import reportsel; f=reportsel.open(w,'profile'); f.move(5000,5000); f=reportsel.open(w,'profile'); ck('profile dialog visible again',f.isVisible())
f.close(); w.drop_results(); w.sync_menus(); T.start(40); seen.clear(); w.on_MnuReportSummary(); ck('summary without results explained',bool(seen),seen)
w.on_MnuWindowCloseAll(); w.mapwin.showNormal(); w.mapwin.move(0,0); pump(20); click(w.mapwin,QPoint(w.mapwin.width()-16,14)); pump(60); ck('X on the map only minimizes it',w.mapwin.isMinimized()); w.mapwin.showNormal(); pump(40); ck('map comes back',w.canvas.isVisible() and not w.mapwin.isMinimized()); w.changed=False; ck('main window still closes',w.close())
print('bad',bad,flush=True); os._exit(1 if bad else 0)

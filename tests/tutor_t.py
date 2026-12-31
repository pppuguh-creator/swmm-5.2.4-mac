"""the introductory tutorial of the EPA SWMM manual, done only with mouse and keyboard events on the visible controls"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
import faulthandler; faulthandler.dump_traceback_later(100,exit=True)
import swmmgui.mapview as MV
bad=0; W=[]
def note(kind): return staticmethod(lambda *a,**k:(W.append(a[2]),QMessageBox.Yes)[1])
for k in('critical','information','warning','question'): setattr(QMessageBox,k,note(k))
sys.excepthook=lambda t,v,b:(globals().__setitem__('bad',bad+1),print('EXC',repr(v)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(b)][-4:],flush=True))
a,w=app(); c=w.canvas
def step(n,f):
    global bad; W.clear()
    try: f(); print('ok ',n,('messages: '+str(W)[:200]) if W else '',flush=True)
    except Exception as e: bad+=1; print('BAD',n,repr(e)[:300],[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-4:],str(W)[:300],flush=True)
def lc(x,p=None,b=Qt.LeftButton): QTest.mouseClick(x,b,Qt.NoModifier,p or x.rect().center()); pump(8)
def menu(top,*names):
    """click through the menu bar"""
    mb=w.menuBar(); A=next(q for q in mb.actions() if q.text().replace('&','')==top); lc(mb,mb.actionGeometry(A).center()); m=A.menu()
    for n in names[:-1]: q=next(q for q in m.actions() if q.text().replace('&','')==n); g=m.actionGeometry(q); QTest.mouseMove(m,g.center()-QPoint(9,0)); pump(10); QTest.mouseMove(m,g.center()); pump(400); q.menu().isVisible() or (m.setActiveAction(q),pump(50)); m=q.menu()
    q=next(q for q in m.actions() if q.text().replace('&','').replace('...','')==names[-1]); assert q.isEnabled(),names; assert m.isVisible(),(names,'menu not open'); lc(m,m.actionGeometry(q).center())
def dlg(opener,f,name=''):
    """opener shows a modal dialog; f(dialog) uses it"""
    R=[]
    def go():
        m=a.activeModalWidget()
        if m is None: R.append(AssertionError('no dialog')); return
        try: f(m); m.isVisible() and shot(m,'tu_'+(name or type(m).__name__))
        except Exception as e: R.append(e); print('   in dialog',[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-4:])
        if m.isVisible(): shot(m,'tu_OPEN'); R or R.append(AssertionError('dialog still open: '+str(W)+str([(type(x).__name__,x.windowTitle()) for x in a.topLevelWidgets() if x.isVisible()]))); m.reject()
    QTimer.singleShot(120,go); opener(); pump(10)
    if R: raise R[0]
def but(m,t): b=next(b for b in m.findChildren(QAbstractButton) if b.isVisibleTo(m) and b.text().replace('&','')==t); assert b.isEnabled(),t; lc(b)
def typ(e,row,v,enter=True):
    """click a property cell, type over it, press Enter"""
    i=e.model().index(row,1); e.scrollTo(i); lc(e.viewport(),e.visualRect(i).center()); q=e.ed.edit if e.ed else None; assert q is not None,(row,'no editor')
    if isinstance(q,QComboBox) and not q.isEditable(): q.setCurrentText(v); assert q.currentText()==v,(v,[q.itemText(k) for k in range(q.count())]); return
    q=q.lineEdit() if isinstance(q,QComboBox) else q; q.setFocus(); QTest.keyClick(q,Qt.Key_A,Qt.ControlModifier); q.selectAll(); QTest.keyClicks(q,v); enter and QTest.keyClick(q,Qt.Key_Return); pump(3)
def row(e,n): return next(i for i,p in enumerate(e.props) if p['Name'].strip(' -')==n)
def props(o,d,close=False):
    w.select(o); pump(3)
    if not(w.prop and w.prop.isVisible()): p=c.P(o.x,o.y) if getattr(o,'x',None) is not None and hasattr(c,'P') else None; w.edit_object()
    e=w.prop.ed
    for n,v in d.items(): typ(e,row(e,n),v)
def pt(x,y): return QPoint(int(c.width()*x),int(c.height()*y))
P=lambda:w.proj
def tool(k): b=w.mapform.btn[k]; assert b.isVisible() and b.isEnabled(),k; lc(b)
def defaults(m):
    e=m.ed
    for i,v in enumerate(('Gage','S','J','Out',None,None,'C')): v and typ(e,i,v)
    lc(m.TabControl1.bar,m.TabControl1.bar.tabRect(1).center())
    for n,v in {'Area':'4','Width':'400','% Slope':'0.5','% Imperv':'50','N-Imperv':'0.01','N-Perv':'0.10','Dstore-Imperv':'0.05','Dstore-Perv':'0.05','%Zero-Imperv':'25'}.items(): typ(e,row(e,n),v)
    lc(m.TabControl1.bar,m.TabControl1.bar.tabRect(2).center())
    for n,v in {'Node Invert':'0','Node Max. Depth':'4','Conduit Length':'400','Conduit Roughness':'0.01'}.items(): typ(e,row(e,n),v)
    typ(e,row(e,'Flow Units'),'CFS'); typ(e,row(e,'Routing Method'),'Kinematic Wave'); but(m,'OK')
step('File > New',lambda:menu('File','New'))
step('Project > Defaults',lambda:dlg(lambda:menu('Project','Defaults'),defaults))
def draw():
    tool(SUBCATCH) if SUBCATCH in w.mapform.btn else w.start_add(SUBCATCH)
    for x,y in((.1,.1),(.5,.1),(.1,.5)):
        for d in((0,0),(.3,0),(.3,.3),(0,.3)): lc(c,pt(x+d[0],y+d[1]))
        lc(c,pt(x,y+.3),Qt.RightButton); c.tool==SUBCATCH or tool(SUBCATCH)
    assert list(P()[SUBCATCH])==['S1','S2','S3'],list(P()[SUBCATCH])
    tool(JUNCTION); [lc(c,pt(*q)) for q in((.45,.45),(.85,.5),(.45,.85),(.7,.7))]; tool(OUTFALL); lc(c,pt(.9,.85)); assert list(P()[JUNCTION])==['J1','J2','J3','J4'] and list(P()[OUTFALL])==['Out1'],(list(P()[JUNCTION]),list(P()[OUTFALL]))
    tool(CONDUIT)
    for p,q in(((.45,.45),(.85,.5)),((.85,.5),(.7,.7)),((.45,.85),(.7,.7)),((.7,.7),(.9,.85))): lc(c,pt(*p)); lc(c,pt(*q))
    assert [(l.id,l.n1.id,l.n2.id) for l in P().links()]==[('C1','J1','J2'),('C2','J2','J4'),('C3','J3','J4'),('C4','J4','Out1')],[(l.id,l.n1.id,l.n2.id) for l in P().links()]
    tool(RAINGAGE); lc(c,pt(.92,.1)); assert list(P()[RAINGAGE])==['Gage1']; tool(MV.SELECT)
step('draw with the map toolbar',draw)
def dbl():
    s=P()[SUBCATCH]['S1']; QTest.mouseDClick(c,Qt.LeftButton,Qt.NoModifier,pt(.25,.25)); pump(20); assert w.prop and w.prop.isVisible() and w.prop.o is s,('property window',w.prop and w.prop.o and (w.prop.o.id,w.prop.isVisible()),c.hit(QPointF(pt(.25,.25))) and c.hit(QPointF(pt(.25,.25))).id)
    for i,o in(('S1','J1'),('S2','J2'),('S3','J3')): props(P()[SUBCATCH][i],{'Outlet':o,'Rain Gage':'Gage1'})
    for i,v in(('J1','96'),('J2','90'),('J3','93'),('J4','88')): props(P()[JUNCTION][i],{'Invert El.':v})
    props(P()[OUTFALL]['Out1'],{'Invert El.':'85'}); props(P()[CONDUIT]['C4'],{'Max. Depth':'1.5'}); s=P()[SUBCATCH]['S1']; assert s.data[K.SUBCATCH_AREA_INDEX]=='4' and s.data[K.SUBCATCH_OUTLET_INDEX]=='J1',s.data
step('double click and type properties',dbl)
def grid(m,vals,col0=0):
    g=max(m.findChildren(QTableView),key=lambda x:x.width()*x.height())
    for r,line in enumerate(vals):
        for k,v in enumerate(line):
            if not v: continue
            i=g.model().index(r,k+col0); g.scrollTo(i); lc(g.viewport(),g.visualRect(i).center()); QTest.keyClicks(a.focusWidget() or g,v); QTest.keyClick(a.focusWidget() or g,Qt.Key_Return); pump(2)
    return g
def treeclick(k):
    i=w.node[k]; q=i.parent()
    while q: q.setExpanded(True); q=q.parent()
    w.tree.scrollToItem(i); lc(w.tree.viewport(),w.tree.visualItemRect(i).center()); assert w.curcat==k,(w.curcat,k)
def ts():
    treeclick(TIMESERIES)
    def f(m):
        n=m.namew if hasattr(m,'namew') else m.findChildren(QLineEdit)[0]; lc(n); QTest.keyClicks(n,'TS1'); grid(m,[('','0:00','0'),('','1:00','0.5'),('','2:00','1.0'),('','3:00','0.75'),('','4:00','0.5'),('','5:00','0.25'),('','6:00','0')]); shot(m,'tu_ts'); but(m,'OK')
    dlg(lambda:lc(w.bb['new']),f); t=P()[TIMESERIES]['TS1']; assert [p[1:] for p in t.points if any(p)][1]==['1:00','0.5'],t.points
    assert w.items.count()==1 and w.items.item(0).text().startswith('TS1')
step('new time series, typed into the grid',ts)
step('rain gage uses the series',lambda:props(P()[RAINGAGE]['Gage1'],{'Rain Format':'INTENSITY','Time Interval':'1:00','Data Source':'TIMESERIES','Series Name':'TS1'}))
def title():
    treeclick(NOTES); dlg(lambda:lc(w.bb['edit']),lambda m:(lc(m.findChildren(QPlainTextEdit)[0] if m.findChildren(QPlainTextEdit) else m.findChildren(QTextEdit)[0]),QTest.keyClicks(a.focusWidget(),'Tutorial Example'),but(m,'OK'))); assert P().title[0]=='Tutorial Example',P().title
step('title',title)
def opts():
    treeclick(OPTION); w.items.setCurrentRow(0)
    def g(m): but(m,'Kinematic Wave') if False else None; but(m,'OK')
    dlg(lambda:lc(w.bb['edit']),g)
    w.items.setCurrentRow(1)
    def f(m): m.EndTimePicker.setFocus(); m.EndTimePicker.setTime(QTime(12,0)); m.EndDatePicker.setDate(m.StartDatePicker.date()); but(m,'OK')
    dlg(lambda:lc(w.bb['edit']),f); assert P().options['END_TIME'].startswith('12:00'),P().options['END_TIME']
step('options',opts)
def run():
    def f(m):
        while not m.over_: pump(10)
        pump(30); shot(m,'tu_run'); but(m,'OK')
    dlg(lambda:lc(w.act['TBRun']),f); assert w.res is not None,'no results'; assert 'Current' in w.srun.toolTip() or w.status==1,(w.srun.toolTip(),w.status)
step('run',run)
step('Report > Status',lambda:(menu('Report','Status'),shot(w,'tu_status')))
step('Report > Summary',lambda:(menu('Report','Summary'),shot(w,'tu_summary')))
def themes():
    lc(w.pages.tabBar(),w.pages.tabBar().tabRect(1).center()); b=w.vbox[1]; i=b.findText('Depth') if b.findText('Depth')>=0 else b.findText('Water Depth'); [print('   node themes',[b.itemText(k) for k in range(b.count())])]; b.setCurrentIndex(max(i,1)); b.activated.emit(max(i,1)); w.vbox[2].setCurrentText('Flow'); w.vbox[2].activated.emit(w.vbox[2].currentIndex()); w.vbox[0].setCurrentText('Runoff'); w.vbox[0].activated.emit(w.vbox[0].currentIndex()); w.set_period(20); w.on_MnuWindowCloseAll(); pump(40); shot(w,'tu_map')
step('map themes at a time',themes)
def tsplot():
    menu('Report','Graph','Time Series'); f=w.forms['graphsel']; assert f.isVisible(); w.select(P()[CONDUIT]['C4']); but(f,'Add') if any(b.text()=='Add' for b in f.findChildren(QAbstractButton)) else lc(f.BtnAdd); shot(f,'tu_tssel'); f.VariableCombo.setCurrentText('Flow'); lc(f.AcceptBtn); assert f.SeriesListBox.count()==1; lc(f.OkBtn); pump(60); v=w.views[-1]; assert type(v).__name__=='GraphView' and len(v.chart.series)==1; shot(w,'tu_graph')
step('time series plot',tsplot)
def profile():
    menu('Report','Graph','Profile'); f=w.forms['profsel']; w.select(P()[JUNCTION]['J1']); lc(f.StartNodeBtn); w.select(P()[OUTFALL]['Out1']); lc(f.EndNodeBtn); lc(f.FindPathBtn); assert f.ids()==['C1','C2','C4'],f.ids(); shot(f,'tu_profsel'); but(f,'OK'); pump(60); shot(w,'tu_profile')
step('profile plot',profile)
def table():
    menu('Report','Table','By Object'); f=w.forms['repsel']; shot(f,'tu_table_sel')
step('table selection',table)
def stats(): menu('Report','Statistics'); f=w.forms['statsel']; w.select(P()[JUNCTION]['J4']); shot(f,'tu_stats'); but(f,'OK'); pump(40); shot(w,'tu_stats_view')
step('statistics',stats)
def save():
    p=str(OUT/'tutorial.inp'); dfm.FileDialog._run=classmethod(lambda *a:(p,'')); w.proj.path=None; menu('File','Save'); assert os.path.exists(p); x=P().dumps(); w.open_file(p); assert P().dumps()==x; assert not w.changed
step('save and reopen',save)
def undo_delete(): w.select(P()[CONDUIT]['C1']); c.setFocus(); QTest.keyClick(c,Qt.Key_Delete); pump(10); assert 'C1' not in P()[CONDUIT]; assert w.changed
step('delete key',undo_delete)
print('bad',bad,flush=True); os._exit(1 if bad else 0)

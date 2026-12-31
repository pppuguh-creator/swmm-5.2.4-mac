"""draw a model with the mouse, fill in properties by typing, run it, save, reopen, compare"""
import sys, traceback, time; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import simulate, views as V, tools as X, reportsel as R, engine, dialogs as D, results
import swmmgui.mapview as MV
a,w=app(); W=[]; QMessageBox.critical=lambda *a,**k:W.append(a[2]); QMessageBox.information=lambda *a,**k:W.append(a[2]); bad=0; c=w.canvas
def step(n,f):
    global bad
    try: f(); print('ok ',n,flush=True)
    except Exception: bad+=1; e=sys.exc_info(); print('ERR',n,repr(e[1])[:400],[(q.name,q.lineno) for q in traceback.extract_tb(e[2])][-4:],flush=True)
def pt(x,y): return QPoint(int(c.width()*x),int(c.height()*y))
def click(x,y,b=Qt.LeftButton): QTest.mouseClick(c,b,Qt.NoModifier,pt(x,y)); pump(5)
def key(k): w.prop and None; f=QApplication.focusWidget(); QTest.keyClick(f,k); pump(5)
def setp(o,name,v):
    w.select(o); w.edit_object(); e=w.prop.ed; r=next(i for i,p in enumerate(e.props) if p['Name'].strip(' -')==name); n=len(W); e.setCurrentCell(r,1); pump(5); q=e.ed
    assert q is not None,(name,'no editor')
    if isinstance(q,QComboBox) : q.setCurrentText(v)
    else: (q if isinstance(q,QLineEdit) else q.findChild(QLineEdit)).setText(v)
    e.commit(); pump(5); return W[n:]
def draw():
    P=w.proj; w.start_add(RAINGAGE); click(.8,.15); w.start_add(SUBCATCH)
    for p in((.1,.1),(.35,.1),(.35,.4),(.1,.4)): click(*p)
    QTest.mouseClick(c,Qt.RightButton,Qt.NoModifier,pt(.1,.4)); pump(5); w.start_add(JUNCTION); click(.4,.5); click(.6,.6); w.start_add(OUTFALL); click(.8,.7)
    w.start_add(CONDUIT); click(.4,.5); click(.5,.45); click(.6,.6); click(.6,.6); click(.8,.7); w.start_add(MAPLABEL); click(.5,.85); c.edit.setText('Uji gambar'); QTest.keyClick(c.edit,Qt.Key_Return); pump(5); c.settool(MV.SELECT)
    n={k:len(P[k]) for k in(RAINGAGE,SUBCATCH,JUNCTION,OUTFALL,CONDUIT)}; assert list(n.values())==[1,1,2,1,2],n; assert len(P[MAPLABEL])==1; assert [len(l.verts) for l in P.links()]==[1,0]
step('draw with mouse',draw); P=w.proj
def props():
    s=next(iter(P[SUBCATCH].values())); j1,j2=P[JUNCTION].values(); o=next(iter(P[OUTFALL].values())); c1,c2=P[CONDUIT].values(); g=next(iter(P[RAINGAGE].values())); t=P.add(TIMESERIES,'TS1')
    t.points=[['','0:00','0'],['','1:00','1.0'],['','2:00','2.0'],['','3:00','.5'],['','4:00','0']]
    r=[]
    for ob,n,v in((s,'Rain Gage',g.id),(s,'Outlet',j1.id),(s,'Area','4'),(s,'Width','400'),(j1,'Invert El.','96'),(j1,'Max. Depth','4'),(j2,'Invert El.','90'),(j2,'Max. Depth','4'),(o,'Invert El.','85'),(c1,'Max. Depth','1'),(c2,'Max. Depth','1'),(c1,'Length','400'),(c2,'Length','400')): r+=setp(ob,n,v)
    assert not r,r; assert s.data[K.SUBCATCH_AREA_INDEX]=='4' and c1.data[7]=='400',(s.data,c1.data)
step('type properties',props)
def invalid():
    j1,j2=P[JUNCTION].values(); s=next(iter(P[SUBCATCH].values())); c1=next(iter(P[CONDUIT].values()))
    for o,n,v in((j1,'Name',j2.id),(j1,'Name','a b'),(j1,'Invert El.','abc'),(c1,'Length','0'),(s,'Outlet','NOPE'),(c1,'Inlet Node',c1.n2.id)):
        before=P.dumps(); r=setp(o,n,v); assert r,(n,v,'accepted'); assert P.dumps()==before,(n,v); w.prop.show_object(o)
    r=setp(j1,'Name','Hulu'); assert not r and 'Hulu' in P.dumps() and next(iter(P[CONDUIT].values())).n1.id=='Hulu'
step('invalid values rejected, rename',invalid)
def ed():
    w.prop.hide(); j=next(iter(P[JUNCTION].values())); x0,y0=j.x,j.y; A=pt(.4,.5); QTest.mousePress(c,Qt.LeftButton,Qt.NoModifier,A); 
    for d in range(5,31,5): QTest.mouseMove(c,A+QPoint(d,d)); pump(3)
    QApplication.sendEvent(c,QMouseEvent(QEvent.MouseMove,QPointF(A+QPoint(30,30)),c.mapToGlobal(QPointF(A+QPoint(30,30))),Qt.NoButton,Qt.LeftButton,Qt.NoModifier)); QTest.mouseRelease(c,Qt.LeftButton,Qt.NoModifier,A+QPoint(30,30)); pump(5); assert j.x>x0 and j.y<y0,(j.x,x0)
    l=next(iter(P[CONDUIT].values())); a,b=l.n1,l.n2; w.reverse_link(l); assert l.n1 is b; w.reverse_link(l); w.select(l); c.settool(MV.VERTEX); c.sel=l; c.vsel=0; c.addvertex(); assert len(l.verts)==2; c.delvertex(); c.settool(MV.SELECT)
    e=c.wpp; c.zoom_in(QRectF(100,100,200,150)); assert c.wpp<e; c.zoom_out(); c.extent(); w.on_MnuOVMap(); pump(20); shot(w,'e2e_ov'); w.on_MnuOVMap()
    o=next(iter(P[OUTFALL].values())); w.convert_object(o,JUNCTION); assert len(P[JUNCTION])==3; o=[x for x in P[JUNCTION].values()][-1]; w.convert_object(o,OUTFALL); assert len(P[OUTFALL])==1; w.select(next(iter(P[JUNCTION].values()))); m=c.menu_for(w.cur); assert len(m.actions())>5
step('move, reverse, vertices, zoom, overview, convert',ed)
def series():
    t=P[TIMESERIES]['TS1']; d=D.TimeSeriesForm(w,t) if hasattr(D,'TimeSeriesForm') else None; g=next(iter(P[RAINGAGE].values())); r=setp(g,'Series Name','TS1'); assert not r and g.data[10]=='TS1',(r,g.data)
step('series',series)
def run(stop=False):
    f=simulate.RunForm(w); f.show(); t=time.time()
    while not f.over_ and time.time()-t<60:
        pump(20)
        if f.ProgressBar1.value()>0 and not getattr(run,'pic',0): run.pic=1; shot(f,'e2e_run')
        if stop and f.ProgressBar1.value()>=1: f.stop()
    f.accept(); w.after_run(); return f
def simulate_():
    P.options.update(START_DATE='01/01/2020',END_DATE='01/01/2020',REPORT_START_DATE='01/01/2020',START_TIME='0:00',END_TIME='12:00',FLOW_ROUTING='DYNWAVE'); f=run()
    if f.kind=='error': print(results.status_text(w.rpt)[-600:])
    print('   ',f.kind,f.end); assert f.kind in('success','warning')
step('run',simulate_)
def save():
    p=str(OUT/'my model é.inp'); assert w.save_to(p); w.proj.path=p; t=w.proj.dumps(); assert w.open_file(p); import difflib; D_=[l for l in difflib.unified_diff(t.splitlines(),w.proj.dumps().splitlines(),lineterm='',n=0)]; assert not D_,D_[:12]; w.prefs['tabdelim']=True; w.save_to(p); w.prefs['tabdelim']=False; assert '\t' in open(p).read(); w.open_file(p); assert w.proj.dumps()==t
step('save, reopen, tab delimited',save)
def errs():
    global P; P=w.proj; l=next(iter(P[CONDUIT].values())); v=l.data[7]; l.data[7]='-5'; f=run(); assert f.kind=='error' and w.status==3 and f.showstatus,f.kind; w.on_MnuReportStatus(); assert 'ERROR 111' in w.views[-1].e.toPlainText(); l.data[7]=v; f=run(); assert f.kind in('success','warning') and w.res
step('failed run then good run',errs)
def stop():
    w.open_file(str(ROOT/'tests/m_full.inp')); P=w.proj; P.options.update(END_DATE='12/31/2020',ROUTING_STEP='0:00:01'); f=run(True); print('   ',f.kind,w.res and w.res.n); assert f.kind=='stopped' and w.res.n>0
step('stop long run',stop)
def kin():
    w.open_file(str(ROOT/'tests/m_full.inp')); P=w.proj; P.options['FLOW_ROUTING']='KINWAVE'; f=run(); print('   ',f.kind); 
    if w.res: q=R.find_path(P,*[P.node(i) for i in('J1','J3')]); v=V.ProfileView(w,q); w.addview(v); w.set_period(28); shot(v,'e2e_kin')
step('kinematic wave profile',kin)
def out():
    w.open_file(str(ROOT/'tests/m_full.inp')); run(); w.on_MnuReportSummary(); sv=w.views[-1]; w.on_MnuReportStatus(); st=w.views[-1]; from PySide6.QtPrintSupport import QPrinter,QPrintDialog; made=[]
    class PD:
        def __init__(s,pr,par): s.pr=pr
        def exec(s): f=str(OUT/f'print{len(made)}.pdf'); made.append(f); s.pr.setOutputFormat(QPrinter.PdfFormat); s.pr.setOutputFileName(f); return True
    import PySide6.QtPrintSupport as PS; PS.QPrintDialog=PD
    for v in(sv,st,w.mapform): X.do_print(w,X.job_for(w,v)); assert os.path.getsize(made[-1])>1500,made[-1]
    ex=X.CopyForm.exec; X.CopyForm.exec=lambda s:True; q=w.view; 
    for v in(w.mapform,sv,st): w.view=lambda v=v:v; X.copy_to(w); m=QApplication.clipboard().mimeData(); assert m.hasImage() or len(m.text())>50
    X.CopyForm.exec=ex; w.view=q
step('print to PDF and copy',out)
print('messages',W[-6:],'errors',bad,flush=True); shot(w,'e2e_main'); os._exit(bad)

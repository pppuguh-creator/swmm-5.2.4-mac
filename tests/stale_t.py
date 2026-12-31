"""after every action the screen must already show the current state: forcing a refresh of everything may not change anything"""
import sys, traceback, time; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
import swmmgui.mapview as MV
from swmmgui import simulate, dialogs as DL, tools as X
a,w=app('m_full.inp'); c=w.canvas; c.blink.stop(); c.on=True; bad=[]; QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.Yes); QMessageBox.information=staticmethod(lambda *a,**k:0); QMessageBox.critical=staticmethod(lambda *a,**k:0); ex=[]
sys.excepthook=lambda t,v,b:(ex.append(repr(v)),print('EXC',repr(v)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(b)][-3:],flush=True))
w.prefs['confirm']=False
def bar(): return {k:(getattr(w,k).text(),) for k in('sauto','soff','sunit','szoom')}|{'flag':w.srun.toolTip(),'title':w.windowTitle()}
def snap():
    p=w.prop; r=bar(); r['zoomtrue']=None
    r|={'menu '+k:(q.isEnabled(),q.isChecked()) for k,q in w.act.items() if isinstance(q,QAction)}; r|={f'theme{k}':([b.itemText(i) for i in range(b.count())],b.currentIndex()) for k,b in enumerate(w.vbox)}
    r['items']=[w.items.item(i).text() for i in range(w.items.count())]; r['row']=w.items.currentRow(); r['tree']={k:(i.text(0),i.font(0).bold()) for k,i in w.node.items()}; r['leg']=[(l.isVisibleTo(c)) for l in c.leg]+[c.tleg.isVisibleTo(c),c.tleg.text() if c.tleg.isVisibleTo(c) else '']; r['time']=(w.timebox.isEnabled(),w.animbox.isEnabled())
    if p and p.isVisible(): r['prop']=(p.windowTitle(),[p.ed.item(i,1).text() if p.ed.item(i,1) else '' for i in range(p.ed.rowCount())])
    return r
def ovimg(): o=w.overview; return o.grab().toImage() if o and o.isVisible() else None
class Paint(QObject):
    n=0
    def eventFilter(s,o,e):
        if e.type()==QEvent.Paint: s.n+=1
        return False
PF=Paint(); ovold=[None]
def viewdata(v):
    if hasattr(v,'chart'): return [(q.title,list(q.y)[:400]) for q in v.chart.series]+[v.chart.title,list(v.chart.o.titles)]
    return v.e.toPlainText() if hasattr(v,'e') and hasattr(v.e,'toPlainText') else v.copy_text() if hasattr(v,'copy_text') else ''
def img(): return c.grab().toImage().convertToFormat(QImage.Format_RGB32)
def check(n):
    pump(40); A=snap(); I=img(); z=f'{round(c.ratio())}%'; out=[]
    r=w.items.currentRow(); k=w.curcat; O=list(w.proj[k].values()) if k>=0 and k not in(NOTES,OPTION,CLIMATE,CONTROL) else []; e=O[r] if 0<=r<len(O) else None
    if w.cur is not e: out.append(f'selected {w.cur and (w.cur.cat,w.cur.id)} but the list highlights {e and (e.cat,e.id)}')
    if z not in w.szoom.text(): out.append(f'zoom shows {w.szoom.text().strip()!r}, is {z}')
    o=w.overview
    if o and o.isVisible():
        n0=PF.n; J=ovimg(); chg=ovold[0] is not None and J!=ovold[0]; ovold[0]=J
        if chg and not ovp[0]: out.append('overview map not repainted')
    for v in w.views:
        q=viewdata(v); f=getattr(v,'refresh',None); (f and (w.res or getattr(v,'keep',False))) and f()
        if viewdata(v)!=q: out.append('window '+v.windowTitle())
    w._v={}; w.sync_status(); w.title(); w.themes(); w.sync_menus(); c.sync_legends(); w.refresh_items(w.items.currentRow()); p=w.prop; p and p.isVisible() and p.o and p.show_object(p.o); c.redraw(); [l.update() for l in c.leg]; pump(10); B=snap(); J=img()
    out+=[f'{k}: {str(A.get(k))[:90]} -> {str(B.get(k))[:90]}' for k in B if A.get(k)!=B.get(k)]
    if I!=J: I.save(str(OUT/f'st_{len(bad)}a.png')); J.save(str(OUT/f'st_{len(bad)}b.png')); out.append(f'map picture ({len(bad)})')
    if out: bad.append(n); print('STALE',n,'|',' | '.join(out[:6]),flush=True)
ovp=[0]
def do(n,f):
    if w.overview: w.overview.removeEventFilter(PF); w.overview.installEventFilter(PF)
    PF.n=0; f0=f
    def f(): f0(); pump(40); ovp[0]=PF.n
    try: f()
    except Exception as e: ex.append(n); print('ERR',n,repr(e)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-3:],flush=True)
    check(n)
def wheel(d,x=.5,y=.5): p=QPointF(c.width()*x,c.height()*y); a.sendEvent(c,QWheelEvent(p,c.mapToGlobal(p),QPoint(),QPoint(0,d),Qt.NoButton,Qt.NoModifier,Qt.NoScrollPhase,False))
def key(k): c.setFocus(); QTest.keyClick(c,k)
def click(x,y): QTest.mouseClick(c,Qt.LeftButton,Qt.NoModifier,QPoint(int(c.width()*x),int(c.height()*y)))
def dlg(open_,fill):
    """open a dialog, change something in it and press OK"""
    def go():
        d=a.activeModalWidget()
        try: fill(d); d.ok() if hasattr(d,'ok') else d.accept()
        except Exception as e: ex.append('dlg'); print('ERR dialog',repr(e)[:200],flush=True); d.reject()
        if d.isVisible(): d.reject()
    QTimer.singleShot(150,go); open_()
def run():
    f=simulate.RunForm(w); f.show()
    while not f.over_: pump(5)
    f.accept(); w.after_run()
th=lambda k,i:(w.vbox[k].setCurrentIndex(i),w.vbox[k].activated.emit(i)); P=lambda:w.proj; first=lambda k:next(iter(P()[k].values())); m=lambda n:(lambda:w.act[n].trigger())
do('start',lambda:0); do('wheel in',lambda:wheel(120)); do('wheel out',lambda:wheel(-120)); do('wheel x3',lambda:[wheel(120) for _ in range(3)]); do('key plus',lambda:key(Qt.Key_Plus)); do('arrow key',lambda:key(Qt.Key_Left)); do('extent',m('MnuFullExtent')); do('zoom in tool',lambda:(c.settool(MV.ZOOMIN),click(.5,.5),c.settool(MV.SELECT))); do('zoom out',lambda:c.zoom_out()); do('resize window',lambda:w.resize(1000,640)); do('resize back',lambda:w.resize(1180,760))
do('overview map',m('MnuOVMap')); do('overview off',m('MnuOVMap'))
for k in(JUNCTION,SUBCATCH,CONDUIT): do(f'select {k}',lambda:w.select(first(k))); do(f'edit {k}',lambda:w.edit_object())
do('units menu',lambda:w.set_units('CMS')); do('units back',lambda:w.set_units('CFS')); do('offsets elevation',lambda:w.set_offsets('ELEVATION',True)); do('offsets depth',lambda:w.set_offsets('DEPTH',True)); do('auto length',lambda:w.set_auto(True)); do('move node',lambda:c.move_obj(first(JUNCTION),5,5)); do('auto off',lambda:w.set_auto(False))
for n in('MnuShowNodes','MnuShowLinks','MnuShowSubcatch','MnuShowGages','MnuShowLabels','MnuSubcatchLegend','MnuNodeLegend','MnuTimeLegend'): do(n,m(n)); do(n+' again',m(n))
do('theme node invert',lambda:th(1,1)); do('theme link',lambda:th(2,2)); do('legend double click',lambda:QTest.mouseDClick(c.leg[1],Qt.LeftButton,Qt.NoModifier,QPoint(20,20)) if c.leg[1].isVisible() else None); do('legend on',m('MnuNodeLegend'))
j=first(JUNCTION)
def typ(o,r,v): w.select(o); w.edit_object(); e=w.prop.ed; e.setCurrentCell(r,1); pump(5); q=e.ed; (q.setCurrentText if isinstance(q,QComboBox) else (q if isinstance(q,QLineEdit) else q.findChild(QLineEdit)).setText)(v); e.commit()
do('type invert',lambda:typ(j,7,'11.5')); do('rename node',lambda:typ(j,0,'JX')); do('rename back',lambda:typ(j,0,'J1')); do('type x',lambda:typ(j,1,'260'))
do('run',run); do('theme depth',lambda:th(1,K.NODEOUTVAR1)); do('theme flow',lambda:th(2,K.LINKOUTVAR1)); do('time slider',lambda:w.set_period(40)); do('time box',lambda:(w.tbox.setCurrentIndex(5),w.tbox.activated.emit(5)))
do('edit after run',lambda:typ(j,8,'7')); do('units after run',lambda:w.set_units('LPS')); do('rerun',run); do('units back 2',lambda:w.set_units('CFS')); do('rerun 2',run)
do('status report',m('MnuReportStatus')); do('summary',m('MnuReportSummary')); do('window cascade',m('MnuWindowCascade')); do('close all',m('MnuWindowCloseAll')); do('map front',lambda:w.mdi.setActiveSubWindow(w.mdi.subWindowList()[0]))
from swmmgui import views as V, reportsel as R
def openviews():
    w.on_MnuReportStatus(); w.on_MnuReportSummary(); q=R.find_path(P(),P().node('J1'),P().node('J3')); w.addview(V.ProfileView(w,q))
do('open windows',openviews); do('period with windows',lambda:w.set_period(60)); do('edit and rerun',lambda:(typ(first(SUBCATCH),7,'20'),run())); do('units and rerun',lambda:(w.set_units('CMS'),run()))
def failrun(): l=first(CONDUIT); v=l.data[7]; l.data[7]='-5'; run(); l.data[7]=v
do('failed run',failrun); do('good run',run); do('units back 3',lambda:(w.set_units('CFS'),run())); do('close all 2',m('MnuWindowCloseAll')); do('overview on',m('MnuOVMap')); do('move with overview',lambda:c.move_obj(first(JUNCTION),40,-30)); do('zoom with overview',lambda:wheel(120)); do('dims with overview',m('MnuFullExtent')); do('delete with overview',lambda:(w.select(first(OUTLET)),w.delete_object()))
do('region all',m('MnuSelectAll')); do('esc',lambda:key(Qt.Key_Escape)); do('click empty',lambda:click(.95,.95)); do('click object',lambda:c.app.select(first(CONDUIT)))
def cat(k): w.tree.setCurrentItem(w.node[k])
do('category aquifer',lambda:cat(AQUIFER)); do('aquifer to conduits',lambda:cat(CONDUIT)); do('select pump',lambda:w.select(first(PUMP))); do('category pollutant',lambda:cat(POLLUTANT)); do('new pollutant',lambda:dlg(w.new_object,lambda d:(d.ed.setCurrentCell(0,1),pump(5),(d.ed.ed if isinstance(d.ed.ed,QLineEdit) else d.ed.ed.findChild(QLineEdit)).setText('Zn2')) if hasattr(d,'ed') else print('no ed',[k for k in d.__dict__][:20]))); do('category option',lambda:cat(OPTION)); do('category conduits',lambda:cat(CONDUIT))
do('project defaults ok',lambda:dlg(w.on_MnuProjectDefaults,lambda d:None)); do('dimensions',lambda:dlg(w.on_MnuDimensions,lambda d:[e.setText(str(float(e.text() or 0)*1.3+50)) for e in d.findChildren(QLineEdit)[:4]]))
def mapopt(d): [b.setChecked(not b.isChecked()) for b in d.findChildren(QCheckBox)[:12]]
do('map options',lambda:dlg(w.on_MnuMapDisplayOptions,mapopt)); do('map options back',lambda:dlg(w.on_MnuMapDisplayOptions,mapopt))
def optdlg(d): [b.setChecked(True) for b in d.findChildren(QRadioButton) if 'Elev' in b.text()]; [b.setCurrentText('MLD') for b in d.findChildren(QComboBox) if b.findText('MLD')>=0]
do('defaults units',lambda:dlg(w.on_MnuProjectDefaults,optdlg)); do('options dialog',lambda:(cat(OPTION),w.items.setCurrentRow(0),dlg(w.edit_object,optdlg)))
bd=str(OUT/'bd.png'); q=QImage(300,200,QImage.Format_RGB32); q.fill(QColor('khaki')); q.save(bd)
do('backdrop set',lambda:dlg(w.on_MnuBackdropLoad,lambda d:[e.setText(bd) for e in d.findChildren(QLineEdit)[:1]])); 
for n in('MnuBackdropWatermark','MnuBackdropGrayscale','MnuShowBackdrop','MnuBackdropUnload'): do(n,m(n))
do('delete object',lambda:(w.select(first(MAPLABEL)),w.delete_object())); do('draw junction',lambda:(w.start_add(JUNCTION),click(.6,.2))); do('draw label',lambda:(w.start_add(MAPLABEL),click(.3,.8),c.edit.setText('halo'),QTest.keyClick(c.edit,Qt.Key_Return))); do('select tool',lambda:c.settool(MV.SELECT)); do('delete by key',lambda:(w.select(first(JUNCTION)),key(Qt.Key_Delete))); do('convert',lambda:w.convert_object(first(JUNCTION),STORAGE)); do('reverse',lambda:w.reverse_link(first(CONDUIT)))
do('query',lambda:(w.on_MnuQuery(),pump(20))); do('wheel before new',lambda:wheel(120)); do('save',lambda:w.save_to(str(OUT/'x.inp'))); do('open other',lambda:w.open_file(str(ROOT/'tests/m_basic.inp'))); do('new',lambda:w.new_project(False))
print('actions with stale display',len(bad),'exceptions',len(ex),flush=True); os._exit(1 if bad or ex else 0)

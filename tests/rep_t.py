"""run a simulation through the GUI and exercise every report window"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import simulate, reportsel as R, views as V, tools as X
from swmmgui.results import SUB,NODE,LINK,SYS
f0=sys.argv[1] if len(sys.argv)>1 else 'm_full.inp'; a,w=app(f0); P=w.proj; G=[]; bad=0
def step(n,f):
    global bad
    try: f()
    except Exception: bad+=1; e=sys.exc_info(); print('ERR',n,repr(e[1])[:300],[(q.name,q.lineno) for q in traceback.extract_tb(e[2])][-4:],flush=True)
def g(n,x): pump(30); q=x.grab(); q.setDevicePixelRatio(1); G.append((n,q))
AForm=X.AForm; warns=[]
from swmmgui import dfm; dfm.Form.warn=lambda s,m,w=None:warns.append(m) or False; QMessageBox.information=lambda *a,**k:warns.append(a[2]); QMessageBox.critical=lambda *a,**k:warns.append(a[2])
def run():
    f=simulate.RunForm(w); f.show()
    for i in range(600):
        pump(20)
        if i==8: g('running',f)
        if f.over_: break
    g('run done',f); print('run',f.kind,f.end,'status',w.status,'periods',w.res and w.res.n); f.accept(); w.after_run()
step('run',run); P=w.proj; r=w.res
o=next(iter(P[SUBCATCH].values()),None); node=next(iter(P[JUNCTION].values())); link=next(iter(P[CONDUIT].values()))
def last(): return w.views[-1]
def status(): w.on_MnuReportStatus(); g('status',last())
def summ():
    w.on_MnuReportSummary(); v=last(); print('topics',[v.box.itemText(i) for i in range(v.box.count())])
    for i in range(v.box.count()): v.box.setCurrentIndex(i); assert v.g.n>0 and all(len(q)==len(v.g.heads) for q in v.rows),(v.box.currentText(),v.g.heads,v.rows[:1]); i in(0,4,5) and g('sum '+v.box.currentText(),v); v.sort(2); v.sort(2); v.sort(0)
    v.copy_text(); v.print_job()
def graph():
    f=R.open(w,'graph'); w.select(o or node); f.BtnAdd.click(); g('ts page2',f); f.VariableCombo.setCurrentIndex(0); f.AcceptBtn.click(); f.BtnAdd.click(); f.object_selected(link); f.VariableCombo.setCurrentIndex(0); f.RightAxisBtn.setChecked(True); f.AcceptBtn.click(); f.BtnAdd.click(); f.object_selected(node); f.VariableCombo.setCurrentIndex(0); f.AcceptBtn.click(); g('ts page1',f); f.OkBtn.click(); v=last(); g('graph',v)
    f=V.ChartOptions(w,v.chart,parent=w); f.show()
    for i in range(4): f.PageControl1.setCurrentIndex(i); g(f'copt{i}',f)
    for i in range(3): f.axis(i)
    f.SeriesComboBox.setCurrentIndex(1); f.LineColorBox.setColor('#800080'); f.LineSizeEdit.setValue(3); f.MarkVisibleBox.setChecked(True); f.ok(); assert v.chart.series[1].width==3; g('graph2',v); f=R.open(w,'graph'); f.DateTimeBtn.setChecked(True); f.items=[f.items[1]]; f.OkBtn.click(); g('graph date',last()); last().refresh()
def scat():
    f=R.open(w,'scatter'); f.XCategoryCombo.setCurrentIndex(1); f.YCategoryCombo.setCurrentIndex(2); w.select(node); f.pick('X'); w.select(link); f.pick('Y'); g('scat sel',f); f.BtnOK.click(); g('scatter',last())
def tabs():
    w.select(link); f=R.open(w,'table_object'); [f.VariableListBox.item(i).setCheckState(Qt.Checked) for i in range(3)]; g('tab obj sel',f); f.BtnOK.click(); g('table obj',last()); last().copy_text(); last().print_job()
    f=R.open(w,'table_variable'); w.select(node); f.CategoryCombo.setCurrentIndex(1); w.select(list(P.nodes())[1]); f.BtnAdd.click(); f.TimeAxisCombo.setCurrentIndex(1); f.BtnOK.click(); g('table var',last())
    f=R.open(w,'table_object'); f.CategoryCombo.setCurrentIndex(3); f.VariableListBox.item(1).setCheckState(Qt.Checked); f.VariableListBox.item(4).setCheckState(Qt.Checked); f.BtnOK.click(); g('table sys',last())
def prof():
    f=R.open(w,'profile'); best=[]; N=list(P.nodes())
    for x in N[:40]:
        for y in N[:40]:
            q=R.find_path(P,x,y)
            if len(q)>len(best): best=q; ends=x,y
    f.StartNodeEdit.setText(ends[0].id); f.EndNodeEdit.setText(ends[1].id); f.FindPathBtn.click(); g('prof sel',f); f.BtnOK.click(); v=last(); q=max(range(r.n),key=lambda i:sum(abs(z) for z in r.all(LINK,K.LINKOUTVAR1,i).values())); w.set_period(q); g('profile',v); f=V.ProfileOptions(w,v,parent=w); f.show(); [ (f.PageControl1.setCurrentIndex(i),g(f'popt{i}',f)) for i in range(5)]; f.LabelsOnPlotBox.setChecked(True); f.CheckBox2.setChecked(True); f.ok(); v.parentWidget().resize(900,500); g('profile2',v)
def stats():
    w.select(link); f=R.open(w,'stats'); f.MinDeltaEdit.setText('0.5'); g('stats sel',f); f.BtnOK.click(); v=last()
    for i in range(4): v.tab.setCurrentIndex(i); pump(); g(f'stats{i}',v); v.print_job()
    for k,id in((SUB,o.id if o else None),(NODE,node.id),(LINK,link.id),(SYS,'')):
        if id is None: continue
        for vv,_ in R.outvars(w,k):
            gr,_=R.groups(k,vv)
            for st in range(len(R.CHOICES[gr])):
                for tp in range(4): V.Stats(k,id,vv,tp,st+(5 if gr==2 else 0),0,0,1).run(r,P).text()
for n,f in(('status',status),('summary',summ),('graph',graph),('scatter',scat),('tables',tabs),('profile',prof),('stats',stats)): step(n,f)
step('main',lambda:g('main',w)); print('warnings',warns); step('rerun',lambda:(simulate.RunForm(w).exec() if 0 else None))
x=y=h=k=0; Wd,H=1500,1150
def new():
    global im,p; im=QPixmap(Wd,H); im.fill('gray'); p=QPainter(im)
new()
for n,q in G:
    if q.width()>1180: q=q.scaledToWidth(1180)
    if x+q.width()>Wd: x=0; y+=h+16; h=0
    if y+q.height()+14>H: p.end(); im.save(str(OUT/f'rp{k}.png')); k+=1; new(); x=y=h=0
    p.drawPixmap(x,y+14,q); p.setPen(QColor('yellow')); p.drawText(x+2,y+11,n); x+=q.width()+6; h=max(h,q.height())
p.end(); im.save(str(OUT/f'rp{k}.png')); print('sheets',k+1,'errors',bad,flush=True); os._exit(bad)

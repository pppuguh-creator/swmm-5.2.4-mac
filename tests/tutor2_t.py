"""EPA SWMM tutorial from an empty project: single event, dynamic wave, water quality, continuous run; all by mouse and keyboard"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); import faulthandler; faulthandler.dump_traceback_later(400,exit=True)
from ui import *
def defaults(m):
    e=m.ed; bar=m.TabControl1.bar
    for i,v in enumerate(('Gage','S','J','Out',None,None,'C')): v and prop(e,i,v)
    lc(bar,bar.tabRect(1).center()); e=m.ed
    for n,v in {'Area':'4','Width':'400','% Slope':'0.5','% Imperv':'50','N-Imperv':'0.01','N-Perv':'0.10','Dstore-Imperv':'0.05','Dstore-Perv':'0.05','%Zero-Imperv':'25'}.items(): prop(e,n,v)
    def inf(q):
        pick(q.ComboBox1 if hasattr(q,'ComboBox1') else q.findChildren(QComboBox)[0],'MODIFIED_GREEN_AMPT'); [prop(q.ed,i,v) for i,v in enumerate(('3.5','0.5','0.26'))]; ok(q,'infil')
    QTimer.singleShot(0,lambda:None); dlg2(lambda:dots(e,'Infiltration Model'),inf)
    lc(bar,bar.tabRect(2).center()); e=m.ed
    for n,v in {'Node Invert':'0','Node Max. Depth':'4','Node Ponded Area':'0','Conduit Length':'400','Conduit Roughness':'0.01'}.items(): prop(e,n,v)
    prop(e,'Flow Units','CFS'); prop(e,'Routing Method','Kinematic Wave'); ok(m,'defaults')
dlg2=dlg
step('File > New',lambda:menu('File','New'))
step('Project > Defaults',lambda:dlg(lambda:menu('Project','Defaults'),defaults))
step('defaults were kept',lambda:dlg(lambda:menu('Project','Defaults'),lambda m:(lc(m.TabControl1.bar,m.TabControl1.bar.tabRect(1).center()),shot(m,'defaults2'),but(m,'Cancel'))))
def mapopt(m):
    def sel(t): L=m.ListBox1; i=next(L.item(k) for k in range(L.count()) if L.item(k).text().strip()==t); lc(L.viewport(),L.visualItemRect(i).center())
    print('   pages',[m.ListBox1.item(k).text() for k in range(m.ListBox1.count())]); sel('Subcatchments'); lc(m.SubcatchFill.buttons()[0] if hasattr(m.SubcatchFill,'buttons') else m.SubcatchFill.findChildren(QRadioButton)[1]); sel('Nodes'); write(m.NodeSpin,'5'); sel('Annotation'); L=m.NotationListBox
    for i in(1,2,3): r=L.visualItemRect(L.item(i)); lc(L.viewport(),QPoint(r.left()+9,r.center().y())); assert L.item(i).checkState()==Qt.Checked,('annotation box',L.item(i).text())
    ok(m,'mapopt')
step('Tools > Map Display Options',lambda:dlg(lambda:menu('Tools','Map Display Options'),mapopt))
J={'J1':(.45,.40),'J2':(.85,.40),'J3':(.45,.8),'J4':(.7,.62),'Out1':(.92,.85)}
def draw():
    tool(SUBCATCH)
    for n,(x,y) in enumerate(((.12,.06),(.52,.06),(.12,.5))):
        for d in((0,0),(.25,0),(.25,.25),(0,.25)): lc(c,pt(x+d[0],y+d[1]))
        lc(c,pt(x,y+.25),Qt.RightButton)
    assert list(P()[SUBCATCH])==['S1','S2','S3'],list(P()[SUBCATCH]); assert all(len(s.poly if hasattr(s,'poly') else s.verts)>=4 for s in P()[SUBCATCH].values())
    tool(JUNCTION); [lc(c,pt(*J[k])) for k in('J1','J2','J3','J4')]; tool(OUTFALL); lc(c,pt(*J['Out1'])); assert list(P()[JUNCTION])+list(P()[OUTFALL])==list(J)
    tool(CONDUIT); [(lc(c,pt(*J[p])),lc(c,pt(*J[q]))) for p,q in(('J1','J2'),('J2','J4'),('J3','J4'),('J4','Out1'))]; assert [(l.id,l.n1.id,l.n2.id) for l in P().links()]==[('C1','J1','J2'),('C2','J2','J4'),('C3','J3','J4'),('C4','J4','Out1')]
    tool(RAINGAGE); lc(c,pt(.93,.08)); assert list(P()[RAINGAGE])==['Gage1']; tool(MV.SELECT); shot(w,'drawn')
step('draw',draw)
def move(): o=P()[JUNCTION]['J4']; x=o.x; click(o); drag(c,scr(o),scr(o)+QPoint(25,10)); assert o.x>x,'did not move'; drag(c,scr(o),scr(o)-QPoint(25,10))
step('drag a node',move)
def pr():
    for i in '123': fill(P()[SUBCATCH]['S'+i],{'Rain Gage':'Gage1','Outlet':'J'+i})
    fill(P()[SUBCATCH]['S3'],{'% Imperv':'25'})
    for i,v in dict(J1='96',J2='90',J3='93',J4='88').items(): fill(P()[JUNCTION][i],{'Invert El.':v})
    fill(P()[OUTFALL]['Out1'],{'Invert El.':'85'}); fill(P()[CONDUIT]['C4'],{'Max. Depth':'1.5'}); shot(w.prop,'prop'); s=P()[SUBCATCH]['S3']; assert s.data[K.SUBCATCH_OUTLET_INDEX]=='J3' and s.data[K.SUBCATCH_IMPERV_INDEX]=='25' if hasattr(K,'SUBCATCH_IMPERV_INDEX') else 1; print('   infil',s.infil)
step('properties by double click',pr)
def ts(m): write(m.SeriesName,'TS1'); grid(m,[('0:00','0'),('1:00','0.5'),('2:00','1.0'),('3:00','0.75'),('4:00','0.5'),('5:00','0.25'),('6:00','0')],1); dlg(lambda:but(m,'View'),lambda v:(shot(v,'ts_view'),but(v,'Close') if any(strip(b.text())=='Close' for b in v.findChildren(QAbstractButton)) else v.reject())); ok(m,'ts')
step('time series',lambda:new(TIMESERIES,ts))
step('rain gage',lambda:fill(P()[RAINGAGE]['Gage1'],{'Rain Format':'INTENSITY','Time Interval':'1:00','Data Source':'TIMESERIES','Series Name':'TS1'}))
def title(m): e=m.Memo1; lc(e.viewport()); QTest.keyClicks(e,'Tutorial Example'); ok(m)
step('title',lambda:(tree(NOTES),dlg(lambda:lc(w.bb['edit']),title)))
def opt(name,f): tree(OPTION); item(name); dlg(lambda:lc(w.bb['edit']),f)
def dates(m):
    e=m.EndTimePicker; d=m.StartDatePicker; print('   dates',m.StartDatePicker.text(),m.EndDatePicker.text(),e.text()); m.EndDatePicker.setFocus(); 
    when(e,'12:00'); ok(m,'opt_dates')
def secs(e,v):
    e.setFocus(); e.setCurrentSection(QDateTimeEdit.HourSection); [ (e.setCurrentSection(s),QTest.keyClicks(e,x)) for s,x in zip((QDateTimeEdit.HourSection,QDateTimeEdit.MinuteSection,QDateTimeEdit.SecondSection),v.split(':'))]
def times(m): print('   time step controls',{k:(type(v).__name__,v.text()) for k,v in m.reg.items() if isinstance(v,(QAbstractSpinBox,QLineEdit)) and v.isVisibleTo(m)}); ok(m,'opt_times')
step('options: dates',lambda:opt('Dates',dates)); step('options: time steps',lambda:opt('Time Steps',times))
print({k:v for k,v in P().options.items()})
step('save as',lambda:(setattr(dfm.FileDialog,'_run',classmethod(lambda *q:(str(OUT/'tutorial.inp'),''))),menu('File','Save As'),print('   ',os.path.exists(OUT/'tutorial.inp'))))
step('run',runsim)
RPT=lambda:open(w.rpt,encoding='latin-1').read()
def sect(n,k=900): t=RPT(); i=t.find(n); print(t[i-5:i+k] if i>=0 else 'NO SECTION '+n)
def rep(): menu('Report','Status'); shot(w,'status'); t=RPT(); i=t.index('Analysis Options'); sect('Runoff Quantity Continuity',2300)
step('status report',rep)
def summary():
    menu('Report','Summary'); v=w.views[-1]; b=next(b for b in v.findChildren(QComboBox) if b.isVisible()); L=[b.itemText(i) for i in range(b.count())]; print('   topics',L)
    for x in L: pick(b,x); g=max((g for g in v.findChildren(QTableView) if g.isVisible()),key=lambda g:g.width()); m=g.model(); print('   ',x,m.rowCount(),[m.index(0,k).data() for k in range(m.columnCount())]); shot(w,'sum_'+x.replace(' ','_')) if x in('Node Flooding','Conduit Surcharge') else None
step('summary report, every topic',summary)
def close_all(): menu('Window','Close All'); assert not w.views or not any(v.isVisible() for v in w.views)
step('close all windows',close_all)
def themes():
    lc(w.pages.tabBar(),w.pages.tabBar().tabRect(1).center())
    for k,b in enumerate(w.vbox):
        for i in range(1,b.count()): v=b.itemText(i); pick(b,v); assert w.var[k]==i,(v,w.var)
    pick(w.vbox[0],'Runoff'); pick(w.vbox[1],'Flooding'); pick(w.vbox[2],'Capacity') if w.vbox[2].findText('Capacity')>=0 else None; print('   time boxes',w.dbox.currentText(),w.tbox.currentText(),[w.tbox.itemText(i) for i in(0,1,w.tbox.count()-1)]); pick(w.tbox,'03:00:00'); shot(w,'theme')
    assert w.var[1]>0
step('map themes, all variables',themes)
def leg():
    dlg(lambda:menu('View','Legends','Modify','Node'),lambda m:(shot(m,'legend'),write(m.Edit1,'0.1'),lc(m.BtnReverse),dlg(lambda:lc(m.BtnColorRamp),lambda q:(pick(q.ComboBox1,q.ComboBox1.itemText(2)),but(q,'OK'))),ok(m)))
    L=c.leg[1]; p=L.pos(); drag(L,QPoint(10,10),QPoint(60,40)); assert L.pos()!=p,'legend cannot be dragged'; dc(L,L.rect().center()); pump(20); assert not L.isVisible(),'double click hides the legend'; menu('View','Legends','Node'); assert L.isVisible()
step('legend: edit, drag, hide, show',leg)
def anim():
    B=w.animbox.findChildren(QToolButton); lc(B[0]); lc(B[3]); pump(1300); a_=w.period; lc(B[2]); assert a_>0; lc(B[1]); pump(400); lc(B[2]); lc(B[0]); assert w.period in(0,1)
step('animation',anim)
def tsplot(kind,ids,var,name):
    menu('Report','Graph','Time Series'); f=w.forms['graphsel']; assert f.isVisible()
    while f.SeriesListBox.count(): lc(f.SeriesListBox.viewport(),f.SeriesListBox.visualItemRect(f.SeriesListBox.item(0)).center()); lc(f.BtnDelete)
    for o in ids: lc(f.BtnAdd); click(o); assert f.ObjNameEdit.text()==o.id,(o.id,f.ObjNameEdit.text()); pick(f.VariableCombo,var); lc(f.AcceptBtn)
    shot(f,name+'_sel'); n=len(w.views); lc(f.OkBtn); pump(60); v=w.views[-1]; assert len(w.views)==n+1 and len(v.chart.series)==len(ids); shot(w,name); return v
def g1():
    v=tsplot(2,[P()[CONDUIT]['C1'],P()[CONDUIT]['C2']],'Flow','g_flow'); ch=v.chart; r=ch.R; i=ch.grab().toImage(); drag(ch,(r.topLeft()+QPointF(40,30)).toPoint(),(r.center()).toPoint()); assert ch.zoom,'zoom by dragging'; shot(w,'g_zoom'); lc(ch,r.center().toPoint(),Qt.RightButton) ; m=a.activePopupWidget(); print('   right click',m and [q.text() for q in m.actions()],'zoom',ch.zoom); m and m.close()
    dlg(lambda:menu('Report','Customize'),lambda m:(shot(m,'g_opts'),write(m.GraphTitleEdit,'Debit') if hasattr(m,'GraphTitleEdit') else print('   fields',[k for k,q in m.reg.items() if isinstance(q,QLineEdit)]),ok(m)))
step('time series plot, zoom, customize',g1)
def prof():
    menu('Report','Graph','Profile'); f=w.forms['profsel']; click(P()[JUNCTION]['J1']); lc(f.StartNodeBtn); click(P()[OUTFALL]['Out1']); lc(f.EndNodeBtn); lc(f.FindPathBtn); assert f.ids()==['C1','C2','C4'],f.ids(); but(f,'OK'); pump(50); v=w.views[-1]; lc(w.pages.tabBar(),w.pages.tabBar().tabRect(1).center()); i0=v.chart.grab().toImage(); pick(w.tbox,'03:00:00'); pump(20); shot(w,'profile'); assert v.chart.grab().toImage()!=i0,'profile does not follow the time'
step('profile plot follows the time',prof)
def tabs():
    click(P()[JUNCTION]['J2']); menu('Report','Table','By Object'); f=w.forms['repsel']; assert f.ItemsListBox.count()==1,f.ItemsListBox.count(); L=f.VariableListBox
    for i in range(L.count()):
        if L.item(i).checkState()!=Qt.Checked: r=L.visualItemRect(L.item(i)); lc(L.viewport(),QPoint(r.left()+9,r.center().y())); assert L.item(i).checkState()==Qt.Checked
    lc(f.BtnOK); pump(30); shot(w,'tab_obj'); g=w.views[-1].findChildren(QTableView)[0]; assert g.model().columnCount()>=6 and g.model().rowCount()==48,(g.model().rowCount(),g.model().columnCount())
    menu('Report','Table','By Variable'); f=w.forms['repsel']
    if f.CategoryCombo.currentText()!='Links': pick(f.CategoryCombo,'Links')
    for x in('C1','C2','C3','C4'): click(P()[CONDUIT][x]); lc(f.BtnAdd)
    assert f.ItemsListBox.count()==4; lc(f.BtnOK); pump(30); shot(w,'tab_var')
step('tables by object and by variable',tabs)
def scat():
    menu('Report','Graph','Scatter'); f=w.forms['repsel']; pick(f.XCategoryCombo,'Nodes'); pick(f.YCategoryCombo,'Links'); lc(f.XObjectEdit); click(P()[JUNCTION]['J4']); assert f.XObjectEdit.text()=='J4',f.XObjectEdit.text(); lc(f.YObjectEdit); click(P()[CONDUIT]['C4']); assert f.YObjectEdit.text()=='C4',f.YObjectEdit.text(); pick(f.XVariableCombo,'Depth'); pick(f.YVariableCombo,'Flow'); shot(f,'scat_sel'); lc(f.BtnOK); pump(40); shot(w,'scatter')
step('scatter plot',scat)
def dw():
    close_all(); opt('General',lambda m:(but(m,'Dynamic Wave'),ok(m,'opt_gen'))); assert P().options['FLOW_ROUTING']=='DYNWAVE' and w.status==2,(P().options['FLOW_ROUTING'],w.status)
    opt('Time Steps',lambda m:(write(m.RouteStepEdit,'15'),when(m.RptStepPicker,'00:05:00'),ok(m))); assert P().options['REPORT_STEP']=='00:05:00' and P().options['ROUTING_STEP']=='15'; opt('Dynamic Wave',lambda m:ok(m,'opt_dw')); runsim('run_dw'); assert w.status==1; sect('Flow Routing Continuity',900); sect('Node Flooding Summary',900); sect('Conduit Surcharge Summary',900)
step('dynamic wave run',dw)
# ---- water quality
def poll(n,**d): return lambda m:([prop(m.ed,{'Units':1,'Rain':2,'Kd':5,'Co':8,'CoF':9}[k] if 0 else k.replace('_',' '),v) for k,v in {'Name':n,**d}.items()],shot(m,'pol_'+n),ok(m))
def pollut(): new(POLLUTANT,lambda m:(print('   props',[p['Name'] for p in m.ed.props]),poll('TSS')(m))); new(POLLUTANT,lambda m:(prop(m.ed,'Name','Lead'),prop(m.ed,'Units','UG/L'),prop(m.ed,row(m.ed,'Co-Pollutant'),'TSS'),prop(m.ed,row(m.ed,'Co-Fraction'),'0.25'),ok(m,'pol_Lead'))); print('   ',[(p.id,p.data) for p in P()[POLLUTANT].values()])
step('pollutants TSS and Lead',pollut)
def lu(name,bu,wo):
    def f(m):
        b=m.TabControl1.bar; prop(m.ed,'Land Use Name',name); lc(b,b.tabRect(1).center()); assert m.PollutCombo.currentText()=='TSS'; [prop(m.ed,n,v) for n,v in bu.items()]; shot(m,'lu_bu'); lc(b,b.tabRect(2).center()); [prop(m.ed,n,v) for n,v in wo.items()]; lc(b,b.tabRect(1).center()); assert m.bu['TSS'][1]==bu['Max. Buildup'],m.bu; ok(m,'lu_'+name)
    new(LANDUSE,f); o=P()[LANDUSE][name]; print('   ',o.id,o.extra)
step('land use Residential',lambda:lu('Residential',{'Function':'SAT','Max. Buildup':'50','Rate Constant':'0','Power/Sat. Constant':'2','Normalizer':'AREA'},{'Function':'EXP','Coefficient':'0.1','Exponent':'1'}))
step('land use Undeveloped',lambda:lu('Undeveloped',{'Function':'SAT','Max. Buildup':'100','Rate Constant':'0','Power/Sat. Constant':'3','Normalizer':'AREA'},{'Function':'EXP','Coefficient':'0.1','Exponent':'0.7'}))
def assign():
    for s,x in(('S1',('75','25')),('S2',('75','25')),('S3',('25','75'))): e=edit(P()[SUBCATCH][s]); dlg(lambda:dots(e,'Land Uses'),lambda m:(grid(m,[(v,) for v in x]),ok(m,'subland'))); assert list(P()[SUBCATCH][s].landuses.values())==list(x),P()[SUBCATCH][s].landuses
    e=edit(P()[SUBCATCH]['S1']); dlg(lambda:dots(e,'Initial Buildup'),lambda m:(shot(m,'loads'),but(m,'Cancel')))
step('land uses of the subcatchments',assign)
step('antecedent dry days',lambda:(opt('Dates',lambda m:(write(m.DryDaysEdit if hasattr(m,'DryDaysEdit') else m.reg['DryDaysEdit'],'5'),ok(m))),print('   ',P().options['DRY_DAYS'])))
def rq(): runsim('run_q'); sect('Runoff Quality Continuity',1000); sect('Quality Routing Continuity',900); tsplot(1,[P()[OUTFALL]['Out1']],'TSS','g_tss'); tsplot(0,[P()[SUBCATCH]['S1'],P()[SUBCATCH]['S3']],'Lead','g_lead')
step('quality run and plots',rq)
def qtheme(): lc(w.pages.tabBar(),w.pages.tabBar().tabRect(1).center()); pick(w.vbox[1],'TSS'); pick(w.tbox,'02:00:00'); close_all(); shot(w,'q_theme')
step('pollutant theme',qtheme)
# ---- continuous simulation
def rainfile():
    import datetime,random; random.seed(3); L=[]; d=datetime.datetime(1998,1,1)
    while d.year<2000:
        if random.random()<.25:
            t=d+datetime.timedelta(hours=random.randrange(18))
            for h in range(random.randrange(2,7)): q=t+datetime.timedelta(hours=h); L.append(f'STA01  {q.year} {q.month} {q.day} {q.hour} 0 {random.choice([.05,.1,.15,.2,.4]):.2f}')
        d+=datetime.timedelta(days=1)
    f=OUT/'Record.dat'; f.write_text('\n'.join(L)+'\n'); return str(f)
RF=rainfile()
def cont():
    menu('File','Save As'); g=P()[RAINGAGE]['Gage1']; e=edit(g); print('   gage props',[(q['Name']) for q in e.props]); prop(e,'Rain Format','VOLUME'); prop(e,'Data Source','FILE'); dfm.FileDialog._run=classmethod(lambda *q:(RF,'')); W.clear(); dots(e,'File Name'); print('   file',g.data); prop(w.prop.ed,'Station ID','STA01'); prop(w.prop.ed,'Rain Units','IN')
    tree(CLIMATE); item('Evaporation'); dlg(lambda:lc(w.bb['edit']),lambda m:(pick(m.EvapSourceCombo,'Monthly Averages') if m.EvapSourceCombo.findText('Monthly Averages')>=0 else print([m.EvapSourceCombo.itemText(i) for i in range(5)]),[cell(q,0,j,v) for q in(m.EvapGrid1,m.EvapGrid2) for j,v in enumerate(('0.05','0.05','0.1','0.1','0.15','0.15'))],[None for q in(m.EvapGrid1,m.EvapGrid2) for j,v in enumerate(('0.05','0.05','0.1','0.1','0.15','0.15')) if q.get(0,j)!=v and hook(0,(q.objectName(),j,q.get(0,j),v),None)],shot(m,'evap'),ok(m))); print('   evap',P().climate.evap_type,P().climate.evap)
    opt('Dates',lambda m:(when(m.StartDatePicker,'01/01/1998'),when(m.RptDatePicker,'01/01/1998'),when(m.EndDatePicker,'01/01/2000'),when(m.EndTimePicker,'00:00'),ok(m,'opt_cont'))); opt('General',lambda m:(but(m,'Kinematic Wave'),ok(m))); opt('Time Steps',lambda m:(when(m.WetStepPicker,'00:15:00'),write(m.RouteStepEdit,'60'),when(m.RptStepPicker,'01:00:00'),ok(m))); print('  ',{k:P().options[k] for k in('START_DATE','END_DATE','WET_STEP','ROUTING_STEP','REPORT_STEP','FLOW_ROUTING')}); runsim('run_cont'); sect('Rainfall File Summary',500); sect('Runoff Quantity Continuity',900)
step('continuous run with a rain file and evaporation',cont)
def stats():
    menu('Report','Statistics'); f=w.forms['statsel']; pick(f.ObjectTypeCombo,'System'); pick(f.VariableCombo,'Precipitation' if f.VariableCombo.findText('Precipitation')>=0 else 'Rainfall'); print('   periods',[f.TimePeriodCombo.itemText(i) for i in range(f.TimePeriodCombo.count())],'stats',[f.StatsTypeCombo.itemText(i) for i in range(f.StatsTypeCombo.count())]); pick(f.TimePeriodCombo,'Event-Dependent'); shot(f,'stat_sel'); lc(f.BtnOK); pump(60); v=w.views[-1]; print('\n'.join(v.memo.toPlainText().split('\n')[:40])); T=v.tab.tabBar()
    for i in range(4): lc(T,T.tabRect(i).center()); shot(w,f'stat{i}')
step('statistics, four pages',stats)
def longplots(): v=tsplot(3,[],'','x') if 0 else tsplot(2,[P()[CONDUIT]['C4']],'Flow','g_long')
step('two-year plot',longplots)
def reopen():
    dfm.FileDialog._run=classmethod(lambda *q:(str(OUT/'cont.inp'),'')); menu('File','Save As'); x=P().dumps(); menu('File','Open'); assert P().dumps()==x and not w.changed; runsim('run_again')
step('save, open, run again',reopen)
finish()

"""every kind of object added by hand to the finished tutorial model, then every tool of the menus; mouse and keyboard only"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); import faulthandler; faulthandler.dump_traceback_later(240,exit=True)
from ui import *; from tutor_model import MODEL
FD=dfm.FileDialog; F0={'v':''}; FD._run=classmethod(lambda *q:(F0['v'],''))
src=OUT/'tut.inp'; src.write_text(MODEL); F0['v']=str(src)
RPT=lambda:open(w.rpt,encoding='latin-1').read(); last=lambda k:list(P()[k].values())[-1]
def sect(n,k=900): t=RPT(); i=t.find(n); print(t[i-5:i+k] if i>=0 else 'NO SECTION '+n)
step('File > Open',lambda:(menu('File','Open'),print('   ',{LABELS[k]:len(P()[k]) for k in VISK})) if 0 else (menu('File','Open'),[None for _ in [0] if len(P()[SUBCATCH])==3 or 1/0]))
def typ(m,**d): [write(m.reg[k],v) for k,v in d.items()]
# ---- data objects
def series(n,rows): new(TIMESERIES,lambda m:(typ(m,SeriesName=n),grid(m,rows,1),ok(m)))
step('series',lambda:(series('TSin',[('0:00','0'),('1:00','1'),('6:00','0')]),series('Tide',[('0:00','80'),('6:00','82'),('12:00','80')])))
def curve(k,n,rows,typ_=None,view=True):
    def f(m):
        typ(m,CurveName=n); typ_ and m.CurveTypeCombo.currentText()!=typ_ and pick(m.CurveTypeCombo,typ_); grid(m,rows)
        if view: dlg(lambda:but(m,'View'),lambda v:(shot(v,'cv_'+n),but(v,'Close')))
        ok(m,'curve_'+n)
    new(k,f); assert P()[k][n].points[:len(rows)]==[list(r) for r in rows] or [tuple(r[:2]) for r in P()[k][n].points]==list(rows),P()[k][n].points
def curves():
    curve(STORAGECURVE,'SC',[('0','500'),('5','1000'),('10','2000')]); curve(PUMPCURVE,'PC',[('1','0.5'),('3','1'),('6','2')],'TYPE2'); curve(CONTROLCURVE,'CC',[('0','0'),('5','1')]); curve(DIVERSIONCURVE,'DC',[('0','0'),('5','2')]); curve(RATINGCURVE,'RC',[('0','0'),('5','3')]); curve(SHAPECURVE,'HC',[('0.1','0.5'),('0.5','1'),('1','0.4')]); curve(TIDALCURVE,'TC',[('0','80'),('12','82'),('24','80')]); curve(WEIRCURVE,'WC',[('0','3.3'),('2','3.4')])
step('eight curve types with View',curves)
def pat():
    def f(m): typ(m,NameEdit='Jam'); pick(m.PatternTypeCombo,'HOURLY'); [cell(m.GridEdit1,i,0,'1.5' if i in(7,8,18,19) else '0.9') for i in range(24)]; ok(m,'pattern')
    new(PATTERN,f); print('   ',P()[PATTERN]['Jam'].extra,P()[PATTERN]['Jam'].points); assert len(P()[PATTERN]['Jam'].points)==24 and P()[PATTERN]['Jam'].points[7]=='1.5'
step('time pattern',pat)
def pol(): new(POLLUTANT,lambda m:(prop(m.ed,'Name','COD'),prop(m.ed,'DWF Concen.','100'),ok(m))); new(LANDUSE,lambda m:(prop(m.ed,'Land Use Name','Kota'),lc(m.TabControl1.bar,m.TabControl1.bar.tabRect(1).center()),prop(m.ed,'Function','POW'),prop(m.ed,'Max. Buildup','50'),prop(m.ed,'Rate Constant','2'),prop(m.ed,'Power/Sat. Constant','1'),lc(m.TabControl1.bar,m.TabControl1.bar.tabRect(2).center()),prop(m.ed,'Function','EMC'),prop(m.ed,'Coefficient','60'),ok(m)))
step('pollutant and land use',pol)
def tr():
    def f(m): typ(m,NameEdit='Sungai'); [prop(m.ed,n,v) for n,v in((1,'0.05'),(2,'0.05'),(3,'0.03'),(5,'10'),(6,'20'))]; grid(m,[('0','6'),('10','3'),('13','0'),('17','0'),('20','3'),('30','6')]); dlg(lambda:but(m,'View'),lambda v:(shot(v,'tr_view'),but(v,'Close'))); ok(m,'transect')
    new(TRANSECT,f)
step('transect with View',tr)
step('street',lambda:new(STREET,lambda m:(typ(m,NameEdit='Jalan',NumEdit0='15'),but(m,'One Sided'),ok(m,'street'))))
step('inlet',lambda:new(INLET,lambda m:(typ(m,NameEdit='Tali'),pick(m.InletTypeCombo,'COMBINATION'),ok(m,'inlet'))))
def aq(): new(AQUIFER,lambda m:([prop(m.ed,n,v) for n,v in {'Aquifer Name':'Akuifer','Bottom Elevation':'70','Water Table Elevation':'85'}.items()],ok(m,'aquifer')))
step('aquifer',aq)
def snow():
    def f(m): typ(m,NameEdit='Salju'); [cell(m.PackGrid,r,k,v) for r,v in enumerate(('0.001','0.002','32','0.1')) for k in range(3)]; ok(m,'snow')
    new(SNOWPACK,f)
step('snow pack',snow)
step('unit hydrograph',lambda:new(HYDROGRAPH,lambda m:(typ(m,UHName='UH'),pick(m.RGname,'Gage1'),grid(m,[('0.05','1','2'),('0.02','3','2'),('0.01','6','3')],g=m.UHGridEdit),ok(m,'uh'))))
def lids():
    T_={'Bio-Retention Cell':('Bio',{'Soil':dict(SoilEdit1='12'),'Storage':dict(StorageEdit1='12')}),'Rain Garden':('Taman',{'Soil*':0,'Soil':dict(SoilEdit1='12')}),'Green Roof':('Atap',{'Soil':dict(SoilEdit1='4')}),'Infiltration Trench':('Parit',{'Storage':dict(StorageEdit1='24')}),'Permeable Pavement':('Paving',{'Pavement':dict(PavementEdit1='4'),'Storage':dict(StorageEdit1='12')}),'Rain Barrel':('Tong',{'Storage':dict(StorageEdit1='48')}),'Rooftop Disconnection':('Lepas',{}),'Vegetative Swale':('Selokan',{'Surface':dict(SurfaceEdit1='6')})}
    for t,(n,d) in T_.items():
        def f(m):
            typ(m,NameEdit=n); m.TypeCombo.currentText()!=t and pick(m.TypeCombo,t); B=m.PageControl1.tabBar()
            for tab,v in d.items():
                if v: i=next(i for i in range(B.count()) if strip(B.tabText(i)).rstrip('*')==tab and B.isTabVisible(i)); m.PageControl1.setCurrentIndex(i); pump(3); typ(m,**v)
            ok(m,'lid_'+n)
        new(LID,f)
    assert len(P()[LID])==8
step('eight LID types',lids)
# ---- second network, drawn on the map
def net():
    tree(JUNCTION); lc(w.pages.tabBar(),w.pages.tabBar().tabRect(0).center()); at={}
    def put(k,*q):
        tool(k)
        for x,y in q: lc(c,pt(x,y)); at[last(k)]=pt(x,y)
        return list(P()[k].values())[-len(q):]
    a1,a2,a3,a4=put(JUNCTION,(.05,.88),(.40,.93),(.55,.93),(.60,.80)); tool(STORAGE); lc(c,pt(.2,.93)); lc(c,pt(.2,.93),Qt.RightButton); st=last(STORAGE); tool(DIVIDER); lc(c,pt(.70,.93)); dv=last(DIVIDER); put(OUTFALL,(.85,.95),(.97,.70),(.97,.6)); O2,O3,O4=list(P()[OUTFALL].values())[-3:]; assert not w.mapform.btn[JUNCTION].isChecked()
    def link(k,p,q,*via): tool(k); lc(c,scr(p)); [lc(c,pt(*v)) for v in via]; lc(c,scr(q)); l=last(k); assert (l.n1,l.n2)==(p,q) and len(l.verts)==len(via),(LABELS[k],l.n1.id,l.n2.id,l.verts); return l
    global N; N=dict(a1=a1,a2=a2,a3=a3,a4=a4,st=st,dv=dv,O2=O2,O3=O3,O4=O4)
    N['c1']=link(CONDUIT,a1,st); N['pu']=link(PUMP,st,a2); N['ori']=link(ORIFICE,st,a2,(.25,.89),(.35,.89)); N['we']=link(WEIR,st,a2,(.25,.85),(.35,.85)); N['ou']=link(OUTLET,st,a2,(.25,.97),(.35,.97)); N['c2']=link(CONDUIT,a2,a3); N['c3']=link(CONDUIT,a3,dv); N['c4']=link(CONDUIT,dv,O2); N['c5']=link(CONDUIT,dv,a4); N['c6']=link(CONDUIT,a4,O3); tool(MV.SELECT); shot(w,'net')
step('draw storage, pump, orifice, weir, outlet, divider',net)
def netp():
    for k,z in dict(a1='100',a2='88',a3='86',a4='83',st='90',dv='84',O2='82',O3='80',O4='80').items(): fill(N[k],{'Invert El.':z})
    fill(N['a3'],{'Max. Depth':'8'}); fill(N['st'],{'Max. Depth':'10','Initial Depth':'2'}); fill(N['O2'],{'Type':'TIMESERIES','Series Name':'Tide'}); fill(N['O3'],{'Type':'TIDAL','Curve Name':'TC'}); fill(N['dv'],{'Diverted Link':N['c5'].id,'Type':'CUTOFF','Cutoff Flow':'0.5'}); print('   divider',N['dv'].data)
    for k in('ori','we','ou','pu'): print('   ',k,[p['Name'] for p in edit(N[k]).props][4:])
    fill(N['pu'],{'Pump Curve':'PC','Startup Depth':'1','Shutoff Depth':'0.5'}); fill(N['ori'],{'Inlet Offset':'3'}); fill(N['we'],{'Inlet Offset':'8'}); fill(N['ou'],{'Inlet Offset':'5'})
step('their properties',netp)
def shape(o,t,cb,name):
    e=edit(o)
    def f(m):
        L=m.ShapeListView; i=next(L.item(i) for i in range(L.count()) if L.item(i).text()==t); L.scrollToItem(i); lc(L.viewport(),L.visualItemRect(i).center()); assert L.currentItem() is i; cb(m); ok(m,'xs_'+name)
    dlg(lambda:dots(e,'Shape'),f); print('   ',o.id,o.data[5],o.data[6],o.data[20:25])
def shapes():
    shape(N['c1'],'Irregular',lambda m:pick(m.TsectCombo,'Sungai'),'irr'); shape(N['c2'],'Street',lambda m:pick(m.TsectCombo,'Jalan'),'street') ; shape(N['c3'],'Trapezoidal',lambda m:typ(m,NumEdit1='4',NumEdit2='3',NumEdit3='2',NumEdit4='2'),'trap'); shape(N['c4'],'Custom',lambda m:(typ(m,NumEdit1='3'),pick(m.TsectCombo,'HC')),'custom')
def names(m=None):
    e=edit(N['c1'])
    dlg(lambda:dots(e,'Shape'),lambda m:(print('    shapes',[m.ShapeListView.item(i).text() for i in range(m.ShapeListView.count())]),but(m,'Cancel')))
step('shape names',names); step('conduit shapes',shapes)
def allshapes():
    o=N['c6']
    for i in range(26):
        e=edit(o)
        def f(m):
            L=m.ShapeListView; q=L.item(i); L.scrollToItem(q); lc(L.viewport(),L.visualItemRect(q).center())
            for k,v in((1,'3'),(2,'1.5'),(3,'1'),(4,'1')):
                x=m.reg[f'NumEdit{k}']
                if x.isVisibleTo(m) and x.isEnabled(): write(x,v)
            if i==9 or i==8: pass
            if m.TsectCombo.isVisibleTo(m): pick(m.TsectCombo,{5:'Jalan',6:'Sungai',24:'HC'}[i])
            W.clear(); but(m,'OK')
            if m.isVisible(): print('    shape',i,q.text(),'refused',W[:]); but(m,'Cancel')
        dlg(lambda:dots(e,'Shape'),f)
    shape(o,'Circular',lambda m:typ(m,NumEdit1='2'),'circ')
step('all 26 conduit shapes',allshapes)
def stor():
    e=edit(N['st']); dlg(lambda:dots(e,'Storage Shape'),lambda m:(lc(m.ListView1.viewport(),m.ListView1.visualItemRect(m.ListView1.item(5)).center()),pick(m.ComboBox1,'SC'),ok(m,'storage'))); assert N['st'].data[13]=='TABULAR'
    e=edit(N['st']); dlg(lambda:dots(e,'Seepage Loss'),lambda m:(prop(m.ed,0,'3'),prop(m.ed,1,'0.1'),prop(m.ed,2,'0.2'),ok(m)))
step('storage curve and seepage',stor)
def inlets():
    e=edit(N['c2']); dots(e,'Inlets'); f=w.forms['inletusage']; assert f.isVisible(); prop(f.ed,0,'Tali'); click(N['a4']); assert f.ed.vals[1]==N['a4'].id if hasattr(f.ed,'vals') else 1; shot(f,'inlet_use'); but(f,'OK'); print('   ',N['c2'].inlet); assert N['c2'].inlet and N['c2'].inlet[1]==N['a4'].id
step('street inlet, node picked on the map',inlets)
def infl():
    e=edit(N['a1'])
    def f(m):
        T=m.PageControl1.tabBar(); pick(m.DxSeriesCombo,'TSin'); write(m.DxBaseEdit,'0.1'); lc(T,T.tabRect(1).center()); write(m.DwAvgEdit,'0.3'); pick(m.DwPatCombo1,'Jam'); pick(m.DwParamCombo,'TSS'); write(m.DwAvgEdit,'120'); lc(T,T.tabRect(2).center()); pick(m.UHGroupCombo,'UH'); write(m.SewerAreaEdit,'5'); ok(m,'inflows')
    dlg(lambda:dots(e,'Inflows'),f); print('   ',N['a1'].dxf,N['a1'].dwf,N['a1'].rdii); assert N['a1'].dxf and len(N['a1'].dwf)==2 and N['a1'].rdii==['UH','5']
step('direct, dry weather and RDII inflow',infl)
step('treatment',lambda:(dlg(lambda:dots(edit(N['st']),'Treatment'),lambda m:(cell(m.Grid,0,0,'R = 0.2'),ok(m,'treat'))),print('   ',N['st'].treat)))
def sub():
    s=P()[SUBCATCH]['S1']; e=edit(s); dlg(lambda:dots(e,'Groundwater'),lambda m:([prop(m.ed,n,v) for n,v in {'Aquifer Name':'Akuifer','Receiving Node':'J1','Surface Elevation':'100','A1 Coefficient':'0.1','B1 Exponent':'1'}.items()],ok(m,'gw'))); print('    gw',s.gw); fill(s,{'Snow Pack':'Salju'}); e=edit(s); dlg(lambda:dots(e,'Land Uses'),lambda m:(cell(m.g,0,0,'50'),cell(m.g,1,0,'25'),cell(m.g,2,0,'25'),ok(m)))
    e=edit(s)
    def lg(m):
        for n,a_ in(('Bio','2000'),('Paving','3000')): dlg(lambda:lc(m.BtnAdd),lambda q:(pick(q.ComboBox1,n) if q.ComboBox1.currentText()!=n else 0,typ(q,UnitAreaEdit=a_,UnitWidthEdit='10',FromImpervEdit='10'),ok(q,'lidusage')))
        ok(m,'lidgroup')
    dlg(lambda:dots(e,'LID Controls'),lg); assert len(s.lids)==2,s.lids
step('groundwater, snow pack, LIDs of a subcatchment',sub)
def ctl(): tree(CONTROL); dlg(lambda:lc(w.bb['new'] if w.bb['new'].isEnabled() else w.bb['edit']),lambda m:(lc(m.Memo1.viewport()),[ (QTest.keyClicks(m.Memo1,l),QTest.keyClick(m.Memo1,Qt.Key_Return)) for l in('RULE R1',f'IF NODE {N["st"].id} DEPTH > 6',f'THEN PUMP {N["pu"].id} STATUS = ON',f'ELSE PUMP {N["pu"].id} STATUS = OFF')],ok(m,'controls'))); assert len(P().controls)==4,P().controls
step('control rule',ctl)
def lab(): tool(MAPLABEL); lc(c,pt(.75,.05)); QTest.keyClicks(c.edit,'Jaringan kedua'); QTest.keyClick(c.edit,Qt.Key_Return); pump(10); assert len(P()[MAPLABEL])==1; tool(MV.SELECT)
step('map label',lab)
def unc(): click(N['O4']); W.clear(); lc(w.bb['del']); assert N['O4'].id not in P()[OUTFALL],W
step('delete the unused outfall',unc)
def opts():
    def opt(name,f): tree(OPTION); item(name); dlg(lambda:lc(w.bb['edit']),f)
    opt('General',lambda m:(but(m,'Dynamic Wave'),ok(m))); opt('Time Steps',lambda m:(write(m.RouteStepEdit,'5'),ok(m)))
    tree(OPTION); item('Reporting'); lc(w.bb['edit']); f=w.forms['reporting']; print('   reporting',[strip(b.text()) for b in f.findChildren(QAbstractButton) if b.isVisibleTo(f)]); lc(f.ReportInputBox); shot(f,'reporting'); lc(f.BtnClose); assert P().options['REPORT_INPUT']=='YES'
step('options and reporting',opts)
def run(): R=runsim('run3'); import re; t=RPT(); print('\n'.join(l for l in t.split('\n') if 'WARN' in l or 'ERROR' in l)); sect('LID Performance Summary',900); sect('Pumping Summary',800); sect('Flow Routing Continuity',900)
step('run the extended model',run)
exec(open(__file__.replace('tutor3_t','tutor4')).read()) if os.path.exists(__file__.replace('tutor3_t','tutor4')) else None
finish()

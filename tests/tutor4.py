# continues tutor3_t.py on the finished model: every tool of the menus
R0=lambda:P().dumps()
def fp(n): F0['v']=str(OUT/n); return OUT/n
def close_all(): menu('Window','Close All')
def cb(b,on=None): (on is None or b.isChecked()!=on) and lc(b); on is not None and (b.isChecked()==on or 1/0)
def expmap():
    for t,x in(('Text File (.map)','m.map'),('Vector PDF File (.pdf)','m.pdf'),('Drawing Exchange File (.dxf)','m.dxf')): f=fp(x); dlg(lambda:menu('File','Export','Map'),lambda m:(but(m,t),but(m,'OK'))); assert f.stat().st_size>200,(x,f.stat().st_size)
step('export map: text, PDF, DXF',expmap)
step('export hot start and report',lambda:(fp('h.hsf'),menu('File','Export','Hot Start File'),fp('r.txt'),menu('File','Export','Status/Summary Report'),print('   ',(OUT/'h.hsf').stat().st_size,(OUT/'r.txt').stat().st_size)))
def usehot():
    tree(OPTION); item('Interface Files')
    def f(m):
        def g(q): print('     iface',[type(x).__name__+':'+(strip(x.text()) if hasattr(x,'text') else str([x.itemText(i) for i in range(x.count())] if isinstance(x,QComboBox) else '')) for x in q.findChildren(QWidget) if isinstance(x,(QComboBox,QLineEdit,QAbstractButton)) and x.isVisibleTo(q)]); C=q.findChildren(QComboBox); pick(C[0],'HOTSTART'); but(q,'Use File'); fp('h.hsf'); b=[x for x in q.findChildren(QPushButton) if x.isVisibleTo(q) and strip(x.text()) not in('OK','Cancel','Help')][0]; lc(b); ok(q,'iface')
        dlg(lambda:but(m,'Add') if any(strip(b.text())=='Add' and b.isVisibleTo(m) for b in m.findChildren(QAbstractButton)) else lc(m.BtnAdd),g); ok(m,'opt_files')
    dlg(lambda:lc(w.bb['edit']),f); assert 'HOTSTART' in R0(); runsim('hot')
step('use the hot start file',usehot)
def prev(): dlg(lambda:menu('File','Print Preview'),lambda m:(pump(100),shot(m,'preview'),m.reject()))
step('print preview',prev)
def page(): 
    def f(m): s=m.findChildren(QDoubleSpinBox); write(s[0],'0.75'); cb(next(x for x in m.findChildren(QCheckBox) if 'Landscape' in x.text())); T=m.findChildren(QTabBar)[0]; lc(T,T.tabRect(1).center()); shot(m,'page'); ok(m)
    dlg(lambda:menu('File','Page Setup'),f)
step('page setup',page)
def copyto():
    a.clipboard().clear(); w.mdi.setActiveSubWindow(w.mapwin); dlg(lambda:menu('Edit','Copy To'),lambda m:(but(m,'Clipboard'),but(m,'Bitmap'),ok(m))); assert not a.clipboard().image().isNull(); dlg(lambda:menu('Edit','Copy To'),lambda m:(but(m,'Data (Text)'),ok(m))); assert len(a.clipboard().text())>100; f=fp('copy.pdf'); dlg(lambda:menu('Edit','Copy To'),lambda m:(but(m,'File'),but(m,'Vector (PDF)'),ok(m))); assert f.exists()
step('copy the map to clipboard and file',copyto)
def dims():
    d=list(P().dims); dlg(lambda:menu('View','Dimensions'),lambda m:(but(m,'Auto-Size'),but(m,'Feet'),ok(m,'dims'))); print('   ',d,P().dims,P().map_units); shot(w,'dims_after')
step('map dimensions',dims)
def bd():
    i=QImage(400,300,QImage.Format_RGB32); i.fill(QColor('#ffe0a0')); p=QPainter(i); p.fillRect(50,50,100,80,QColor('red')); p.end(); g=OUT/'latar.png'; i.save(str(g)); F0['v']=str(g)
    def f(m): print('     backdrop',[(k,v.text()) for k,v in m.reg.items() if isinstance(v,(QLineEdit,QAbstractButton)) and v.isVisibleTo(m)]); (m.reg.get('BackdropFileBtn') or [b for b in m.findChildren(QPushButton) if strip(b.text()) not in('OK','Cancel','Help')][0]).click() if 0 else lc([b for b in m.findChildren(QPushButton) if strip(b.text()) not in('OK','Cancel','Help') and b.isVisibleTo(m)][0]); ok(m,'backdrop')
    x=c.grab().toImage(); dlg(lambda:menu('View','Backdrop','Load'),f); assert P().backdrop; pump(20); assert c.grab().toImage()!=x; shot(w,'bd1'); y=c.grab().toImage(); menu('View','Backdrop','Watermark'); assert c.grab().toImage()!=y,'watermark'; menu('View','Backdrop','Grayscale'); shot(w,'bd2'); b0=str(P().backdrop); menu('View','Backdrop','Align'); drag(c,pt(.5,.5),pt(.6,.55)); assert str(P().backdrop)!=b0; QTest.keyClick(c,Qt.Key_Escape); dlg(lambda:menu('View','Backdrop','Resize'),lambda m:(shot(m,'bd_resize'),but(m,'Cancel')))
    menu('View','Layers','Backdrop'); s=R0(); assert 'latar.png' in s; menu('View','Backdrop','Unload'); assert 'latar.png' not in R0()
step('backdrop: load, watermark, gray, align, resize, unload',bd)
def zoom():
    menu('View','Zoom In'); z=w.szoom.text(); drag(c,pt(.3,.3),pt(.6,.6)); assert w.szoom.text()!=z,(z,w.szoom.text()); x=(c.cx,c.cy); menu('View','Pan'); drag(c,pt(.5,.5),pt(.6,.6)); assert (c.cx,c.cy)!=x; menu('View','Zoom Out'); z=w.szoom.text(); menu('View','Full Extent'); print('   ',z,w.szoom.text()); assert '100%' in w.szoom.text(); menu('View','Overview'); assert w.overview.isVisible(); shot(w.overview,'overview'); menu('View','Overview'); assert not w.overview.isVisible()
step('zoom, pan, extent, overview',zoom)
def layers():
    for n in('Rain Gages','Subcatchments','Nodes','Links','Labels'): x=c.grab().toImage(); menu('View','Layers',n); assert c.grab().toImage()!=x,n; menu('View','Layers',n); assert c.grab().toImage()==x,n
step('layers',layers)
def query():
    menu('View','Query'); f=next(x for x in a.topLevelWidgets() if type(x).__name__=='QueryForm' and x.isVisible()); pick(f.ComboBox1,'Links') if f.ComboBox1.currentText()!='Links' else 0; pick(f.ComboBox2,'Roughness'); pick(f.ComboBox3,'Above'); write(f.Edit1,'0.005'); but(f,'Go'); shot(w,'query'); print('   ',[l.text() for l in f.findChildren(QLabel) if l.isVisible()]); f.close(); pump(10); assert w.query is None
step('map query',query)
def find(): 
    menu('Edit','Find Object'); f=next(x for x in a.topLevelWidgets() if type(x).__name__=='FindForm' and x.isVisible()); pick(f.ComboBox1,'Link'); write(f.Edit1,'C3'); but(f,'Go'); assert w.cur.id=='C3' and f.ListBox1.count(),(w.cur and w.cur.id); print('   adjacent',[f.ListBox1.item(i).text() for i in range(f.ListBox1.count())]); lc(f.ListBox1.viewport(),f.ListBox1.visualItemRect(f.ListBox1.item(0)).center()); print('   then',w.cur.id); f.close()
step('find object and its neighbours',find)
def gedit():
    menu('Edit','Select All'); W.clear()
    def f(m):
        L=m.ClassListbox; pickl=lambda b,t:(b.currentText()!=t and pick(b,t)) if isinstance(b,QComboBox) else lc(b.viewport(),b.visualItemRect(next(b.item(i) for i in range(b.count()) if b.item(i).text()==t)).center()); pickl(m.ClassListbox,'Conduit'); pickl(m.PropertyListBox,'Roughness'); write(m.PropertyNumEdit,'0.013'); shot(m,'gedit'); QMessageBox.question=staticmethod(lambda *q,**k:(W.append(q[2]),QMessageBox.No)[1]); lc(m.OKBtn); QMessageBox.question=note('question')
    dlg(lambda:menu('Edit','Group Edit'),f); print('   ',{l.id:l.data[K.CONDUIT_ROUGHNESS_INDEX] for l in P()[CONDUIT].values()}); assert all(l.data[K.CONDUIT_ROUGHNESS_INDEX]=='0.013' for l in P()[CONDUIT].values())
step('group edit',gedit)
def calib():
    g=OUT/'kal.dat'; g.write_text(';flow\nC4\n0 1:00 1.0\n0 2:00 2.0\n0 3:00 4.0\n0 5:00 2.0\n')
    def f(m): F0['v']=str(g); G=m.StringGrid1; r=next(r for r in range(G.rowCount()) if 'Flow' in G.item(r,0).text() and 'Link' in G.item(r,0).text()) if any('Link' in (G.item(r,0).text()) for r in range(G.rowCount())) else 8; lc(G.viewport(),G.visualItemRect(G.item(r,1) or G.item(r,0)).center()); lc(m.BtnBrowse); print('   row',G.item(r,0).text(),G.item(r,1).text()); ok(m,'calib')
    dlg(lambda:menu('Project','Calibration Data'),f); print('   ',w.calib); runsim('r'); menu('Report','Graph','Time Series'); f=w.forms['graphsel']; lc(f.BtnAdd); click(P()[CONDUIT]['C4']); pick(f.VariableCombo,'Flow') if f.VariableCombo.currentText()!='Flow' else 0; lc(f.AcceptBtn); lc(f.OkBtn); pump(40); v=w.views[-1]; print('   series',[q.title for q in v.chart.series]); shot(w,'calib_plot'); assert len(v.chart.series)==2
step('calibration data on a plot',calib)
def status():
    def st(tip,t):
        b=next(b for b in w.statusBar().findChildren(QToolButton) if tip in b.toolTip()); 
        def go(): m=a.activePopupWidget(); q=next(q for q in m.actions() if strip(q.text())==t); lc(m,m.actionGeometry(q).center())
        QTimer.singleShot(100,go); lc(b); pump(130)
    st('Automatically','Auto-Length: On') if 0 else None
    for b in w.statusBar().findChildren(QToolButton): print('   ',b.toolTip(),'|',b.text(),'|',[strip(q.text()) for q in b.menu().actions()] if b.menu() else '')
    c3=P()[CONDUIT]['C3']; o0=c3.data[K.CONDUIT_INLET_HT_INDEX]; st('offset','Elevation Offsets'); print('   offsets',o0,'->',c3.data[K.CONDUIT_INLET_HT_INDEX],P().options['LINK_OFFSETS'],N['ori'].data,W); st('offset','Depth Offsets'); print('   back',c3.data[K.CONDUIT_INLET_HT_INDEX],N['ori'].data)
    runsim('r2'); L=[];  W.clear(); st('flow units','LPS'); print('   units',P().options['FLOW_UNITS'],w.status,W); st('flow units','CFS')
    b=next(b for b in w.statusBar().findChildren(QToolButton) if 'lengths' in b.toolTip()); st('lengths',next(strip(q.text()) for q in b.menu().actions() if 'On' in q.text())); j=P()[JUNCTION]['J2']; l0=P()[CONDUIT]['C1'].data[K.CONDUIT_LENGTH_INDEX]; click(j); drag(c,scr(j),scr(j)+QPoint(-60,20)); print('   length',l0,'->',P()[CONDUIT]['C1'].data[K.CONDUIT_LENGTH_INDEX]); assert P()[CONDUIT]['C1'].data[K.CONDUIT_LENGTH_INDEX]!=l0; st('lengths',next(strip(q.text()) for q in b.menu().actions() if 'Off' in q.text()))
step('status bar: offsets, units, auto-length',status)
def info():
    dlg(lambda:menu('Project','Summary'),lambda m:(shot(m,'psum'),m.close()))
    def det(f):
        L=f.ListBox1
        for i in range(L.count()): L.scrollToItem(L.item(i)); lc(L.viewport(),L.visualItemRect(L.item(i)).center())
        shot(f,'pdet'); f.close()
    X=[]; QTimer.singleShot(200,lambda:X.append((det(next(x for x in a.topLevelWidgets() if type(x).__name__=='ProjectData' and x.isVisible())),1))); menu('Project','Details'); pump(300); assert X
step('project summary and details',info)
def helps():
    for n in(('User Guide',),('How do I',),("What's New",),('Keyboard Shortcuts',),('Measurement Units',),('Error Messages',),('Tutorials','Basic Tutorial'),('Tutorials','Inlets Tutorial')):
        menu('Help',*n); f=next(x for x in a.topLevelWidgets() if type(x).__name__=='Help' and x.isVisible()); T=[t for t in f.findChildren(QTextEdit)+f.findChildren(QPlainTextEdit)]; assert T and len(T[0].toPlainText())>60,n; f.close()
    dlg(lambda:menu('Help','Welcome Screen'),lambda f:(shot(f,'welcome'),lc(f.CloseButton))); dlg(lambda:menu('Help','About'),lambda f:ok(f,'about'))
step('help menu',helps)
def events():
    tree(OPTION); item('Events'); dlg(lambda:lc(w.bb['edit']),lambda m:(print('     events',[strip(b.text()) for b in m.findChildren(QAbstractButton) if b.isVisibleTo(m)]),shot(m,'events'),but(m,'Cancel')))
step('events window',events)
def grp():
    menu('Edit','Select Region') ; assert c.tool==MV.REGION; [lc(c,p) for p in(pt(.88,.02),pt(.99,.02),pt(.99,.15))]; lc(c,pt(.88,.15),Qt.RightButton); print('   region',[o.id for o in c.region_objs()]); n=len(P()[RAINGAGE]); W.clear(); menu('Edit','Select All'); m0=len(P()[MAPLABEL]); dlg(lambda:menu('Edit','Group Delete'),lambda m:([cb(m.reg[k],k=='LabelCheckBox') for k in('RainGageCheckBox','SubcatchCheckBox','NodeCheckBox','LabelCheckBox')],ok(m,'gdel'))); print('   ',W,len(P()[MAPLABEL])); assert m0 and not P()[MAPLABEL] and P()[JUNCTION] and len(P()[RAINGAGE])==n
step('region and group delete of labels only',grp)
def lidrep(): 
    f=fp('lid.txt'); s=P()[SUBCATCH]['S1']; e=edit(s)
    dlg(lambda:dots(e,'LID Controls'),lambda m:(lc(m.StringGrid1.viewport(),m.StringGrid1.visualItemRect(m.StringGrid1.item(0,0)).center()),dlg(lambda:lc(m.BtnEdit),lambda q:(lc(q.BrowseBtn),ok(q))),ok(m))); print('   ',s.lids[0]); runsim('lidr'); assert f.exists() and f.stat().st_size>300,f.exists()
step('LID report file',lidrep)
def save(): f=fp('besar.inp'); menu('File','Save As'); x=R0(); menu('File','New'); menu('File','Open'); y=R0(); assert x==y,[(p,q) for p,q in zip(x.split('\n'),y.split('\n')) if p!=q][:4]; runsim('besar'); print('   err',[l for l in RPT().split('\n') if 'WARN' in l])
step('save, new, open, run',save)

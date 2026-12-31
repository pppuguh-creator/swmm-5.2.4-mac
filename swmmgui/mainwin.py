"""Main window: menus, tool bars, project browser, map browser, status bar and project level actions."""
import sys, os, json, math, pathlib, tempfile, shutil, datetime as dt
from PySide6.QtCore import Qt, QSize, QTimer, QPoint, QPointF, QRect, QUrl, QEvent
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from . import dfm
from .dfm import FileDialog as QFileDialog, FORMS, btn_icon, prj_icon, icon, txt, QSS, ask, Box, Splitter
from .project import *
from .results import Results, SUB,NODE,LINK,SYS,VARS,QUAL,var_units,var_name,n_vars
from .views import load_defaults as load_graphopts
from .mapview import MapForm, MapOptions, Overview, DEFCOLORS, SELECT,VERTEX,REGION,PAN,ZOOMIN,ZOOMOUT,EXTENT,RULER,ALIGN, VARS_OUT
APP='SWMM5 Mac'; VERSION='5.2.4-py1'
CFG=pathlib.Path(os.environ.get('SWMM5MAC_CONFIG') or pathlib.Path.home()/'Library/Application Support'/APP)
VIS=(RAINGAGE,SUBCATCH,*NODE_CATS,*LINK_CATS,MAPLABEL)
OPT_ITEMS=['General','Dates','Time Steps','Dynamic Wave','Interface Files','Reporting','Events']; CLI_ITEMS=['Temperature','Evaporation','Wind Speed','Snow Melt','Areal Depletion','Adjustments']
TREE=[('Title/Notes',NOTES),('Options',OPTION),('Climatology',CLIMATE),
 ('Hydrology',[('Rain Gages',RAINGAGE),('Subcatchments',SUBCATCH),('Aquifers',AQUIFER),('Snow Packs',SNOWPACK),('Unit Hydrographs',HYDROGRAPH),('LID Controls',LID)]),
 ('Hydraulics',[('Nodes',[('Junctions',JUNCTION),('Outfalls',OUTFALL),('Dividers',DIVIDER),('Storage Units',STORAGE)]),('Links',[('Conduits',CONDUIT),('Pumps',PUMP),('Orifices',ORIFICE),('Weirs',WEIR),('Outlets',OUTLET)]),('Streets',STREET),('Inlets',INLET),('Transects',TRANSECT),('Controls',CONTROL)]),
 ('Quality',[('Pollutants',POLLUTANT),('Land Uses',LANDUSE)]),
 ('Curves',[('Control Curves',CONTROLCURVE),('Diversion Curves',DIVERSIONCURVE),('Pump Curves',PUMPCURVE),('Rating Curves',RATINGCURVE),('Shape Curves',SHAPECURVE),('Storage Curves',STORAGECURVE),('Tidal Curves',TIDALCURVE),('Weir Curves',WEIRCURVE)]),
 ('Time Series',TIMESERIES),('Time Patterns',PATTERN),('Map Labels',MAPLABEL)]
HINT_ADD={RAINGAGE:'Click the map where the new Rain Gage should be placed.',SUBCATCH:'Draw the outline of the new Subcatchment on the map (right-click to close).',STORAGE:'Draw the outline of the new Storage unit on the map (right-click to close) or click once and right-click.',MAPLABEL:'Click the map where the new Label should be placed.'}
RUNHINT=['No Results Available','Results Are Current','Results Need Updating','Last Run Failed']
DEFPREF={'blink':True,'flyover':True,'confirm':True,'backup':False,'tabdelim':False,'reportbacks':True,'saveresults':True,'clearlist':False,'large':False,'boldfonts':False,'tempdir':'','digits':[[2]*21,[2]*16,[2]*15],'mru':[],'tools':[],'welcome':True,'autolength':False}
class MainWindow(QMainWindow):
    def __init__(s):
        super().__init__(); s.setWindowTitle('SWMM 5.2'); s.resize(1180,760); s.cfgfile=CFG/'settings.json'; s.prefs=json.loads(json.dumps(DEFPREF))
        try: s.prefs.update(json.loads(s.cfgfile.read_text()))
        except Exception: pass
        s.tmp=tempfile.mkdtemp(prefix='swmm5mac_'); s.defaults=new_defaults(); s.load_defaults(); s.proj=Project(s.defaults); s.res=None; s.var=[0,0,0]; s.period=0; s.query=None; s.changed=False; s.upd=False; s.status=0; s.autolength=False; s.calib={}; s.cur=None; s.curcat=NOTES; s._v={}
        s.legend={}; s.colors=[list(DEFCOLORS) for _ in range(3)]; s.mapform=None; s.forms={}; s.prop=None; s.nrun=0; s.views=[]
        s.mdi=QMdiArea(); s.mdi.setBackground(QColor('#ababab')); s.mdi.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded); s.mdi.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        s.act={}; s._menus(); s._toolbar(); s._browser(); s._statusbar(); c=QSplitter(Qt.Horizontal); c.addWidget(s.pages); c.addWidget(s.mdi); c.setStretchFactor(1,1); c.setSizes([186,1000]); c.setHandleWidth(4); c.setChildrenCollapsible(False); s.setCentralWidget(c)
        s.mapform=MapForm(s); s.canvas=s.mapform.canvas; s.load_mapopts(); load_graphopts(s); s.mapwin=s.mdi.addSubWindow(s.mapform,Qt.CustomizeWindowHint|Qt.WindowTitleHint|Qt.WindowSystemMenuHint|Qt.WindowMinMaxButtonsHint); s.mapwin.setWindowIcon(btn_icon(24)); s.setAcceptDrops(True); s.overview=None
        s.anim=QTimer(s); s.anim.timeout.connect(s._tick); s.mdi.subWindowActivated.connect(s._subwin); s.canvas.viewchanged.connect(s.view_changed); s.fit=QTimer(s); s.fit.setSingleShot(True); s.fit.setInterval(120); s.fit.timeout.connect(s.keep_reachable); s.mdi.viewport().installEventFilter(s); s.mapwin.installEventFilter(s); s.ready=True; s.new_project(False)
    def _subwin(s,w):
        try: w is not None and s.sync_menus()
        except RuntimeError: pass
    def showEvent(s,e):
        super().showEvent(e)
        if not getattr(s,'_shown',False): s._shown=True; QTimer.singleShot(0,s.place_map)
    def place_map(s): v=s.mdi.viewport().size(); s.mapwin.setGeometry(0,0,max(300,v.width()-24),max(300,v.height()-24)); s.canvas.extent()
    # ================= construction
    def _menus(s):
        mb=s.menuBar(); mb.setNativeMenuBar(False); root=next(k for k in FORMS['Fmain']['k'] if k['n']=='MainMenu1'); fire=lambda n:(lambda *_:getattr(s,'on_'+n)()); check={'MnuOVMap','MnuShowGages','MnuShowSubcatch','MnuShowNodes','MnuShowLinks','MnuShowLabels','MnuShowBackdrop','MnuSubcatchLegend','MnuNodeLegend','MnuLinkLegend','MnuTimeLegend','MnuToolbars','MnuBackdropWatermark','MnuBackdropGrayscale'}
        def fill(m,ks):
            for k in ks:
                p=k['p']; n=k['n']; c=p.get('Caption','')
                if c=='-': m.addSeparator(); continue
                if k['k'] or n in('MnuReopen','MnuAddObject'): q=m.addMenu(c); s.act[n]=q; fill(q,k['k']); continue
                a=QAction(c,s); s.act[n]=a; m.addAction(a); a.triggered.connect(fire(n)); 
                if n in check: a.setCheckable(True)
                sc=p.get('ShortCut')
                if sc: a.setShortcut(QKeySequence(s._key(sc)))
                if p.get('ImageIndex',-1)>=0 and p.get('Bitmap.Data') is None: pass
        for k in root['k']: m=mb.addMenu(k['p']['Caption']); s.act[k['n']]=m; fill(m,k['k'])
        s.act['MnuReopen'].aboutToShow.connect(s._mru); ad=s.act['MnuAddObject']
        for t,c in s._leaves(TREE):
            if c not in(NOTES,OPTION,CLIMATE,CONTROL): ad.addAction(LABELS[c] if c<len(LABELS) else t,lambda c=c:s.start_add(c))
        s.act['MnuTools'].aboutToShow.connect(s._tools_menu); s.act['MnuWindow'].aboutToShow.connect(s._win_menu); s.act['MnuEdit'].aboutToShow.connect(s.sync_menus); s.act['MnuExit'].setMenuRole(QAction.NoRole); s.act['MnuAbout'].setMenuRole(QAction.NoRole); s.act['MnuProgramOptions'].setMenuRole(QAction.NoRole)
        s.act['MnuExit'].setShortcut(QKeySequence.Quit); 
        if sys.platform=='darwin': s.act['MnuExit'].setShortcut(QKeySequence('Ctrl+Q')); s.act['MnuQuery'].setShortcut(QKeySequence('Meta+Q')); s.act['MnuDeleteObject'].setShortcuts([QKeySequence('Ctrl+Backspace'),QKeySequence('Ctrl+Del')])      # Cmd+Q must quit on a Mac
        s.act['MnuSave'].setShortcut(QKeySequence.Save); s.act['MnuOpen'].setShortcut(QKeySequence.Open); s.act['MnuNew'].setShortcut(QKeySequence.New); s.act['MnuProjectRunSimulation'].setShortcuts([QKeySequence('F9'),QKeySequence('Ctrl+R')])
    def _key(s,c): k=c&255; m=('Ctrl+' if c&0x4000 else '')+('Shift+' if c&0x2000 else '')+('Alt+' if c&0x8000 else ''); return m+(f'F{k-111}' if 112<=k<=123 else {46:'Del',45:'Ins',13:'Return'}.get(k,chr(k)))
    def _leaves(s,t):
        for n,c in t:
            if isinstance(c,list): yield from s._leaves(c)
            else: yield n,c
    def _toolbar(s):
        tb=QToolBar(); tb.setMovable(False); tb.setIconSize(QSize(16,16)); tb.setStyleSheet('QToolBar{background:#f0f0f0;border:0;border-bottom:1px solid #d7d7d7;spacing:0;padding:2px} QToolButton{border:1px solid transparent;padding:2px} QToolButton:hover{background:#e5f1fb;border-color:#99ccff} QToolButton:pressed{background:#cce4f7}'); s.addToolBar(tb); s.tb=tb; tb.setContextMenuPolicy(Qt.PreventContextMenu); s.setContextMenuPolicy(Qt.NoContextMenu)
        go={'TBNew':'MnuNew','TBOpen':'MnuOpen','TBSave':'MnuSave','TBPrint':'MnuPrint','TBCopy':'MnuCopy','TBFind':'MnuFindObject','TBQuery':'MnuQuery','TBOverview':'MnuOVMap','TBRun':'MnuProjectRunSimulation','TBReport':None,'TBProfile':'MnuGraphProfile','TBGraph':'MnuGraphTimeSeries','TBTable':None,'TBScatter':'MnuGraphScatter','TBStats':'MnuReportStatistics','TBOptions':'options','TBArrange':'MnuWindowCascade'}
        bar=next(q for k in FORMS['Fmain']['k'] if k['n']=='ToolbarPanel' for q in k['k'])
        for b in bar['k']:
            p=b['p']
            if p.get('Style')=='tbsSeparator': tb.addSeparator(); continue
            w=QToolButton(); w.setIcon(btn_icon(p['ImageIndex'])); w.setToolTip(p['Hint']); g=go[b['n']]; s.act[b['n']]=w; w.setFocusPolicy(Qt.NoFocus)
            if b['n']=='TBReport': m=QMenu(w); m.addAction('Status Report',s.on_MnuReportStatus); m.addAction('Summary Results',s.on_MnuReportSummary); w.setMenu(m); w.setPopupMode(QToolButton.InstantPopup)
            elif b['n']=='TBTable': m=QMenu(w); m.addAction('by Object',s.on_MnuTableByObject); m.addAction('by Variable',s.on_MnuTableByVariable); w.setMenu(m); w.setPopupMode(QToolButton.InstantPopup)
            elif g=='options': w.clicked.connect(lambda:s.on_options())
            elif g=='MnuOVMap': w.clicked.connect(lambda:s.act['MnuOVMap'].trigger())
            else: w.clicked.connect(lambda _=0,g=g:getattr(s,'on_'+g)())
            tb.addWidget(w)
    def _browser(s):
        s.pages=QTabWidget(); s.pages.setMinimumWidth(150); s.pages.tabBar().setExpanding(False); sp=QSplitter(Qt.Vertical); sp.setHandleWidth(5); s.tree=QTreeWidget(); s.tree.setHeaderHidden(True); s.tree.setIndentation(16); s.tree.setStyleSheet('QTreeWidget{border:0}'); s.node={}
        def fill(par,t):
            for n,c in t:
                i=QTreeWidgetItem(par,[n]); i.setData(0,Qt.UserRole,-1 if isinstance(c,list) else c)
                if isinstance(c,list): fill(i,c)
                else: s.node[c]=i
        fill(s.tree,TREE); s.tree.currentItemChanged.connect(s._treesel); s.tree.itemClicked.connect(lambda *_:s.canvas.settool(SELECT) if s.canvas.tool!=SELECT else None)
        w=QWidget(); L=QVBoxLayout(w); L.setContentsMargins(0,0,0,0); L.setSpacing(0); bar=QWidget(); bar.setFixedHeight(24); bar.setStyleSheet('QWidget{background:#f0f0f0} QToolButton{border:1px solid transparent} QToolButton:hover{background:#e5f1fb;border-color:#99ccff}'); H=QHBoxLayout(bar); H.setContentsMargins(1,1,1,1); H.setSpacing(0); s.bb={}
        for i,(k,h,f) in enumerate([('new','Add Object',s.new_object),('del','Delete Object',s.delete_object),('edit','Edit Selection',s.edit_object),('up','Move Up',lambda:s.move_item(-1)),('down','Move Down',lambda:s.move_item(1)),('sort','Sort Objects',s.sort_items)]):
            b=QToolButton(); b.setIcon(prj_icon(i)); b.setToolTip(h); b.setFixedSize(26,22); b.clicked.connect(lambda _=0,f=f:f()); b.setFocusPolicy(Qt.NoFocus); H.addWidget(b); s.bb[k]=b
        H.addStretch(); s.lab=QLabel('Title/Notes'); s.lab.setAlignment(Qt.AlignCenter); s.lab.setFixedHeight(18); s.lab.setStyleSheet('background:#f0f0f0'); s.items=QListWidget(); s.items.setStyleSheet('QListWidget{border:0;border-top:1px solid #c0c0c0}'); s.items.setUniformItemSizes(True); s.items.itemSelectionChanged.connect(s._itemsel); s.items.itemDoubleClicked.connect(lambda *_:s.edit_object()); s.items.installEventFilter(s)
        s.notes=QPlainTextEdit(); s.notes.setReadOnly(True); s.notes.setStyleSheet('QPlainTextEdit{border:0;border-top:1px solid #c0c0c0}'); s.notes.mouseDoubleClickEvent=lambda e:s.edit_object(); st=QStackedWidget(); st.addWidget(s.items); st.addWidget(s.notes); s.stack=st
        for x in(bar,s.lab,st): L.addWidget(x)
        sp.addWidget(s.tree); sp.addWidget(w); sp.setSizes([370,240]); s.pages.addTab(sp,'Project'); s.pages.addTab(s._mappage(),'Map')
    def _mappage(s):
        A=QScrollArea(); A.setFrameShape(QFrame.NoFrame); A.setWidgetResizable(True); A.setStyleSheet('QScrollArea,#mp{background:#fff}'); w=QWidget(); w.setObjectName('mp'); A.setWidget(w); L=QVBoxLayout(w); L.setContentsMargins(6,6,6,6); L.setSpacing(8); g=QGroupBox('Themes'); V=QVBoxLayout(g); V.setContentsMargins(8,14,8,10); V.setSpacing(4); s.vbox=[]
        for k,n in enumerate(('Subcatchments','Nodes','Links')):
            V.addWidget(QLabel(n)); c=QComboBox(); c.setFixedHeight(22); c.setMaxVisibleItems(24); c.activated.connect(lambda i,k=k:s.set_theme(k,i)); V.addWidget(c); s.vbox.append(c)
        L.addWidget(g); g=QGroupBox('Time Period'); V=QVBoxLayout(g); V.setContentsMargins(8,14,8,10); V.setSpacing(4); s.timebox=g
        s.dbox=QComboBox(); s.dbar=QScrollBar(Qt.Horizontal); s.tbox=QComboBox(); s.tbar=QScrollBar(Qt.Horizontal); s.ebox=QLineEdit('0'); s.ebox.setReadOnly(True); s.eup=QToolButton(); s.edn=QToolButton(); s.eup.setArrowType(Qt.UpArrow); s.edn.setArrowType(Qt.DownArrow)
        for b in(s.eup,s.edn): b.setFixedSize(17,11); b.setAutoRepeat(True); b.setStyleSheet('QToolButton{background:#e8e8e8;border:1px solid #adadad}')
        for l,*ws in(('Date',s.dbox,s.dbar),('Time of Day',s.tbox,s.tbar)):
            V.addWidget(QLabel(l))
            for x in ws: V.addWidget(x)
        for b in(s.dbox,s.tbox): b.setFixedHeight(22); b.setMaxVisibleItems(24)
        V.addWidget(QLabel('Elapsed Time')); h=QHBoxLayout(); h.setSpacing(0); h.addWidget(s.ebox); u=QVBoxLayout(); u.setSpacing(0); u.addWidget(s.eup); u.addWidget(s.edn); h.addLayout(u); V.addLayout(h); s.eup.clicked.connect(lambda:s.set_period(s.period+1)); s.edn.clicked.connect(lambda:s.set_period(s.period-1))
        s.dbox.activated.connect(lambda i:s._dateto(i)); s.dbar.valueChanged.connect(lambda i:None if s._busy else s._dateto(i)); s.tbox.activated.connect(lambda i:s.set_period(s._tix[i])); s.tbar.valueChanged.connect(lambda i:None if s._busy or i>=len(s._tix) else s.set_period(s._tix[i])); s._busy=False; s._tix=[]; s._dates=[]
        L.addWidget(g); g=QGroupBox('Animator'); s.animbox=g; V=QVBoxLayout(g); V.setContentsMargins(8,14,8,8); H=QHBoxLayout(); H.setSpacing(2)
        for i,(t,f) in enumerate([('Return to start',lambda:(s.stop_anim(),s.set_period(0))),('Animate back in time',lambda:s.start_anim(-1)),('Pause animation',s.stop_anim),('Animate forward in time',lambda:s.start_anim(1))]): b=QToolButton(); b.setIcon(icon('Fmain_AnimatorImageCollection',i)); b.setToolTip(t); b.clicked.connect(lambda _=0,f=f:f()); b.setFixedSize(26,22); H.addWidget(b)
        H.addStretch(); V.addLayout(H); s.speed=QSlider(Qt.Horizontal); s.speed.setRange(0,10); s.speed.setValue(5); s.speed.setToolTip('Animation speed'); s.speed.valueChanged.connect(lambda v:s.anim.setInterval(s._ms())); V.addWidget(s.speed); L.addWidget(g); L.addStretch(); return A
    def _statusbar(s):
        sb=s.statusBar(); sb.setSizeGripEnabled(True); sb.setStyleSheet('QStatusBar{background:#f0f0f0;border-top:1px solid #d7d7d7} QStatusBar::item{border:0} QToolButton{border:1px solid transparent;padding:2px 14px 2px 4px} QToolButton:hover{background:#e5f1fb;border-color:#99ccff} QToolButton::menu-indicator{subcontrol-position:right center;right:3px}')
        def btn(tip,menu=None):
            b=QToolButton(); b.setToolTip(tip); b.setToolButtonStyle(Qt.ToolButtonTextOnly)
            if menu: b.setMenu(menu); b.setPopupMode(QToolButton.InstantPopup)
            return b
        def sep(): f=QFrame(); f.setFrameShape(QFrame.VLine); f.setStyleSheet('color:#c8c8c8'); return f
        m=QMenu(s); m.addAction('Auto-Length: On',lambda:s.set_auto(True)); m.addAction('Auto-Length: Off',lambda:s.set_auto(False)); s.sauto=btn('Automatically calculate lengths and areas',m)
        m=QMenu(s); m.addAction('Depth Offsets',lambda:s.set_offsets('DEPTH')); m.addAction('Elevation Offsets',lambda:s.set_offsets('ELEVATION')); s.soff=btn('Link offset convention.',m); m=QMenu(s)
        for u in('CFS','GPM','MGD','','CMS','LPS','MLD'): m.addAction(u,lambda u=u:s.set_units(u)) if u else m.addSeparator()
        s.sunit=btn('Choice of flow units (and unit system)',m); s.srun=QToolButton(); s.srun.setStyleSheet('padding:1px'); s.srun.clicked.connect(lambda:s.on_MnuReportStatus() if s.res or s.status==3 else None); s.szoom=QLabel(' Zoom Level: 100% '); s.sxy=QLabel(' X,Y: '); s.shint=QLabel(''); s.shint.setStyleSheet('color:#000080')
        for w in(s.sauto,sep(),s.soff,sep(),s.sunit,sep(),s.srun,sep(),s.szoom,sep(),s.sxy): sb.addWidget(w)
        sb.addWidget(s.shint,1)
    # ================= state helpers used by the map
    def values(s,k):
        v=s.var[k]; key=(k,v,s.period if v>=VARS_OUT[k] else -1)
        if s._v.get(k,(None,))[0]==key: return s._v[k][1]
        r=s.compute(k,v,s.period); s._v[k]=(key,r); return r
    def compute(s,k,v,p):
        if v<=0: return {}
        out=VARS_OUT[k]; r1=(K.SUBCATCHRPTVAR1,K.NODERPTVAR1,K.LINKRPTVAR1)[k]
        if v>=out: return s.res.all(k,v,p) if s.res and p<s.res.n else {}
        if v>=r1: return s.res.report_values(k,v) if s.res else {}
        c=VARS[k][v]['SourceIndex']; P=s.proj; r={}
        if k==LINK and c==120:
            for l in P[CONDUIT].values(): r[l.id]=s.slope(l)
            return r
        if k==SUB and v==5:
            for x in P[SUBCATCH].values(): a=num(x.data[K.SUBCATCH_AREA_INDEX])*(10000 if P.metric() else 43560); r[x.id]=sum(num(u[1])*num(u[2]) for u in x.lids)/a*100 if a else 0
            return r
        for o in(P[SUBCATCH].values() if k==SUB else P.nodes() if k==NODE else P.links()):
            if k==LINK and o.cat!=CONDUIT and v==2: continue
            if k==LINK and o.cat==PUMP: continue
            if c<len(o.data) and isnum(o.data[c]): r[o.id]=float(o.data[c])
        return r
    def slope(s,l):
        d=l.data; e=s.proj.options['LINK_OFFSETS']=='ELEVATION'; z=lambda n,o:(num(n.data[K.NODE_INVERT_INDEX]) if o in('*','') else num(o)) if e else num(n.data[K.NODE_INVERT_INDEX])+num(o)
        L=num(d[K.CONDUIT_LENGTH_INDEX]); D=z(l.n1,d[K.CONDUIT_INLET_HT_INDEX])-z(l.n2,d[K.CONDUIT_OUTLET_HT_INDEX])
        if L<=0: return 0
        if abs(D)<L: L=math.sqrt(L*L-D*D)
        return D/L*100
    def intervals(s,k,v=None):
        v=s.var[k] if v is None else v; key=(k,v); 
        if key in s.legend: return s.legend[key]
        d=VARS[k][min(v,QUAL[k])]['DefIntervals']; 
        L=[float(x) for x in d]
        if not any(L): L=s.autoscale(k,v); s.legend[key]=L
        return L
    def _absvals(s,k,v): return [abs(x) for x in s.compute(k,v,s.period).values() if x is not None and math.isfinite(x)]
    def autoscale(s,k,v):
        """first legend of a summary variable (Uresults.SetLegend and Uutils.AutoScale)"""
        z=s._absvals(k,v); lo,hi=(min(z),max(z)) if z else (0,0)
        if hi<=0: return [.2,.4,.6,.8]
        if hi-lo<.01: lo,hi=.5*lo,1.5*hi
        d=hi-lo; T=10.0**int(math.log(d)/math.log(10)); T=.2*T if T>.5*d else .5*T if T>.2*d else T; hi=(int(hi/T)+1)*T; lo=int(lo/T)*T
        if (hi-lo)/T>10: T*=2
        return [round(lo+i*T,10) for i in range(1,5)]
    def rescale(s,k,v):
        """the Auto-Scale button of the legend editor (Dlegend.BtnAutoScaleClick)"""
        z=s._absvals(k,v)
        if not z: return None
        lo=10*int(min(z)/10); hi=max(z); hi=int(hi)+1 if hi<10 else 10*(int(hi/10)+1); return [round(lo+i*(hi-lo)/5,10) for i in range(1,5)]
    def color_index(s,k,vals):
        if s.var[k]<=0: return {}
        L=s.intervals(k); return {i:sum(abs(v)>=q for q in L) for i,v in vals.items() if v is not None}
    def digits(s,k,v): d=s.prefs['digits'][k]; return d[min(v,len(d)-1)]
    def fmtval(s,k,v,var=None): return f'{v:.{s.digits(k,s.var[k] if var is None else var)}f}'
    @property
    def cur(s): return getattr(s,'_cur',None)
    @cur.setter
    def cur(s,o):
        ch=(o is None)!=(s.cur is None); s._cur=o
        if ch: s.sync_menus()
    def view_changed(s):
        c=s.canvas; s.szoom.setText(f' Zoom Level: {round(c.ratio())}% ')
        if c.underMouse(): s.show_xy(*c.W(QPointF(c.mapFromGlobal(QCursor.pos()))))
    def show_xy(s,x,y): d=3 if s.proj.map_units!='Degrees' else 6; s.sxy.setText(f' X,Y: {x:.{d}f}, {y:.{d}f} '+{'None':'','Feet':'ft','Meters':'m','Degrees':'deg'}.get(s.proj.map_units,''))
    def tool_changed(s,t): s.mapform.mark(t); s.shint.setText('  '+(HINT_ADD.get(t) or ('Click the map where the new Node should be placed.' if t in NODE_CATS else "Click on the new Link's start node and then on its end node." if t in LINK_CATS else '')))
    # ================= browser
    def names(s,c):
        P=s.proj
        if c==OPTION: return OPT_ITEMS
        if c==CLIMATE: return CLI_ITEMS
        if c==NOTES: return []
        if c==CONTROL: return [l.split(None,1)[1].strip() for l in P.controls if l.strip().upper().startswith('RULE ')]
        if c==MAPLABEL: return [o.extra['text'] for o in P[c].values()]
        return list(P[c])
    def _treesel(s,i,_=None):
        if i is None: return
        c=i.data(0,Qt.UserRole); s.curcat=c; s.lab.setText(i.text(0) if c>=0 else ''); s.cur=None                # nothing of the previous category stays selected
        if s.canvas.sel is not None: s.canvas.sel=None; s.canvas.update()
        s.refresh_items()
    def refresh_items(s,sel=None):
        c=s.curcat; s.items.blockSignals(True); s.items.clear(); s.stack.setCurrentIndex(1 if c==NOTES else 0); s.items.addItems(s.names(c) if c>=0 else []); s.notes.setPlainText('\n'.join(s.proj.title)); s.items.blockSignals(False)
        if sel is None and s.items.count() and c not in VIS: sel=0
        if sel is not None and 0<=sel<s.items.count(): s.items.setCurrentRow(sel)
        s.bb_state()
        for k,i in s.node.items():
            f=i.font(0); b=k not in(NOTES,OPTION,CLIMATE) and bool(s.proj.controls if k==CONTROL else s.proj[k]) or (k==NOTES and any(s.proj.title))
            if f.bold()!=b: f.setBold(b); i.setFont(0,f)
    def bb_state(s):
        c=s.curcat; n=s.items.count(); r=s.items.currentRow(); fixed=c in(NOTES,OPTION,CLIMATE,CONTROL); s.bb['new'].setEnabled(c>=0 and not fixed); s.bb['del'].setEnabled(r>=0 and not fixed); s.bb['edit'].setEnabled(c in(NOTES,CONTROL) or r>=0); s.bb['up'].setEnabled(r>0 and not fixed); s.bb['down'].setEnabled(0<=r<n-1 and not fixed); s.bb['sort'].setEnabled(n>1 and not fixed)
    def _itemsel(s):
        s.bb_state(); r=s.items.currentRow(); c=s.curcat
        if c in(OPTION,CLIMATE,CONTROL,NOTES) or r<0: s.cur=None; return
        o=list(s.proj[c].values())[r]; s.cur=o
        if c in VIS: s.canvas.sel=o; s.canvas.on=True; s.canvas.vsel=0 if o.verts else -1; s.canvas.update(); s.prop and s.prop.isVisible() and s.prop.show_object(o); s.notify(o)
    def notify(s,o):
        for w in list(s.forms.values()):
            f=getattr(w,'object_selected',None); f and w.isVisible() and f(o)
    def select(s,o):
        s.pages.currentIndex()
        if o.cat!=s.curcat: s.tree.blockSignals(True); s.tree.setCurrentItem(s.node[o.cat]); s.tree.blockSignals(False); s.curcat=o.cat; s.lab.setText(s.node[o.cat].text(0)); s.refresh_items()
        i=next((i for i,x in enumerate(s.proj[o.cat].values()) if x is o),-1); 
        if s.items.currentRow()==i: s._itemsel()
        else: s.items.setCurrentRow(i)
    def title_button(s,q,e):
        p=e.position(); d=q.width()-p.x()
        if e.button()!=Qt.LeftButton or q.isMinimized() or q.isMaximized() or not 4<p.y()<30: return ''
        return 'close' if 5<d<=26 else 'max' if 26<d<=48 else 'min' if 48<d<=70 else ''
    def title_do(s,q,b,mn,mx):
        """Qt loses the first click on a title bar button after the window was dragged; carry it out if nothing happened"""
        try:
            if not q.isVisible() or q.isMinimized()!=mn or q.isMaximized()!=mx: return
            q.close() if b=='close' else q.showMaximized() if b=='max' else q.showMinimized()
        except RuntimeError: pass                      # already closed
    def title_press(s,q,e):
        """a second press on a title bar also counts as a double click when the application lost the focus in between"""
        now=e.timestamp(); p=e.position(); o,s._tp=getattr(s,'_tp',None),(q,now,p)
        if not o or o[0] is not q or not 0<=now-o[1]<=QApplication.doubleClickInterval() or (p-o[2]).manhattanLength()>4: return False
        if e.button()!=Qt.LeftButton or q.isMinimized() or q.isMaximized() or not 4<p.y()<30 or not 28<p.x()<q.width()-76: return False
        s._tp=None; QTimer.singleShot(0,q.showMaximized); return True
    def eventFilter(s,w,e):
        if e.type()==QEvent.Close and w is getattr(s,'mapwin',None):           # the map cannot be closed: as in the original it becomes an icon
            e.ignore()
            if not w.isMinimized(): QTimer.singleShot(0,w.showMinimized)
            return True
        if isinstance(w,QMdiSubWindow) and e.type() in(QEvent.MouseButtonPress,QEvent.MouseButtonRelease):
            if e.type()==QEvent.MouseButtonPress:
                s._tb=(w,s.title_button(w,e),w.isMinimized(),w.isMaximized())
                if s.title_press(w,e): return True
            else:
                o,s._tb=getattr(s,'_tb',None),None
                if o and o[0] is w and o[1] and o[1]==s.title_button(w,e): QTimer.singleShot(0,lambda:s.title_do(*o))
        if e.type()==QEvent.Resize and w is s.mdi.viewport(): s.fit.start()
        if w is s.items and e.type()==QEvent.KeyPress:
            if e.key() in(Qt.Key_Delete,Qt.Key_Backspace): s.delete_object(); return True
            if e.key() in(Qt.Key_Return,Qt.Key_Enter): s.edit_object(); return True
            if e.key()==Qt.Key_Insert: s.new_object(); return True
        return False
    def start_add(s,c): s.tree.setCurrentItem(s.node[c]); s.new_object()
    def new_object(s):
        c=s.curcat
        if c in VIS: s.mdi.setActiveSubWindow(s.mapwin); s.canvas.settool(c); return
        if c<0 or c in(NOTES,OPTION,CLIMATE): return
        from . import dialogs
        o=dialogs.edit(s,c,None)
        if o: s.touch(); s.refresh_items(list(s.proj[c].values()).index(o) if c!=CONTROL and o in s.proj[c].values() else None)
    def edit_object(s):
        from . import dialogs
        c=s.curcat; r=s.items.currentRow()
        if c in VIS and c!=-1:
            if s.cur is None: return
            if s.prop is None: from .propedit import PropWindow; s.prop=PropWindow(s)
            s.prop.show_object(s.cur); dfm.front(s.prop); return
        if c<0: return
        if c not in(NOTES,OPTION,CLIMATE,CONTROL) and s.cur is None: return
        if dialogs.edit(s,c,s.cur if c not in(NOTES,OPTION,CLIMATE,CONTROL) else r): s.touch(); s.refresh_items(r if r>=0 else None); s._v={}; s.canvas.redraw(); s.sync_status(); s.refresh_editor()
    def delete_object(s):
        if s.canvas.region and s.canvas.hasFocus(): return s.group_delete()
        o=s.cur
        if not o: return
        if s.prefs['confirm'] and not ask(s,f'Delete {LABELS[o.cat]} {o.extra["text"] if o.cat==MAPLABEL else o.id}?'): return
        r=s.items.currentRow(); s.proj.delete(o); s.cur=None; s.canvas.sel=None; s.prop and s.prop.hide(); s.touch(); s.refresh_items(min(r,len(s.proj[o.cat])-1)); s._v={}; s.canvas.redraw(); s.themes()
    def group_delete(s):
        from . import tools; tools.group_delete(s)
    def move_item(s,d):
        r=s.items.currentRow(); D=s.proj[s.curcat]; L=list(D.items()); t=r+d
        if 0<=r<len(L) and 0<=t<len(L): L[r],L[t]=L[t],L[r]; D.clear(); D.update(L); s.touch(False); s.refresh_items(t)
    def sort_items(s):
        import re; D=s.proj[s.curcat]; L=sorted(D.items(),key=lambda t:[(0,int(x),'') if x.isdigit() else (1,0,x.lower()) for x in re.split(r'(\d+)',t[0]) if x]); D.clear(); D.update(L); s.touch(False); s.refresh_items(0)
    def refresh_editor(s):
        if s.prop and s.prop.isVisible() and s.prop.o: s.prop.show_object(s.cur if s.cur and s.cur.cat in VIS else s.prop.o)
    # ================= map edits
    def added(s,o,edit=False): s.touch(); s.select(o); s.refresh_items(len(s.proj[o.cat])-1); s._v={}; s.canvas.redraw()
    def add_visual(s,c,w): o=s.proj.add(c,s.proj.new_id(c)); o.x,o.y=w; s.added(o); return o
    def add_polygon(s,c,g):
        if c==SUBCATCH and len(g)<3: return
        o=s.proj.add(c,s.proj.new_id(c)); o.verts=g if len(g)>2 else []
        if c==STORAGE:
            o.data[K.STORAGE_COEFF0_INDEX]='1000' if s.proj.metric() else '10000'; o.x,o.y=s.proj.centroid(o) if o.verts else g[0]
            if o.verts: o.x,o.y=(sum(v)/len(v) for v in zip(*o.verts)) if o.x is None else (o.x,o.y)
        elif s.autolength: o.data[K.SUBCATCH_AREA_INDEX]=fmt(s.proj.calc_area(o),2)
        s.added(o); return o
    def add_link(s,c,a,b,v):
        o=s.proj.add(c,s.proj.new_id(c)); o.n1,o.n2=a,b; o.data[1]=a.id; o.data[2]=b.id; o.verts=list(v)
        if c==CONDUIT and s.autolength: o.data[K.CONDUIT_LENGTH_INDEX]=fmt(s.proj.calc_length(o),2)
        s.added(o); return o
    def add_label(s,t,w):
        P=s.proj; i=1
        while f'L{i}' in P[MAPLABEL]: i+=1
        o=P.add(MAPLABEL,f'L{i}'); o.extra['text']=t; o.x,o.y=w; s.added(o); return o
    def geometry_changed(s,o):
        P=s.proj
        if o.cat==STORAGE and len(o.verts)>2: o.x,o.y=P.centroid(o)
        if s.autolength:
            if o.cat==SUBCATCH and len(o.verts)>2: o.data[K.SUBCATCH_AREA_INDEX]=fmt(P.calc_area(o),2)
            for l in P[CONDUIT].values():
                if o in(l,l.n1,l.n2): L=P.calc_length(l); L and l.data.__setitem__(K.CONDUIT_LENGTH_INDEX,fmt(L,2))
        s.touch(s.autolength); s._v={}; s.canvas.redraw(); s.refresh_editor()
    def reverse_link(s,l):
        d=l.data; l.n1,l.n2=l.n2,l.n1; l.verts=l.verts[::-1]; d[1],d[2]=d[2],d[1]
        if l.cat==CONDUIT: i,j=K.CONDUIT_INLET_HT_INDEX,K.CONDUIT_OUTLET_HT_INDEX; d[i],d[j]=d[j],d[i]
        s.touch(); s._v={}; s.canvas.redraw(); s.refresh_editor()
    def convert_object(s,o,c):
        if c==OUTFALL and sum(o in(l.n1,l.n2) for l in s.proj.links())>1 and not ask(s,'This node is connected to more than one link. An Outfall node may only have one. Convert anyway?'): return
        n=s.proj.convert(o,c); s.cur=n; s.touch(); s._v={}; s.select(n); s.canvas.redraw(); s.refresh_editor()
    def touch(s,upd=True):
        s.changed=True; s.title()
        if upd: s.query and s.canvas.redraw()
        if upd and s.status in(1,): s.upd=True; s.status=2; s.sync_status()
    # ================= time and themes
    def themes(s):
        P=s.proj
        for k,c in enumerate(s.vbox):
            n=n_vars(k,P); L=[v['Name'] for v in VARS[k][:QUAL[k]]]+(list(P[POLLUTANT])[:n-QUAL[k]]); c.blockSignals(True); c.clear(); c.addItems(L)
            if s.var[k]>=len(L): s.var[k]=0
            c.setCurrentIndex(s.var[k]); c.blockSignals(False)
    def set_theme(s,k,v):
        s.var[k]=v; s.query=None
        if s.vbox[k].currentIndex()!=v: s.vbox[k].setCurrentIndex(v)
        s.timebox_state(); s.canvas.sync_legends(); s.canvas.redraw()
    def timebox_state(s): on=s.res is not None and s.res.n>0; s.timebox.setEnabled(on); s.animbox.setEnabled(on)
    def set_results(s):
        r=s.res; s.period=0; s._v={}; s.legend={k:v for k,v in s.legend.items() if k in getattr(s,'userleg',set())}; s._dates=[]; s._byday={}
        if r:
            for p in range(r.n): s._byday.setdefault(r.date(p).date(),[]).append(p)
            s._dates=list(s._byday)
        s._busy=True; s.dbox.clear(); s.dbox.addItems([f'{d:%m/%d/%Y}' for d in s._dates]); s.dbar.setRange(0,max(0,len(s._dates)-1)); s._busy=False; s._tix=[]; s.ebox.setText('0')
        s.timebox_state()
        if r and r.n: s.set_period(0)
        s.canvas.sync_legends(); s.canvas.redraw()
    def _dateto(s,i):
        if 0<=i<len(s._dates):
            L=s._byday[s._dates[i]]; t=s.res.date(s.period).time(); s.set_period(min(L,key=lambda p:abs((dt.datetime.combine(dt.date(2000,1,1),s.res.date(p).time())-dt.datetime.combine(dt.date(2000,1,1),t)).total_seconds())))
    def set_period(s,p):
        r=s.res
        if not r or not r.n: return
        s.period=max(0,min(r.n-1,p)); d=r.date(s.period); i=s._dates.index(d.date()); s._busy=True; L=s._byday[d.date()]
        if s._tix!=L: s._tix=L; s.tbox.clear(); s.tbox.addItems([f'{r.date(q):%H:%M:%S}' for q in L]); s.tbar.setRange(0,len(L)-1)
        j=s.period-L[0]; s.dbox.setCurrentIndex(i); s.dbar.setValue(i); s.tbox.setCurrentIndex(j); s.tbar.setValue(j); h=round((s.period+1)*r.step); s.ebox.setText(f'{h//86400}.{h%86400//3600:02d}:{h%3600//60:02d}:{h%60:02d}'); s._busy=False
        s.canvas.sync_legends(); s.forms.get('query') and s.query and s.forms['query'].count()
        if any(s.var[k]>=VARS_OUT[k] for k in range(3)) or s.canvas.o.arrow: s.canvas.redraw()
        for w in s.views: f=getattr(w,'period_changed',None); f and f(s.period)
    def _ms(s): return int(1000*2**(-s.speed.value()*.6))+15
    def start_anim(s,d):
        if s.res: s.dir=d; s.anim.start(s._ms())
    def stop_anim(s): s.anim.stop()
    def _tick(s):
        p=s.period+s.dir
        if not s.res or not 0<=p<s.res.n: s.anim.stop(); return
        s.set_period(p)
    def edit_legend(s,k):
        if k<0: return
        from . import tools; tools.legend(s,k)
    # ================= status bar
    def sync_status(s):
        o=s.proj.options; s.sauto.setText('Auto-Length: '+('On' if s.autolength else 'Off')); s.soff.setText('Offsets: '+('Elevation' if o['LINK_OFFSETS']=='ELEVATION' else 'Depth')); s.sunit.setText('Flow Units: '+o['FLOW_UNITS']); s.srun.setIcon(icon('Fmain_RunImageCollection',s.status)); s.srun.setToolTip(RUNHINT[s.status]); s.szoom.setText(f' Zoom Level: {s.canvas.ratio():.0f}% ')
    def set_auto(s,v): s.autolength=v; s.sync_status()
    def set_units(s,u):
        if s.proj.options['FLOW_UNITS']!=u: s.proj.options['FLOW_UNITS']=u; s.touch(); s.sync_status(); s.canvas.sync_legends(); s.refresh_editor()
    def set_offsets(s,v,convert=None):
        if s.proj.options['LINK_OFFSETS']==v: return
        s.proj.options['LINK_OFFSETS']=v
        if any(True for _ in s.proj.links()) and (convert if convert is not None else ask(s,f'Should all current link offsets be converted to {"elevations" if v=="ELEVATION" else "depths"}?')):
            for l in s.proj.links():
                for i,n in s.offset_fields(l):
                    z=num(n.data[K.NODE_INVERT_INDEX]); x=l.data[i]
                    if v=='ELEVATION': l.data[i]=fmtnum(round(z+num(x),4)) if num(x) else '*'
                    else: l.data[i]='0' if x in('*','') else fmtnum(round(num(x)-z,4))
        s.touch(); s.sync_status(); s.refresh_editor(); s._v={}; s.canvas.redraw()
    def offset_fields(s,l):
        if l.cat==CONDUIT: return [(K.CONDUIT_INLET_HT_INDEX,l.n1),(K.CONDUIT_OUTLET_HT_INDEX,l.n2)]
        i={ORIFICE:K.ORIFICE_BOTTOM_HT_INDEX,WEIR:K.WEIR_CREST_INDEX,OUTLET:K.OUTLET_CREST_INDEX}.get(l.cat); return [(i,l.n1)] if i is not None else []
    def title(s): n=os.path.basename(s.proj.path) if s.proj.path else ''; s.setWindowTitle('SWMM 5.2'+(f' - {n}' if n else '')+('*' if s.changed else ''))
    def sync_menus(s):
        A=getattr(s,'act',None); c=getattr(s,'canvas',None)
        if not c or not A or not getattr(s,'ready',False): return
        o=c.o; done=s.res is not None
        for n,v in(('MnuShowGages',o.gages),('MnuShowSubcatch',o.subs),('MnuShowNodes',o.nodes),('MnuShowLinks',o.links),('MnuShowLabels',o.labels),('MnuShowBackdrop',bool(s.proj.backdrop and s.proj.backdrop.get('visible',True))),('MnuSubcatchLegend',c.leg[0].want),('MnuNodeLegend',c.leg[1].want),('MnuLinkLegend',c.leg[2].want),('MnuTimeLegend',c.tleg.want),('MnuToolbars',s.tb.isVisible() or not s.isVisible()),('MnuOVMap',bool(s.overview and s.overview.isVisible())),('MnuBackdropWatermark',bool(s.proj.backdrop and s.proj.backdrop.get('water'))),('MnuBackdropGrayscale',bool(s.proj.backdrop and s.proj.backdrop.get('gray')))): A[n].setChecked(v)
        b=bool(s.proj.backdrop and s.proj.backdrop.get('file'))
        for n in('MnuBackdropUnload','MnuBackdropAlign','MnuBackdropResize','MnuBackdropWatermark','MnuBackdropGrayscale','MnuShowBackdrop'): A[n].setEnabled(b)
        for n in('MnuGraphTimeSeries','MnuGraphScatter','MnuTableByObject','MnuTableByVariable','MnuReportStatistics','MnuReportSummary','MnuExportHotstart','TBGraph','TBTable','TBScatter','TBStats'): A[n].setEnabled(done)
        for n in('MnuReportStatus','TBReport','MnuExportStatusRpt'): A[n].setEnabled(done or s.status==3)
        w=s.mdi.activeSubWindow(); v=w.widget() if w else None; A['MnuReportOptions'].setEnabled(hasattr(v,'customize')); A['MnuGroupEdit'].setEnabled(bool(c.region)); A['MnuGroupDelete'].setEnabled(bool(c.region)); A['MnuEditObject'].setEnabled(s.curcat>=0); A['MnuDeleteObject'].setEnabled(s.cur is not None)
    def map_popup(s,g):
        s.sync_menus(); m=QMenu(s); A=s.act; l=m.addMenu('Layers'); [l.addAction(A[n]) for n in('MnuShowGages','MnuShowSubcatch','MnuShowNodes','MnuShowLinks','MnuShowLabels','MnuShowBackdrop')]; l=m.addMenu('Legends'); [l.addAction(A[n]) for n in('MnuSubcatchLegend','MnuNodeLegend','MnuLinkLegend','MnuTimeLegend')]; m.addAction('Options...',s.on_MnuMapDisplayOptions); m.exec(g)
    # ================= project files
    def save_prefs(s):
        try: CFG.mkdir(parents=True,exist_ok=True); s.prefs['map']=dict(s.canvas.o.__dict__); s.cfgfile.write_text(json.dumps(s.prefs,indent=1))
        except OSError: pass
    def load_mapopts(s): s.canvas.o.__dict__.update({k:v for k,v in (s.prefs.get('map') or {}).items() if k in s.canvas.o.__dict__})
    def load_defaults(s):
        for k,v in (s.prefs.get('defaults') or {}).items(): s.defaults[int(k) if k.lstrip('-').isdigit() else k]={int(a):b for a,b in v.items()} if k=='prefix' else v
    def can_close(s):
        if s.prop: s.prop.commit()
        if not s.changed: return True
        r=QMessageBox.question(s,'SWMM','Save changes made to current project?',QMessageBox.Yes|QMessageBox.No|QMessageBox.Cancel)
        return False if r==QMessageBox.Cancel else (s.on_MnuSave() if r==QMessageBox.Yes else True)
    def close_views(s):
        s.stop_anim()
        for w in s.mdi.subWindowList():
            if w is not s.mapwin: w.close()
        s.views=[]
        for f in list(s.forms.values()): f.close()
        s.forms={}; s.prop and s.prop.hide()
    def after_run(s):
        if not s.res: s.var=[0 if v>=VARS_OUT[k] or v>=(K.SUBCATCHRPTVAR1,K.NODERPTVAR1,K.LINKRPTVAR1)[k] else v for k,v in enumerate(s.var)]; s.themes()
        s.set_results(); s.sync_status(); s.sync_menus()
        for w in list(s.views):
            f=getattr(w,'refresh',None)
            if f and (s.res or getattr(w,'keep',False)): f()                # the status report also follows a failed run
            elif not s.res: w.parentWidget().close()
    def drop_results(s,keep=False):
        if s.res and not keep: s.res.close()               # keep: open reports still read the old results until they are refreshed
        s.res=None; s.rpt=None; s.status=0; s.upd=False
    def reset(s):
        s.close_views(); s.drop_results(); s.cur=None; c=s.canvas; c.sel=None; c.region=[]; c.bdkey=None; s.var=[0,0,0]; s.query=None; s.legend={}; s.userleg=set(); s.calib={}
    def refresh_all(s):
        s.themes(); s.set_results(); s.tree.blockSignals(True); s.tree.setCurrentItem(s.node[NOTES]); s.tree.blockSignals(False); s.curcat=NOTES; s.lab.setText('Title/Notes'); s.refresh_items(); s.sync_status(); s.title(); s.canvas.settool(SELECT); s.canvas.extent(); s.sync_menus()
    def new_project(s,check=True):
        if check and not s.can_close(): return
        s.reset(); s.proj=Project(s.defaults); s.changed=False; s.refresh_all()
    def open_file(s,path):
        P=Project(s.defaults)
        try: P.load(path)
        except (OSError,ValueError) as e: QMessageBox.critical(s,'SWMM',f'Could not open {path}\n\n{e}'); return False
        s.reset(); s.proj=P; s.changed=False; e=P.extent()
        if e and (not getattr(P,'hasdims',False) or P.dims[2]<=P.dims[0]) and not(0<=e[0] and e[2]<=10000 and 0<=e[1] and e[3]<=10000 and max(e[2]-e[0],e[3]-e[1])>300): m=.05*max(e[2]-e[0],e[3]-e[1],1); P.dims=[e[0]-m,e[1]-m,e[2]+m,e[3]+m]
        if P.backdrop and not P.backdrop.get('dims'): P.backdrop['dims']=list(P.dims)
        b,_=os.path.splitext(path); s.remember(path)
        if os.path.exists(b+'.out') and os.path.exists(b+'.rpt') and os.path.getmtime(b+'.out')>=os.path.getmtime(path)-1: s.attach(b+'.rpt',b+'.out',True)
        s.refresh_all()
        if P.warnings: s.show_text('Import warnings','The following input lines could not be read and were skipped:\n\n'+'\n'.join(P.warnings))
        if P.backdrop and P.backdrop['file'] and not os.path.exists(P.backdrop['file']): QMessageBox.information(s,'SWMM',f"Could not find backdrop file {P.backdrop['file']}")
        return True
    def attach(s,rpt,out,quiet=False):
        try:
            r=Results(out,rpt)
            if r.err or r.n<=0: raise ValueError('no results')
            if quiet and (r.ids[0]!=[i for i in s.proj[SUBCATCH]] and set(r.ids[0])-set(s.proj[SUBCATCH])): raise ValueError('results belong to another project')
            s.res=r; s.rpt=rpt; s.status=1; s.upd=False; return True
        except (ValueError,OSError,IndexError) as e: return False
    def remember(s,p): L=[p]+[x for x in s.prefs['mru'] if x!=p]; s.prefs['mru']=L[:8]; s.save_prefs()
    def _mru(s):
        m=s.act['MnuReopen']; m.clear()
        for p in s.prefs['mru']: m.addAction(p,lambda p=p:s.can_close() and s.open_file(p))
        m.setEnabled(True)
    def show_text(s,t,m):
        d=QDialog(s); d.setWindowTitle(t); d.resize(620,380); L=QVBoxLayout(d); e=QPlainTextEdit(m); e.setReadOnly(True); e.setStyleSheet('font-family:"Courier New";font-size:12px'); L.addWidget(e); b=QPushButton('Close'); b.setFixedSize(80,25); b.clicked.connect(d.accept); L.addWidget(b,0,Qt.AlignRight); d.exec()
    def save_to(s,path):
        try:
            if s.prefs['backup'] and os.path.exists(path): shutil.copy2(path,os.path.splitext(path)[0]+'.bak')
            s.proj.save(path,s.prefs['tabdelim'])
        except OSError as e: QMessageBox.critical(s,'SWMM',f'Could not save {path}\n\n{e}'); return False
        s.proj.path=str(path); s.changed=False; s.remember(path); s.title(); return True
    def dialog_dir(s): return os.path.dirname(s.proj.path) if s.proj.path else s.prefs.get('dir') or str(pathlib.Path.home()/'Documents')
    def open_name(s,title,flt,d=None): return QFileDialog.getOpenFileName(s,title,d or s.dialog_dir(),flt)[0]
    def save_name(s,title,flt,name=''): return QFileDialog.getSaveFileName(s,title,os.path.join(s.dialog_dir(),name),flt)[0]
    def closeEvent(s,e):
        if not s.can_close(): e.ignore(); return
        if s.res and s.proj.path and s.prefs['saveresults'] and s.rpt and s.rpt.startswith(s.tmp) and not s.upd and ask(s,'Save current simulation results?'): s.save_results()
        s.save_prefs(); s.drop_results(); shutil.rmtree(s.tmp,True); QApplication.instance().quit(); e.accept()
    def save_results(s): b=os.path.splitext(s.proj.path)[0]; shutil.copyfile(s.rpt,b+'.rpt'); shutil.copyfile(s.res.out,b+'.out'); s.rpt=b+'.rpt'
    def dragEnterEvent(s,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(s,e):
        p=e.mimeData().urls()[0].toLocalFile()
        if p.lower().endswith('.inp') and s.can_close(): s.open_file(p)
    # ================= File menu
    def on_MnuNew(s): s.new_project()
    def on_MnuOpen(s):
        if s.can_close():
            p=s.open_name('Open a Project','Input files (*.inp *.INP);;Network files (*.net);;Backup files (*.bak);;All files (*)')
            if p: s.open_file(p)
    def on_MnuSave(s):
        if s.prop: s.prop.commit()
        return s.save_to(s.proj.path) if s.proj.path else s.on_MnuSaveAs()
    def on_MnuSaveAs(s):
        p=s.save_name('Save Project As','Input files (*.inp);;All files (*)',os.path.basename(s.proj.path or 'Project.inp')); return bool(p) and s.save_to(p if os.path.splitext(p)[1] else p+'.inp')
    def tool(s,n,*a): from . import tools; return getattr(tools,n)(s,*a)
    def view(s): w=s.mdi.activeSubWindow(); return w.widget() if w else s.mapform
    def on_MnuExportMap(s): s.tool('export_map')
    def on_MnuExportHotstart(s): s.tool('export_hotstart')
    def on_MnuExportStatusRpt(s):
        if s.rpt: p=s.save_name('Save Status and Summary Report As','Report files (*.rpt);;All files (*)',os.path.splitext(os.path.basename(s.proj.path or 'report'))[0]+'.rpt'); p and os.path.abspath(p)!=os.path.abspath(s.rpt) and shutil.copyfile(s.rpt,p)
    def on_MnuCombine(s): s.tool('combine')
    def on_MnuPageSetup(s): s.tool('page_setup')
    def on_MnuPrintPreview(s): s.tool('print_view',True)
    def on_MnuPrint(s): s.tool('print_view',False)
    def on_MnuExit(s): s.close()
    # ================= Edit menu
    def on_MnuCopy(s): s.tool('copy_to')
    def on_MnuSelectObject(s): s.canvas.settool(SELECT)
    def on_MnuSelectVertex(s): s.canvas.settool(VERTEX)
    def on_MnuSelectRegion(s): s.canvas.settool(REGION)
    def on_MnuSelectAll(s):
        v=s.view()
        if hasattr(v,'select_all'): v.select_all()
        else: s.canvas.settool(SELECT); s.canvas.select_all(); s.sync_menus()
    def on_MnuFindObject(s):
        v=s.view(); 
        if hasattr(v,'find_text'): v.find_text()
        else: s.tool('find_object')
    def on_MnuEditObject(s): s.edit_object()
    def on_MnuDeleteObject(s): s.delete_object()
    def on_MnuGroupEdit(s): s.tool('group_edit')
    def on_MnuGroupDelete(s): s.group_delete()
    # ================= View menu
    def on_MnuDimensions(s): s.tool('dimensions')
    def on_MnuBackdropLoad(s): s.tool('backdrop_load')
    def on_MnuBackdropUnload(s): s.proj.backdrop=None; s.canvas.bdkey=None; s.touch(False); s.canvas.redraw(); s.sync_menus()
    def on_MnuBackdropAlign(s): s.canvas.settool(ALIGN); s.shint.setText('  Drag the backdrop to a new position; press Esc when done.')
    def on_MnuBackdropResize(s): s.tool('backdrop_resize')
    def _bd(s,k): s.proj.backdrop[k]=not s.proj.backdrop.get(k); s.canvas.redraw(); s.sync_menus()
    def on_MnuBackdropWatermark(s): s._bd('water')
    def on_MnuBackdropGrayscale(s): s._bd('gray')
    def on_MnuPan(s): s.canvas.settool(PAN)
    def on_MnuZoomIn(s): s.canvas.settool(ZOOMIN)
    def on_MnuZoomOut(s): s.canvas.zoom_out()
    def on_MnuFullExtent(s): s.canvas.extent()
    def on_MnuQuery(s): s.tool('query')
    def on_MnuOVMap(s):
        if s.overview is None: s.overview=Overview(s)
        s.overview.setVisible(not s.overview.isVisible()); s.sync_menus()
    def _layer(s,a): setattr(s.canvas.o,a,not getattr(s.canvas.o,a)); s.canvas.redraw(); s.sync_menus()
    def on_MnuShowGages(s): s._layer('gages')
    def on_MnuShowSubcatch(s): s._layer('subs')
    def on_MnuShowNodes(s): s._layer('nodes')
    def on_MnuShowLinks(s): s._layer('links')
    def on_MnuShowLabels(s): s._layer('labels')
    def on_MnuShowBackdrop(s): b=s.proj.backdrop; b['visible']=not b.get('visible',True); s.canvas.redraw(); s.sync_menus()
    def _leg(s,k): l=s.canvas.leg[k] if k<3 else s.canvas.tleg; l.want=not l.want; s.canvas.sync_legends(); s.sync_menus()
    def on_MnuSubcatchLegend(s): s._leg(0)
    def on_MnuNodeLegend(s): s._leg(1)
    def on_MnuLinkLegend(s): s._leg(2)
    def on_MnuTimeLegend(s): s._leg(3)
    def on_MnuModifySubcatchLegend(s): s.edit_legend(0)
    def on_MnuModifyNodeLegend(s): s.edit_legend(1)
    def on_MnuModifyLinkLegend(s): s.edit_legend(2)
    def on_MnuToolbars(s): s.tb.setVisible(not s.tb.isVisible()); s.sync_menus()
    # ================= Project menu
    def on_MnuProjectSummary(s): s.tool('project_summary')
    def on_MnuProjectDetails(s): s.tool('project_details')
    def on_MnuProjectDefaults(s): s.tool('project_defaults')
    def on_MnuProjectCalibData(s): s.tool('calibration')
    def on_MnuProjectRunSimulation(s):
        if s.prop: s.prop.commit()
        from .simulate import RunForm; f=RunForm(s); f.exec(); s.after_run()
        if f.showstatus: s.on_MnuReportStatus()
    # ================= Report menu
    def place(s,q,W,H):
        """new child windows are cascaded, always wholly inside the work area"""
        v=s.mdi.viewport().size(); W=min(W,v.width()); H=min(H,v.height()); q.resize(W,H); s._casc=n=getattr(s,'_casc',-1)+1; dx=v.width()-W; dy=v.height()-H; q.move(22*(n%8+1)%(dx+1),24*(n%8+1)%(dy+1))
    def keep_reachable(s):
        """after the work area shrinks no child window may have its title bar outside of it"""
        v=s.mdi.viewport().size()
        for q in s.mdi.subWindowList():
            if q.isMinimized() or q.isMaximized() or not q.isVisible(): continue
            g=q.geometry(); x=max(0,min(g.x(),v.width()-g.width())); y=max(0,min(g.y(),v.height()-g.height()))
            if (x,y)!=(g.x(),g.y()) or g.width()>v.width() or g.height()>v.height(): q.setGeometry(x,y,min(g.width(),v.width()),min(g.height(),v.height()))
    def addview(s,w,size=(640,440),ic=None):
        q=s.mdi.addSubWindow(w); s.place(q,*size); q.setAttribute(Qt.WA_DeleteOnClose); ic is not None and q.setWindowIcon(btn_icon(ic)); q.installEventFilter(s); s.views.append(w); q.destroyed.connect(lambda *_:s.views.remove(w) if w in s.views else None); q.show(); s.sync_menus(); return q
    def on_MnuReportStatus(s):
        from .views import StatusView; s._single(StatusView,(660,460),9)
    def on_MnuReportSummary(s):
        if not s.res: QMessageBox.information(s,'SWMM','No simulation results are available. Run a simulation first.'); return
        from .views import SummaryView; s._single(SummaryView,(760,420),9)
    def _single(s,C,size,ic):
        for w in s.mdi.subWindowList():
            if isinstance(w.widget(),C): w.close()
        s.addview(C(s),size,ic)
    def on_MnuGraphProfile(s): s.rep('profile')
    def on_MnuGraphTimeSeries(s): s.rep('graph')
    def on_MnuGraphScatter(s): s.rep('scatter')
    def on_MnuTableByObject(s): s.rep('table_object')
    def on_MnuTableByVariable(s): s.rep('table_variable')
    def on_MnuReportStatistics(s): s.rep('stats')
    def rep(s,k):
        if not s.res and k!='profile': QMessageBox.information(s,'SWMM','No simulation results are available. Run a simulation first.'); return
        from . import reportsel; reportsel.open(s,k)
    def on_MnuReportOptions(s): s.on_options()
    def on_options(s):
        v=s.view()
        if hasattr(v,'customize'): v.customize()
        elif v is s.mapform: s.on_MnuMapDisplayOptions()
    # ================= Tools / Window / Help
    def on_MnuProgramOptions(s): s.tool('preferences')
    def on_MnuMapDisplayOptions(s): s.tool('map_options')
    def on_MnuConfigureTools(s): s.tool('configure_tools')
    def _tools_menu(s):
        m=s.act['MnuTools']
        for a in getattr(s,'_ta',[]): m.removeAction(a)
        s._ta=[m.addAction(t['name'],lambda t=t:s.tool('run_tool',t)) for t in s.prefs['tools']]
    def on_MnuWindowCascade(s):
        for i,w in enumerate(x for x in s.mdi.subWindowList(QMdiArea.CreationOrder) if not x.isMinimized()): v=s.mdi.viewport(); w.showNormal(); w.setGeometry(22*i,24*i,int(v.width()*.72),int(v.height()*.72)); w.raise_()
    def on_MnuWindowTile(s):
        """as in the original: the map becomes an icon and the others share the space above it, stacked when fewer than four"""
        s.mapwin.showMinimized(); L=[w for w in s.mdi.subWindowList(QMdiArea.CreationOrder) if w.isVisible() and not w.isMinimized()]; n=len(L)
        if not n: return
        a=s.mdi.activeSubWindow(); v=s.mdi.viewport().size(); h=v.height()-s.mapwin.height()-2; s.mapwin.move(0,v.height()-s.mapwin.height()); C=1 if n<4 else math.isqrt(n); i=0
        for c in range(C):
            R=n//C+(c>=C-n%C); x0=v.width()*c//C; x1=v.width()*(c+1)//C
            for r in range(R): w=L[i]; i+=1; w.showNormal(); y0=h*r//R; w.setGeometry(x0,y0,x1-x0,h*(r+1)//R-y0)
        if a in L: s.mdi.setActiveSubWindow(a)
    def on_MnuWindowCloseAll(s):
        for w in s.mdi.subWindowList():
            if w is not s.mapwin: w.close()
    def _win_menu(s):
        m=s.act['MnuWindow']
        for a in getattr(s,'_wa',[]): m.removeAction(a)
        s._wa=[m.addSeparator()]
        for i,w in enumerate(s.mdi.subWindowList()): a=m.addAction(f'{i+1} {w.windowTitle()}',lambda w=w:(w.showNormal() if w.isMinimized() else None,s.mdi.setActiveSubWindow(w))); a.setCheckable(True); a.setChecked(w is s.mdi.activeSubWindow()); s._wa.append(a)
    def help(s,t): from . import helptext; helptext.show(s,t)
    def on_MnuHelpTopics(s): s.help('index')
    def on_MnuHowdoI(s): s.help('howdoi')
    def on_MnuWhatsNew(s): s.help('whatsnew')
    def on_MnuHelpShortcuts(s): s.help('shortcuts')
    def on_MnuHelpUnits(s): s.help('units')
    def on_MnuHelpErrors(s): s.help('errors')
    def on_MnuIntroTutorial(s): s.help('tutorial')
    def on_MnuInletsTutorial(s): s.help('inlets')
    def on_MnuWelcomeScreen(s): s.tool('welcome')
    def on_MnuAbout(s): s.tool('about')
def palette():
    from PySide6.QtCore import QLocale; QLocale.setDefault(QLocale(QLocale.English,QLocale.UnitedStates))   # decimal points, like the .inp format
    p=QPalette(); C=QPalette
    for r,c in((C.Window,'#f0f0f0'),(C.WindowText,'#000'),(C.Base,'#fff'),(C.AlternateBase,'#f7f7f7'),(C.Text,'#000'),(C.Button,'#f0f0f0'),(C.ButtonText,'#000'),(C.Highlight,'#0078d7'),(C.HighlightedText,'#fff'),(C.ToolTipBase,'#ffffe1'),(C.ToolTipText,'#000'),(C.Light,'#ffffff'),(C.Mid,'#a0a0a0'),(C.Dark,'#808080'),(C.Link,'#0066cc')): p.setColor(r,QColor(c))
    for r in(C.Text,C.WindowText,C.ButtonText): p.setColor(C.Disabled,r,QColor('#6d6d6d'))
    return p

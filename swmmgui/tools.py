"""Map, project and utility dialogs (ports of Dgrouped, Dlegend, Dquery, Dfind, Dmapdim, Dbackdrp, Dproject, Dprefers, Utools ...)."""
import copy, datetime as dt, html, math, os, pathlib, re, shlex, shutil, struct, subprocess, sys
from PySide6.QtCore import Qt, QRectF, QSize, QTimer, QUrl, QProcess, QMarginsF, QPointF, QMimeData
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from .project import *
from .dfm import FileDialog as QFileDialog, Form, GridEdit, PropEditor, Shape, ColorBox, ask, icon, pix, prj_icon, color, FORMS, IMG
from .dialogs import AForm, P_, XsectForm, InfilForm, StorageForm, GwForm, SubLand
from .results import SUB,NODE,LINK,VARS,QUAL,var_name,n_vars
RES=pathlib.Path(__file__).with_name('res')
info=lambda p,m:QMessageBox.information(p,'SWMM',m)
def error(p,m): QMessageBox.critical(p,'SWMM',m); return False
def modeless(app,key,make):
    f=app.forms.get(key)
    if f is None: f=app.forms[key]=make()
    from .dfm import front; return front(f)
def corner(app,f): p=app.mdi.mapToGlobal(app.mdi.rect().topLeft()); f.move(p.x()+4,p.y()+4)
# ================================================================ group editing
ORDER=(('SubcatchProps',SUBCATCH),('Infil',SUBCATCH),('JunctionProps',JUNCTION),('StorageProps',STORAGE),('ConduitProps',CONDUIT))
SUBP=[K.TAG_INDEX,K.SUBCATCH_RAINGAGE_INDEX]+list(range(K.SUBCATCH_AREA_INDEX,K.SUBCATCH_PCTZERO_INDEX+1))+[K.SUBCATCH_LANDUSE_INDEX,K.SUBCATCH_CURBLENGTH_INDEX,K.SUBCATCH_SNOWPACK_INDEX,K.SUBCATCH_GWATER_INDEX]
JUNP=[K.TAG_INDEX,K.NODE_INVERT_INDEX]+list(range(K.JUNCTION_MAX_DEPTH_INDEX,K.JUNCTION_PONDED_AREA_INDEX+1))
STOP=[K.TAG_INDEX,K.NODE_INVERT_INDEX,K.STORAGE_MAX_DEPTH_INDEX,K.STORAGE_INIT_DEPTH_INDEX,K.STORAGE_SURCHARGE_DEPTH_INDEX,K.STORAGE_EVAP_FACTOR_INDEX,'GEOM']
CONP=[K.TAG_INDEX,K.CONDUIT_SHAPE_INDEX,K.CONDUIT_GEOM1_INDEX,K.CONDUIT_LENGTH_INDEX,K.CONDUIT_ROUGHNESS_INDEX,K.CONDUIT_INLET_HT_INDEX,K.CONDUIT_OUTLET_HT_INDEX,K.CONDUIT_INIT_FLOW_INDEX,K.CONDUIT_MAX_FLOW_INDEX,K.CONDUIT_ENTRY_LOSS_INDEX,K.CONDUIT_EXIT_LOSS_INDEX,K.CONDUIT_AVG_LOSS_INDEX]
GEO=[K.CONDUIT_SHAPE_INDEX,K.CONDUIT_GEOM1_INDEX,K.CONDUIT_GEOM2_INDEX,K.CONDUIT_GEOM3_INDEX,K.CONDUIT_GEOM4_INDEX,K.CONDUIT_BARRELS_INDEX,K.CONDUIT_TSECT_INDEX]
INFP={'H':['Max. Rate','Min. Rate','Decay Constant','Drying Time','Max. Volume'],'G':['Suction Head','Conductivity','Initial Deficit'],'C':['Curve Number','Conductivity','Drying Time']}
CLICK='<Click to Edit>'
class GroupEdit(AForm):
    form='Dgrouped'
    def init(s):
        s.objs=s.a[0]; m=s.P.options['INFILTRATION']; s.kind='H' if 'HORTON' in m else 'G' if 'GREEN' in m else 'C'; s.new=None
        s.NoOptionsLabel.move(s.NoOptionsLabel.x(),s.ReplaceWithLabel.y()); s.EditTypeListBox.move(16,144); s.SelectionCombo.move(176,144); s.SelectionCombo.setEditable(False); s.TagEditBox.setEnabled(False); s.TagCheckBox.toggled.connect(s.TagEditBox.setEnabled); s.EditTypeListBox.setCurrentIndex(0)
        s.ClassListbox.addItems(['Subcatchment','Infiltration','Junction','Storage Unit','Conduit']); s.ClassListbox.currentIndexChanged.connect(s.cls); s.PropertyListBox.currentIndexChanged.connect(s.prop); s.PropertyEditBtn.clicked.connect(s.editbtn); s.PropertyEditBtn.setGeometry(278,143,20,24); s.cls()
    def cls(s):
        c=s.ClassListbox.currentIndex(); n=lambda t,L:[(T[t][i]['Name'] if i!='GEOM' else 'Storage Shape',i) for i in L]
        s.props=[n('SubcatchProps',SUBP),[(x,i) for i,x in enumerate(INFP[s.kind])]+[('Method','METHOD')],n('JunctionProps',JUNP),n('StorageProps',STOP),n('ConduitProps',CONP)][c]
        b=s.PropertyListBox; b.blockSignals(True); b.clear(); b.addItems([p[0] for p in s.props]); b.setCurrentIndex(0); b.blockSignals(False); s.prop()
    def cur(s): return s.ClassListbox.currentIndex(),s.props[max(0,s.PropertyListBox.currentIndex())][1]
    def prop(s):
        c,i=s.cur(); sub=c==0; s.new=None; tag=c!=1 and i==K.TAG_INDEX; lst={K.SUBCATCH_RAINGAGE_INDEX:RAINGAGE,K.SUBCATCH_SNOWPACK_INDEX:SNOWPACK}.get(i) if sub else None
        special=(sub and i in(K.SUBCATCH_LANDUSE_INDEX,K.SUBCATCH_GWATER_INDEX)) or i in('METHOD','GEOM') or (c==4 and i==K.CONDUIT_SHAPE_INDEX); L=list(s.P[lst]) if lst is not None else []
        s.special=special; s.SelectionCombo.clear(); s.SelectionCombo.addItems(L); s.SelectionCombo.setVisible(bool(L)); s.NoOptionsLabel.setVisible(lst is not None and not L); s.PropertyNumEdit.setVisible(lst is None); s.PropertyNumEdit.setEnabled(not special); s.PropertyNumEdit.setText(CLICK if special else ''); s.PropertyEditBtn.setVisible(special); s.PropertyEditBtn.raise_()
        s.EditTypeListBox.setVisible(not(tag or special or lst is not None)); s.ReplaceWithLabel.setVisible((tag or special or bool(L)))
        from .dfm import set_mask; set_mask(s.PropertyNumEdit,'esNoSpace' if tag or special else 'esNumber')
    def targets(s):
        t=s.TagEditBox.text().strip() if s.TagCheckBox.isChecked() else None; c=ORDER[s.ClassListbox.currentIndex()][1]; return [o for o in s.objs if o.cat==c and (t is None or str(o.data[K.TAG_INDEX]).upper()==t.upper())]
    def editbtn(s):
        c,i=s.cur(); a=s.app; tmp=Obj(ORDER[c][1],'group',list(s.P.defaults.get(ORDER[c][1]) or []))
        if i=='METHOD':
            m=s.P.options['INFILTRATION']; tmp.data[K.SUBCATCH_INFIL_INDEX]=m; f=InfilForm(a,tmp,m,s.P.defaults['infil'][m],parent=s)
            if f.exec(): s.new=lambda o:(o.data.__setitem__(K.SUBCATCH_INFIL_INDEX,f.model),setattr(o,'infil',list(f.data)))
        elif i=='GEOM':
            f=StorageForm(a,tmp.data,parent=s)
            if f.exec(): s.new=lambda o:[o.data.__setitem__(k,f.d[k]) for k in range(len(f.d)) if f.d[k]!=tmp.data[k] or k in range(11,19)]
        elif c==4:
            f=XsectForm(a,tmp.data,parent=s)
            def fn(o):
                for k in GEO: o.data[k]=f.d[k]
                x=o.inlet and s.P[INLET].get(o.inlet[0]); ty=x.extra['type'] if x else -1
                if o.inlet and f.d[5]!='STREET' and not(ty==6 or ty in(4,5) and f.d[5] in('RECT_OPEN','TRAPEZOIDAL')): o.inlet=None
            if f.exec(): s.new=fn
        elif i==K.SUBCATCH_LANDUSE_INDEX:
            if not s.P[LANDUSE]: return info(s,'No land uses have been defined yet for this project.')
            f=SubLand(a,tmp,parent=s)
            if f.exec(): s.new=lambda o:setattr(o,'landuses',dict(tmp.landuses))
        else:
            f=GwForm(a,tmp,parent=s)
            if f.exec():
                def gw(o):
                    if not tmp.gw or not tmp.gw[0]: o.gw=[]; o.gwlat=o.gwdeep=''
                    else: o.gw=[n if n!='*' or not o.gw else q for n,q in zip(tmp.gw,(list(o.gw)+['']*20))]; o.gwlat=tmp.gwlat or o.gwlat; o.gwdeep=tmp.gwdeep or o.gwdeep
                s.new=gw
        if s.new: s.ok()
    def ok(s):
        c,i=s.cur(); v=s.PropertyNumEdit.text().strip(); L=s.targets(); n=0; tag=c!=1 and i==K.TAG_INDEX
        if s.special:
            if not s.new: return error(s,'No new value was entered.')
            for o in L: s.new(o); n+=1
        elif s.SelectionCombo.isVisibleTo(s):
            for o in L: o.data[i]=s.SelectionCombo.currentText(); n+=1
        elif not s.PropertyNumEdit.isVisibleTo(s): return
        else:
            k=s.EditTypeListBox.currentIndex() if s.EditTypeListBox.isVisibleTo(s) else 0
            if not tag and not isnum(v): error(s,'No new value was entered.'); return s.PropertyNumEdit.setFocus()
            for o in L:
                D=o.infil if c==1 else o.data; mod=o.data[K.SUBCATCH_INFIL_INDEX] if c==1 else ''
                if c==1 and ('H' if 'HORTON' in mod else 'G' if 'GREEN' in mod else 'C')!=s.kind or i>=len(D): continue
                if tag or k==0: D[i]=v; n+=1
                elif isnum(D[i]): D[i]=fmtnum(float(f'{num(D[i])*num(v) if k==1 else num(D[i])+num(v):.7g}')); n+=1
        if n: a=s.app; a.touch(not tag); a._v={}; a.canvas.sync_legends(); a.canvas.redraw(); a.refresh_editor()
        if not ask(s,f'{n} {s.ClassListbox.currentText()}s were changed.\nContinue editing?'): s.accept()
def group_edit(app):
    L=app.canvas.region_objs()
    if not L: return info(app,'No region has been selected on the map. Use Edit >> Select Region first.')
    GroupEdit(app,L).exec(); app.canvas.region=[]; app.canvas.update(); app.sync_menus()
class GroupDelete(AForm):
    form='Dgrpdel'
    def init(s):
        s.pairs=[(getattr(s,n+'CheckBox'),getattr(s,n+'TagCheck',None) if n!='Label' else None,getattr(s,n+'TagEdit') if n!='Label' else None) for n in('RainGage','Subcatch','Node','Label')]
        for c,t,e in s.pairs:
            if t: f=lambda *_,c=c,t=t,e=e:(t.setEnabled(c.isChecked()),e.setEnabled(c.isChecked() and t.isChecked())); c.toggled.connect(f); t.toggled.connect(f); f()
    def ok(s):
        kill=[]
        for (c,t,e),k in zip(s.pairs,((RAINGAGE,),(SUBCATCH,),NODE_CATS,(MAPLABEL,))):
            if c.isChecked(): kill+=[o for o in s.a[0] if o.cat in k and (not t or not t.isChecked() or str(o.data[K.TAG_INDEX]).upper()==e.text().strip().upper())]
        s.kill=kill; s.accept()
def group_delete(app):
    L=app.canvas.region_objs()
    if not L: return info(app,'There are no objects in the selected region.')
    f=GroupDelete(app,L)
    if not f.exec() or not f.kill: return
    if app.prefs['confirm'] and not ask(app,f'Delete {len(f.kill)} selected objects?'): return
    for o in f.kill: app.proj.delete(o)
    app.cur=None; app.canvas.sel=None; app.canvas.region=[]; app.prop and app.prop.hide(); app._v={}; app.touch(); app.refresh_items(); app.canvas.redraw(); app.sync_menus()
# ================================================================ legend editor
SCH=['Rainbow','Pastel','Red','Orange','Yellow','Green','Blue','Purple','Magenta','Gray']
SCOL=[[0xFF0000,0xFFFF00,0xFF00,0xFFFF,0xFF],[0xBE9270,0xEAD999,0x1DE6B5,0x0EC9FF,0x277FFF],[0xEAEAEA,0x8080FF,0xFF,0x99,0x66],[0xF0FBFF,0x99CCFF,0x3399FF,0x66CC,0x3399],[0xF0FBFF,0x99FFFF,0x33CCFF,0x99CC,0x8080],[0xF1F1F1,0x99FF99,0xFF00,0x9900,0x6600],[0xEAEAEA,0xFF9999,0xFF3333,0xCC0000,0x800000],[0xFFCCFF,0xFF99FF,0xFF00CC,0xCC0099,0x660066],[0xF1F1F1,0xCC99FF,0xCC33FF,0x9900CC,0x660099],[0xF8F8F8,0xC0C0C0,0x808080,0x424242,0]]
bgr=lambda v:QColor(v&255,v>>8&255,v>>16&255).name()
class ColorRamp(Form):
    form='Dcolramp'
    def init(s): s.sh=[getattr(s,f'Shape{i}') for i in range(5)]; s.ComboBox1.addItems(SCH); s.ComboBox1.currentIndexChanged.connect(s.pick); s.Button1.clicked.connect(s.accept) if not s.Button1.receivers('2clicked()') else None; s.pick(0)
    def pick(s,i): s.cols=[bgr(v) for v in SCOL[i]]; [b.setColor(c) for b,c in zip(s.sh,s.cols)]
class LegendForm(AForm):
    form='Dlegend'
    def init(s):
        k=s.k=s.a[0]; a=s.app; v=a.var[k]; s.box=[getattr(s,f'Box{i}') for i in range(5)]; s.ed=[getattr(s,f'Edit{i}') for i in range(1,5)]; s.NameLabel.setText(var_name(k,v,s.P)); s.NameLabel.adjustSize(); from .results import var_units; s.UnitsLabel.setText(var_units(k,v,s.P)); s.UnitsLabel.adjustSize()
        for b,c in zip(s.box,a.colors[k]): b.setColor(c); b.clicked.connect(lambda b=b:s.pickcol(b)); b.setCursor(Qt.PointingHandCursor)
        from .dfm import set_mask
        for e,x in zip(s.ed,a.intervals(k)): e.setText(f'{x:g}'); set_mask(e,'esPosNumber')
        s.CheckFramed.setChecked(a.canvas.leg[k].frame); s.BtnAutoScale.clicked.connect(lambda:s.auto(k,v)); s.BtnReverse.clicked.connect(s.rev); s.BtnColorRamp.clicked.connect(s.ramp)
    def auto(s,k,v):
        L=s.app.rescale(k,v)
        if not L: return s.warn('Range too small.')
        for e,x in zip(s.ed,L): e.setText(f'{x:g}')
    def pickcol(s,b):
        c=QColorDialog.getColor(QColor(b.c),s)
        if c.isValid(): b.setColor(c.name())
    def rev(s): c=[b.c for b in s.box][::-1]; [b.setColor(x) for b,x in zip(s.box,c)]
    def ramp(s):
        f=ColorRamp(s)
        if f.exec(): [b.setColor(c) for b,c in zip(s.box,f.cols)]
    def ok(s):
        t=[e.text().strip() for e in s.ed]
        if not any(t): return error(s,'No intervals specified.')
        L=[num(x,None) if x else None for x in t]; L=[x for x in L if x is not None]
        if L!=sorted(L): return error(s,'Values are not in increasing order.')
        L+= [L[-1]]*(4-len(L)); a=s.app; k=s.k; key=(k,a.var[k]); a.legend[key]=L; a.userleg.add(key); a.colors[k]=[b.c for b in s.box]; a.canvas.leg[k].frame=s.CheckFramed.isChecked(); s.accept()
def legend(app,k):
    if app.var[k]<=0: return info(app,'No theme is being displayed for this type of object.')
    if LegendForm(app,k).exec(): app.canvas.sync_legends(); app.canvas.redraw()
# ================================================================ map options
class MapOpts(AForm):
    form='Dmap'
    def init(s):
        o=s.app.canvas.o; s.ListBox1.currentRowChanged.connect(s.Notebook1.setCurrentIndex); s.ListBox1.setCurrentRow(0); [s.ListBox1.item(i).setSizeHint(QSize(110,30)) for i in range(s.ListBox1.count())]
        for w,lo,hi in((s.SubcatchSymbol,1,20),(s.SubcatchLine,0,10),(s.NodeSpin,1,10),(s.LinkSpin,1,10),(s.NotationFontSize,5,24),(s.ArrowSpin,1,10),(s.ZoomForLabels,0,10000),(s.ZoomForNotation,0,10000),(s.ZoomForSymbols,0,10000),(s.ZoomForArrows,0,10000)): w.setRange(lo,hi)
        for w in(s.ZoomForLabels,s.ZoomForNotation,s.ZoomForSymbols,s.ZoomForArrows): w.setSingleStep(100)
        for l in s.reg.values():
            if isinstance(l,QLabel): l.setWordWrap(False); l.adjustSize()
        s.M=[(s.SubcatchSymbol,'subsize'),(s.SubcatchLine,'subline'),(s.SubcatchLink,'sublink'),(s.NodeSpin,'nodesize'),(s.NodesBySize,'nodeprop'),(s.NodeBorder,'nodeborder'),(s.LinkSpin,'linksize'),(s.LinksBySize,'linkprop'),(s.LinkBorder,'linkborder'),(s.LabelsTransparent,'labtrans'),(s.ZoomForLabels,'labzoom'),(s.NotationTransparent,'nottrans'),(s.NotationFontSize,'notsize'),(s.ZoomForNotation,'notzoom'),(s.NodeSymbols,'nodesym'),(s.LinkSymbols,'linksym'),(s.ZoomForSymbols,'symzoom'),(s.ArrowSpin,'arrowsize'),(s.ZoomForArrows,'arrowzoom')]
        for w,a in s.M: w.setChecked(getattr(o,a)) if isinstance(w,QCheckBox) else w.setValue(getattr(o,a))
        s.SubcatchFill.setItemIndex({0:1,1:0,5:2,7:3}.get(o.fill,2)); s.LinkArrows.setItemIndex(o.arrow); s.NA=['gageid','subid','nodeid','linkid','subval','nodeval','linkval']
        for i,a in enumerate(s.NA): s.NotationListBox.item(i).setCheckState(Qt.Checked if getattr(o,a) else Qt.Unchecked)
        from .mapview import BACK
        L=s.ColorListBox1; L.clear(); L.setIconSize(QSize(60,16))
        for c,n in zip(BACK[1:],['White','Info Tip','Sky','Button Face','Black','Light Cyan','Money Green','Light Red','Default']):
            p=QPixmap(60,16); p.fill(QColor(c)); q=QPainter(p); q.setPen(QColor('#888')); q.drawRect(0,0,59,15); q.end(); L.addItem(QListWidgetItem(QIcon(p),n))
        L.setCurrentRow(o.back-1); s.NodeSpin.valueChanged.connect(s.shapes); s.LinkSpin.valueChanged.connect(s.shapes); s.shapes()
    def shapes(s): n=2*s.NodeSpin.value()+1; s.NodeShape.setGeometry(100-n//2,35-n//2,n,n); s.NodeShape.setColor('#000000'); n=s.LinkSpin.value(); s.LinkShape.setGeometry(88,35-n//2,39,n+(n<2)); s.LinkShape.setColor('#000000')
    def ok(s):
        o=s.app.canvas.o
        for w,a in s.M: setattr(o,a,w.isChecked() if isinstance(w,QCheckBox) else w.value())
        o.fill=[1,0,5,7][s.SubcatchFill.itemIndex()]; o.arrow=s.LinkArrows.itemIndex(); o.back=s.ColorListBox1.currentRow()+1
        for i,a in enumerate(s.NA): setattr(o,a,s.NotationListBox.item(i).checkState()==Qt.Checked)
        s.accept()
def map_options(app):
    if MapOpts(app).exec(): app.canvas.sync_legends(); app.canvas.redraw(); app.save_prefs()
# ================================================================ map dimensions and backdrop
class MapDim(AForm):
    form='Dmapdim'
    def init(s):
        s.E=(s.LLXEdit,s.LLYEdit,s.URXEdit,s.URYEdit); s.show_(s.P.dims); s.MapUnits.setItemIndex(['Feet','Meters','Degrees','None'].index(s.P.map_units) if s.P.map_units in('Feet','Meters','Degrees','None') else 3); s.AutoLengths.setVisible(s.app.autolength); s.BtnAuto.clicked.connect(s.auto)
        for x,y in zip(s.MapUnits.btn,(12,102,192,292)): x.move(y,28)
    def show_(s,d): n=6 if s.P.map_units=='Degrees' else 3; [e.setText(f'{v:.{n}f}') for e,v in zip(s.E,d)]
    def auto(s):
        e=s.P.extent()
        if e: m=.05*max(e[2]-e[0],e[3]-e[1]) or 1; s.show_([e[0]-m,e[1]-m,e[2]+m,e[3]+m])
    def ok(s):
        for e in s.E:
            if not isnum(e.text()): error(s,'Blank data field not allowed.'); return e.setFocus()
        d=[num(e.text()) for e in s.E]
        if d[0]==d[2] or d[1]==d[3]: return error(s,'Lower and upper limits cannot be equal.')
        s.P.dims=[min(d[0],d[2]),min(d[1],d[3]),max(d[0],d[2]),max(d[1],d[3])]; s.P.map_units=['Feet','Meters','Degrees','None'][s.MapUnits.itemIndex()]
        if s.app.autolength and s.AutoLengths.isChecked():
            for l in s.P[CONDUIT].values(): L=s.P.calc_length(l); L and l.data.__setitem__(K.CONDUIT_LENGTH_INDEX,fmt(L,2))
            for c in s.P[SUBCATCH].values():
                if len(c.verts)>2: c.data[K.SUBCATCH_AREA_INDEX]=fmt(s.P.calc_area(c),2)
        s.accept()
def dimensions(app):
    if MapDim(app).exec(): app.touch(False); app._v={}; app.canvas.extent(); app.refresh_editor()
def img_size(f): r=QImageReader(f); z=r.size(); return (z.width(),z.height()) if z.isValid() else None
class BackdropForm(AForm):
    form='Dbackdrp'
    def init(s):
        s.ImageFileBtn.clicked.connect(lambda:s.br(s.ImageFileEdit,'Select a Backdrop Image','Image files (*.bmp *.png *.jpg *.jpeg *.tif *.tiff *.gif *.pdf);;All files (*)')); s.WorldFileBtn.clicked.connect(lambda:s.br(s.WorldFileEdit,'Select a World File','World files (*.*w);;All files (*)')); s.WorldFileDelBtn.clicked.connect(s.WorldFileEdit.clear); s.WorldFileEdit.textChanged.connect(lambda t:s.ScaleMapCheckBox.setEnabled(bool(t.strip()))); s.ScaleMapCheckBox.setEnabled(False)
    def br(s,e,t,f):
        p=s.app.open_name(t,f); 
        if p: e.setText(p)
    def ok(s):
        f=s.ImageFileEdit.text().strip(); w=s.WorldFileEdit.text().strip(); a=s.app; d=list(s.P.dims)
        if not os.path.exists(f): return s.warn('Cannot find image file '+f,s.ImageFileEdit)
        z=img_size(f)
        if not z: return s.warn('Cannot read image file '+f,s.ImageFileEdit)
        scale=False
        if w:
            if not os.path.exists(w): return s.warn('Cannot find world file '+w,s.WorldFileEdit)
            try: v=[float(x) for x in open(w,errors='replace').read().split()[:6]]
            except ValueError: v=[]
            if len(v)<6 or not v[0] or not v[3]: return s.warn('Invalid world file '+w,s.WorldFileEdit)
            b=[v[4],v[5]+v[3]*z[1],v[4]+v[0]*z[0],v[5]]; scale=s.ScaleMapCheckBox.isChecked()
            if not scale and (b[2]<d[0] or b[0]>d[2] or b[3]<d[1] or b[1]>d[3]) and not ask(s,'The backdrop image does not overlap the current map. Scale the map to the backdrop instead?'): return
            elif not scale and (b[2]<d[0] or b[0]>d[2] or b[3]<d[1] or b[1]>d[3]): scale=True
        else:                                       # full map width or height, keeping the aspect ratio
            W,H=d[2]-d[0],d[3]-d[1]; k=min(W/z[0],H/z[1]); b=[d[0],d[3]-k*z[1],d[0]+k*z[0],d[3]]
        s.P.backdrop={'file':f,'dims':b,'visible':True}
        if scale: rescale(s.P,d,b)
        s.accept()
def rescale(P,d,b):
    """move every map coordinate from extent d to extent b"""
    if not any(True for _ in P.nodes()) and not P[SUBCATCH] and not P[RAINGAGE]: P.dims=list(b); return
    kx,ky=(b[2]-b[0])/(d[2]-d[0]),(b[3]-b[1])/(d[3]-d[1]); g=lambda x,y:(b[0]+(x-d[0])*kx,b[1]+(y-d[1])*ky)
    for c in(RAINGAGE,SUBCATCH,*NODE_CATS,*LINK_CATS,MAPLABEL):
        for o in P[c].values():
            if o.x is not None: o.x,o.y=g(o.x,o.y)
            o.verts=[g(*v) for v in o.verts]
    P.dims=list(b)
def backdrop_load(app):
    if BackdropForm(app).exec(): app.canvas.bdkey=None; app.touch(False); app.canvas.extent(); app.sync_menus()
class BackdropDim(AForm):
    form='Dbackdim'
    def init(s):
        s.B=list(s.P.backdrop.get('dims') or s.P.dims); s.M=list(s.P.dims); s.E=(s.LLXEdit,s.LLYEdit,s.URXEdit,s.URYEdit); s.F=(s.MapLLX,s.MapLLY,s.MapURX,s.MapURY); [f.setReadOnly(True) for f in s.F]; [f.setStyleSheet('background:#f0f0f0') for f in s.F]
        s.ResizeOnlyBtn.setChecked(True); [b.toggled.connect(lambda on:on and s.mode()) for b in(s.ResizeOnlyBtn,s.ScaleBackdropBtn,s.ScaleMapBtn)]; [e.textEdited.connect(lambda *_:s.ScaleMapBtn.isChecked() and [f.setText(e.text()) for f,e in zip(s.F,s.E)]) for e in s.E]; s.mode()
    def mode(s):
        b=s.M if s.ScaleBackdropBtn.isChecked() else s.B; m=s.B if s.ScaleMapBtn.isChecked() else s.M
        for e,f,x,y in zip(s.E,s.F,b,m): e.setText(f'{x:.3f}'); f.setText(f'{y:.3f}'); e.setEnabled(not s.ScaleBackdropBtn.isChecked())
    def ok(s):
        for e in s.E:
            if not isnum(e.text()): return s.warn('Blank data field not allowed.',e)
        d=[num(e.text()) for e in s.E]
        if d[0]==d[2] or d[1]==d[3]: return s.warn('Lower and upper limits cannot be equal.',s.LLXEdit)
        s.P.backdrop['dims']=d
        if s.ScaleMapBtn.isChecked(): rescale(s.P,s.M,d)
        s.accept()
def backdrop_resize(app):
    if app.proj.backdrop and BackdropDim(app).exec(): app.touch(False); app.canvas.extent()
# ================================================================ find and query
def show_on_map(app,o):
    P=app.proj; c=app.canvas; z=P.centroid(o) if o.cat==SUBCATCH else ((o.n1.x+o.n2.x)/2,(o.n1.y+o.n2.y)/2) if o.cat in LINK_CATS and o.n1.x is not None and o.n2.x is not None else (o.x,o.y)
    if not z or z[0] is None: return False
    if not(0<=c.X(z[0])<=c.width() and 0<=c.Y(z[1])<=c.height()): c.zoom_to(z[0],z[1],c.zf)
    app.mdi.setActiveSubWindow(app.mapwin); app.select(o); return True
class FindForm(AForm):
    form='Dfind'
    def init(s): s.setWindowFlag(Qt.Tool); s.ComboBox1.setCurrentIndex(0); s.ComboBox1.currentIndexChanged.connect(s.kind); s.Edit1.returnPressed.connect(s.go); s.Button1.clicked.connect(s.go); s.ListBox1.itemClicked.connect(s.adj); s.kind(0)
    def kind(s,i): s.Label3.setText(['Outlet','Adjacent Links','Adjacent Nodes'][i]); s.ListBox1.clear()
    def go(s):
        P=s.app.proj; i=s.ComboBox1.currentIndex(); t=s.Edit1.text().strip(); o=(P.subcatch,P.node,P.link)[i](t); s.ListBox1.clear()
        if not o: info(s,'There is no such object on the map')
        else:
            s.ListBox1.addItems([o.data[K.SUBCATCH_OUTLET_INDEX]] if i==0 else [l.id for l in P.links() if o in(l.n1,l.n2)] if i==1 else [o.n1.id,o.n2.id])
            if not show_on_map(s.app,o): info(s,['Subcatchment','Node','Link'][i]+' exists but is not on the map.')
        s.Edit1.setFocus(); s.Edit1.selectAll()
    def adj(s,it):
        i=s.ComboBox1.currentIndex(); P=s.app.proj; t=it.text(); j=[1 if P.node(t) else 0,2,1][i]; s.ComboBox1.setCurrentIndex(j); s.Edit1.setText(t); s.go()
def find_object(app): f=modeless(app,'find',lambda:FindForm(app)); corner(app,f); f.Edit1.setFocus()
class QueryForm(AForm):
    form='Dquery'
    def init(s):
        s.setWindowFlag(Qt.Tool); s.ComboBox1.addItems(['Subcatchments','Nodes','Links','LID Subcatchments','Inflow Nodes']); s.ComboBox3.addItems(['Below','Equal to','Above']); s.old=list(s.app.var); s.res=QLabel(s.Panel1); s.res.setGeometry(2,1,118,21); s.res.setAlignment(Qt.AlignCenter); s.ComboBox1.currentIndexChanged.connect(s.vars_); s.ComboBox2.currentIndexChanged.connect(lambda *_:s.res.clear()); s.Button1.clicked.connect(s.go); s.vars_()
    def vars_(s,*_):
        i=s.ComboBox1.currentIndex(); b=s.ComboBox2; b.clear(); b.addItems([var_name(i,v,s.app.proj) for v in range(1,n_vars(i,s.app.proj))] if i<3 else ['Any LIDs']+list(LID_LONG) if i==3 else ['Direct Inflow','DW Inflow','RDII Inflow','GW Inflow']); s.ComboBox3.setVisible(i<3); s.Edit1.setVisible(i<3); s.res.clear()
    def go(s):
        a=s.app; P=a.proj; i=s.ComboBox1.currentIndex(); j=s.ComboBox2.currentIndex(); r=s.ComboBox3.currentIndex(); t=s.Edit1.text().strip(); a.var=[0,0,0]
        if i<3:
            if not isnum(t): return s.Edit1.setFocus()
            q=float(t); a.var[i]=j+1; f=lambda:{k for k,v in a.values(i).items() if v is not None and (v<q if r==0 else abs(v-q)<=1e-6*max(1,abs(q)) if r==1 else v>q)}; k=i
        elif i==3:
            def f():
                T_=lambda n:next((x.extra['type'] for x in P[LID].values() if x.id==n),-1); return {c.id for c in P[SUBCATCH].values() if any(j==0 or T_(u[0])==j-1 for u in c.lids)}
            k=0
        else:
            f=lambda:{c.gw[1] for c in P[SUBCATCH].values() if c.gw and P.node(c.gw[1])} if j==3 else {n.id for n in P.nodes() if (n.dxf,n.dwf,n.rdii)[j]}; k=1
        a.query=(k,f); [c.setEnabled(False) for c in a.vbox]; a.canvas.sync_legends(); a.canvas.redraw(); s.count()
    def count(s): s.res.setText(f'{len(s.app.query[1]())} items found' if s.app.query else '')
    def closeEvent(s,e): s.done(0); e.accept()
    def done(s,r):
        a=s.app
        if a.forms.pop('query',None) is s:
            a.query=None; a.var=[v if v<n_vars(k,a.proj) else 0 for k,v in enumerate(s.old)]; [c.setEnabled(True) for c in a.vbox]; a.themes(); a.canvas.sync_legends(); a.canvas.redraw()
        super().done(r)
def query(app): corner(app,modeless(app,'query',lambda:QueryForm(app)))
# ================================================================ project data
class Summary(AForm):
    form='Dsummary'
    def init(s):
        P=s.P; n=lambda c:str(len(P[c])); o=P.options; N=list(P.nodes()); S=list(P[SUBCATCH].values()); R=[('Raingages',n(RAINGAGE)),('Subcatchments',n(SUBCATCH)),('Aquifers',n(AQUIFER)),('Snowpacks',n(SNOWPACK)),('RDII Hydrographs',n(HYDROGRAPH)),('Infiltration Model',o['INFILTRATION']),('Junction Nodes',n(JUNCTION)),('Outfall Nodes',n(OUTFALL)),('Divider Nodes',n(DIVIDER)),('Storage Nodes',n(STORAGE)),('Conduit Links',n(CONDUIT)),('Pump Links',n(PUMP)),('Orifice Links',n(ORIFICE)),('Weir Links',n(WEIR)),('Outlet Links',n(OUTLET)),('Flow Units',o['FLOW_UNITS']),('Flow Routing',o['FLOW_ROUTING']),('Control Rules',str(sum(l.strip().upper().startswith('RULE ') for l in P.controls))),('Pollutants',n(POLLUTANT)),('Land Uses',n(LANDUSE)),('Time Series Inflows',str(sum(bool(x.dxf) for x in N))),('Dry Weather Inflows',str(sum(bool(x.dwf) for x in N))),('Groundwater Inflows',str(sum(len(x.gw)>1 for x in S))),('RDII Inflows',str(sum(bool(x.rdii) for x in N))),('LID Controls',str(sum(len(x.lids) for x in S))),('Treatment Units',str(sum(bool(x.treat) for x in N)))]
        g=s.StringGrid1; g.setRowCount(len(R)); g.setColumnCount(2); g.horizontalHeader().hide(); g.verticalHeader().hide(); g.setEditTriggers(QAbstractItemView.NoEditTriggers); s.resize(340,430)
        for i,(a,b) in enumerate(R): g.setItem(i,0,QTableWidgetItem(' '+a)); g.setItem(i,1,QTableWidgetItem(b)); g.setRowHeight(i,20); g.item(i,0).setBackground(QColor('#f0f0f0'))
        QTimer.singleShot(0,lambda:(g.setColumnWidth(0,170),g.setColumnWidth(1,max(80,g.viewport().width()-170))))
def project_summary(app): Summary(app).exec()
def sections(text):
    D={}; k=None
    for l in text.split('\n'):
        if l.startswith('['): k=l.strip(); D[k]=[]
        elif k and l.strip(): D[k].append(l)
    return D
class ProjectData(AForm):
    form='Dproject'
    def init(s):
        s.D=sections(s.P.dumps()); s.resize(760,520); g=s.StringGrid1; g.hide(); s.e=QTableWidget(0,1); s.put('Panel1',s.e); s.e.setEditTriggers(QAbstractItemView.NoEditTriggers); s.e.verticalHeader().hide(); s.e.setStyleSheet('QTableWidget{font-family:"Courier New";font-size:12px} QHeaderView::section{font-family:"Courier New";font-size:12px}'); s.e.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter); s.e.verticalHeader().setDefaultSectionSize(20); s.ListBox1.currentTextChanged.connect(s.show_); s.ListBox1.addItems(list(s.D)); s.ListBox1.setCurrentRow(0); s.Panel2.setFixedWidth(150); s.body.relayout(); QTimer.singleShot(0,lambda:s.show_(s.ListBox1.currentItem().text()))
    def show_(s,t):
        L=s.D.get(t,[]); h=[l for l in L if l.startswith(';;') and '---' not in l]; R=[l for l in L if not l.startswith(';;')]; s.e.setRowCount(len(R)); s.e.setHorizontalHeaderLabels([h[0].replace(';;','  ',1) if h else ''])
        for i,l in enumerate(R): s.e.setItem(i,0,QTableWidgetItem(l))
        s.e.resizeColumnToContents(0); s.e.setColumnWidth(0,max(s.e.columnWidth(0)+12,s.e.viewport().width()))
def project_details(app): ProjectData(app).exec()
class Defaults(AForm):
    form='Ddefault'
    PF=[('Rain Gages',RAINGAGE),('Subcatchments',SUBCATCH),('Junctions',JUNCTION),('Outfalls',OUTFALL),('Dividers',DIVIDER),('Storage Units',STORAGE),('Conduits',CONDUIT),('Pumps',PUMP),('Regulators',ORIFICE)]
    SI=[K.SUBCATCH_AREA_INDEX,K.SUBCATCH_WIDTH_INDEX,K.SUBCATCH_SLOPE_INDEX,K.SUBCATCH_IMPERV_INDEX,K.SUBCATCH_IMPERV_N_INDEX,K.SUBCATCH_PERV_N_INDEX,K.SUBCATCH_IMPERV_DS_INDEX,K.SUBCATCH_PERV_DS_INDEX,K.SUBCATCH_PCTZERO_INDEX]
    MD={JUNCTION:K.JUNCTION_MAX_DEPTH_INDEX,DIVIDER:K.DIVIDER_MAX_DEPTH_INDEX,STORAGE:K.STORAGE_MAX_DEPTH_INDEX}; PA={JUNCTION:K.JUNCTION_PONDED_AREA_INDEX,DIVIDER:K.DIVIDER_PONDED_AREA_INDEX}
    RT=['Steady Flow','Kinematic Wave','Dynamic Wave']; RK=['STEADY','KINWAVE','DYNWAVE']; EQ=['Hazen-Williams','Darcy-Weisbach']
    def init(s):
        d=s.d=copy.deepcopy(s.P.defaults); o=s.P.options; s.op={k:o[k] for k in('FLOW_UNITS','LINK_OFFSETS','FLOW_ROUTING','FORCE_MAIN_EQUATION','INFILTRATION')}; c=d[CONDUIT]; s.con=list(c)
        s.v=[[d['prefix'].get(k,'') for _,k in s.PF]+[str(d.get('increment',1))],[d[SUBCATCH][i] for i in s.SI]+[s.op['INFILTRATION']],[d[JUNCTION][K.NODE_INVERT_INDEX],d[JUNCTION][s.MD[JUNCTION]],d[JUNCTION][s.PA[JUNCTION]],c[K.CONDUIT_LENGTH_INDEX],c[K.CONDUIT_SHAPE_INDEX],c[K.CONDUIT_ROUGHNESS_INDEX],s.op['FLOW_UNITS'],s.op['LINK_OFFSETS'],s.RT[s.RK.index(s.op['FLOW_ROUTING'])],s.EQ[s.op['FORCE_MAIN_EQUATION']=='D-W']]]
        s.props=[[P_(n,mask='emNoSpace') for n,_ in s.PF]+[P_('ID Increment',mask='emPosNumber')],[P_(n,mask='emPosNumber') for n in('Area','Width','% Slope','% Imperv','N-Imperv','N-Perv','Dstore-Imperv','Dstore-Perv','%Zero-Imperv')]+[P_('Infiltration Model','esButton')],
            [P_('Node Invert',mask='emNumber'),P_('Node Max. Depth',mask='emPosNumber'),P_('Node Ponded Area',mask='emNumber'),P_('Conduit Length',mask='emPosNumber'),P_('Conduit Geometry','esButton'),P_('Conduit Roughness',mask='emPosNumber'),P_('Flow Units','esComboList',lst=['CFS','GPM','MGD','CMS','LPS','MLD']),P_('Link Offsets','esComboList',lst=['DEPTH','ELEVATION']),P_('Routing Method','esComboList',lst=s.RT),P_('Force Main Equation','esComboList',lst=s.EQ)]]
        t=s.TabControl1; s.ed=PropEditor(t); s.ed.setGeometry(4,28,t.width()-8,t.height()-32); s.ed.ratio=.52; s.ed.button.connect(s.btn); s.t=-1; t.bar.currentChanged.connect(s.tab); s.tab(0)
    def keep(s):
        if s.t>=0: s.ed.commit(); s.v[s.t]=[str(x) for x in s.ed.vals]
    def tab(s,i): s.keep(); s.t=i; s.ed.load(s.props[i],s.v[i]); s.ed.setHorizontalHeaderLabels([['Object','ID Prefix'],['Property','Default Value'],['Option','Default Value']][i])
    def btn(s,r):
        if s.t==1:
            m=s.ed.vals[9]; f=InfilForm(s.app,Obj(SUBCATCH,'',[]),m,s.d['infil'][m],parent=s)
            if f.exec(): s.d['infil'][f.model]=list(f.data); s.ed.setValue(9,f.model)
        else:
            f=XsectForm(s.app,s.con,parent=s)
            if f.exec(): s.con=f.d; s.ed.setValue(4,f.d[K.CONDUIT_SHAPE_INDEX])
    def ok(s):
        s.keep(); d=s.d; a,b,c=s.v
        for (n,k),x in zip(s.PF,a): d['prefix'][k]=x[:6]
        d['prefix'][WEIR]=d['prefix'][OUTLET]=d['prefix'][ORIFICE]; d['increment']=max(1,int(num(a[9],1)))
        for i,x in zip(s.SI,b): d[SUBCATCH][i]=x
        for k in(JUNCTION,OUTFALL,DIVIDER,STORAGE): d[k][K.NODE_INVERT_INDEX]=c[0]
        for k,i in s.MD.items(): d[k][i]=c[1]
        for k,i in s.PA.items(): d[k][i]=c[2]
        for i in GEO: d[CONDUIT][i]=s.con[i]
        d[CONDUIT][K.CONDUIT_LENGTH_INDEX]=c[3]; d[CONDUIT][K.CONDUIT_ROUGHNESS_INDEX]=c[5]
        op={'INFILTRATION':b[9],'FLOW_UNITS':c[6],'LINK_OFFSETS':c[7],'FLOW_ROUTING':s.RK[s.RT.index(c[8])],'FORCE_MAIN_EQUATION':['H-W','D-W'][s.EQ.index(c[9])]}
        A=s.app; P=s.P; P.defaults=d
        if op['LINK_OFFSETS']!=P.options['LINK_OFFSETS']: A.set_offsets(op['LINK_OFFSETS'])
        if any(P.options[k]!=v for k,v in op.items()): P.options.update(op); A.touch()
        if s.CheckDefault.isChecked(): d['options']=op; A.defaults=copy.deepcopy(d); A.prefs['defaults']={str(k):({str(a):b for a,b in v.items()} if k=='prefix' else v) for k,v in d.items()}; A.save_prefs()
        s.accept()
def project_defaults(app):
    if Defaults(app).exec(): app.sync_status(); app._v={}; app.canvas.sync_legends(); app.canvas.redraw(); app.refresh_editor()
CALIB=['Subcatchment Runoff','Subcatchment Washoff','Node Water Depth','Link Flow Rate','Node Water Quality','Node Lateral Inflow','Node Flooding','Groundwater Flow','Groundwater Elevation','Snow Pack Depth','Link Flow Depth','Link Flow Velocity']
class CalibForm(AForm):
    form='Dcalib1'
    def init(s):
        s.f={i:s.app.calib.get(i,'') for i in range(1,13)}; g=s.g=s.StringGrid1; g.setColumnCount(2); g.setRowCount(12); g.setHorizontalHeaderLabels(['Calibration Variable','Name of Calibration File']); g.verticalHeader().hide(); g.setEditTriggers(QAbstractItemView.NoEditTriggers); g.setSelectionBehavior(QAbstractItemView.SelectRows)
        for b,i in((s.BtnBrowse,14),(s.BtnEdit,2),(s.BtnDelete,13)): b.setIcon(prj_icon(i))
        QTimer.singleShot(0,lambda:(g.setColumnWidth(0,180),g.setColumnWidth(1,g.viewport().width()-180))); s.show_(); g.setCurrentCell(0,1); s.BtnBrowse.clicked.connect(s.add); s.BtnEdit.clicked.connect(s.edit); s.BtnDelete.clicked.connect(lambda:(s.f.__setitem__(g.currentRow()+1,''),s.show_())); g.cellDoubleClicked.connect(lambda *_:s.add())
    def show_(s):
        for i in range(12): s.g.setItem(i,0,QTableWidgetItem(CALIB[i])); s.g.item(i,0).setBackground(QColor('#f0f0f0')); s.g.setItem(i,1,QTableWidgetItem(s.f[i+1])); s.g.setRowHeight(i,24)
    def add(s):
        p=s.app.open_name('Select a Calibration File','Data files (*.dat *.DAT *.txt);;All files (*)')
        if p: s.f[s.g.currentRow()+1]=p; s.show_()
    def edit(s):
        p=s.f[s.g.currentRow()+1]
        if p: QDesktopServices.openUrl(QUrl.fromLocalFile(p)) or subprocess.Popen(['open','-t',p])
    def ok(s): s.app.calib={k:v for k,v in s.f.items() if v}; s.accept()
def calibration(app): CalibForm(app).exec()
CIDX={SUB:{4:1,1:10,5:8,6:9},NODE:{0:3,3:6,5:7},LINK:{0:4,1:11,2:12}}
def calib_series(app,kind,id,v):
    """observed data for output variable v (GUI index) of an object: [(datetime,value)]"""
    r=app.res; off=max(0,v-QUAL[kind]) if kind<3 else 0
    if kind>2: return []
    i={SUB:2,NODE:5}.get(kind) if v>=QUAL[kind] else CIDX[kind].get(VARS[kind][v]['SourceIndex']); f=app.calib.get(i)
    if not f or not os.path.exists(f): return []
    t0=r.t0-dt.timedelta(seconds=r.step); on=False; R=[]
    for l in open(f,errors='replace'):
        t=l.split(';')[0].split()
        if len(t)==1: on=t[0]==id
        elif on and len(t)>2+off:
            try: h=sum(float(x)/60**k for k,x in enumerate(t[1].split(':'))); y=float(t[2+off])
            except ValueError: continue
            d=re.split('[/-]',t[0])
            try: x=dt.datetime(int(d[2]),int(d[0]),int(d[1])) if len(d)==3 else t0+dt.timedelta(days=float(t[0]))
            except (ValueError,IndexError): continue
            R.append((x+dt.timedelta(hours=h),y))
    return R
# ================================================================ preferences and add-on tools
class Prefs(AForm):
    form='Dprefers'
    PL=[('Blinking Map Highlighter','blink'),('Flyover Map Labeling','flyover'),('Confirm Deletions','confirm'),('Automatic Backup File','backup'),('Tab Delimited Project File','tabdelim'),('Report Elapsed Time by Default','reportbacks'),('Prompt to Save Results','saveresults'),('Show Welcome Screen at Startup','welcome'),('Clear Recent Project List','clearlist')]
    def init(s):
        p=s.app.prefs; s.c=[getattr(s,f'CheckBox{i}') for i in range(1,10)]
        for c,(t,k) in zip(s.c,s.PL): c.setText(t); c.resize(230,21); c.setChecked(bool(p.get(k)) if k!='clearlist' else False)
        s.Label5.hide(); s.StylesCombo.hide(); s.Label6.setText('Select number of decimal places for computed results:'); s.Label6.setWordWrap(True); s.dg=[list(x) for x in p['digits']]; s.B=[(s.SubcatchVarBox,s.SubcatchVarSpin,SUB),(s.NodeVarBox,s.NodeVarSpin,NODE),(s.LinkVarBox,s.LinkVarSpin,LINK)]
        for b,q,k in s.B:
            from .mapview import VARS_OUT; b.v=list(range(VARS_OUT[k],QUAL[k]+1)); b.addItems([var_name(k,v,s.P) if v<QUAL[k] else 'Quality' for v in b.v]); q.setRange(0,6); b.resize(130,24); f=lambda i,b=b,q=q,k=k:q.setValue(s.dg[k][min(b.v[i],len(s.dg[k])-1)]); b.currentIndexChanged.connect(f); f(0); q.valueChanged.connect(lambda n,b=b,k=k:s.dg[k].__setitem__(min(b.v[b.currentIndex()],len(s.dg[k])-1),n))
    def ok(s):
        p=s.app.prefs
        for c,(t,k) in zip(s.c,s.PL): p[k]=c.isChecked()
        if p['clearlist']: p['mru']=[]; p['clearlist']=False
        p['digits']=s.dg; s.app.save_prefs(); s.accept()
def preferences(app):
    if Prefs(app).exec(): app.canvas.redraw()
MACROS=['$PROJDIR','$SWMMDIR','$INPFILE','$RPTFILE','$OUTFILE','$RIFFILE']
class ToolProps(AForm):
    form='Dtools2'
    def init(s):
        t=s.t=dict(s.a[0] or {'name':'','exe':'','dir':'','params':'','disable':False,'update':False}); s.ToolNameEdit.setText(t['name']); s.ToolExeEdit.setText(t['exe']); s.ToolDirEdit.setText(t['dir']); s.ToolParamsEdit.setText(t['params']); s.DisableSWMMCheckBox.setChecked(t['disable']); s.UpdateSWMMCheckBox.setChecked(t['update']); s.UpdateSWMMCheckBox.setEnabled(t['disable']); s.DisableSWMMCheckBox.toggled.connect(s.UpdateSWMMCheckBox.setEnabled); s.MacrosListBox.setCurrentRow(0)
        s.FindProgBtn.clicked.connect(s.prog); s.FindDirBtn.clicked.connect(s.dir_); [b.setIcon(prj_icon(14)) for b in(s.FindProgBtn,s.FindDirBtn)]; s.AddMacroBtn1.clicked.connect(lambda:s.ToolDirEdit.insert(s.mac())); s.AddMacroBtn2.clicked.connect(lambda:s.ToolParamsEdit.insert(s.mac()+' ')); [b.setIcon(prj_icon(9)) for b in(s.AddMacroBtn1,s.AddMacroBtn2)]
    def mac(s): i=s.MacrosListBox.currentItem(); return i.text().split()[0] if i else ''
    def prog(s):
        p=QFileDialog.getOpenFileName(s,'Select a Program','/Applications','All files (*)')[0]
        if p: s.ToolExeEdit.setText(p)
    def dir_(s):
        p=QFileDialog.getExistingDirectory(s,'Select a Directory')
        if p: s.ToolDirEdit.setText(p)
    def ok(s):
        n=s.ToolNameEdit.text().strip(); x=s.ToolExeEdit.text().strip()
        if not n: return s.warn('Tool name field is blank.',s.ToolNameEdit)
        if n in s.a[1]: return s.warn('A tool with that name already exists.',s.ToolNameEdit)
        if not x: return s.warn('No program was specified.',s.ToolExeEdit)
        s.t=dict(name=n,exe=x,dir=s.ToolDirEdit.text().strip(),params=s.ToolParamsEdit.text().strip(),disable=s.DisableSWMMCheckBox.isChecked(),update=s.UpdateSWMMCheckBox.isChecked()); s.accept()
class ToolList(AForm):
    form='Dtools1'
    def init(s):
        s.L=s.app.prefs['tools']; b=s.ToolsListBox; s.show_(0); s.MoveUpBtn.setIcon(prj_icon(3)); s.MoveDownBtn.setIcon(prj_icon(4)); s.AddBtn.clicked.connect(lambda:s.edit(None)); s.EditBtn.clicked.connect(lambda:b.currentRow()>=0 and s.edit(b.currentRow())); b.itemDoubleClicked.connect(lambda *_:s.edit(b.currentRow())); s.DeleteBtn.clicked.connect(s.dele); s.MoveUpBtn.clicked.connect(lambda:s.mv(-1)); s.MoveDownBtn.clicked.connect(lambda:s.mv(1)); s.CloseBtn.clicked.connect(s.accept)
    def show_(s,i): b=s.ToolsListBox; b.clear(); b.addItems([t['name'] for t in s.L]); b.setCurrentRow(min(i,len(s.L)-1))
    def edit(s,i):
        f=ToolProps(s.app,s.L[i] if i is not None else None,[t['name'] for j,t in enumerate(s.L) if j!=i],parent=s)
        if f.exec():
            if i is None: s.L.append(f.t); i=len(s.L)-1
            else: s.L[i]=f.t
            s.show_(i)
    def dele(s):
        i=s.ToolsListBox.currentRow()
        if i>=0: s.L.pop(i); s.show_(i)
    def mv(s,d):
        i=s.ToolsListBox.currentRow(); j=i+d
        if i>=0 and 0<=j<len(s.L): s.L[i],s.L[j]=s.L[j],s.L[i]; s.show_(j)
def configure_tools(app): ToolList(app).exec(); app.save_prefs()
def run_tool(app,t):
    """start an add-on program with SWMM's macros expanded"""
    inp,rpt,out=(os.path.join(app.tmp,'tool.'+x) for x in('inp','rpt','out')); pd=os.path.dirname(app.proj.path) if app.proj.path else app.tmp
    if '$INPFILE' in t['params']: open(inp,'w',encoding='utf-8').write(app.proj.dumps())
    if '$RPTFILE' in t['params'] and app.rpt: shutil.copyfile(app.rpt,rpt)
    if '$OUTFILE' in t['params'] and app.res: shutil.copyfile(app.res.out,out)
    rif=next((f[2] for f in app.proj.files if f[1]=='RUNOFF'),''); M=dict(zip(MACROS,[pd,str(RES.parent),inp,rpt,out,rif]))
    def sub(x):
        for k,v in M.items(): x=re.sub(re.escape(k),lambda _:v,x,flags=re.I)
        return x
    try: args=[sub(x).strip('"') for x in shlex.split(t['params'].replace('\\','\\\\'))]
    except ValueError as e: return error(app,f'Tool parameters could not be read: {e}')
    exe=t['exe']; m0=[os.path.getmtime(f) if os.path.exists(f) else 0 for f in(inp,out)]
    if exe.rstrip('/').endswith('.app'): args=['-W','-n','-a',exe,'--args',*args]; exe='/usr/bin/open'
    if not os.path.exists(exe): return error(app,'Could not find program '+exe)
    p=QProcess(app); wd=sub(t['dir']); p.setWorkingDirectory(wd if os.path.isdir(wd) else pd); p.errorOccurred.connect(lambda e:e==QProcess.FailedToStart and error(app,'Could not run '+t['exe']))
    def fin(*_):
        app.setEnabled(True); p.deleteLater()
        if not t['update']: return
        m1=[os.path.getmtime(f) if os.path.exists(f) else 0 for f in(inp,out)]
        if m1[0]>m0[0]:
            try: P=Project(app.defaults); P.load(inp); P.path=app.proj.path; app.reset(); app.proj=P; app.changed=True; app.refresh_all()
            except (OSError,ValueError) as e: return error(app,f'The updated input file could not be read.\n{e}')
        if m1[1]>m0[1] and os.path.exists(rpt): app.close_views(); app.drop_results(); app.attach(rpt,out); app.set_results(); app.sync_status(); app.sync_menus()
    p.finished.connect(fin); p.start(exe,args)
    if t['disable'] and p.waitForStarted(3000): app.setEnabled(False)
# ================================================================ printing and copying
PAGE={'margins':[1.0,1.0,1.0,1.0],'header':'','hal':1,'footer':'SWMM 5.2','fal':0,'num':5,'landscape':False}
class PageSetup(QDialog):
    def __init__(s,app):
        super().__init__(app); s.app=app; s.setWindowTitle('Page Setup'); s.setFixedSize(370,300); p=s.p={**PAGE,**app.prefs.get('page',{})}; t=QTabWidget(); L=QVBoxLayout(s); L.addWidget(t); a=QWidget(); G=QGridLayout(a); s.m=[]
        for i,n in enumerate(('Left','Right','Top','Bottom')): q=QDoubleSpinBox(); q.setRange(0,4); q.setSingleStep(.25); q.setValue(p['margins'][i]); s.m.append(q); G.addWidget(QLabel(n+' (inches)'),i,0); G.addWidget(q,i,1)
        s.ls=QCheckBox('Landscape orientation'); s.ls.setChecked(p['landscape']); G.addWidget(s.ls,4,0,1,2); t.addTab(a,'Margins'); b=QWidget(); G=QGridLayout(b); G.addWidget(QLabel('Header'),0,0); s.h=QLineEdit(p['header']); G.addWidget(s.h,0,1); s.ha=QComboBox(); s.ha.addItems(['Left','Center','Right']); s.ha.setCurrentIndex(p['hal']); G.addWidget(s.ha,0,2); G.addWidget(QLabel('Footer'),1,0); s.f=QLineEdit(p['footer']); G.addWidget(s.f,1,1); s.fa=QComboBox(); s.fa.addItems(['Left','Center','Right']); s.fa.setCurrentIndex(p['fal']); G.addWidget(s.fa,1,2)
        s.n=QComboBox(); s.n.addItems(['None','Upper Left','Upper Center','Upper Right','Lower Left','Lower Right']); s.n.setCurrentIndex(p['num']); G.addWidget(QLabel('Page Numbers'),2,0); G.addWidget(s.n,2,1); G.setRowStretch(3,1); t.addTab(b,'Headers/Footers'); H=QHBoxLayout(); H.addStretch(); L.addLayout(H)
        for x,f in(('OK',s.ok),('Cancel',s.reject)): q=QPushButton(x); q.setFixedSize(75,25); q.clicked.connect(f); H.addWidget(q)
    def ok(s): s.app.prefs['page']={'margins':[q.value() for q in s.m],'header':s.h.text(),'hal':s.ha.currentIndex(),'footer':s.f.text(),'fal':s.fa.currentIndex(),'num':s.n.currentIndex(),'landscape':s.ls.isChecked()}; s.app.save_prefs(); s.accept()
def page_setup(app): PageSetup(app).exec()
AL=[Qt.AlignLeft,Qt.AlignHCenter,Qt.AlignRight]
def draw_map(canvas,p,rect):
    """paint the study area map with its visible legends into rect"""
    k=min(rect.width()/canvas.width(),rect.height()/canvas.height()); p.save(); p.translate(rect.x()+(rect.width()-canvas.width()*k)/2,rect.y()); p.scale(k,k); p.setClipRect(canvas.rect()); canvas.draw(p); p.setRenderHint(QPainter.Antialiasing,False)
    for l in(*canvas.leg,canvas.tleg):
        if l.isVisibleTo(canvas): p.save(); p.translate(l.pos()); l.render(p,l.rect().topLeft(),QRegion(l.rect()),QWidget.DrawWindowBackground); p.restore()
    p.restore()
def printer(app):
    from PySide6.QtPrintSupport import QPrinter
    P={**PAGE,**app.prefs.get('page',{})}; q=QPrinter(QPrinter.HighResolution); m=P['margins']; q.setPageMargins(QMarginsF(m[0],m[2],m[1],m[3]),QPageLayout.Inch); q.setPageOrientation(QPageLayout.Landscape if P['landscape'] else QPageLayout.Portrait); return q,P
def do_print(app,job,preview=False,parent=None):
    """job: ('paint', function(painter, rect)) or ('html', text)"""
    from PySide6.QtPrintSupport import QPrintDialog, QPrintPreviewDialog
    pr,P=printer(app)
    def go(q):
        p=QPainter(q); d=q.resolution()/96; full=QRectF(0,0,q.pageRect(q.Unit.DevicePixel).width()/d,q.pageRect(q.Unit.DevicePixel).height()/d); p.scale(d,d); body=full.adjusted(0,26,0,-26); n=1; doc=None
        if job[0]=='html': doc=QTextDocument(); doc.setDefaultFont(QFont('Courier New',7)); doc.setHtml(job[1]); doc.documentLayout().setPaintDevice(None); doc.setPageSize(body.size()); n=doc.pageCount()
        for i in range(n):
            if i: q.newPage()
            f=QFont('Arial'); f.setPixelSize(13); f.setBold(True); p.setFont(f); p.setPen(Qt.black); P['header'] and p.drawText(QRectF(0,0,full.width(),20),AL[P['hal']]|Qt.AlignVCenter,P['header']); f.setBold(False); f.setPixelSize(11); p.setFont(f); b=QRectF(0,full.height()-20,full.width(),20); P['footer'] and p.drawText(b,AL[P['fal']]|Qt.AlignVCenter,P['footer'])
            if P['num']: p.drawText(QRectF(0,0,full.width(),20) if P['num']<4 else b,{1:AL[0],2:AL[1],3:AL[2],4:AL[0],5:AL[2]}[P['num']]|Qt.AlignVCenter,f'Page {i+1}')
            p.save(); p.setClipRect(body)
            if doc: p.translate(body.x(),body.y()-i*body.height()); doc.drawContents(p,QRectF(0,i*body.height(),body.width(),body.height()))
            else: job[1](p,body)
            p.restore()
        p.end()
    if preview: f=QPrintPreviewDialog(pr,parent or app); f.setWindowTitle('Print Preview'); f.resize(900,700); f.paintRequested.connect(go); f.exec()
    else:
        f=QPrintDialog(pr,parent or app)
        if f.exec(): go(pr)
def job_for(app,v): return ('paint',lambda p,r:draw_map(app.canvas,p,r)) if v is app.mapform else v.print_job()
def print_view(app,preview=False): do_print(app,job_for(app,app.view()),preview)
def chart_job(c): return 'paint',lambda p,r:c.render_to(p,QRectF(r.x(),r.y(),r.width(),min(r.height(),r.width()*max(.45,c.height()/max(1,c.width())))))
def print_widget(app,w,parent=None): do_print(app,chart_job(w),False,parent)
def save_pdf(path,size,paint):
    w=QPdfWriter(path); w.setResolution(300); w.setPageSize(QPageSize(QSize(size.width(),size.height())*.75,'chart')); w.setPageMargins(QMarginsF(0,0,0,0)); p=QPainter(w); k=300/96; p.scale(k,k); paint(p,QRectF(0,0,size.width(),size.height())); p.end()
class CopyForm(AForm):
    form='Dcopy'
    def init(s):
        what,text=s.a[0],s.a[1]; s.setWindowTitle('Copy '+what); s.DestGroup.setItemIndex(0); s.FormatGroup.setItems(['Bitmap','Vector (PDF)','Data (Text)']); s.FormatGroup.place();  s.FormatGroup.setItemIndex(2 if text else 0)
        if text: [b.setEnabled(False) for b in s.FormatGroup.btn[:2]]
def copy_out(app,what,size,paint,text,parent=None):
    f=CopyForm(app,what,paint is None,parent=parent)
    if not f.exec(): return
    file=f.DestGroup.itemIndex()==1; k=f.FormatGroup.itemIndex(); path=None
    if file:
        path=(app.save_name('Copy to File',['PNG image (*.png);;JPEG image (*.jpg);;Bitmap (*.bmp)','PDF file (*.pdf)','Text files (*.txt);;All files (*)'][k],what.replace(' ','_')+['.png','.pdf','.txt'][k]))
        if not path: return
    if k==0:
        im=QImage(size*2,QImage.Format_RGB32); im.setDevicePixelRatio(2); im.fill(Qt.white); p=QPainter(im); paint(p,QRectF(0,0,size.width(),size.height())); p.end()
        if not file: QApplication.clipboard().setImage(im)
        elif not im.save(path): error(app,'Could not write '+path)
    elif k==1:
        q=path or os.path.join(app.tmp,'clip.pdf'); save_pdf(q,size,paint)
        if not file: m=QMimeData(); m.setData('application/pdf',open(q,'rb').read()); m.setUrls([QUrl.fromLocalFile(q)]); QApplication.clipboard().setMimeData(m)
    else:
        t=text()
        if not file: QApplication.clipboard().setText(t)
        else:
            try: open(path,'w',encoding='utf-8').write(t)
            except OSError as e: error(app,str(e))
def copy_chart(app,c,parent=None): copy_out(app,'Graph',c.size(),c.render_to,c.table_text,parent)
MAPSEC=['[MAP]','[COORDINATES]','[VERTICES]','[POLYGONS]','[SYMBOLS]','[LABELS]','[BACKDROP]']
def map_text(app): D={k.upper():v for k,v in sections(app.proj.dumps()).items()}; return '\n\n'.join('\n'.join([k]+D[k]) for k in MAPSEC if k in D)+'\n'
def copy_to(app):
    v=app.view()
    if v is app.mapform: copy_out(app,'Map',app.canvas.size(),lambda p,r:draw_map(app.canvas,p,r),lambda:map_text(app))
    elif hasattr(v,'chart'): copy_chart(app,v.chart)
    elif hasattr(v,'copy_text'): copy_out(app,v.windowTitle().split(' - ')[0],None,None,v.copy_text)
# ================================================================ map export, hot start, file combine
class MapExport(AForm):
    form='Dmapexp'
    def init(s): s.RadioButton2.setText('Vector PDF File (.pdf)'); s.RadioButton1.setChecked(True); s.RadioGroup1.setItemIndex(0); s.RadioButton3.toggled.connect(s.RadioGroup1.setEnabled); s.RadioGroup1.setEnabled(False)
def dxf(app,how):
    P=app.proj; c=app.canvas; d=P.dims; r=max(d[2]-d[0],d[3]-d[1])/200; L=['0','SECTION','2','HEADER','9','$EXTMIN','10',f'{d[0]}','20',f'{d[1]}','9','$EXTMAX','10',f'{d[2]}','20',f'{d[3]}','0','ENDSEC','0','SECTION','2','ENTITIES']; w=lambda *t:L.extend(map(str,t))
    def poly(lay,pts,closed=0):
        w(0,'POLYLINE',8,lay,66,1,70,closed,10,0,20,0,30,0)
        for x,y in pts: w(0,'VERTEX',8,lay,10,x,20,y,30,0)
        w(0,'SEQEND',8,lay)
    def disc(lay,x,y,h):
        if h==0: w(0,'CIRCLE',8,lay,10,x,20,y,30,0,40,r/2)
        elif h==1: w(0,'POLYLINE',8,lay,66,1,70,1,40,r/2,41,r/2,10,0,20,0,30,0); [w(0,'VERTEX',8,lay,10,x+q*r/4,20,y,30,0,42,1) for q in(-1,1)]; w(0,'SEQEND',8,lay)
        else: w(0,'SOLID',8,lay,10,x-r/2,20,y-r/2,30,0,11,x+r/2,21,y-r/2,31,0,12,x-r/2,22,y+r/2,32,0,13,x+r/2,23,y+r/2,33,0)
    text=lambda lay,x,y,t,h=r:w(0,'TEXT',8,lay,10,x,20,y,30,0,40,h,1,t)
    for o in P[SUBCATCH].values():
        if len(o.verts)>2: poly('SUBCATCHMENTS',o.verts,1)
        z=P.centroid(o); z and text('SUBCATCH_ID',*z,o.id)
    for o in P.links():
        if o.n1 and o.n2 and o.n1.x is not None and o.n2.x is not None: q=[(o.n1.x,o.n1.y),*o.verts,(o.n2.x,o.n2.y)]; poly({CONDUIT:'CONDUITS',PUMP:'PUMPS'}.get(o.cat,'REGULATORS'),q); a,b=q[(len(q)-1)//2],q[(len(q)-1)//2+1]; text('LINK_ID',(a[0]+b[0])/2,(a[1]+b[1])/2,o.id)
    for o in P.nodes():
        if o.x is not None: disc({JUNCTION:'JUNCTIONS',OUTFALL:'OUTFALLS',DIVIDER:'DIVIDERS',STORAGE:'STORAGE'}[o.cat],o.x,o.y,how if o.cat==JUNCTION else 2); text('NODE_ID',o.x+r,o.y+r/2,o.id)
    for o in P[RAINGAGE].values():
        if o.x is not None: disc('RAINGAGES',o.x,o.y,0); text('GAGE_ID',o.x+r,o.y,o.id)
    for o in P[MAPLABEL].values(): text('LABELS',o.x,o.y-r,o.extra['text'],r*1.3)
    w(0,'ENDSEC',0,'EOF'); return '\n'.join(L)+'\n'
def export_map(app):
    f=MapExport(app)
    if not f.exec(): return
    k=next(i for i,b in enumerate((f.RadioButton1,f.RadioButton2,f.RadioButton3)) if b.isChecked()); e=('.map','.pdf','.dxf')[k]; p=app.save_name('Save Map As',('Text files (*.map)','PDF files (*.pdf)','DXF files (*.dxf)')[k],os.path.splitext(os.path.basename(app.proj.path or 'map'))[0]+e)
    if not p: return
    if k==1: return save_pdf(p,app.canvas.size(),lambda q,r:draw_map(app.canvas,q,r))
    try: open(p,'w',encoding='utf-8').write(map_text(app) if k==0 else dxf(app,f.RadioGroup1.itemIndex()))
    except OSError as x: error(app,str(x))
def gui_var(k,src): from .mapview import VARS_OUT; return next(v for v in range(VARS_OUT[k],QUAL[k]) if VARS[k][v]['SourceIndex']==src)
def hotstart(app,path):
    """SWMM5-HOTSTART2 file with the state at the current map time (Uexport.SaveHotstartFile)"""
    P=app.proj; r=app.res; t=app.period; u=['CFS','GPM','MGD','CMS','LPS','MLD'].index(P.options['FLOW_UNITS']); q=(1.0,448.831,0.64632,0.02832,28.317,2.4466)[u]; l=.3048 if u>2 else 1; N=len(P[POLLUTANT]); nq=0 if P.options['IGNORE_QUALITY']=='YES' else N; F=[]
    val=lambda k,o,s,d=0.:r.value(k,o.id,gui_var(k,s),t) if r.has(k,o.id) else d; ql=lambda k,o:[r.value(k,o.id,QUAL[k]+i,t) if i<nq and r.has(k,o.id) else 0. for i in range(N)]
    for o in P[SUBCATCH].values(): F+=[val(SUB,o,7),val(SUB,o,6)/l]
    for o in P.nodes(): F+=[val(NODE,o,0)/l,val(NODE,o,3)/q]+ql(NODE,o)+[0.]*N
    for o in P.links(): F+=[val(LINK,o,0)/q,val(LINK,o,1)/l,val(LINK,o,4,1.)]+ql(LINK,o)
    with open(path,'wb') as f: f.write(b'SWMM5-HOTSTART2'+struct.pack('<5i',len(P[SUBCATCH]),len(list(P.nodes())),len(list(P.links())),N,u)+struct.pack(f'<{len(F)}f',*F))
def export_hotstart(app):
    if not app.res: return
    p=app.save_name('Save Results to Hot Start File','Hot start files (*.hsf);;All files (*)','results.hsf')
    if p:
        try: hotstart(app,p)
        except OSError as e: error(app,f'I/O error writing to hotstart file.\n{e}')
def read_iface(path,i):
    L=[l.rstrip('\r\n') for l in open(path,errors='replace')]; bad=ValueError(f'File {i} has incorrect format.')
    try:
        if not L[0].startswith('SWMM5'): raise bad
        st=int(L[2].split()[0]); n=int(L[3].split()[0]); pr=[(l.split()+[''])[:2] for l in L[4:4+n]]; m=int(L[4+n].split()[0]); nd=[l.strip() for l in L[5+n:5+n+m]]; R={}
        for l in L[6+n+m:]:
            t=l.split()
            if len(t)>=7+n: R.setdefault(dt.datetime(*map(int,t[1:7])),{})[t[0]]=[float(x) for x in t[7:7+n]]
    except (ValueError,IndexError): raise bad
    if not pr or pr[0][0].upper()!='FLOW': raise ValueError(f'Flow is not first parameter on File {i}')
    return st,pr,nd,R
def combine_files(a,b,out,title):
    """merge two routing interface files: flows add, concentrations mix by flow"""
    A,B=read_iface(a,1),read_iface(b,2); pr=[list(x) for x in A[1]]; ix=[]
    for n,u in B[1]:
        j=next((i for i,p in enumerate(pr) if p[0].upper()==n.upper()),-1)
        if j<0: pr.append([n,u]); j=len(pr)-1
        elif pr[j][1].upper()!=u.upper(): raise ValueError(f'{n} units differ on Files 1 and 2.')
        ix.append(j)
    nodes=A[2]+[n for n in B[2] if n not in A[2]]; p,s=(A,B) if A[0]<=B[0] else (B,A); pi,si=(range(len(A[1])),ix) if p is A else (ix,range(len(A[1]))); T2=sorted(s[3]); L=['SWMM5 Interface File',title,str(p[0]),str(len(pr))]+[' '.join(x) for x in pr]+[str(len(nodes))]+nodes+['Node             Year Mon Day Hr  Min Sec Flow']; import bisect; cnt=0
    def second(t):
        if not T2 or t<T2[0] or t>T2[-1]: return {}
        i=bisect.bisect_left(T2,t)
        if T2[i]==t: return s[3][t]
        t0,t1=T2[i-1],T2[i]; f=(t-t0)/(t1-t0); return {n:[(1-f)*x+f*y for x,y in zip(s[3][t0].get(n,[0]*len(s[1])),v)] for n,v in s[3][t1].items()}
    def alldates():
        P=set(p[3]); lo,hi=(min(P),max(P)) if P else (dt.datetime.max,dt.datetime.min); return sorted(P|{t for t in T2 if t<lo or t>hi})
    for t in alldates():
        V={n:[0.]*len(pr) for n in nodes}
        for D,I in((p[3].get(t,{}),pi),(second(t),si)):
            for n,v in D.items():
                if n not in V: continue
                V[n][0]+=v[0]
                for k,x in list(zip(I,v))[1:]: V[n][k]+=abs(v[0])*x
        for n in nodes: q=abs(V[n][0]); L.append(f'{n:<16} {t:%Y %m  %d  %H  %M  %S} '+' '.join(f'{x:<10.6f}' for x in [V[n][0]]+[x/q if q>1e-6 else 0. for x in V[n][1:]])); 
        cnt+=1
    if not cnt: raise ValueError('There are no dates in the files.')
    open(out,'w').write('\n'.join(L)+'\n'); return cnt
class Combine(AForm):
    form='Dcombine'
    def init(s):
        g=s.g=s.StringGrid1; g.setRowCount(4); g.setColumnCount(2); g.horizontalHeader().hide(); g.verticalHeader().hide(); s.Label1.setText('This utility will combine the contents of Routing Interface File 1 with those of Routing Interface File 2 and save the results to Interface File 3.'); s.Label1.setWordWrap(True); s.SpeedButton1.setIcon(prj_icon(14))
        for i,t in enumerate(('Interface File 1','Interface File 2','Interface File 3','Description')): it=QTableWidgetItem(t); it.setFlags(Qt.ItemIsEnabled); it.setBackground(QColor('#f0f0f0')); g.setItem(i,0,it); g.setItem(i,1,QTableWidgetItem('')); g.setRowHeight(i,25)
        g.setEditTriggers(QAbstractItemView.AllEditTriggers); QTimer.singleShot(0,lambda:(g.setColumnWidth(0,120),g.setColumnWidth(1,g.viewport().width()-120))); g.setCurrentCell(0,1); g.currentCellChanged.connect(lambda r,*_:s.SpeedButton1.setEnabled(r<3)); s.SpeedButton1.clicked.connect(s.br); s.BtnCombine.clicked.connect(s.go)
    def br(s):
        r=s.g.currentRow(); p=s.app.save_name('Save Combined File to','Text files (*.txt);;All files (*)','combined.txt') if r==2 else s.app.open_name(f'Select File {r+1}','Text files (*.txt);;All files (*)')
        if p: s.g.item(r,1).setText(p)
    def go(s):
        s.g.setCurrentCell(3,0); a,b,c,t=(s.g.item(i,1).text().strip() for i in range(4))
        m='File 1 does not exist.' if not os.path.isfile(a) else 'File 2 does not exist.' if not os.path.isfile(b) else 'No name supplied for combined file.' if not c else 'Files 1 and 2 are the same file.' if a==b else 'Combined file cannot have same name as File 1.' if a==c else 'Combined file cannot have same name as File 2.' if b==c else ''
        if m: return error(s,m)
        s.Label2.show(); QApplication.setOverrideCursor(Qt.WaitCursor); QApplication.processEvents()
        try: n=combine_files(a,b,c,t); m=''
        except (OSError,ValueError) as e: m=str(e)
        QApplication.restoreOverrideCursor(); s.Label2.hide()
        if m: return error(s,m)
        info(s,f'{n} time periods were written to the combined file.'); s.accept()
def combine(app): Combine(app).exec()
# ================================================================ welcome and about
SAMPLES=[('Site Drainage Model','Site_Drainage.inp'),('All Element Types','All_Elements.inp')]
class Welcome(AForm):
    form='Dwelcome'
    def init(s):
        s.act=None; s.setWindowTitle('Welcome'); s.setFixedSize(558,572); g=[QIcon(pix(f'Dwelcome_ImageCollection1_{i}_0.png')) for i in range(4)]; R=[p for p in s.app.prefs['mru'] if os.path.exists(p)][:8]; s.CloseButton.setText('✕'); s.CloseButton.clicked.connect(s.reject); s.ShowStartPageCB.setChecked(s.app.prefs.get('welcome',True)); s.ShowStartPageCB.toggled.connect(lambda v:s.app.prefs.__setitem__('welcome',v))
        for L,items in((s.GetStartedListView,[('Tutorial',2,'tut'),("User's Guide",2,'help')]),(s.DevelopListView,[('Start a New Project',0,'new'),('Open an Existing Project',1,'open')]),(s.SamplesListView,[(n,1,RES/'samples'/f) for n,f in SAMPLES]),(s.ProjectsListView,[(os.path.basename(p),3,p) for p in R])):
            L.setFrameShape(QFrame.NoFrame); L.setStyleSheet('QListWidget{border:0;background:transparent} QListWidget::item{height:38px} QListWidget::item:hover{background:#e5f1fb}'); L.setIconSize(QSize(28,28)); L.setCursor(Qt.PointingHandCursor)
            for t,i,k in items: it=QListWidgetItem(g[i],t); it.setData(Qt.UserRole,str(k)); it.setToolTip(str(k) if i==3 else ''); L.addItem(it)
            L.itemClicked.connect(lambda it:(setattr(s,'act',it.data(Qt.UserRole)),s.accept()))
        s.ProjectsListView.setVisible(bool(R)); s.Label1.setVisible(not R); s.Label1.move(300,253); c=s.reg.get('ClearProjectsLinkLabel') or QLabel(s.Panel1); c.setText('<a href="#">Clear recent project list</a>'); c.setGeometry(299,538,160,19); c.setVisible(bool(R)); s.clr=c; c.linkActivated.connect(s.clear)
    def clear(s): s.app.prefs['mru']=[]; s.ProjectsListView.clear(); s.ProjectsListView.hide(); s.Label1.show(); s.clr.hide()
def welcome(app):
    f=Welcome(app); r=f.exec(); app.save_prefs()
    if not r or not f.act: return
    k=f.act
    if k=='tut': app.on_MnuIntroTutorial()
    elif k=='help': app.on_MnuHelpTopics()
    elif k=='new': app.on_MnuNew()
    elif k=='open': app.on_MnuOpen()
    elif app.can_close():
        if k.startswith(str(RES)):                       # samples open as an unsaved copy
            if app.open_file(k): app.proj.path=None; app.prefs['mru']=[p for p in app.prefs['mru'] if p!=k]; app.save_prefs(); app.title()
        else: app.open_file(k)
class About(AForm):
    form='Dabout'
    def init(s):
        from .mainwin import APP,VERSION
        s.setWindowTitle('About '+APP); C=T.get('x') or {}; s.Image1.clear(); s.Image1.setPixmap(QPixmap(str(IMG/'appicon.png')).scaled(72,72,Qt.KeepAspectRatio,Qt.SmoothTransformation)); s.Label4.setText(f'{APP}\nStorm Water Management Model'); s.Label4.setAlignment(Qt.AlignCenter); s.Label4.setStyleSheet('font-size:18px;font-weight:bold;color:#1f4e79')
        s.Label5.setText('Independent macOS port of the public domain EPA SWMM 5.2.4 source code.'); s.Label1.setText('Not produced, endorsed or supported by the U.S. EPA.'); s.Label2.setText('Uses the original SWMM 5.2.4 engine; interface rewritten in Python/Qt.'); [l.adjustSize() for l in(s.Label5,s.Label1,s.Label2)]; s.Label3.setText('Release '+VERSION); s.Label3.adjustSize(); s.Label3.move(430,343); s.Label6.setText('64-bit Edition'); s.Label6.adjustSize(); s.Label6.move(430,326); l=s.reg.get('LinkLabel1'); l and l.hide()
        s.Memo2.setPlainText(DESC); s.Memo1.setPlainText(DISC)
        if not s.Button1.receivers('2clicked()'): s.Button1.clicked.connect(s.accept)
DESC='''The EPA Storm Water Management Model (SWMM) is a dynamic rainfall-runoff-routing simulation model used for single event or long-term (continuous) simulation of runoff quantity and quality from primarily urban areas. The runoff component of SWMM operates on a collection of subcatchment areas that receive precipitation and generate runoff and pollutant loads. The routing portion of SWMM transports this runoff through a system of pipes, channels, storage/treatment devices, pumps, and regulators. SWMM tracks the quantity and quality of runoff generated within each subcatchment, and the flow rate, flow depth, and quality of water in each pipe and channel during a simulation period comprised of multiple time steps.

EPA SWMM is public domain software that may be freely copied and distributed.'''
DISC='''This software is provided on an "as-is" basis. No representations or warranties of any kind are made, express or implied, including, without limitation, warranties of merchantability or fitness for a particular purpose. The user is solely responsible for the selection, use, efficiency and suitability of the software product. Any person who uses this product does so at their sole risk.

The computational engine is the original EPA SWMM 5.2.4 source code, compiled for macOS without changes. This user interface is an independent work based on the layout of the original program; the U.S. EPA has not reviewed it and has no responsibility for it.'''
def about(app): About(app).exec()

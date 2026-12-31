"""Dialogs that choose what to put in a graph, table, profile plot or statistics report. They are modeless so objects can be picked on the map."""
from PySide6.QtCore import Qt; from PySide6.QtWidgets import *
from .dialogs import AForm
from .dfm import prj_icon
from .project import *
from .results import SUB,NODE,LINK,SYS,VARS,QUAL,OUT1,var_name,n_vars
from .stats import Stats, groups, CHOICES
from . import views, tools
CATS=['Subcatchments','Nodes','Links','System']; ONE=['Subcatchment','Node','Link','System']; NEED=['Must select a subcatchment.','Must select a node.','Must select a link.']
def kind_of(o): return SUB if o.cat==SUBCATCH else NODE if o.cat in NODE_CATS else LINK if o.cat in LINK_CATS else None
def outvars(app,k):
    """[(variable index, name)] of the computed variables of an object category"""
    if k==SYS: return [(i,var_name(SYS,i,app.proj)) for i in range(15)]
    n=QUAL[k]+len(app.res.pollut) if app.res else n_vars(k,app.proj); return [(i,var_name(k,i,app.proj)) for i in range(OUT1[k],n)]
def find(app,k,id):
    P=app.proj; id=id.strip(); o=P.find_node(id) if k==NODE else P.find_link(id) if k==LINK else P.find([SUBCATCH],id); return o
def add(app,w,size=(560,400),ic=None): app.addview(w,size,ic)
class Sel(AForm):
    """common parts of the selection dialogs"""
    def __init__(s,*a,**k): super().__init__(*a,**k); s.setWindowFlag(Qt.Tool)             # stays in front of the map while objects are clicked there
    def hideEvent(s,e): super().hideEvent(e); s.app.isVisible() and not s.app.isMinimized() and s.app.activateWindow()   # the keyboard goes back to the main window
    def ok(s): pass                                   # the OK buttons are wired explicitly
    def dates(s,a,b):
        L=[f'{d:%m/%d/%Y}' for d in s.app._dates]
        for c in(a,b): c.clear(); c.addItems(L)
        a.setCurrentIndex(0); b.setCurrentIndex(len(L)-1)
    def current(s,k,msg=True):
        o=s.app.cur
        if o is None or kind_of(o)!=k: return msg and s.warn(NEED[k]) or None
        if not s.app.res.has(k,o.id): QMessageBox.information(s,'SWMM','There are no results available for this object.'); return None
        return o
    def move_item(s,L,d):
        i=L.currentRow(); j=i+d
        if i>=0 and 0<=j<L.count(): L.insertItem(j,L.takeItem(i)); L.setCurrentRow(j)
    def icons(s,**k): [s.reg[n].setIcon(prj_icon(i)) for n,i in k.items()]
def elapsed(app): return bool(app.prefs.get('reportbacks',True))
# ================================================================ time series graph
class TimePlot(Sel):
    form='Dtimeplot'; saved=None
    def init(s):
        s.icons(BtnAdd=9,BtnEdit=2,BtnDelete=10,BtnMoveUp=11,BtnMoveDown=12); s.items=[]; s.idx=0; s.ObjTypeCombo.addItems(ONE); s.PageControl1.setCurrentIndex(0); s.ObjTypeCombo.currentIndexChanged.connect(s.vars); s.vars(0); s.LeftAxisBtn.setChecked(True); s.LegendLabelEdit.setMaxLength(60)
        s.OkBtn.clicked.connect(s.accept_all); s.CancelBtn1.clicked.connect(s.hide); s.CancelBtn2.clicked.connect(lambda:s.page(0)); s.AcceptBtn.clicked.connect(s.take); s.BtnAdd.clicked.connect(s.new); s.BtnEdit.clicked.connect(s.edit); s.BtnDelete.clicked.connect(s.delete); s.BtnMoveUp.clicked.connect(lambda:s.mv(-1)); s.BtnMoveDown.clicked.connect(lambda:s.mv(1)); s.SeriesListBox.itemDoubleClicked.connect(lambda _:s.edit()); s.ref()
    def restart(s):
        s.dates(s.StartDateCombo1,s.EndDateCombo1); (s.ElapsedTimeBtn if elapsed(s.app) else s.DateTimeBtn).setChecked(True); s.page(0); s.vars(s.ObjTypeCombo.currentIndex()); L=s.SeriesListBox; keep=[i for i in s.items if s.app.res.has(i['kind'],i['id'])]; s.items=keep; L.clear(); L.addItems([s.label(i) for i in keep]); s.ref()
    def page(s,i): s.PageControl1.setCurrentIndex(i); s.setWindowTitle(['Time Series Plot Selection','Data Series Selection'][i])
    def vars(s,k): t=s.VariableCombo.currentText(); s.V=outvars(s.app,k); s.VariableCombo.clear(); s.VariableCombo.addItems([n for _,n in s.V]); s.VariableCombo.setCurrentIndex(max(0,s.VariableCombo.findText(t))); on=k!=SYS; s.ObjNameEdit.setEnabled(on); s.ObjNameLabel.setEnabled(on); on or s.ObjNameEdit.clear()
    def ref(s):
        n=s.SeriesListBox.count()
        for b in(s.BtnEdit,s.BtnDelete,s.BtnMoveUp,s.BtnMoveDown,s.OkBtn): b.setEnabled(n>0)
        s.BtnAdd.setEnabled(n<6)
    def object_selected(s,o):
        k=kind_of(o)
        if s.PageControl1.currentIndex()==1 and k is not None: s.ObjTypeCombo.setCurrentIndex(k); s.ObjNameEdit.setText(o.id)
    def new(s):
        s.ObjNameEdit.clear(); s.LegendLabelEdit.clear(); s.LeftAxisBtn.setChecked(True); s.idx=len(s.items); s.page(1)
        if s.app.cur is not None: s.object_selected(s.app.cur)
    def edit(s):
        s.idx=s.SeriesListBox.currentRow()
        if s.idx<0: return
        i=s.items[s.idx]; s.ObjTypeCombo.setCurrentIndex(i['kind']); s.ObjNameEdit.setText(i['id']); s.VariableCombo.setCurrentIndex(next((j for j,(v,_) in enumerate(s.V) if v==i['v']),0)); s.LegendLabelEdit.setText(i['legend']); (s.RightAxisBtn if i['right'] else s.LeftAxisBtn).setChecked(True); s.page(1)
    def label(s,i): return i['legend'] or ' '.join(x for x in(ONE[i['kind']],i['id'],var_name(i['kind'],i['v'],s.app.proj)) if x)
    def take(s):
        k=s.ObjTypeCombo.currentIndex(); id=''
        if k!=SYS:
            o=find(s.app,k,s.ObjNameEdit.text())
            if not o: return s.warn('There is no such object in your project.',s.ObjNameEdit)
            id=o.id
            if not s.app.res.has(k,id): return s.warn('There are no results available for this object.',s.ObjNameEdit)
        i=dict(kind=k,id=id,v=s.V[s.VariableCombo.currentIndex()][0],right=s.RightAxisBtn.isChecked(),legend=s.LegendLabelEdit.text().strip()); L=s.SeriesListBox
        if s.idx<len(s.items): s.items[s.idx]=i; L.item(s.idx).setText(s.label(i))
        else: s.items.append(i); L.addItem(s.label(i))
        L.setCurrentRow(s.idx); s.ref(); s.page(0)
    def delete(s):
        i=s.SeriesListBox.currentRow()
        if i>=0: s.items.pop(i); s.SeriesListBox.takeItem(i); s.ref()
    def mv(s,d):
        i=s.SeriesListBox.currentRow(); j=i+d
        if i>=0 and 0<=j<len(s.items): s.items[i],s.items[j]=s.items[j],s.items[i]; s.move_item(s.SeriesListBox,d)
    def accept_all(s):
        a,b=s.StartDateCombo1.currentIndex(),s.EndDateCombo1.currentIndex()
        if a>b: return s.warn('End date comes before start date.')
        s.hide(); add(s.app,views.GraphView(s.app,[dict(i) for i in s.items],a,b+1,s.DateTimeBtn.isChecked()),ic=11)
# ================================================================ tables and scatter plot
class ReportSel(Sel):
    form='Dreport'
    def init(s):
        s.icons(BtnAdd=9,BtnDelete=10,BtnMoveUp=11,BtnMoveDown=12,XObjectBtn=9,YObjectBtn=9); s.BtnOK.clicked.connect(s.go); s.BtnCancel.clicked.connect(s.hide); s.CategoryCombo.currentIndexChanged.connect(s.cat); s.VariableListBox.itemChanged.connect(s.checked); s.VariableListBox.itemClicked.connect(s.clicked)
        L=s.ItemsListBox; s.BtnAdd.clicked.connect(s.additem); s.BtnDelete.clicked.connect(lambda:L.takeItem(L.currentRow())); s.BtnMoveUp.clicked.connect(lambda:s.move_item(L,-1)); s.BtnMoveDown.clicked.connect(lambda:s.move_item(L,1)); s.busy=False
        for a in 'XY': c=s.reg[a+'CategoryCombo']; c.addItems(CATS[:3]); c.currentIndexChanged.connect(lambda k,a=a:s.xyvars(a,k)); s.reg[a+'ObjectBtn'].clicked.connect(lambda _=0,a=a:s.pick(a)); s.xyvars(a,0)
        s.last='X'; s.XObjectEdit.installEventFilter(s); s.YObjectEdit.installEventFilter(s)
    def eventFilter(s,o,e):
        if e.type()==e.Type.FocusIn and 'last' in s.__dict__: s.last='X' if o is s.XObjectEdit else 'Y'
        return super().eventFilter(o,e)
    def restart(s,mode):
        s.mode=mode; s.setWindowTitle({'scatter':'Scatter Plot Selection','table_object':'Table by Object Selection','table_variable':'Table by Variable Selection'}[mode]); s.Notebook1.setCurrentIndex(int(mode=='scatter')); s.multi=mode=='table_object'; s.maxobj=1 if s.multi else 50; [b.setVisible(not s.multi) for b in(s.BtnDelete,s.BtnMoveUp,s.BtnMoveDown)]; k=kind_of(s.app.cur) if s.app.cur is not None else None
        if mode=='scatter': s.dates(s.StartDateCombo2,s.EndDateCombo2); [s.xyvars(a,s.reg[a+'CategoryCombo'].currentIndex()) for a in 'XY']; return
        s.dates(s.StartDateCombo1,s.EndDateCombo1); s.TimeAxisCombo.setCurrentIndex(0 if elapsed(s.app) else 1); C=s.CategoryCombo; C.blockSignals(True); C.clear(); C.addItems(CATS if s.multi else CATS[:3]); C.setCurrentIndex(k or 0); C.blockSignals(False); s.cat(C.currentIndex())
    def cat(s,k):
        if k<0: return
        s.busy=True; s.V=outvars(s.app,k); L=s.VariableListBox; L.clear()
        for v,n in s.V: i=QListWidgetItem(n,L); i.setFlags(i.flags()|Qt.ItemIsUserCheckable); i.setCheckState(Qt.Unchecked)
        L.setCurrentRow(0); k!=SYS and L.item(0).setCheckState(Qt.Checked); s.busy=False; s.ItemsListBox.clear(); s.ObjectsPanel.setVisible(k!=SYS); s.ObjectsLabel.setText(CATS[k]); s.ObjectsLabel.setFixedWidth(110); o=s.app.cur
        if o is not None and kind_of(o)==k and s.app.res.has(k,o.id): s.ItemsListBox.addItem(o.id)
    def single(s): return not s.multi and s.CategoryCombo.currentIndex()!=SYS
    def clicked(s,i):
        if s.single(): i.setCheckState(Qt.Checked); s.checked(i)
    def checked(s,i):
        if s.busy or not s.single() or i.checkState()!=Qt.Checked: return
        s.busy=True; L=s.VariableListBox; [L.item(j).setCheckState(Qt.Unchecked) for j in range(L.count()) if L.item(j) is not i]; s.busy=False
    def additem(s):
        o=s.current(s.CategoryCombo.currentIndex()); L=s.ItemsListBox
        if not o: return
        if s.maxobj==1: L.clear()
        if not L.findItems(o.id,Qt.MatchExactly): L.addItem(o.id); L.setCurrentRow(L.count()-1)
    def object_selected(s,o):
        if s.mode=='scatter':
            k=kind_of(o)
            if k is not None and s.app.res and s.app.res.has(k,o.id) and s.reg[s.last+'CategoryCombo'].currentIndex()==k and not s.reg[s.last+'ObjectEdit'].text(): s.reg[s.last+'ObjectEdit'].setText(o.id)
    def xyvars(s,a,k): c=s.reg[a+'VariableCombo']; t=c.currentText(); V=outvars(s.app,k); c.clear(); [c.addItem(n,v) for v,n in V]; c.setCurrentIndex(max(0,c.findText(t)))
    def pick(s,a):
        o=s.app.cur; k=kind_of(o) if o is not None else None; c=s.reg[a+'CategoryCombo']; o=s.current(c.currentIndex())
        if o: s.reg[a+'ObjectEdit'].setText(o.id)
    def go(s):
        A=s.app
        if s.mode=='scatter':
            a,b=s.StartDateCombo2.currentIndex(),s.EndDateCombo2.currentIndex(); xy=[]
            for q in 'XY':
                k=s.reg[q+'CategoryCombo'].currentIndex(); e=s.reg[q+'ObjectEdit']
                if not e.text().strip(): return s.warn('Too few objects to display',e)
                o=find(A,k,e.text())
                if not o or not A.res.has(k,o.id): return s.warn('There are no results available for this object.',e)
                xy.append((k,o.id,s.reg[q+'VariableCombo'].currentData()))
            if a>b: return s.warn('End date comes before start date.')
            s.hide(); add(A,views.ScatterView(A,*xy,a,b+1),ic=12); return
        k=s.CategoryCombo.currentIndex(); a,b=s.StartDateCombo1.currentIndex(),s.EndDateCombo1.currentIndex(); O=[s.ItemsListBox.item(i).text() for i in range(s.ItemsListBox.count())] if k!=SYS else ['']; V=[s.V[i][0] for i in range(len(s.V)) if s.VariableListBox.item(i).checkState()==Qt.Checked]
        if not O: return s.warn('No objects to display')
        if len(O)>s.maxobj: return s.warn('Too many objects to display')
        if not V: return s.warn('No variable was selected')
        if a>b: return s.warn('End date comes before start date.')
        C=[(k,o,V[0]) for o in O] if s.mode=='table_variable' else [(k,O[0],v) for v in V]; w=views.TableView(A,C,s.mode=='table_variable',a,b+1,s.TimeAxisCombo.currentIndex()>0); s.hide(); add(A,w,(min(900,190+102*len(C)),400),13)
# ================================================================ profile plot
def find_path(P,a,b):
    """links on a path with the fewest links between nodes a and b"""
    adj={}
    for l in P.links(): adj.setdefault(id(l.n1),[]).append((l,l.n2)); adj.setdefault(id(l.n2),[]).append((l,l.n1))
    prev={id(a):None}; Q=[a]
    while Q and id(b) not in prev:
        R=[]
        for n in Q:
            for l,m in adj.get(id(n),[]):
                if id(m) not in prev: prev[id(m)]=(l,n); R.append(m)
        Q=R
    if id(b) not in prev or a is b: return []
    o=[]; n=b
    while prev[id(n)]: l,n=prev[id(n)]; o.append(l.id)
    return o[::-1]
class ProfileSel(Sel):
    form='Dproselect'
    def init(s):
        s.icons(StartNodeBtn=9,EndNodeBtn=9,BtnAddLink=9,BtnDelLink=10,BtnLinkUp=11,BtnLinkDown=12,BtnClearLinks=13); L=s.LinksListBox; s.last=s.StartNodeEdit
        s.StartNodeBtn.clicked.connect(lambda:s.node(s.StartNodeEdit)); s.EndNodeBtn.clicked.connect(lambda:s.node(s.EndNodeEdit)); s.FindPathBtn.clicked.connect(s.path); s.UseProfileBtn.clicked.connect(s.use); s.SaveProfileBtn.clicked.connect(s.save); s.BtnAddLink.clicked.connect(s.addlink); s.BtnDelLink.clicked.connect(lambda:(L.takeItem(L.currentRow()),s.ref())); s.BtnLinkUp.clicked.connect(lambda:s.move_item(L,-1)); s.BtnLinkDown.clicked.connect(lambda:s.move_item(L,1)); s.BtnClearLinks.clicked.connect(lambda:(L.clear(),s.ref())); s.BtnOK.clicked.connect(s.go); s.BtnCancel.clicked.connect(s.hide)
    def restart(s):
        L=s.LinksListBox; ids=[i for i in s.ids() if s.app.proj.find_link(i)]; L.clear(); L.addItems(ids); s.ref()
    def ids(s): return [s.LinksListBox.item(i).text() for i in range(s.LinksListBox.count())]
    def ref(s): s.UseProfileBtn.setEnabled(bool(s.app.proj.profiles)); s.SaveProfileBtn.setEnabled(s.LinksListBox.count()>0)
    def node(s,e):
        o=s.app.cur
        if o is None or o.cat not in NODE_CATS: return s.warn('Must select a node.')
        e.setText(o.id)
    def addlink(s):
        o=s.app.cur; L=s.LinksListBox
        if o is None or o.cat not in LINK_CATS: return s.warn('Must select a link.')
        i=L.currentRow()+1 if L.currentRow()>=0 else L.count(); L.insertItem(i,o.id); L.setCurrentRow(i); s.ref()
    def path(s):
        P=s.app.proj; a,b=P.find_node(s.StartNodeEdit.text().strip()),P.find_node(s.EndNodeEdit.text().strip())
        if not a: return s.warn('Starting node does not exist.',s.StartNodeEdit)
        if not b: return s.warn('Ending node does not exist.',s.EndNodeEdit)
        R=find_path(P,a,b); s.LinksListBox.clear(); s.LinksListBox.addItems(R); s.ref()
        if not R: return s.warn('Cannot find a path between start and end nodes.')
    def save(s):
        n,ok=QInputDialog.getText(s,'Profile Name','Name:'); n=n.strip()
        if not ok or not n: return
        if n.lower() in(k.lower() for k in s.app.proj.profiles): return s.warn('A profile with that name already exists.')
        s.app.proj.profiles[n]=s.ids(); s.ProfileLinksBox.setTitle(n); s.app.touch(False); s.ref()
    def use(s):
        f=SavedProfiles(s.app,parent=s)
        if f.exec() and f.name: s.StartNodeEdit.clear(); s.EndNodeEdit.clear(); s.ProfileLinksBox.setTitle(f.name); s.LinksListBox.clear(); s.LinksListBox.addItems(s.app.proj.profiles[f.name])
        s.ref()
    def go(s):
        I=s.ids(); P=s.app.proj
        if not I: return s.warn('No objects to display')
        L=[P.find_link(i) for i in I]; n=None
        if len(L)>1: n=L[0].n2 if L[0].n1 in(L[1].n1,L[1].n2) and L[0].n2 not in(L[1].n1,L[1].n2) else L[0].n1
        for l in L if n else []:
            if n not in(l.n1,l.n2): return s.warn(f'Link {l.id} is not connected to the link before it.')
            n=l.n2 if n is l.n1 else l.n1
        s.hide(); add(s.app,views.ProfileView(s.app,I),(620,420),10)
class SavedProfiles(AForm):
    form='Dprofile'
    def init(s):
        s.name=None; L=s.ProfilesListBox; L.addItems(list(s.P.profiles)); L.setCurrentRow(0); s.RenameBtn.clicked.connect(s.ren); s.RemoveBtn.clicked.connect(s.rem); s.OKBtn.clicked.connect(s.ok_); s.CancelBtn.clicked.connect(s.reject); L.itemDoubleClicked.connect(lambda _:s.ok_())
    def ok(s): pass
    def ok_(s):
        i=s.ProfilesListBox.currentItem(); s.name=i.text() if i else None; s.accept()
    def ren(s):
        i=s.ProfilesListBox.currentItem()
        if not i: return
        n,ok=QInputDialog.getText(s,'New Profile Name','Name:',text=i.text()); n=n.strip()
        if not ok or not n or n==i.text(): return
        if n in s.P.profiles: return s.warn('A profile with that name already exists.')
        s.P.profiles={n if k==i.text() else k:v for k,v in s.P.profiles.items()}; i.setText(n); s.app.touch(False)
    def rem(s):
        i=s.ProfilesListBox.currentItem()
        if i: s.P.profiles.pop(i.text(),None); s.ProfilesListBox.takeItem(s.ProfilesListBox.row(i)); s.app.touch(False)
# ================================================================ statistics
class StatsSel(Sel):
    form='Dstats'
    def init(s):
        s.icons(ObjectIDBtn=9); s.ObjectTypeCombo.currentIndexChanged.connect(s.kind); s.VariableCombo.currentIndexChanged.connect(s.var); s.TimePeriodCombo.currentIndexChanged.connect(s.per); s.BtnOK.clicked.connect(s.go); s.BtnCancel.clicked.connect(s.hide); s.ObjectIDBtn.clicked.connect(s.pick); s.Label109.setFixedWidth(150)
    def restart(s): k=kind_of(s.app.cur) if s.app.cur is not None else None; s.ObjectTypeCombo.blockSignals(True); s.ObjectTypeCombo.setCurrentIndex(k or 0); s.ObjectTypeCombo.blockSignals(False); s.kind(k or 0); s.per(s.TimePeriodCombo.currentIndex())
    def kind(s,k):
        on=k!=SYS; s.V=outvars(s.app,k); s.VariableCombo.clear(); s.VariableCombo.addItems([n for _,n in s.V]); [w.setEnabled(on) for w in(s.ObjectIDEdit,s.Label102)]; s.ObjectIDBtn.setVisible(on); o=s.app.cur; s.ObjectIDEdit.setText(o.id if on and o is not None and kind_of(o)==k else '')
    def var(s,i):
        if i<0: return
        g,vol=groups(s.ObjectTypeCombo.currentIndex(),s.V[i][0]); c=s.StatsTypeCombo; j=c.currentIndex(); c.clear(); c.addItems(CHOICES[g]); c.setCurrentIndex(j if 0<=j<c.count() else 0); s.g=g; s.Label109.setText(s.VariableCombo.currentText()); s.Label110.setEnabled(vol); s.MinVolEdit.setEnabled(vol)
    def per(s,i): s.Label111.setEnabled(i==0); s.MinDeltaEdit.setEnabled(i==0)
    def object_selected(s,o):
        if kind_of(o)==s.ObjectTypeCombo.currentIndex(): s.ObjectIDEdit.setText(o.id)
    def pick(s):
        o=s.current(s.ObjectTypeCombo.currentIndex())
        if o: s.ObjectIDEdit.setText(o.id)
    def go(s):
        A=s.app; k=s.ObjectTypeCombo.currentIndex(); id=''
        if k!=SYS:
            o=find(A,k,s.ObjectIDEdit.text())
            if not o: return s.warn('No object was selected.',s.ObjectIDEdit)
            if not A.res.has(k,o.id): return s.warn('There are no results available for this object.',s.ObjectIDEdit)
            id=o.id
        n=lambda e,d:views.flt(e,d) if e.text().strip() else d; st=s.StatsTypeCombo.currentIndex()+(5 if s.g==2 else 0); q=Stats(k,id,s.V[s.VariableCombo.currentIndex()][0],s.TimePeriodCombo.currentIndex(),st,n(s.MinValueEdit,-1),n(s.MinVolEdit,-1),n(s.MinDeltaEdit,0)); s.hide(); add(A,views.StatsView(A,q),(600,420),14)
def open(app,k):
    C,key,a={'profile':(ProfileSel,'profsel',()),'graph':(TimePlot,'graphsel',()),'scatter':(ReportSel,'repsel',(k,)),'table_object':(ReportSel,'repsel',(k,)),'table_variable':(ReportSel,'repsel',(k,)),'stats':(StatsSel,'statsel',())}[k]
    f=app.forms.get(key)
    if f is None: f=app.forms[key]=C(app)
    if hasattr(f,'restart'): f.restart(*a)
    f.isVisible() or tools.corner(app,f); from .dfm import front; return front(f)

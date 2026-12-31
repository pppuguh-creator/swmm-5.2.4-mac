"""as save_t.py for dialogs opened through the menus and the ... buttons of the property window"""
import sys, runpy, copy, json; sys.argv=[sys.argv[0]]+sys.argv[1:]; src=open(__file__.rsplit('/',1)[0]+'/save_t.py').read().split("for n,mk in T:")[0]; exec(compile(src,__file__,'exec'))
from swmmgui import simulate, views as V, reportsel as R
def flat(o,depth=0):
    if isinstance(o,(str,int,float,bool,type(None))): return o
    if isinstance(o,(QColor,)): return o.name()
    if isinstance(o,QFont): return o.toString()
    if isinstance(o,dict): return {str(k):flat(v,depth+1) for k,v in o.items()} if depth<6 else ''
    if isinstance(o,(list,tuple,set)): return [flat(v,depth+1) for v in o] if depth<6 else ''
    if hasattr(o,'__dict__') and depth<6 and not isinstance(o,(QObject,)) and type(o).__module__.startswith('swmmgui') and type(o).__name__ not in('Project','MainWindow'): return {k:flat(v,depth+1) for k,v in vars(o).items()}
    return type(o).__name__
chart=[None]
def state():
    s=[w.proj.dumps(),flat(w.prefs),flat(w.canvas.o),flat(w.colors),flat(w.legend),flat(w.proj.defaults),flat(getattr(w,'defaults',None)),flat(w.canvas.backcolor) if hasattr(w.canvas,'backcolor') else '',flat(w.proj.backdrop)]
    v=chart[0]
    if v is not None: s.append(flat({k:x for k,x in vars(v).items() if k not in('app','chart')})); s.append(flat(vars(v.chart)) if hasattr(v,'chart') else '')
    return json.dumps(s,sort_keys=True,default=str)
def run(): r=simulate.RunForm(w); r.show(); [pump(10) for _ in iter(lambda:r.over_,True)]; r.accept(); w.after_run()
run()
def graph():
    w.on_MnuWindowCloseAll(); pump(5); q=w.addview(V.GraphView(w,[dict(kind=2,id=first(CONDUIT).id,v=0,right=False,legend='')],elapsed=True) if 0 else mkgraph()); return q
def mkgraph(): f=R.open(w,'graph'); f.items=[dict(kind=2,id=first(CONDUIT).id,v=0,right=False,legend='')]; f.SeriesListBox.clear(); f.SeriesListBox.addItem('x'); f.accept_all(); pump(20); return w.views[-1]
def custom(mk):
    def f():
        w.on_MnuWindowCloseAll(); pump(5); chart[0]=mk(); chart[0].customize()
    return f
def prof(): w.addview(V.ProfileView(w,R.find_path(w.proj,w.proj.node('J1'),w.proj.node('J3')))); pump(5); return w.views[-1]
M=lambda n:(lambda:getattr(w,'on_Mnu'+n)())
T=[(n,M(n)) for n in('ProjectDefaults','Dimensions','MapDisplayOptions','ProgramOptions','ModifySubcatchLegend','ModifyNodeLegend','ModifyLinkLegend','PageSetup')]+[('GraphOptions',custom(mkgraph)),('ProfilePlotOptions',custom(prof))]
w.var=[1,1,1]
def props():
    out=[]
    for c in(SUBCATCH,JUNCTION,OUTFALL,STORAGE,CONDUIT):
        w.select(first(c)); w.edit_object(); e=w.prop.ed
        for i,p in enumerate(e.props):
            e.setCurrentCell(i,1); pump(1); b=e.ed.findChild(QAbstractButton) if e.ed else None
            if b is None or p['Name'].strip(' -') in('Description','Tag'): continue
            def op(c=c,i=i): w.select(first(c)); w.edit_object(); q=w.prop.ed; q.setCurrentCell(i,1); pump(1); lc(q.ed.findChild(QAbstractButton)); pump(2)
            out.append((f"{w.node[c].text(0)}.{p['Name'].strip(' -')}",op))
        w.prop.hide()
    return out
T+=props(); pr=json.dumps(flat(w.prefs),default=str); PR=copy.deepcopy(w.prefs); OO=copy.deepcopy(vars(w.canvas.o)); CO=copy.deepcopy(w.colors); LE=copy.deepcopy(w.legend); DF=copy.deepcopy(w.defaults)
for n,mk in T:
    if only and not any(o.lower() in n.lower() for o in only): continue
    i=0; lost=[]; cnt=[10**6]
    while i<cnt[0]:
        if w.proj.dumps()!=BASE: w.open_file(str(ROOT/'tests/m_full.inp')); run()
        w.prefs.clear(); w.prefs.update(copy.deepcopy(PR)); vars(w.canvas.o).update(copy.deepcopy(OO)); w.colors[:]=copy.deepcopy(CO); w.legend.clear(); w.legend.update(copy.deepcopy(LE)); w.defaults=copy.deepcopy(DF)
        msgs.clear(); cur=n; R_=[None,None]; top=[None]
        def drive():
            m=a.activeModalWidget()
            if m is None: return
            if top[0] is None:
                top[0]=m; F=fields(m); tb=[t for t in m.findChildren(QTabBar) if t.isVisibleTo(m)]; idx=i; 
                if tb and tb[0].count()>1:         # fields of the other pages too
                    F=[]; 
                    for k in range(tb[0].count()):
                        if tb[0].isTabEnabled(k): tb[0].setCurrentIndex(k); pump(2); F+=[(x,h,k) for x,h in fields(m) if (id(x),h,k) and not any(x is y and h==g and not isinstance(x,dfm.PropEditor) for y,g,_ in F)]
                else: F=[(x,h,0) for x,h in F]
                cnt[0]=len(F)
                if idx>=len(F): m.reject(); return
                x,h,k=F[idx]; tb and tb[0].count()>1 and (tb[0].setCurrentIndex(k),pump(2)); before=state(); 
                try: s=change(x,h)
                except Exception as e: print('ERR',n,h,repr(e)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-3:]); isinstance(e,RuntimeError) or bad.append(n); s=None
                R_[:]=[s,before]
                if s is None or not m.isVisible(): m.reject(); return
                oks=[b for b in m.findChildren(QPushButton) if b.text().replace('&','').lower() in('ok','close') and b.isVisibleTo(m)]
                lc(oks[0]); pump(2)
                if m.isVisible(): R_[0]=None if msgs else 'STILL OPEN '+s; m.reject()
            elif m is not top[0]: m.reject() if isinstance(m,QDialog) else m.close()
        tm=QTimer(); tm.timeout.connect(drive); tm.start(15); QTimer.singleShot(60,lambda:None)
        nest=QTimer(); nest.timeout.connect(lambda:top[0] is not None and a.activeModalWidget() not in(None,top[0]) and a.activeModalWidget().reject()); nest.start(20); mk(); pump(2); tm.stop(); nest.stop(); i+=1
        if top[0] is None: print('NO DIALOG',n); break
        s,before=R_
        if s is None: continue
        if msgs: n_msg+=1
        elif s.startswith(('NOT ','STILL')) or state()==before: lost.append(s)
        else: n_ok+=1
    lost=real(lost)
    if lost: bad.append(n); print('LOST',n,lost[:16],flush=True)
print('saved',n_ok,'explained by a message',n_msg,'problems',len(bad),flush=True); os._exit(1 if bad else 0)

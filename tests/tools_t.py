"""tool dialogs: screenshots plus functional checks"""
import sys, traceback, tempfile; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import tools as X, engine
a,w=app('m_full.inp'); P=w.proj; T=[]; X.ask=lambda *a:False; ERR=[]; X.error=lambda p,m:ERR.append(m) or False; X.info=lambda p,m:ERR.append(m)
w.canvas.select_all(); objs=w.canvas.region_objs(); w.var=[1,1,1]; w.prefs['mru']=[str(ROOT/'tests/m_full.inp')]
D=[('GroupEdit',lambda:X.GroupEdit(w,objs)),('GroupDelete',lambda:X.GroupDelete(w,objs)),('Legend',lambda:X.LegendForm(w,1)),('Ramp',lambda:X.ColorRamp(w)),('MapDim',lambda:X.MapDim(w)),('Backdrop',lambda:X.BackdropForm(w)),('Find',lambda:X.FindForm(w)),('Query',lambda:X.QueryForm(w)),('Summary',lambda:X.Summary(w)),('Data',lambda:X.ProjectData(w)),('Calib',lambda:X.CalibForm(w)),('Prefs0',lambda:X.Prefs(w)),('Prefs1',lambda:tab(X.Prefs(w),'PageControl1',1)),('Tools',lambda:X.ToolList(w)),('ToolProps',lambda:X.ToolProps(w,None,[])),('Page',lambda:X.PageSetup(w)),('Copy',lambda:X.CopyForm(w,'Map',False)),('Export',lambda:X.MapExport(w)),('Combine',lambda:X.Combine(w)),('Welcome',lambda:X.Welcome(w)),('About',lambda:X.About(w))]
def tab(f,n,i): getattr(f,n).setCurrentIndex(i); return f
def dtab(i): f=X.Defaults(w); f.TabControl1.bar.setCurrentIndex(i); return f
def mp(i): f=X.MapOpts(w); f.ListBox1.setCurrentRow(i); return f
D+=[(f'Def{i}',lambda i=i:dtab(i)) for i in range(3)]+[(f'Map{i}',lambda i=i:mp(i)) for i in range(8)]
P.backdrop={'file':str(ROOT/'swmmgui/res/img/appicon.png'),'dims':list(P.dims),'visible':False}; D.append(('BackDim',lambda:X.BackdropDim(w))); sheets=[]; bad=0; base=P.dumps()
for n,f in D:
    try: d=f(); d.show(); pump(25); g=d.grab(); g.setDevicePixelRatio(1); sheets.append((n,g)); n[:3] in('Def','Map','Pre','Mapd','Bac') and n!='Backdrop' and d.ok(); d.close()
    except Exception: bad+=1; e=sys.exc_info(); print('ERR',n,repr(e[1])[:300],[(f.name,f.lineno) for f in traceback.extract_tb(e[2])][-3:])
P.backdrop=None
base=''; 
if 0: import difflib; print('CHANGED',[l for l in difflib.unified_diff(base.splitlines(),P.dumps().splitlines(),lineterm='',n=0)][:10])
x=y=h=k=0; W,H=1500,1150
def new():
    global im,p; im=QPixmap(W,H); im.fill('gray'); p=QPainter(im)
new()
for n,g in sheets:
    if x+g.width()>W: x=0; y+=h+16; h=0
    if y+g.height()+14>H: p.end(); im.save(str(OUT/f'tl{k}.png')); k+=1; new(); x=y=h=0
    p.drawPixmap(x,y+14,g); p.setPen(QColor('yellow')); p.drawText(x+2,y+11,n); x+=g.width()+6; h=max(h,g.height())
p.end(); im.save(str(OUT/f'tl{k}.png')); print('sheets',k+1,'errors',bad,ERR)
# ---- functional checks
def ok(n,c): print(('ok   ' if c else 'FAIL ')+n)
f=X.GroupEdit(w,objs); f.ClassListbox.setCurrentIndex(4); f.PropertyListBox.setCurrentIndex([p[1] for p in f.props].index(K.CONDUIT_ROUGHNESS_INDEX)); old=[float(o.data[K.CONDUIT_ROUGHNESS_INDEX]) for o in P[CONDUIT].values()]; f.EditTypeListBox.setCurrentIndex(1); f.PropertyNumEdit.setText('2'); f.show(); f.ok(); ok('group edit multiply',all(abs(float(o.data[K.CONDUIT_ROUGHNESS_INDEX])-2*v)<1e-9 for o,v in zip(P[CONDUIT].values(),old))); w.proj.loads if 0 else None
q=X.modeless(w,'query',lambda:X.QueryForm(w)); q.ComboBox1.setCurrentIndex(2); q.ComboBox3.setCurrentIndex(2); q.Edit1.setText('0'); q.go(); ok('query '+q.res.text(),'items found' in q.res.text()); shot(w,'query'); q.close(); ok('query closed',w.query is None and 'query' not in w.forms)
d=tempfile.mkdtemp(); X.save_pdf(d+'/m.pdf',w.canvas.size(),lambda p,r:X.draw_map(w.canvas,p,r)); ok('pdf',os.path.getsize(d+'/m.pdf')>3000); open(d+'/m.dxf','w').write(X.dxf(w,1)); t=X.map_text(w); ok('map text','[COORDINATES]' in t)
from PySide6.QtPrintSupport import QPrinter
import subprocess
w.open_file(str(ROOT/'tests/m_full.inp')); r=engine.run(str(ROOT/'tests/m_full.inp'),d+'/r.rpt',d+'/r.out'); ok('attach',w.attach(d+'/r.rpt',d+'/r.out')); w.set_results(); w.set_period(w.res.n//2); X.hotstart(w,d+'/h.hsf')
s=w.proj.dumps(); s=s.replace('[OPTIONS]','[FILES]\nUSE HOTSTART "'+d+'/h.hsf"\n\n[OPTIONS]',1); open(d+'/h.inp','w').write(s); r=engine.run(d+'/h.inp',d+'/h.rpt',d+'/h.out'); rep=open(d+'/h.rpt',errors='replace').read(); ok('hot start accepted '+str(r),'ERROR' not in rep); print([l for l in rep.splitlines() if 'ERROR' in l][:3])
def iface(f,nodes,step,q,n=4):
    import datetime as D; t=D.datetime(2026,1,1); open(f,'w').write('\n'.join(['SWMM5 Interface File','t',str(step),'2','FLOW CFS','TSS MG/L',str(len(nodes))]+nodes+['Node Year ...']+[f'{m} {t+D.timedelta(seconds=step*i):%Y %m %d %H %M %S} {q} {10*q}' for i in range(n) for m in nodes])+'\n')
iface(d+'/a.txt',['A','B'],300,1,7); iface(d+'/b.txt',['B','C'],600,3); X.combine_files(d+'/a.txt',d+'/b.txt',d+'/c.txt','x'); st,pr,nd,R=X.read_iface(d+'/c.txt',3); v=list(R.values())[1]; ok('combine',nd==['A','B','C'] and abs(v['B'][0]-4)<1e-6 and abs(v['B'][1]-25)<1e-6 and len(R)==7)
n0=len(list(w.proj.nodes())); w.canvas.select_all(); L=w.canvas.region_objs(); f=X.GroupDelete(w,L); f.NodeCheckBox.setChecked(True); f.ok(); [w.proj.delete(o) for o in f.kill]; ok('group delete',n0 and not list(w.proj.nodes()) and not list(w.proj.links()))
sys.stdout.flush(); os._exit(0)

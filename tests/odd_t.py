"""unusual project files, external data files, calibration data, external tools, large networks"""
import sys, traceback, time, os, tempfile, shutil; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import simulate, views as V, tools as X; from swmmgui.tools import VARS
a,w=app(); W=[]; D=os.path.realpath(tempfile.mkdtemp(prefix='uji é ')); bad=0; T0=(ROOT/'tests/m_basic.inp').read_text()
for k in('critical','information','warning'): setattr(QMessageBox,k,staticmethod(lambda *a,**k:W.append(a[2])))
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.No); X.error.__globals__['QMessageBox']=QMessageBox
sys.excepthook=lambda t,v,b:(W.append('EXC '+repr(v)),print('  EXC',repr(v)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(b)][-3:],flush=True))
def closer():
    m=a.activeModalWidget()
    if isinstance(m,QDialog) and not isinstance(m,simulate.RunForm): W.append(m.windowTitle()+': '+' '.join(e.toPlainText()[:200] for e in m.findChildren(QPlainTextEdit))); m.reject()
T=QTimer(); T.timeout.connect(closer); T.start(20)
def step(n,f):
    global bad
    W.clear()
    try: r=f(); print('ok ',n,r or '',[str(x)[:170] for x in W],flush=True)
    except Exception: bad+=1; e=sys.exc_info(); print('ERR',n,repr(e[1])[:300],[(q.name,q.lineno) for q in traceback.extract_tb(e[2])][-4:],W[:3],flush=True)
def op(name,data):
    p=f'{D}/{name}'; open(p,'wb').write(data if isinstance(data,bytes) else data.encode()); r=w.open_file(p); pump(5); return r
def run():
    f=simulate.RunForm(w); f.show(); t=time.time()
    while not f.over_ and time.time()-t<40: pump(5)
    k=f.kind; f.accept(); w.after_run(); return k
step('empty',lambda:op('empty.inp',b'')); step('binary',lambda:op('bin.inp',bytes(range(256))*40)); step('missing',lambda:w.open_file(D+'/none.inp')); step('folder',lambda:w.open_file(D))
step('crlf',lambda:(op('crlf.inp',T0.replace('\n','\r\n')),run())); step('bom',lambda:(op('bom.inp','\ufeff'+T0),run()))
step('latin1',lambda:(op('l1.inp',T0.replace('[TITLE]','[TITLE]\nJal\xe9 \xb0',1).encode('latin-1')),run()))
step('lowercase sections',lambda:(op('low.inp','\n'.join(l.lower() if l.startswith('[') else l for l in T0.split('\n'))),run()))
def sec(t,n): i=t.index(f'[{n}]'); j=t.find('\n[',i+1); return i,(j if j>0 else len(t))
def nocoord():
    t=T0
    for n in('COORDINATES','POLYGONS','VERTICES','SYMBOLS','MAP'):
        if f'[{n}]' in t: i,j=sec(t,n); t=t[:i]+t[j:]
    op('nc.inp',t); shot(w,'nc'); return run()
step('no coordinates',nocoord)
def badref(): i,j=sec(T0,'CONDUITS'); op('br.inp',T0[:j]+'\nCX  NOPE1 NOPE2 100 0.01 0 0 0 0\nCY J1\n'+T0[j:]); return run()
step('bad references',badref)
def rain():
    P=Project(w.defaults); P.load(str(ROOT/'tests/m_basic.inp')); g=next(iter(P[RAINGAGE].values())); y=P.options['START_DATE'].split('/')
    open(f'{D}/hujan.dat','w').write('\n'.join(f'STA01 {y[2]} {int(y[0])} {int(y[1])} {h} 0 {v}' for h,v in((1,.5),(2,1.5),(3,.7)))); g.data[8]='FILE'; g.data[12]='hujan.dat'; g.data[13]='STA01'; g.data[6]='1:00'; P.save(f'{D}/rf.inp'); w.open_file(f'{D}/rf.inp'); k=run()
    from swmmgui import results; assert k in('success','warning'),results.status_text(w.rpt)[-500:]; m=max(w.res.series(3,'',1)) if hasattr(w.res,'series') else None; return k,'rain in report:', [l for l in open(w.rpt,errors='replace') if 'Total Precipitation' in l]
step('relative rain file',rain)
def calib():
    w.open_file(str(ROOT/'tests/m_basic.inp')); run(); P=w.proj; l=next(iter(P[CONDUIT])); open(f'{D}/cal.txt','w').write(f'; obs\n{l}\n0 1:00 1.5\n0 2:00 2.5\n 0 3 0.7\n{P.options["START_DATE"]} 4:00 0.9\n'); w.calib={4:f'{D}/cal.txt'}; r=X.calib_series(w,2,l,next(i for i,v in VARS[2].items() if v.get('SourceIndex')==0) if isinstance(VARS[2],dict) else next(i for i,v in enumerate(VARS[2]) if v and v['SourceIndex']==0 and i>K.LINKOUTVAR1-1)); assert len(r)==4,r; return [str(z) for z in r]
step('calibration',calib)
def tool():
    w.open_file(str(ROOT/'tests/m_basic.inp')); run(); out=f'{D}/tool.txt'; open(f'{D}/t.sh','w').write(f'#!/bin/sh\nls -l "$1" "$2" "$3" > "{out}"\n'); os.chmod(f'{D}/t.sh',0o755); X.run_tool(w,dict(name='x',exe=f'{D}/t.sh',dir='$PROJDIR',params='"$INPFILE" "$RPTFILE" "$OUTFILE"',disable=True,update=True)); t=time.time()
    while not (os.path.exists(out) and w.isEnabled()) and time.time()-t<8: pump(20)
    assert w.isEnabled() and open(out).read().count('\n')==3; return
step('external tool',tool)
def ro():
    w.open_file(str(ROOT/'tests/m_basic.inp')); r=w.save_to('/System/x.inp'); assert not r and W; return
step('save to read-only folder',ro)
def big():
    N=8000; L=['[OPTIONS]','FLOW_UNITS CMS','FLOW_ROUTING KINWAVE','START_DATE 01/01/2020','END_DATE 01/01/2020','END_TIME 02:00:00','ROUTING_STEP 60','[JUNCTIONS]']+[f'J{i} {100-i*.001:.3f} 3 0 0 0' for i in range(N)]+['[OUTFALLS]','O1 0 FREE NO','[CONDUITS]']+[f'C{i} J{i} {"J"+str(i+1) if i<N-1 else "O1"} 50 .013 0 0 0 0' for i in range(N)]+['[XSECTIONS]']+[f'C{i} CIRCULAR 1 0 0 0 1' for i in range(N)]+['[COORDINATES]']+[f'J{i} {(i%100)*50} {(i//100)*50}' for i in range(N)]+['O1 5000 5000']; t=time.time(); op('big.inp','\n'.join(L)); t1=time.time()-t; t=time.time(); w.canvas.redraw(); w.canvas.grab(); t2=time.time()-t; t=time.time(); k=run(); t3=time.time()-t; t=time.time(); w.on_MnuReportSummary(); t4=time.time()-t; t=time.time(); w.set_theme(1,K.NODEOUTVAR1); [w.set_period(i) for i in range(3)]; w.canvas.grab(); return k,f'open {t1:.2f}s draw {t2:.2f}s run {t3:.2f}s summary {t4:.2f}s theme {time.time()-t:.2f}s'
step('8000 nodes',big)
def samples():
    r=[]
    for f in sorted((ROOT/'swmmgui/res/samples').glob('*.inp')): w.open_file(str(f)); r.append((f.name,run()))
    return r
step('samples',samples)
w.proj.path and None; shutil.rmtree(D); print('errors',bad,flush=True); os._exit(bad)

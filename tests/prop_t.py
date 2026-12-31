"""help topics, property editor and map editing"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import helptext, mapview as MV, propedit
a,w=app('m_full.inp'); P=w.proj; bad=0; W=[]; QMessageBox.critical=lambda *a,**k:W.append(a[2]); QMessageBox.information=lambda *a,**k:W.append(a[2])
def step(n,f):
    global bad
    try: f()
    except Exception: bad+=1; e=sys.exc_info(); print('ERR',n,repr(e[1])[:300],[(q.name,q.lineno) for q in traceback.extract_tb(e[2])][-4:],flush=True)
def hlp():
    for t in helptext.TOPICS: h=helptext.show(w,t); assert len(h.v.toPlainText())>30,t
    helptext.show(w,'index'); shot(h,'help0'); h.go('Conduit'); shot(h,'help1'); h.close()
step('help',hlp)
im=QPixmap(1450,1100); im.fill('gray'); p=QPainter(im); x=y=0
def props():
    global x,y
    for c in (RAINGAGE,SUBCATCH,JUNCTION,OUTFALL,STORAGE,CONDUIT,PUMP,ORIFICE,WEIR,OUTLET,MAPLABEL):
        o=next(iter(P[c].values()),None)
        if not o: print('none',c); continue
        w.select(o); w.edit_object(); pump(20); d=w.prop; q=d.grab(); q.setDevicePixelRatio(1)
        if x+q.width()>1450: x=0; y+=360
        p.drawPixmap(x,y,q); x+=q.width()+5
    p.end(); im.save(str(OUT/'props.png'))
step('props',props)
print('warnings',W,'errors',bad,flush=True); os._exit(bad)

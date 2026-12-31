"""Property Editor window for map objects (port of Fproped / Uedit / Uvalidate)."""
import os
from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import *
from .project import *
from .dfm import PropEditor
WEIRSHAPE={'TRANSVERSE':'RECT_OPEN','SIDEFLOW':'RECT_OPEN','V-NOTCH':'TRIANGULAR','TRAPEZOIDAL':'TRAPEZOIDAL','ROADWAY':'RECT_OPEN'}
OPTIONAL={SUBCATCH:(K.SUBCATCH_CURBLENGTH_INDEX,),CONDUIT:(9,10,11,12,13,14,15,16),OUTFALL:(),DIVIDER:()}
def xy(v): return '' if v is None else f'{v:.3f}'
def infl(n): return 'YES' if n.dwf or n.dxf or n.rdii else 'NO'
def display(P,o):
    """list of values shown in the editor"""
    c=o.cat; d=list(o.data); n=len(T[PROPS[c]+'Props']) if c in PROPS else 0; d+=['']*(n-len(d)); d=d[:n]
    if c==MAPLABEL: e=o.extra; return [e['text'],xy(o.x),xy(o.y),e['anchor'],e['font']]
    d[0]=o.id
    if c in(RAINGAGE,SUBCATCH) or c in NODE_CATS: z=P.centroid(o) if c==SUBCATCH else (o.x,o.y); d[1],d[2]=(xy(z[0]),xy(z[1])) if z else ('','')
    if c==RAINGAGE: d[12]=os.path.basename(d[12].replace('\\','/'))
    elif c==SUBCATCH: d[19]='YES' if o.gw else 'NO'; d[21]=str(len(o.lids)); d[22]=str(len(o.landuses)); d[23]='YES' if o.loadings else 'NONE'
    elif c in NODE_CATS:
        d[5]=infl(o); d[6]='YES' if o.treat else 'NO'
        if c==STORAGE: d[12]='YES' if num(o.infil[1] if len(o.infil)>1 else 0)>0 else 'NO'
    elif c in LINK_CATS:
        d[1],d[2]=o.n1.id if o.n1 else d[1],o.n2.id if o.n2 else d[2]
        if c==CONDUIT:
            d[19]='YES' if o.inlet else 'NO'
            if d[5] in('IRREGULAR','STREET'): d[6]='N/A'; d[8]='N/A'
            elif d[5]=='DUMMY': d[6]='N/A'
    return d
def props_for(P,o):
    c=o.cat; L=[dict(p) for p in T[('Label' if c==MAPLABEL else PROPS[c])+'Props']]
    def lst(i,k,f=None): L[i]['List']=['']+[x.id for x in P[k].values() if not f or f(x)] if L[i]['Style']=='esComboEdit' else L[i].get('List')
    if c==RAINGAGE: lst(10,TIMESERIES)
    elif c==SUBCATCH:
        lst(5,RAINGAGE); lst(20,SNOWPACK); m=lambda x:x.extra['type']=='MONTHLY'
        for i in(25,26,27): lst(i,PATTERN,m)
    elif c==OUTFALL: lst(14,TIDALCURVE); lst(16,TIMESERIES)
    elif c==DIVIDER: lst(17,DIVERSIONCURVE)
    elif c==PUMP: lst(5,PUMPCURVE)
    elif c==WEIR: lst(15,WEIRCURVE)
    elif c==OUTLET: lst(12,RATINGCURVE)
    elif c==CONDUIT and o.data[5] in('IRREGULAR','STREET','DUMMY'):
        L[6]['Style']='esReadOnly'
        if o.data[5]!='DUMMY': L[8]['Style']='esReadOnly'
    return L
def valid_id(P,cat,old,new):
    if not new.strip(): return 'Name cannot be blank.'
    if ' ' in new or '"' in new or ';' in new[:1] or '[' in new[:1]: return 'Name cannot contain spaces or quotes or begin with [ or ;'
    x=P.find(P.group(cat),new)
    if x and new.upper()!=old.upper(): return f'There is already an object named {new}.'
class PropWindow(QWidget):
    def __init__(s,app):
        super().__init__(app,Qt.Tool); s.app=app; s.o=None; s.resize(300,430); s.setMaximumSize(700,900); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); L.setSpacing(0); s.ed=PropEditor(s,s.validate); s.h=QLabel(); s.h.setWordWrap(True); s.h.setFixedHeight(62); s.h.setAlignment(Qt.AlignTop|Qt.AlignLeft); s.h.setContentsMargins(4,3,4,3); s.h.setStyleSheet('background:#f0f0f0;border-top:1px solid #c0c0c0'); L.addWidget(s.ed,1); L.addWidget(s.h); s.ed.hint.connect(s.hint); s.ed.button.connect(s.button); g=app.geometry(); s.move(g.right()-340,g.top()+120)
    def commit(s): return s.ed.commit() if s.isVisible() else True
    def show_object(s,o):
        r=s.ed.currentRow() if s.o and s.o.cat==o.cat else None; s.o=o; s.setWindowTitle('Map Label' if o.cat==MAPLABEL else f'{LABELS[o.cat]} {o.id}'); s.ed.load(props_for(s.app.proj,o),display(s.app.proj,o),r if r and r>=0 else None)
    def hint(s,r):
        c=s.o.cat; n='Label' if c==MAPLABEL else PROPS[c]; h=T[n+'Hint']; u=T.get(n+'PropUnits'); t=h[r] if r<len(h) else ''; s.h.setText(t+(u[r][s.app.proj.metric()] if u and r<len(u) else ''))
    def validate(s,r,v):
        """store the new value; returns an error text when it is not valid"""
        m=s._store(r,v)
        if m: return m
        a=s.app; a.touch(r not in(3,4)); a._v={}; a.canvas.sync_legends(); a.canvas.redraw()
        if r in(1,2) and s.o.cat not in LINK_CATS: s.later()             # coordinates are shown rounded
    def later(s): from PySide6.QtCore import QTimer; QTimer.singleShot(0,lambda:s.o and s.isVisible() and s.show_object(s.o))
    def _store(s,r,v):
        o=s.o; P=s.app.proj; c=o.cat; d=o.data; p=s.ed.props[r]; numeric=p.get('Mask') in('emNumber','emPosNumber')
        if c==MAPLABEL:
            e=o.extra
            if r==0:
                if not v: return 'Label text cannot be blank.'
                e['text']=v; s.app.refresh_items(s.app.items.currentRow())
            elif r in(1,2):
                if not isnum(v): return 'A number is required.'
                setattr(o,'xy'[r-1],float(v))
            elif r==3:
                x=P.node(v) or P.subcatch(v)
                if v and not x: return f'There is no node named {v}.'
                e['anchor']=x.id if x else ''
            return
        if r==0:
            m=valid_id(P,c,o.id,v)
            if m: return m
            P.rename(o,v); s.setWindowTitle(f'{LABELS[c]} {v}'); i=s.app.items.currentRow(); s.app.refresh_items(i); return
        if r in(1,2) and c not in LINK_CATS:
            if not isnum(v): return 'A number is required for this property.'
            if c==SUBCATCH:
                z=P.centroid(o)
                if z and o.verts: dx=(float(v)-z[0]) if r==1 else 0; dy=(float(v)-z[1]) if r==2 else 0; o.verts=[(x+dx,y+dy) for x,y in o.verts]; return
                o.x,o.y=(float(v),o.y or 0) if r==1 else (o.x or 0,float(v)); return
            z=(o.x,o.y); w=(float(v),o.y or 0) if r==1 else (o.x or 0,float(v))
            if o.verts and z[0] is not None: o.verts=[(x+w[0]-z[0],y+w[1]-z[1]) for x,y in o.verts]
            o.x,o.y=w; return
        if c in LINK_CATS and r in(1,2):
            n=P.node(v)
            if not n: return f'There is no node named {v}.'
            if n is (o.n2 if r==1 else o.n1): return 'A link cannot have the same inlet and outlet node.'
            setattr(o,'n1' if r==1 else 'n2',n); d[r]=n.id
            if c==CONDUIT and s.app.autolength: d[7]=fmt(P.calc_length(o),2); s.later()
            return
        if c==SUBCATCH and r==K.SUBCATCH_OUTLET_INDEX and v not in('','*'):
            x=P.node(v) or P.subcatch(v)
            if not x: return f'There is no node or subcatchment named {v}.'
            d[r]=x.id; return
        if c==OUTFALL and r==K.OUTFALL_ROUTETO_INDEX and v:
            x=P.subcatch(v)
            if not x: return f'There is no subcatchment named {v}.'
            d[r]=x.id; return
        if c==DIVIDER and r==K.DIVIDER_LINK_INDEX and v:
            x=P.link(v)
            if not x: return f'There is no link named {v}.'
            d[r]=x.id; return
        if numeric:
            offs=P.options['LINK_OFFSETS']=='ELEVATION' and r in [i for i,_ in s.app.offset_fields(o)] if c in LINK_CATS else False
            if v=='*' and offs: d[r]=v; return
            if v=='' and s.ed.vals[r]!='' and r not in OPTIONAL.get(c,()): return 'This property cannot be blank.'
            if v and not isnum(v): return f'{v} is not a valid number.'
            if c==CONDUIT and r in(6,7,8) and num(v)<=0: return 'A value greater than zero is required.'
        if c==RAINGAGE and r==6 and not isnum(v) and ':' not in v: return 'Enter the interval as hours or hh:mm.'
        d[r]=v
        if c==WEIR and r==K.WEIR_TYPE_INDEX: d[K.WEIR_SHAPE_INDEX]=WEIRSHAPE[v]
    def button(s,r):
        from . import dialogs as D
        o=s.o; a=s.app; c=o.cat; d=o.data; ok=False
        if c==MAPLABEL:
            if r==4: ok=s.pick_font()
        elif r==3:
            t=D.edit_comment(a,s.windowTitle(),d[3])
            if t is not None and t!=d[3]: d[3]=t; ok=True
        elif c==RAINGAGE and r==12:
            f=a.open_name('Select a Rainfall Data File','Data files (*.dat);;All files (*)')
            if f: d[12]=f; ok=True
        elif c==SUBCATCH: ok={18:D.edit_infil,19:D.edit_groundwater,21:D.edit_lid_group,22:D.edit_sub_landuses,23:D.edit_loadings}.get(r,lambda *_:False)(a,o)
        elif c in NODE_CATS and r==5: ok=D.edit_inflows(a,o)
        elif c in NODE_CATS and r==6: ok=D.edit_treatment(a,o)
        elif c==STORAGE and r==12: ok=D.edit_infil(a,o)
        elif c==STORAGE and r==13: ok=D.edit_storage(a,o)
        elif c==CONDUIT and r==5: ok=D.edit_xsection(a,o)
        elif c==CONDUIT and r==18: ok=D.edit_culvert(a,o)
        elif c==CONDUIT and r==19: ok=D.edit_inlet_usage(a,o)
        ref={(RAINGAGE,10):TIMESERIES,(SUBCATCH,20):SNOWPACK,(SUBCATCH,25):PATTERN,(SUBCATCH,26):PATTERN,(SUBCATCH,27):PATTERN,(SUBCATCH,5):None,(OUTFALL,14):TIDALCURVE,(OUTFALL,16):TIMESERIES,(DIVIDER,17):DIVERSIONCURVE,(PUMP,5):PUMPCURVE,(WEIR,15):WEIRCURVE,(OUTLET,12):RATINGCURVE}.get((c,r))
        if ref: n=D.edit_ref(a,ref,s.ed.text() if s.ed.ed else d[r]); ok=n is not None; ok and d.__setitem__(r,n)
        if ok: a.touch(); a._v={}; a.canvas.redraw(); s.show_object(o)
    def pick_font(s):
        from PySide6.QtGui import QFont; e=s.o.extra; f=QFont(e['font'],int(num(e['size'],10))); f.setBold(e['bold']); f.setItalic(e['italic']); ok,q=QFontDialog.getFont(f,s)
        if not isinstance(ok,bool): ok,q=q,ok
        if ok: e.update(font=q.family(),size=q.pointSize(),bold=q.bold(),italic=q.italic())
        return ok
    def keyPressEvent(s,e):
        k=e.key(); a=s.app; n=a.items.count(); r=a.items.currentRow()
        if k==Qt.Key_Escape: s.close()
        elif k==Qt.Key_PageUp: a.items.setCurrentRow(0 if e.modifiers()&Qt.ControlModifier else max(0,r-1))
        elif k==Qt.Key_PageDown: a.items.setCurrentRow(n-1 if e.modifiers()&Qt.ControlModifier else min(n-1,r+1))
        elif k==Qt.Key_F1: a.help(PROPS.get(s.o.cat,'Label'))
        else: super().keyPressEvent(e)
    def closeEvent(s,e): s.commit(); super().closeEvent(e)

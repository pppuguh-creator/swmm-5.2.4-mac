"""Study Area Map: drawing, legends, selection, editing tools (port of Umap / Fmap behaviour)."""
import math, os
from PySide6.QtCore import Qt, QPointF, QRectF, QRect, QTimer, Signal, QPoint, QSize, QEvent
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from .project import *
from .dfm import btn_icon, icon, txt, FORMS, ask
from .results import SUB,NODE,LINK,VARS,QUAL,var_units,var_name,to_dt
SELECT,VERTEX,REGION,PAN,ZOOMIN,ZOOMOUT,EXTENT,RULER=range(101,109); ALIGN=110
BACK=[None,'#ffffff','#ffffe1','#cde8ff','#f0f0f0','#000000','#e0ffff','#ccffcc','#ffafaf','#ffffff']
FORE=[None]+['#000000']*4+['#ffffff']+['#000000']*3+['#c0c0c0']; GRAY=[None]+['#808080']*8+['#c0c0c0']
DEFCOLORS=['#0000ff','#00ffff','#00ff00','#ffff00','#ff0000']; SYM=4; PIXTOL=5
FILLS=[Qt.SolidPattern,Qt.NoBrush,Qt.HorPattern,Qt.VerPattern,Qt.FDiagPattern,Qt.BDiagPattern,Qt.CrossPattern,Qt.DiagCrossPattern]
class MapOptions:
    def __init__(s):
        s.gageid=s.subid=s.subval=False; s.sublink=True; s.fill=5; s.subline=1; s.snap=0; s.subsize=5; s.nodeid=s.nodeval=s.nodeprop=False; s.nodeborder=True; s.nodesize=3; s.linkid=s.linkval=s.linkprop=s.linkborder=False; s.linksize=1
        s.gages=s.subs=s.nodes=s.links=s.labels=True; s.nodesym=s.linksym=True; s.labtrans=True; s.nottrans=False; s.notsize=7; s.arrow=0; s.arrowsize=2; s.back=1; s.notzoom=s.labzoom=s.symzoom=s.arrowzoom=100
class Legend(QWidget):
    """draggable legend box"""
    def __init__(s,view,kind): super().__init__(view); s.v=view; s.kind=kind; s.frame=True; s.p0=None; s.want=True; s.resize(90,152); s.setToolTip('Drag to move, double-click to hide, right-click to edit'); s.anchored=False
    def paintEvent(s,e):
        a=s.v.app; k=s.kind; v=a.var[k]; p=QPainter(s); o=s.v.o; p.fillRect(s.rect(),QColor(BACK[o.back])); fg=QColor(FORE[o.back]); p.setPen(fg)
        if s.frame: p.drawRect(s.rect().adjusted(0,0,-1,-1))
        f=p.font(); f.setPixelSize(11); p.setFont(f); W=s.width(); h=15; y=3
        for t in(['Subcatch','Node','Link'][k],var_name(k,v,a.proj)): p.drawText(QRect(0,y,W,h),Qt.AlignCenter,t); y+=h
        y+=4; L=a.intervals(k); C=a.colors[k]; bh=19
        for i in range(5): p.fillRect(QRect(8,y+i*bh,17,bh),QColor(C[i]))
        for i in range(4): p.drawText(QRect(31,y+(i+1)*bh-8,W-32,16),Qt.AlignLeft|Qt.AlignVCenter,f'{L[i]:.2f}')
        y+=5*bh+2; p.drawText(QRect(0,y,W,h),Qt.AlignCenter,var_units(k,v,a.proj)); H=y+h+3
        if H!=s.height(): s.resize(W,H)
    def mousePressEvent(s,e):
        if e.button()==Qt.RightButton: s.v.app.edit_legend(s.kind)
        else: s.p0=e.position().toPoint()
    def mouseMoveEvent(s,e):
        if s.p0: q=s.mapToParent(e.position().toPoint())-s.p0; s.move(max(0,min(s.v.width()-s.width(),q.x())),max(0,min(s.v.height()-s.height(),q.y())))
    def mouseReleaseEvent(s,e): s.p0=None
    def mouseDoubleClickEvent(s,e): s.want=False; s.v.sync_legends(); s.v.app.sync_menus()
class TimeLegend(QLabel):
    def __init__(s,v): super().__init__(v); s.v=v; s.want=True; s.resize(150,20); s.setAlignment(Qt.AlignCenter); s.setStyleSheet('background:#000080;color:#ffffff;border:1px solid #808080'); s.hide()
    mousePressEvent=Legend.mousePressEvent; mouseMoveEvent=Legend.mouseMoveEvent; mouseReleaseEvent=Legend.mouseReleaseEvent; mouseDoubleClickEvent=Legend.mouseDoubleClickEvent
    kind=-1; p0=None
def inpoly(x,y,P):
    r=False; j=len(P)-1
    for i in range(len(P)):
        (a,b),(c,d)=P[i],P[j]
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a: r=not r
        j=i
    return r
def segdist(x,y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; L=dx*dx+dy*dy; t=0 if L==0 else max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/L)); return math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)
class MapCanvas(QWidget):
    viewchanged=Signal(); drawn=Signal(); _region=[]
    @property
    def region(s): return s._region
    @region.setter
    def region(s,v):
        """commands that need a region follow it at once"""
        ch=bool(v)!=bool(s._region); s._region=v
        if ch: s.app.sync_menus()
    def __init__(s,app):
        super().__init__(); s.app=app; s.o=MapOptions(); s.setMouseTracking(True); s.setFocusPolicy(Qt.StrongFocus); s.tool=SELECT; s.zooms=[]; s.cache=None; s.dirty=True; s.wpp=1; s.cx=s.cy=5000; s.zf=1
        s.fence=[]; s.linking=[]; s.press=None; s.moving=False; s.mouse=QPointF(); s.sel=None; s.vsel=-1; s.region=[]; s.rband=None; s.on=True; s.ruler=[]; s.edit=None; s.bd=None; s.bdkey=None; s.clip=None; s.box=None
        s.leg=[Legend(s,k) for k in range(3)]; s.tleg=TimeLegend(s); s.blink=QTimer(s); s.blink.timeout.connect(s._blink); s.blink.start(500); s.placed=False
        s.fly=QLabel(s); s.fly.setStyleSheet('background:#ffffe1;border:1px solid #767676;padding:1px 3px'); s.fly.hide(); s.ft=QTimer(s); s.ft.setSingleShot(True); s.ft.timeout.connect(s._fly); s.inlet=icon('Fmap_ImageCollection1',0)
    # ---- view
    def X(s,x): return (x-s.cx)/s.wpp+s.width()/2
    def Y(s,y): return s.height()/2-(y-s.cy)/s.wpp
    def W(s,p): return s.cx+(p.x()-s.width()/2)*s.wpp,s.cy-(p.y()-s.height()/2)*s.wpp
    def base(s):
        d=s.app.proj.dims; w,h=max(1,s.width()),max(1,s.height()); return max((d[2]-d[0])/w,(d[3]-d[1])/h) or 1
    def ratio(s): return 100/s.zf
    def apply(s): s.wpp=s.base()*s.zf; s.redraw(); s.viewchanged.emit()
    def extent(s): d=s.app.proj.dims; s.zooms=[]; s.zf=1; s.cx,s.cy=(d[0]+d[2])/2,(d[1]+d[3])/2; s.apply()
    def resizeEvent(s,e): s.wpp=s.base()*s.zf; s.redraw(); s._place(e.oldSize()); s.viewchanged.emit()
    def _place(s,old):
        if not s.placed:
            y=4
            for l in s.leg: l.move(4,y); y+=l.height()+4
            s.placed=True
        s.tleg.move(s.width()-s.tleg.width()-4,4)
    def zoom_to(s,cx,cy,zf): s.zooms.append((s.cx,s.cy,s.zf)); s.cx,s.cy,s.zf=cx,cy,zf; s.apply()
    def zoom_in(s,r=None):
        if r and r.width()>6 and r.height()>6:
            a,b=s.W(r.topLeft()),s.W(r.bottomRight()); k=max((b[0]-a[0])/s.width(),(a[1]-b[1])/s.height()); s.zoom_to((a[0]+b[0])/2,(a[1]+b[1])/2,max(1e-5,k/s.base()))
        else: x,y=s.W(r.topLeft() if r else QPointF(s.width()/2,s.height()/2)); s.zoom_to(x,y,s.zf/2)
    def zoom_out(s):
        if s.zooms: s.cx,s.cy,s.zf=s.zooms.pop(); s.apply()
        else: s.zf*=2; s.apply()
    def wheelEvent(s,e):
        d=e.angleDelta().y() or e.pixelDelta().y()
        if not d: return
        k=.8 if d>0 else 1.25; x,y=s.W(e.position()); s.zf=max(1e-6,min(1000,s.zf*k)); w=s.base()*s.zf; s.cx=x-(e.position().x()-s.width()/2)*w; s.cy=y+(e.position().y()-s.height()/2)*w; s.apply()
    def redraw(s): s.dirty=True; s.update(); s.drawn.emit()
    def sync_legends(s):
        for k,l in enumerate(s.leg): l.setVisible(l.want and s.app.var[k]>0); l.update()
        t=s.app.res is not None and any(s.app.var[k]>=VARS_OUT[k] for k in range(3)); s.tleg.setVisible(s.tleg.want and t)
        if t: s.tleg.setText(f'{s.app.res.date(s.app.period):%m/%d/%Y %H:%M:%S}')
    # ---- painting
    def nodept(s,n): return None if n is None or n.x is None else (s.X(n.x),s.Y(n.y))
    def linkpts(s,l):
        a,b=s.nodept(l.n1),s.nodept(l.n2)
        return None if a is None or b is None else [a]+[(s.X(x),s.Y(y)) for x,y in l.verts]+[b]
    def midseg(s,P):
        n=len(P)-2
        if n<1: return P[0],P[-1]
        k=n//2; return (P[k] if k>=1 else P[0]),P[1+k]
    def paintEvent(s,e):
        if s.dirty or s.cache is None or s.cache.size()!=s.size()*s.devicePixelRatio():
            s.cache=QPixmap(s.size()*s.devicePixelRatio()); s.cache.setDevicePixelRatio(s.devicePixelRatio()); p=QPainter(s.cache); s.draw(p); p.end(); s.dirty=False
        p=QPainter(s); p.drawPixmap(0,0,s.cache); s.overlay(p)
    def backdrop(s):
        b=s.app.proj.backdrop
        if not b or not b.get('file'): return None
        k=(b['file'],bool(b.get('gray')),bool(b.get('water')))
        if s.bdkey!=k:
            s.bdkey=k; im=QImage(b['file'])
            if not im.isNull():
                if k[1]: im=im.convertToFormat(QImage.Format_Grayscale8).convertToFormat(QImage.Format_RGB32)
                if k[2]: im=im.convertToFormat(QImage.Format_RGB32); q=QPainter(im); q.fillRect(im.rect(),QColor(255,255,255,150)); q.end()
            s.bd=None if im.isNull() else im
        return s.bd
    def draw(s,p):
        a=s.app; P=a.proj; o=s.o; back=QColor(BACK[o.back]); fore=QColor(FORE[o.back]); gray=QColor(GRAY[o.back]); R=s.rect(); p.fillRect(R,back); s.box=R
        im=s.backdrop()
        if im is not None and P.backdrop.get('visible',True):
            d=P.backdrop['dims']; p.setRenderHint(QPainter.SmoothPixmapTransform); p.drawImage(QRectF(QPointF(s.X(d[0]),s.Y(d[3])),QPointF(s.X(d[2]),s.Y(d[1]))),im)
        p.setRenderHint(QPainter.Antialiasing); nf=p.font(); nf.setFamily('Arial'); nf.setPixelSize(round(o.notsize*4/3)); p.setFont(nf); fm=QFontMetricsF(nf); ch=fm.height(); it=QFont(nf); it.setItalic(True); zr=s.ratio(); note=zr>=o.notzoom; sym=zr>=o.symzoom
        W,H=s.width(),s.height(); vals=[a.values(k) for k in range(3)]; ci=[a.color_index(k,vals[k]) for k in range(3)]; q=a.query; qs=q[1]() if q else (); qc=QColor('#ff0000')
        def col(k,id):
            if q: return (qc,4) if q[0]==k and id in qs else (gray,-1)
            i=ci[k].get(id,-1)
            if a.var[k]<=0 or i<0: return gray,-1
            return QColor(a.colors[k][i]),i
        def text(x,y,t,f=nf):
            if not o.nottrans: p.fillRect(QRectF(x,y,fm.horizontalAdvance(t)+1,ch),back)
            p.setFont(f); p.setPen(gray); p.drawText(QPointF(x,y+fm.ascent()),t)
        vis=lambda x,y,m=40:-m<=x<=W+m and -m<=y<=H+m
        if o.subs:
            for c in P[SUBCATCH].values():
                pts=[QPointF(s.X(x),s.Y(y)) for x,y in c.verts]; cc,i=col(0,c.id); z=P.centroid(c)
                if pts:
                    b=QPolygonF(pts)
                    if not b.boundingRect().adjusted(-1,-1,1,1).intersects(QRectF(R)): 
                        if not z: continue
                    if len(pts)>2:
                        p.setPen(Qt.NoPen); f=FILLS[o.fill]
                        if f!=Qt.NoBrush: p.setBrush(QBrush(cc,f)); p.drawPolygon(b)
                    if o.subline>0: p.setPen(QPen(fore if a.var[0]<=0 or True else cc,o.subline)); p.setBrush(Qt.NoBrush); p.drawPolygon(b)
                if not z: continue
                x,y=s.X(z[0]),s.Y(z[1]); n=o.subsize
                if o.sublink:
                    t=c.data[K.SUBCATCH_OUTLET_INDEX]; t1=P.node(t); q1=s.nodept(t1)
                    if not t1:
                        t2=P.subcatch(t); q1=None
                        if t2 and t2 is not c: zz=P.centroid(t2); q1=zz and (s.X(zz[0]),s.Y(zz[1]))
                    if q1: p.setPen(QPen(fore,1,Qt.DotLine)); p.drawLine(QPointF(x,y),QPointF(*q1))
                if n>0: p.setPen(QPen(fore,1)); p.setBrush(cc); p.drawRect(QRectF(x-n+.5,y-n+.5,2*n,2*n))
                if note and vis(x,y):
                    if o.subid: text(x,y-n-ch-1,c.id)
                    if o.subval and a.var[0]>0 and c.id in vals[0]: text(x,y+n+2,a.fmtval(0,vals[0][c.id]),it)
        labs=[]
        if o.links:
            for l in P.links():
                pts=s.linkpts(l)
                if not pts: continue
                xs=[z[0] for z in pts]; ys=[z[1] for z in pts]
                if max(xs)<0 or min(xs)>W or max(ys)<0 or min(ys)>H: continue
                cc,i=col(2,l.id); size=o.linksize+(2*max(0,i) if o.linkprop else 0); pg=QPolygonF([QPointF(*z) for z in pts]); p.setBrush(Qt.NoBrush)
                if o.linkborder and cc!=fore: p.setPen(QPen(fore,size+2)); p.drawPolyline(pg)
                p.setPen(QPen(cc,size)); p.drawPolyline(pg); p1,p2=s.midseg(pts); off=size; mx,my=(p1[0]+p2[0])/2,(p1[1]+p2[1])/2; an=math.atan2(p2[1]-p1[1],p2[0]-p1[0]); sn,cs=math.sin(an),math.cos(an)
                p.setBrush(cc); flow=1
                if o.arrow and a.res and a.var[2]>=K.LINKOUTVAR1:
                    v=a.res.value(LINK,l.id,K.FLOW,a.period); flow=-1 if v is not None and v<0 else 1
                if l.cat!=CONDUIT and o.linksym and sym:
                    n=SYM+size; p.setPen(QPen(fore,1))
                    if l.cat==PUMP: s.pumpsym(p,mx,my,n,1 if p2[0]>=p1[0] else -1,sn,cs)
                    else: s.arrow(p,mx,my,2,n,1.0,sn,cs); s.arrow(p,mx,my,2,n,1.0,-sn,-cs)
                    off+=SYM
                else:
                    if l.cat==CONDUIT and l.inlet and o.linksym and sym: p.drawPixmap(QPointF(mx-5,my-5),s.inlet.pixmap(QSize(10,10)))
                    if o.arrow and zr>=o.arrowzoom: p.setPen(QPen(fore,1)); s.arrow(p,mx+flow*cs*o.arrowsize*1.5,my+flow*sn*o.arrowsize*1.5,o.arrow,o.arrowsize*3,.5,flow*sn,flow*cs); off+=o.arrowsize//2
                if note: labs.append((l,p1,p2,off,mx,my))
        for l,p1,p2,off,mx,my in labs:
            flat=abs(p2[1]-p1[1])<off; down=p1[1]<p2[1] and p1[0]<p2[0]
            if o.linkid: w=fm.horizontalAdvance(l.id); text(mx-w/2,my-off-ch,l.id) if flat else text(mx-w-off,my+off if down else my-off-ch,l.id)
            if o.linkval and a.var[2]>0 and l.id in vals[2]: t=a.fmtval(2,vals[2][l.id]); w=fm.horizontalAdvance(t); text(mx-w/2,my+off,t,it) if flat else text(mx+off,my-off-ch if down else my+off,t,it)
        if o.nodes:
            for n in P.nodes():
                z=s.nodept(n)
                if not z or not(vis(*z) or n.verts): continue
                x,y=z; cc,i=col(1,n.id); w=o.nodesize+(max(0,i) if o.nodeprop else 0); pen=QPen(fore if o.nodeborder else cc,1); extra=0; ss=o.nodesym and sym
                if n.cat==STORAGE:
                    if len(n.verts)>2: p.setPen(QPen(fore,1)); p.setBrush(QColor('#bfd9f2')); p.drawPolygon(QPolygonF([QPointF(s.X(u),s.Y(v)) for u,v in n.verts]))
                    p.setPen(pen); p.setBrush(cc)
                    if ss: v=2*w; p.drawRect(QRectF(x-v+.5,y-w+.5,2*v+1,2*w+1)); p.drawPolyline(QPolygonF([QPointF(x-v+.5,y-v+.5),QPointF(x-v+.5,y+w+1.5),QPointF(x+v+1.5,y+w+1.5),QPointF(x+v+1.5,y-v+.5)])); extra=w
                    else: p.drawRect(QRectF(x-w,y-w,2*w,2*w))
                else:
                    p.setPen(pen); p.setBrush(cc)
                    if n.cat==OUTFALL and ss: v=w+1; p.drawPolygon(QPolygonF([QPointF(x-v,y-v),QPointF(x,y+v),QPointF(x+v,y-v)]))
                    elif n.cat==DIVIDER and ss: v=w+1; p.drawPolygon(QPolygonF([QPointF(x,y-v),QPointF(x+v,y),QPointF(x,y+v),QPointF(x-v,y)]))
                    else: p.drawEllipse(QPointF(x,y),w,w)
                if note:
                    if o.nodeid: text(x,y-w-ch-1-(extra+1 if extra else 0),n.id)
                    if o.nodeval and a.var[1]>0 and n.id in vals[1]: text(x,y+w+2+extra,a.fmtval(1,vals[1][n.id]),it)
        if o.gages:
            g=icon('Fmain_ProjectImageCollection',8).pixmap(QSize(16,16))
            for r in P[RAINGAGE].values():
                if r.x is None: continue
                x,y=s.X(r.x),s.Y(r.y); p.drawPixmap(QPointF(x,y),g)
                if o.gageid and note: text(x+16,y,r.id)
        if o.labels and zr>=o.labzoom:
            for l in P[MAPLABEL].values():
                r=s.labrect(l)
                if r is None: continue
                p.setFont(s.labfont(l))
                if not o.labtrans: p.fillRect(r,back)
                p.setPen(fore); p.drawText(r,Qt.AlignLeft|Qt.AlignTop|Qt.TextDontClip,l.extra['text'])
    def labfont(s,l): e=l.extra; f=QFont(e['font']); f.setPixelSize(max(4,round(num(e['size'],10)*4/3))); f.setBold(e['bold']); f.setItalic(e['italic']); return f
    def labrect(s,l):
        if l.x is None: return None
        x,y=s.X(l.x),s.Y(l.y); n=l.extra['anchor'] and (s.app.proj.node(l.extra['anchor']) or s.app.proj.subcatch(l.extra['anchor']))
        if n:
            z=s.app.proj.centroid(n) if n.cat==SUBCATCH else (n.x,n.y)
            if z and z[0] is not None: b=s.base(); x=s.X(z[0])+(l.x-z[0])/b; y=s.Y(z[1])-(l.y-z[1])/b
        m=QFontMetricsF(s.labfont(l)); return QRectF(x,y,m.horizontalAdvance(l.extra['text'])+2,m.height())
    def arrow(s,p,x,y,st,z,r,sn,cs):
        a=QPointF(x+(-cs+r*sn)*z,y-(sn+r*cs)*z); b=QPointF(x+(-cs-r*sn)*z,y-(sn-r*cs)*z); t=QPointF(x,y)
        if st==1: p.drawPolyline(QPolygonF([a,t,b]))
        elif st==2: p.drawPolygon(QPolygonF([t,a,b]))
        else: p.drawPolygon(QPolygonF([t,a,QPointF(x-.67*cs*z,y-.67*sn*z),b]))
    def pumpsym(s,p,x,y,z,d,sn,cs):
        R=2*z; p.drawPolygon(QPolygonF([QPointF(x,y),QPointF(x+cs*R,y+sn*R),QPointF(x+(cs+.5*sn*d)*R,y+(sn-.5*cs*d)*R),QPointF(x+.5*sn*R*d,y-.5*cs*R*d)])); p.drawEllipse(QPointF(x,y),z,z)
    def selrect(s):
        o=s.sel
        if not o or s.app.proj[o.cat].get(o.id) is not o: return None
        v=s.o; z=None
        if o.cat==SUBCATCH and v.subs: c=s.app.proj.centroid(o); z=c and (s.X(c[0]),s.Y(c[1])); n=max(PIXTOL,v.subsize+1)
        elif o.cat in NODE_CATS and v.nodes: z=s.nodept(o); n=max(PIXTOL,v.nodesize+1)
        elif o.cat in LINK_CATS and v.links:
            q=s.linkpts(o); n=max(PIXTOL,v.linksize+1)
            if q: a,b=s.midseg(q); z=((a[0]+b[0])/2,(a[1]+b[1])/2)
        elif o.cat==MAPLABEL: return s.labrect(o)
        elif o.cat==RAINGAGE and o.x is not None: return QRectF(s.X(o.x),s.Y(o.y),16,16)
        return QRectF(z[0]-n,z[1]-n,2*n+1,2*n+1) if z else None
    def _blink(s):
        if s.sel and s.app.prefs.get('blink',True): s.on=not s.on; r=s.selrect(); r and s.update(r.toAlignedRect().adjusted(-2,-2,2,2))
        elif not s.on: s.on=True; s.update()
    def overlay(s,p):
        fg=QColor(FORE[s.o.back]); vt=s.tool==VERTEX and s.sel and (s.sel.cat in LINK_CATS or s.sel.cat in(SUBCATCH,STORAGE))
        if vt:
            for i,(x,y) in enumerate(s.sel.verts): p.setPen(fg); p.setBrush(fg if i==s.vsel else QColor(BACK[s.o.back])); p.drawRect(QRectF(s.X(x)-4,s.Y(y)-4,8,8))
        elif s.sel and s.on:
            r=s.selrect()
            if r: p.setCompositionMode(QPainter.RasterOp_SourceXorDestination if False else QPainter.CompositionMode_Difference); p.fillRect(r,QColor('white')); p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.setBrush(Qt.NoBrush); p.setPen(QPen(fg,1,Qt.DashLine)); m=s.mouse
        F=s.fence or s.ruler
        if F: p.drawPolyline(QPolygonF([QPointF(s.X(x),s.Y(y)) for x,y in F]+[m]))
        if s.region and s.tool in(REGION,SELECT): p.drawPolygon(QPolygonF([QPointF(s.X(x),s.Y(y)) for x,y in s.region]))
        if s.linking: n=s.linking[0]; p.drawPolyline(QPolygonF([QPointF(s.X(n.x),s.Y(n.y))]+[QPointF(s.X(x),s.Y(y)) for x,y in s.linking[1:]]+[m]))
        if s.rband: p.drawRect(s.rband)
        if s.moving and s.press and s.sel: o=s.sel; d=m-s.press; q=s.selrect(); q and p.drawRect(q.translated(d))
    # ---- hit testing
    def hit(s,pt,cats=None):
        P=s.app.proj; x,y=pt.x(),pt.y(); o=s.o; ok=lambda c:cats is None or c in cats; t=PIXTOL
        if o.labels and ok(MAPLABEL):
            for l in P[MAPLABEL].values():
                r=s.labrect(l)
                if r and r.contains(pt): return l
        if o.gages and ok(RAINGAGE):
            for g in P[RAINGAGE].values():
                if g.x is not None and QRectF(s.X(g.x),s.Y(g.y),16,16).contains(pt): return g
        if o.nodes:
            b=None; bd=max(t,o.nodesize)+3
            for c in NODE_CATS:
                if ok(c):
                    for n in P[c].values():
                        if n.x is None: continue
                        d=max(abs(s.X(n.x)-x),abs(s.Y(n.y)-y))
                        if d<bd: b,bd=n,d
            if b: return b
        if o.links:
            b=None; bd=t
            for c in LINK_CATS:
                if ok(c):
                    for l in P[c].values():
                        q=s.linkpts(l)
                        if q:
                            d=min(segdist(x,y,u,v) for u,v in zip(q,q[1:]))
                            if d<bd: b,bd=l,d
            if b: return b
        w=s.W(pt)
        if o.subs and ok(SUBCATCH):
            for c in P[SUBCATCH].values():
                z=P.centroid(c)
                if z and max(abs(s.X(z[0])-x),abs(s.Y(z[1])-y))<=max(t,o.subsize): return c
            for c in P[SUBCATCH].values():
                if len(c.verts)>2 and inpoly(*w,c.verts): return c
        if ok(STORAGE):
            for n in P[STORAGE].values():
                if len(n.verts)>2 and inpoly(*w,n.verts): return n
    # ---- tools
    def settool(s,t):
        if t==EXTENT: s.extent(); return
        if t==ZOOMOUT: s.zoom_out(); return
        s.cancel(); s.tool=t; s.region=[] if t!=SELECT else s.region
        if t==VERTEX: s.vsel=0 if s.sel and s.sel.verts else -1
        c={SELECT:Qt.ArrowCursor,VERTEX:Qt.PointingHandCursor,PAN:Qt.OpenHandCursor,ALIGN:Qt.SizeAllCursor,MAPLABEL:Qt.IBeamCursor}.get(t,Qt.CrossCursor); s.setCursor(c); s.fly.hide()
        if t==MAPLABEL and not s.o.labels: s.o.labels=True; s.redraw()
        s.update(); s.app.tool_changed(t)
    def cancel(s): s.fence=[]; s.linking=[]; s.ruler=[]; s.rband=None; s.press=None; s.moving=False; s.update()
    def mousePressEvent(s,e):
        s.setFocus(); s.fly.hide(); p=e.position(); w=s.W(p); t=s.tool; s.mouse=p; L=e.button()==Qt.LeftButton
        if e.button()==Qt.MiddleButton or (t==PAN and L): s.press=p; s.pan0=(s.cx,s.cy); s.panning=True; s.setCursor(Qt.ClosedHandCursor); return
        if e.button()==Qt.RightButton: s.rightclick(p,e.globalPosition().toPoint()); return
        if not L: return
        if t==SELECT:
            o=s.hit(p); s.region=[]
            if o: s.app.select(o); s.press=p
            s.update()
        elif t==VERTEX:
            if s.sel:
                i=next((i for i,(x,y) in enumerate(s.sel.verts) if abs(s.X(x)-p.x())<6 and abs(s.Y(y)-p.y())<6),-1) if s.sel.cat in(SUBCATCH,STORAGE,*LINK_CATS) else -1
                if i>=0: s.vsel=i; s.press=p; s.update(); return
            o=s.hit(p,(SUBCATCH,STORAGE,*LINK_CATS))
            if o: s.app.select(o); s.vsel=0 if o.verts else -1; s.update()
        elif t==REGION or t in(SUBCATCH,STORAGE):
            if t!=REGION and s.o.snap>0: w=s.snapped(p,w)
            if t==REGION and not s.fence: s.region=[]
            s.fence.append(w); s.update()
        elif t==RULER: s.ruler.append(w); s.update()
        elif t==ZOOMIN: s.press=p; s.rband=None
        elif t==ALIGN: s.press=p; s.bd0=list(s.app.proj.backdrop['dims'])
        elif t in(RAINGAGE,JUNCTION,OUTFALL,DIVIDER): s.app.add_visual(t,w)
        elif t==MAPLABEL: s.label_edit(p)
        elif t in LINK_CATS:
            n=s.hit(p,NODE_CATS)
            if not s.linking:
                if n: s.linking=[n]
            elif n:
                if n is not s.linking[0]: a=s.linking; s.linking=[]; s.app.add_link(t,a[0],n,a[1:])
            else: s.linking.append(w)
            s.update()
    def snapped(s,p,w):
        b=s.o.snap; r=w
        for c in s.app.proj[SUBCATCH].values():
            for x,y in c.verts:
                d=math.hypot(s.X(x)-p.x(),s.Y(y)-p.y())
                if d<=b: b,r=d,(x,y)
        return r
    def label_edit(s,p):
        if s.edit: s._labdone()
        s.edit=QLineEdit(s); s.edit.pt=s.W(p); s.edit.setGeometry(int(p.x()),int(p.y()),140,20); s.edit.show(); s.edit.setFocus(); s.edit.editingFinished.connect(s._labdone)
    def _labdone(s):
        e=s.edit
        if not e: return
        s.edit=None; t=e.text().strip(); e.hide(); e.deleteLater()
        if t: s.app.add_label(t,e.pt)
    def mouseMoveEvent(s,e):
        p=e.position(); s.mouse=p; w=s.W(p); s.app.show_xy(*w); t=s.tool; b=e.buttons()
        if getattr(s,'panning',False) and s.press: d=p-s.press; s.cx=s.pan0[0]-d.x()*s.wpp; s.cy=s.pan0[1]+d.y()*s.wpp; s.redraw(); s.viewchanged.emit(); return
        if b&Qt.LeftButton and s.press:
            if t==SELECT and s.sel and (s.moving or (p-s.press).manhattanLength()>4): s.moving=True; s.update()
            elif t==VERTEX and 0<=s.vsel<len(s.sel.verts): s.sel.verts[s.vsel]=w; s.moving=True; s.redraw()
            elif t==ZOOMIN: s.rband=QRectF(s.press,p).normalized(); s.update()
            elif t==ALIGN: d=p-s.press; k=s.bd0; dx,dy=d.x()*s.wpp,-d.y()*s.wpp; s.app.proj.backdrop['dims']=[k[0]+dx,k[1]+dy,k[2]+dx,k[3]+dy]; s.redraw()
        elif s.fence or s.linking or s.ruler: s.update()
        elif t==SELECT and s.app.prefs.get('flyover',True): s.fly.hide(); s.ft.start(350)
    def mouseReleaseEvent(s,e):
        p=e.position()
        if getattr(s,'panning',False): s.panning=False; s.press=None; s.settool_cursor(); return
        if e.button()!=Qt.LeftButton: return
        t=s.tool; pr=s.press; s.press=None
        if t==SELECT and s.moving and pr and s.sel: d=p-pr; s.moving=False; s.move_obj(s.sel,d.x()*s.wpp,-d.y()*s.wpp)
        elif t==VERTEX and s.moving: s.moving=False; s.app.geometry_changed(s.sel)
        elif t==ZOOMIN and pr: r=s.rband; s.rband=None; s.zoom_in(r or QRectF(pr,pr))
        elif t==ALIGN and pr: s.app.touch(False)
        s.moving=False; s.update()
    def settool_cursor(s): t=s.tool; s.setCursor({SELECT:Qt.ArrowCursor,VERTEX:Qt.PointingHandCursor,PAN:Qt.OpenHandCursor,MAPLABEL:Qt.IBeamCursor}.get(t,Qt.CrossCursor))
    def move_obj(s,o,dx,dy):
        if o.cat in LINK_CATS: o.verts=[(x+dx,y+dy) for x,y in o.verts]
        else:
            if o.x is not None: o.x+=dx; o.y+=dy
            if o.cat in(SUBCATCH,STORAGE): o.verts=[(x+dx,y+dy) for x,y in o.verts]
        s.app.geometry_changed(o)
    def mouseDoubleClickEvent(s,e):
        t=s.tool
        if t==SELECT:
            o=s.hit(e.position())
            if o: s.app.select(o); s.app.edit_object()
        elif t==RULER: s.finish()
        elif t==VERTEX: s.settool(SELECT)
        elif t in(SUBCATCH,STORAGE,REGION): s.finish()
        else: s.mousePressEvent(e)
    def finish(s):
        t=s.tool
        if s.ruler: r=s.ruler; s.ruler=[]; s.measure(r); s.update()
        elif s.fence:
            f=s.fence; s.fence=[]
            g=[f[0]]+[b for a,b in zip(f,f[1:]) if a!=b]
            if t==REGION:
                if len(g)>2: s.region=g; s.settool(SELECT)
            else: s.app.add_polygon(t,g)
            s.update()
    def measure(s,r):
        P=s.app.proj; u=P.map_units; n=len(r)
        class F: pass
        L=sum(math.dist(a,b) for a,b in zip(r,r[1:])); un={'None':'','Feet':'ft','Meters':'m','Degrees':'deg'}[u]; m=f'Distance = {L:,.2f} {un}'
        if n>2:
            A=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(r,r[1:]+r[:1])))/2; ac=P.calc_area(type('o',(),{'verts':r})()); m+=f'\nArea = {A:,.2f} {un+"²" if un else ""}\n         ({ac:,.4f} {"hectares" if P.metric() else "acres"})'
        QMessageBox.information(s,'Measurement',m)
    def rightclick(s,p,g):
        t=s.tool; a=s.app
        if t in(SUBCATCH,STORAGE,REGION) and s.fence: s.finish(); return
        if t==RULER and s.ruler: s.ruler.append(s.W(p)); s.finish(); return
        if s.linking: s.linking=[]; s.update(); return
        if t==VERTEX and s.sel:
            i=next((i for i,(x,y) in enumerate(s.sel.verts) if abs(s.X(x)-p.x())<6 and abs(s.Y(y)-p.y())<6),-1)
            if i>=0: s.vsel=i; s.update()
            m=QMenu(s); A=m.addAction; x=A('Add Vertex',s.addvertex); A('Delete Vertex',s.delvertex).setEnabled(s.vsel>=0); A('Delete All',s.delall).setEnabled(s.sel.cat in LINK_CATS and bool(s.sel.verts)); m.addSeparator(); A('Quit Editing',lambda:s.settool(SELECT)); m.exec(g); return
        if t!=SELECT: s.settool(SELECT); return
        o=s.hit(p)
        if not o: a.map_popup(g); return
        a.select(o); s.menu_for(o).exec(g)
    def menu_for(s,o):
        a=s.app; m=QMenu(s); A=m.addAction; A('Copy',lambda:s.copyobj(o)); A('Paste',lambda:s.pasteobj(o)).setEnabled(bool(s.clip) and s.clip[0]==o.cat); A('Delete',a.delete_object); L=o.cat in LINK_CATS
        if L: A('Reverse',lambda:a.reverse_link(o))
        if L or o.cat in NODE_CATS:
            c=m.addMenu('Convert to ...')
            for t in(LINK_CATS if L else NODE_CATS):
                if t!=o.cat: c.addAction(LABELS[t],lambda t=t:a.convert_object(o,t))
        m.addSeparator()
        if L or o.cat in(SUBCATCH,STORAGE): A('Vertices',lambda:s.settool(VERTEX))
        A('Properties',a.edit_object); return m
    def copyobj(s,o): import copy; s.clip=(o.cat,{k:copy.deepcopy(getattr(o,k)) for k in('data','infil','gw','landuses','lids','loadings','dwf','dxf','rdii','treat','extra')})
    KEEP={RAINGAGE:4,SUBCATCH:5,JUNCTION:5,OUTFALL:5,DIVIDER:5,STORAGE:5,CONDUIT:5,PUMP:5,ORIFICE:5,WEIR:5,OUTLET:5}
    def pasteobj(s,o):
        import copy; c,d=s.clip; n=s.KEEP.get(c,0); q=copy.deepcopy(d)
        if c==MAPLABEL: t=o.extra['text']; o.extra=q['extra']; o.extra['text']=t; o.extra['anchor']=''
        else:
            keep=o.data[:n]
            for k,v in q.items(): 
                if k!='extra': setattr(o,k,v)
            o.data[:n]=keep
        s.app.touch(); s.app.refresh_editor(); s.redraw()
    def addvertex(s):
        o=s.sel
        if not o: return
        v=o.verts
        if o.cat in LINK_CATS and not v: v.append(((o.n1.x+o.n2.x)/2,(o.n1.y+o.n2.y)/2)); s.vsel=0
        elif v:
            i=max(0,s.vsel); a=v[i]; b=v[(i+1)%len(v)] if o.cat not in LINK_CATS else (v[i+1] if i+1<len(v) else (o.n2.x,o.n2.y)); v.insert(i+1,((a[0]+b[0])/2,(a[1]+b[1])/2)); s.vsel=i+1
        s.app.geometry_changed(o)
    def delvertex(s):
        o=s.sel
        if o and 0<=s.vsel<len(o.verts) and (o.cat in LINK_CATS or len(o.verts)>3): o.verts.pop(s.vsel); s.vsel=min(s.vsel,len(o.verts)-1); s.app.geometry_changed(o)
    def delall(s):
        if s.sel and s.sel.cat in LINK_CATS: s.sel.verts=[]; s.vsel=-1; s.app.geometry_changed(s.sel)
    def keyPressEvent(s,e):
        k=e.key(); t=s.tool
        if k in(Qt.Key_Delete,Qt.Key_Backspace):
            if t==VERTEX: s.delvertex()
            elif s.region: s.app.group_delete()
            elif s.sel: s.app.delete_object()
        elif k==Qt.Key_Insert and t==VERTEX: s.addvertex()
        elif k in(Qt.Key_Return,Qt.Key_Enter):
            if s.fence or s.ruler: s.finish()
            elif s.sel: s.app.edit_object()
        elif k==Qt.Key_Escape:
            if s.fence or s.linking or s.ruler: s.cancel()
            else: s.settool(SELECT)
        elif k in(Qt.Key_Plus,Qt.Key_Equal): s.zoom_in()
        elif k==Qt.Key_Minus: s.zoom_out()
        elif k==Qt.Key_Home: s.extent()
        elif k in(Qt.Key_Left,Qt.Key_Right,Qt.Key_Up,Qt.Key_Down): d=s.wpp*40; s.cx+=d*((k==Qt.Key_Right)-(k==Qt.Key_Left)); s.cy+=d*((k==Qt.Key_Up)-(k==Qt.Key_Down)); s.apply()
        else: super().keyPressEvent(e)
    def leaveEvent(s,e): s.ft.stop(); s.fly.hide()
    def _fly(s):
        if s.tool!=SELECT or s.press or not s.isVisible(): return
        o=s.hit(s.mouse)
        if not o or o.cat==MAPLABEL: return
        a=s.app; t=f'{LABELS[o.cat]} {o.id}'
        k=SUB if o.cat==SUBCATCH else NODE if o.cat in NODE_CATS else LINK if o.cat in LINK_CATS else None
        if k is not None and a.var[k]>0:
            v=a.values(k).get(o.id); t+=f'\n{var_name(k,a.var[k],a.proj)}: '+('N/A' if v is None else a.fmtval(k,v)+' '+var_units(k,a.var[k],a.proj))
        s.fly.setText(t); s.fly.adjustSize(); x=int(min(s.mouse.x()+12,s.width()-s.fly.width()-2)); y=int(min(s.mouse.y()+16,s.height()-s.fly.height()-2)); s.fly.move(x,y); s.fly.show(); s.fly.raise_()
    def region_objs(s):
        if s.region=='all' or not s.region: return []
        P=s.app.proj; r=s.region; R=[]
        for c in(RAINGAGE,*NODE_CATS,MAPLABEL): R+=[o for o in P[c].values() if o.x is not None and inpoly(o.x,o.y,r)]
        for l in P.links():
            if l.n1 and l.n2 and l.n1.x is not None and l.n2.x is not None and inpoly(l.n1.x,l.n1.y,r) and inpoly(l.n2.x,l.n2.y,r): R.append(l)
        for c in P[SUBCATCH].values():
            z=P.centroid(c)
            if z and inpoly(*z,r): R.append(c)
        return R
    def select_all(s):
        d=s.app.proj.dims; e=s.app.proj.extent() or d; m=.02*max(e[2]-e[0],e[3]-e[1],1); s.region=[(min(d[0],e[0])-m,min(d[1],e[1])-m),(max(d[2],e[2])+m,min(d[1],e[1])-m),(max(d[2],e[2])+m,max(d[3],e[3])+m),(min(d[0],e[0])-m,max(d[3],e[3])+m)]; s.update()
VARS_OUT=[K.SUBCATCHOUTVAR1,K.NODEOUTVAR1,K.LINKOUTVAR1]
class MapForm(QWidget):
    """map canvas with the vertical tool palette"""
    def __init__(s,app):
        super().__init__(); s.setWindowTitle('Study Area Map'); s.canvas=MapCanvas(app); s.bar=QWidget(); s.bar.setFixedWidth(27); s.bar.setStyleSheet('QWidget{background:#f0f0f0} QToolButton{border:1px solid transparent;padding:0} QToolButton:hover{background:#e5f1fb;border-color:#99ccff} QToolButton:checked{background:#cce4f7;border-color:#005499}'); s.btn={}; g=QButtonGroup(s); g.setExclusive(True); y=0; L=QVBoxLayout(s.bar); L.setContentsMargins(2,0,2,0); L.setSpacing(0)
        for t in next(k for k in FORMS['Fmap']['k'] if k['n']=='MapToolBar')['k']:
            p=t['p']; b=QToolButton(); b.setIcon(btn_icon(p['ImageIndex'])); b.setIconSize(QSize(16,16)); b.setToolTip(p['Hint']); b.setFixedSize(23,22); k=p['Tag']; b.setFocusPolicy(Qt.NoFocus)
            if k not in(ZOOMOUT,EXTENT): b.setCheckable(True); g.addButton(b)
            b.clicked.connect(lambda _,k=k:s.canvas.settool(k)); s.btn[k]=b; L.addWidget(b)
        L.addStretch(); s.btn[SELECT].setChecked(True); H=QHBoxLayout(s); H.setContentsMargins(0,0,0,0); H.setSpacing(0); H.addWidget(s.canvas,1); H.addWidget(s.bar)
    def mark(s,t):
        if t in s.btn and s.btn[t].isCheckable(): s.btn[t].setChecked(True)
        else: s.btn[SELECT].setChecked(True)
class Overview(QWidget):
    """Overview Map window"""
    def __init__(s,app): super().__init__(app,Qt.Tool); s.app=app; s.setWindowTitle('Overview Map'); s.resize(220,170); s.setMaximumSize(700,600); s.pm=None; app.mapform.canvas.viewchanged.connect(s.update); app.mapform.canvas.drawn.connect(s.update)
    def scale(s):
        d=s.app.proj.dims; k=max((d[2]-d[0])/max(1,s.width()),(d[3]-d[1])/max(1,s.height())) or 1; return k,(d[0]+d[2])/2,(d[1]+d[3])/2
    def paintEvent(s,e):
        p=QPainter(s); p.fillRect(s.rect(),QColor('white')); k,cx,cy=s.scale(); X=lambda x:(x-cx)/k+s.width()/2; Y=lambda y:s.height()/2-(y-cy)/k; p.setPen(QColor('#808080')); P=s.app.proj
        for c in P[SUBCATCH].values(): p.drawPolygon(QPolygonF([QPointF(X(x),Y(y)) for x,y in c.verts]))
        for l in P.links():
            if l.n1 and l.n2 and l.n1.x is not None and l.n2.x is not None: p.drawPolyline(QPolygonF([QPointF(X(x),Y(y)) for x,y in [(l.n1.x,l.n1.y)]+l.verts+[(l.n2.x,l.n2.y)]]))
        c=s.app.mapform.canvas; a=c.W(QPointF(0,0)); b=c.W(QPointF(c.width(),c.height())); p.setPen(QPen(QColor('red'),2)); p.drawRect(QRectF(QPointF(X(a[0]),Y(a[1])),QPointF(X(b[0]),Y(b[1]))))
    def mousePressEvent(s,e): s.mouseMoveEvent(e)
    def mouseMoveEvent(s,e):
        if e.buttons(): k,cx,cy=s.scale(); c=s.app.mapform.canvas; c.cx=cx+(e.position().x()-s.width()/2)*k; c.cy=cy-(e.position().y()-s.height()/2)*k; c.apply(); s.update()
    def closeEvent(s,e): s.app.sync_menus(); super().closeEvent(e)

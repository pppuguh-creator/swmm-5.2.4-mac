"""Charts drawn directly with Qt (line, scatter, bar, area) with SWMM's default graph styling."""
import math, datetime as dt
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QRect
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QPolygonF, QFontMetricsF, QLinearGradient, QBrush, QPainterPath
from PySide6.QtWidgets import QWidget
SERIES=['#ff0000','#0000ff','#ff00ff','#008000','#808080','#00ff00']
def nice(x):
    if x<=0 or not math.isfinite(x): return 1
    e=10**math.floor(math.log10(x)); f=x/e; return (1 if f<=1 else 2 if f<=2 else 2.5 if f<=2.5 else 5 if f<=5 else 10)*e
def scale(lo,hi,n=6):
    if not(math.isfinite(lo) and math.isfinite(hi)): lo,hi=0,1
    if hi-lo<1e-12*max(1,abs(hi)): hi=lo+(abs(lo)*.1 or 1); lo-= (abs(lo)*.1 if lo else 0)
    st=nice((hi-lo)/n); return math.floor(lo/st+1e-9)*st,math.ceil(hi/st-1e-9)*st,st
def lab(v,st):
    d=max(0,-math.floor(math.log10(st)+1e-9)) if st>0 else 0
    if round(st*10**d,6)%1: d+=1
    return f'{v:.{d}f}' if abs(v)<1e7 else f'{v:.3g}'
class Series:
    def __init__(s,x,y,title='',color=None,right=False,kind='line',pts=False):
        s.x=x; s.y=y; s.title=title; s.color=color; s.right=right; s.kind=kind; s.width=2; s.style=0; s.visible=kind!='point'; s.pvis=pts or kind=='point'; s.pstyle=1; s.psize=3; s.pcolor=color; s.on=True; s.fill=0; s.stack=0; s.edge=None; s.ewidth=1; s.estyle=0; s.evis=True; s.labels=False; s.lstyle=0; s.lback='#ffffe1'; s.lclear=False
class Options:
    def __init__(s):
        s.panel='#f0f0f0'; s.back='#ffffff'; s.back2='#ffffff'; s.legend=True; s.legendpos=2; s.legendframe=True; s.legendcolor='#ffffff'; s.legendclear=False; s.shadow=False; s.tcolor='#0000ff'; s.areacolor='#0000ff'; s.grid=[True,True,False]; s.tfont=('Arial',12,True,False); s.afont=('Arial',8,False,False); s.inverted=False; s.fmt=''
        s.titles=['','','']; s.ranges=[None,None,None]; s.v3d=False; s.pct3d=25; s.legcheck=False; s.legwidth=20; s.lfont=('Arial',8,False,False); s.widths=[2]*6; s.colors=list(SERIES)
    def copy(s): n=Options(); n.__dict__.update({k:(list(v) if isinstance(v,list) else v) for k,v in s.__dict__.items()}); return n
DEFAULTS=Options(); FILL=[Qt.SolidPattern,Qt.NoBrush,Qt.HorPattern,Qt.VerPattern,Qt.BDiagPattern,Qt.FDiagPattern,Qt.CrossPattern,Qt.DiagCrossPattern]
def qf(f): q=QFont(f[0] if f[0]!='Arial' else 'Arial'); q.setPixelSize(round(f[1]*4/3)); q.setBold(f[2]); q.setItalic(f[3]); return q
DFMT=['h:nn','h:nn m/d/yy','m/d yyyy','mmm yyyy','yyyy']
def dfmt(d,f): return {'h:nn':f'{d.hour}:{d.minute:02d}','h:nn m/d/yy':f'{d.hour}:{d.minute:02d}\n{d.month}/{d.day}/{d:%y}','m/d yyyy':f'{d.month}/{d.day}\n{d.year}','mmm yyyy':d.strftime('%b %Y'),'yyyy':str(d.year)}[f]
class Chart(QWidget):
    picked=Signal(float,float)
    def __init__(s,parent=None):
        super().__init__(parent); s.o=DEFAULTS.copy(); s.series=[]; s.title=''; s.xdate=False; s.zoom=None; s.p0=s.p1=None; s.ylog=False; s.setMinimumSize(80,60); s.setMouseTracking(True); s.swap=False; s.lock=False; s.bars=0; s.extra=None; s.over=None; s.topm=0; s.xinv=False; s.foot=''
        s.setToolTip(''); s.R=QRectF()
    def clear(s): s.series=[]; s.zoom=None
    def axis_range(s,which):
        X=[]
        if which==0: X=[v for q in s.series if q.on for v in q.x]
        else: X=[v for q in s.series if q.on and q.right==(which==2) and (q.visible or q.pvis or q.kind!='line') for v in q.y if v is not None and math.isfinite(v)]
        if not X: return 0,1
        return min(X),max(X)
    def paintEvent(s,e): p=QPainter(s); s.render_to(p,QRectF(s.rect())); p.end()
    def render_to(s,p,W):
        o=s.o; p.setRenderHint(QPainter.Antialiasing); p.fillRect(W,QColor(o.panel)); tf,af=qf(o.tfont),qf(o.afont); fm=QFontMetricsF(af); p.setPen(QColor(o.tcolor)); p.setFont(tf); y=W.top()+4
        for l in s.title.split('\n') if s.title else []: h=QFontMetricsF(tf).height(); p.drawText(QRectF(W.left(),y,W.width(),h),Qt.AlignCenter,l); y+=h
        y+=4; p.setFont(af); vis=[q for q in s.series if q.title]; leg=o.legend and vis; L=W.left()+8; R=W.right()-14; B=W.bottom()-6; hh=fm.height(); s.boxes=[]; lm=QFontMetricsF(qf(o.lfont)); lh0=lm.height(); sw=24*max(5,o.legwidth)/20; s.sw=sw
        if leg:
            ws=[lm.horizontalAdvance(q.title)+sw+12+(16 if o.legcheck else 0) for q in vis]
            if o.legendpos>=2:
                rows=[[]]; w=0
                for q,ww in zip(vis,ws):
                    if w+ww>W.width()-30 and rows[-1]: rows.append([]); w=0
                    rows[-1].append((q,ww)); w+=ww
                lw=max(sum(ww for _,ww in r) for r in rows)+6; lh=len(rows)*(lh0+3)+4; lx=W.center().x()-lw/2; ly=y if o.legendpos==2 else B-lh
                s._leg(p,QRectF(lx,ly,lw,lh),rows,lh0); 
                if o.legendpos==2: y+=lh+4
                else: B-=lh+4
            else:
                lw=max(ws)+6; lh=len(vis)*(lh0+3)+4; lx=L if o.legendpos==0 else R-lw; s._leg(p,QRectF(lx,y+20,lw,lh),[[(q,0)] for q in vis],lh0)
                if o.legendpos==0: L+=lw+8
                else: R-=lw+8
        if s.foot: p.setPen(QColor('#0000ff')); p.drawText(QRectF(L,B-hh,R-L,hh+2),Qt.AlignRight|Qt.AlignVCenter,s.foot); B-=hh+2
        y+=s.topm
        # ranges
        has2=any(q.right for q in s.series); has1=not has2 or any(not q.right for q in s.series); rg=[]
        for i in range(3):
            lo,hi=s.axis_range(i)
            if i and any(q.kind in('bar','area') for q in s.series): lo=min(0,lo)
            if o.ranges[i]: rg.append(o.ranges[i])
            elif i==0:
                rg.append((lo,hi,nice((hi-lo)/8) if hi>lo else 1) if not s.bars else (lo-s.bars/2,hi+s.bars/2,s.bars))
                if s.bars: rg[0]=scale(rg[0][0],rg[0][1],8)
            else: rg.append(scale(min(lo,0) if 0<=lo<.5*hi else lo,hi))
        if s.zoom:
            z=s.zoom; rg[0]=(z[0],z[1],nice((z[1]-z[0])/8)); rg[1]=(z[2],z[3],nice((z[3]-z[2])/6))
            if has2 and len(z)>4: rg[2]=(z[4],z[5],nice((z[5]-z[4])/6))
        if s.ylog: rg[1]=(math.floor(math.log10(max(1e-3,min((v for q in s.series for v in q.y if v>0),default=1)))+1e-9),2,1); rg[1]=(min(rg[1][0],1),2,1)
        yl=lambda v,st:lab(v,st)
        def ticks(r):
            a,b,st=r
            if (b-a)/st>60: st=nice((b-a)/8)
            k=math.ceil(a/st-1e-6); t=[]
            while k*st<=b+st*1e-6 and len(t)<200: t.append(k*st); k+=1
            return t
        ly=max([fm.horizontalAdvance((lambda v:f'{10**v:g}')(t) if s.ylog else yl(t,rg[1][2])) for t in ticks(rg[1])] or [10]) if has1 else 0; L+=ly+8+(hh+4 if o.titles[1] else 0)
        if has2: R-=max(fm.horizontalAdvance(yl(t,rg[2][2])) for t in ticks(rg[2]))+8+(hh+4 if o.titles[2] else 0)-10
        two=s.xdate and (o.fmt or '')!='h:nn'; B-=hh*(2 if two else 1)+6+(hh+4 if o.titles[0] else 0); G=QRectF(L,y,max(10,R-L),max(10,B-y)); D3=o.v3d and not s.extra; dz=max(4,min(G.width(),G.height())*o.pct3d/100*.6) if D3 else 0; G=G.adjusted(0,dz,-dz,0) if G.height()>dz+20 else G; s.R=G; s.dz=dz; BW=G.translated(dz,-dz); s.rg=rg
        if D3:
            p.setPen(QPen(QColor('#808080'),1))
            for c,Q in(('#e4e4e4',[G.topLeft(),BW.topLeft(),BW.bottomLeft(),G.bottomLeft()]),('#d2d2d2',[G.bottomLeft(),BW.bottomLeft(),BW.bottomRight(),G.bottomRight()])): p.setBrush(QColor(c)); p.drawPolygon(QPolygonF(Q))
        if o.back!=o.back2: g=QLinearGradient(BW.topLeft(),BW.bottomLeft()); g.setColorAt(0,QColor(o.back2)); g.setColorAt(1,QColor(o.back)); p.fillRect(BW,g)
        else: p.fillRect(BW,QColor(o.back))
        fx=lambda v:G.left()+(lambda u:1-u if s.xinv else u)((v-rg[0][0])/((rg[0][1]-rg[0][0]) or 1))*G.width()
        def fy(v,i=1):
            if s.ylog and i==1: v=math.log10(max(v,1e-9))
            t=(v-rg[i][0])/((rg[i][1]-rg[i][0]) or 1); t=1-t if not(o.inverted and i==1) else t; return G.top()+t*G.height()
        s.fx,s.fy=fx,fy; gp=QPen(QColor('#808080'),0,Qt.DotLine); p.setRenderHint(QPainter.Antialiasing,False)
        # x axis
        xt=ticks(rg[0])
        if s.xdate:
            n=max(2,int(G.width()/70)); span=(rg[0][1]-rg[0][0]); c=[60,300,600,900,1800,3600,7200,10800,14400,21600,43200,86400,172800,345600,604800,1209600,2592000,5184000,7776000,15552000,31536000,63072000]; st=next((k for k in c if span/k<=n),c[-1]); a=math.ceil(rg[0][0]/st)*st; xt=[]
            while a<=rg[0][1]: xt.append(a); a+=st
            f=o.fmt or ('h:nn m/d/yy' if span<86400*8 else 'm/d yyyy' if span<86400*900 else 'yyyy')
        last=-1e9
        for t in xt:
            X=fx(t); p.setPen(gp); o.grid[0] and (p.drawLine(QPointF(X+dz,BW.top()),QPointF(X+dz,BW.bottom())),dz and p.drawLine(QPointF(X,G.bottom()),QPointF(X+dz,BW.bottom()))); p.setPen(QColor('black')); p.drawLine(QPointF(X,G.bottom()),QPointF(X,G.bottom()+4)); u=dfmt(dt.datetime(2000,1,1)+dt.timedelta(seconds=t),f) if s.xdate else lab(t,rg[0][2]); tw=max(fm.horizontalAdvance(k) for k in u.split('\n'))
            if X-tw/2>last+4: p.drawText(QRectF(X-80,G.bottom()+5,160,hh*2.2),Qt.AlignHCenter|Qt.AlignTop,u); last=X+tw/2
        for i in(1,2):
            if i==2 and not has2 or i==1 and not has1: continue
            for t in ticks(rg[i]):
                Y=G.bottom()-(t-rg[i][0])/((rg[i][1]-rg[i][0]) or 1)*G.height() if not(o.inverted and i==1) else G.top()+(t-rg[i][0])/((rg[i][1]-rg[i][0]) or 1)*G.height(); p.setPen(gp); o.grid[i] and (p.drawLine(QPointF(BW.left(),Y-dz),QPointF(BW.right(),Y-dz)),dz and i==1 and p.drawLine(QPointF(G.left(),Y),QPointF(BW.left(),Y-dz))); p.setPen(QColor('black')); X=G.left() if i==1 else G.right()+dz; Y-=dz if i==2 else 0; d=-4 if i==1 else 4; p.drawLine(QPointF(X,Y),QPointF(X+d,Y)); u=f'{10**t:g}' if s.ylog and i==1 else lab(t,rg[i][2])
                p.drawText(QRectF(X-6-100,Y-hh/2,100,hh),Qt.AlignRight|Qt.AlignVCenter,u) if i==1 else p.drawText(QRectF(X+6,Y-hh/2,100,hh),Qt.AlignLeft|Qt.AlignVCenter,u)
        p.setPen(QPen(QColor('black'),1)); p.setBrush(Qt.NoBrush); p.drawRect(BW)
        if dz: p.drawLine(G.topLeft(),G.bottomLeft()); p.drawLine(G.bottomLeft(),G.bottomRight())
        if o.titles[0]: p.drawText(QRectF(G.left(),G.bottom()+6+hh*(2 if two else 1),G.width(),hh+3),Qt.AlignCenter,o.titles[0])
        for i in(1,2):
            if o.titles[i] and (i==1 or has2): p.save(); p.translate(L-ly-hh-10 if i==1 else W.right()-hh-5,G.center().y()); p.rotate(-90); p.drawText(QRectF(-G.height(),0,2*G.height(),hh+3),Qt.AlignCenter,o.titles[i]); p.restore()
        # data
        p.save(); p.setClipRect(G.adjusted(0,-1-dz,1+dz,1)); p.setRenderHint(QPainter.Antialiasing); act=[(k,q) for k,q in enumerate(s.series) if q.on]; n3=max(1,len(act)); th=dz/n3
        for m,(k,q) in reversed(list(enumerate(act))) if dz else enumerate(act):
            p.save(); p.translate(th*m,-th*m) if dz else None
            if not dz: p.setClipRect(G.adjusted(0,-1,1,1))
            s._draw(p,k,q,fx,lambda v,i=2 if q.right else 1:fy(v,i),rg[2 if q.right else 1],G,th*.9); p.restore()
        if s.extra: s.extra(p,fx,fy,G)
        p.restore()
        if s.over: s.over(p,fx,fy,G)
        if s.p0 and s.p1: p.setPen(QPen(QColor('black'),1,Qt.DashLine)); p.setBrush(Qt.NoBrush); p.drawRect(QRectF(s.p0,s.p1).normalized())
    def _draw(s,p,k,q,fx,fy,r,G,th):
        """one data series; th is its thickness in the 3-D view (0 = flat)"""
        o=s.o; c=QColor(q.color or o.colors[k%6]); PS=[Qt.SolidLine,Qt.DashLine,Qt.DotLine,Qt.DashDotLine,Qt.DashDotDotLine]; off=QPointF(th,-th)
        base=10**r[0] if s.ylog and not q.right else r[0]; edge=QPen(QColor(q.edge or ('black' if q.kind=='bar' else c.darker())),q.ewidth,PS[q.estyle]) if q.evis else QPen(Qt.NoPen); br=QBrush(c,FILL[q.fill])
        def quad(a,b,col): p.setBrush(col); p.drawPolygon(QPolygonF([a,b,b+off,a+off]))
        if q.kind=='bar':
            w=s.bars*.95; p.setPen(edge)
            for a,b in zip(q.x,q.y):
                R=QRectF(QPointF(fx(a-w/2),fy(b)),QPointF(fx(a+w/2),fy(max(0,base)))).normalized()
                if th and b: quad(R.topLeft(),R.topRight(),c.lighter(125)); quad(R.bottomRight(),R.topRight(),c.darker(140))
                if q.fill>1: p.fillRect(R,QColor(o.back))
                p.setBrush(br); p.drawRect(R)
        P=s._poly(q,fx,fy,G)
        if q.kind=='area' and P:
            z=fy(base)
            for seg in P:
                if th:
                    p.setPen(Qt.NoPen)
                    for a,b in zip(seg,seg[1:]): quad(a,b,c.lighter(125) if abs(a.x()-b.x())>=abs(a.y()-b.y()) else c.darker(140))
                    p.setPen(edge); quad(QPointF(seg[-1].x(),z),seg[-1],c.darker(140))
                p.setPen(Qt.NoPen); p.setBrush(br); p.drawPolygon(QPolygonF([QPointF(seg[0].x(),z)]+seg+[QPointF(seg[-1].x(),z)])); p.setPen(edge); p.setBrush(Qt.NoBrush); p.drawPolyline(QPolygonF(seg))
        elif q.kind=='line' and q.visible:
            for seg in P:
                if th:
                    d=c.darker(130); l=c.lighter(120); p.setPen(QPen(c.darker(170),.6))
                    for a,b in zip(seg,seg[1:]): quad(a,b,l if b.y()<=a.y() else d)
                else: p.setPen(QPen(c,q.width,PS[q.style])); p.setBrush(Qt.NoBrush); p.drawPolyline(QPolygonF(seg))
        if q.pvis and q.kind in('line','point'):
            pc=QColor(q.pcolor or c); pts=[z for seg in P for z in seg]
            if len(pts)<20000:
                for z in pts:
                    if th:
                        p.setPen(QPen(pc.darker(150),1)); p.setBrush(pc.darker(150)); h=min(th,q.psize)
                        for u in range(int(h),0,-1): s._mark(p,z+QPointF(u,-u),q.psize,q.pstyle)
                    p.setPen(QPen(pc.darker(170) if th else pc,1)); p.setBrush(pc); s._mark(p,z,q.psize,q.pstyle)
        if q.labels: s._marks(p,q,fx,fy,G)
    def _marks(s,p,q,fx,fy,G):
        """value labels above the data points; labels that would overlap an earlier one are left out"""
        o=s.o; f=qf(o.afont); m=QFontMetricsF(f); p.setFont(f); p.setClipping(False); tot=sum(v for v in q.y if v is not None and math.isfinite(v)) or 1; used=[]; X0=lambda x:(dt.datetime(2000,1,1)+dt.timedelta(seconds=x)).strftime('%m/%d/%Y %H:%M') if s.xdate else f'{x:.6g}'
        for x,y in zip(q.x,q.y):
            if y is None or not math.isfinite(y): continue
            a=QPointF(fx(x),fy(y))
            if not G.adjusted(-1,-1,1,1).contains(a): continue
            v=f'{y:,.3f}'.rstrip('0').rstrip('.'); c=f'{100*y/tot:.2f} %'; l=X0(x); u=f'{tot:,.3f}'.rstrip('0').rstrip('.')
            t=[v,c,l,f'{l} {c}',f'{l} {v}',q.title or v,f'{c} of {u}',f'{l} {c} of {u}',l][q.lstyle]; w=m.horizontalAdvance(t)+6; h=m.height()+2; b=QRectF(a.x()-w/2,a.y()-12-h,w,h)
            if any(b.intersects(z) for z in used[-60:]): continue
            used.append(b); p.setPen(QPen(QColor('#808080'),1)); p.drawLine(a,QPointF(a.x(),b.bottom()))
            if not q.lclear: p.setBrush(QColor(q.lback)); p.setPen(QPen(QColor('black'),1)); p.drawRect(b)
            p.setPen(QColor('black')); p.drawText(b,Qt.AlignCenter,t)
    def _mark(s,p,z,r,st):
        x,y=z.x(),z.y()
        if st==0: p.drawRect(QRectF(x-r,y-r,2*r,2*r))
        elif st==1: p.drawEllipse(z,r,r)
        elif st==2: p.drawPolygon(QPolygonF([QPointF(x-r,y+r),QPointF(x,y-r),QPointF(x+r,y+r)]))
        elif st==3: p.drawPolygon(QPolygonF([QPointF(x-r,y-r),QPointF(x,y+r),QPointF(x+r,y-r)]))
        elif st==7: p.drawPolygon(QPolygonF([QPointF(x-r,y),QPointF(x,y-r),QPointF(x+r,y),QPointF(x,y+r)]))
        else:
            if st in(4,6): p.drawLine(QPointF(x-r,y),QPointF(x+r,y)); p.drawLine(QPointF(x,y-r),QPointF(x,y+r))
            if st in(5,6): p.drawLine(QPointF(x-r,y-r),QPointF(x+r,y+r)); p.drawLine(QPointF(x-r,y+r),QPointF(x+r,y-r))
    def _poly(s,q,fx,fy,G):
        """polyline segments; dense data reduced to min/max per pixel column"""
        n=len(q.x); segs=[]; cur=[]
        if n>4*G.width() and q.kind=='line':
            col=None; a=b=f=l=None
            for x,y in zip(q.x,q.y):
                X=int(fx(x))
                if X<G.left()-2 or X>G.right()+2: continue
                Y=fy(y)
                if X!=col:
                    if col is not None: cur+=[QPointF(col,f),QPointF(col,a),QPointF(col,b),QPointF(col,l)]
                    col=X; a=b=f=Y
                a=min(a,Y); b=max(b,Y); l=Y
            if col is not None: cur+=[QPointF(col,f),QPointF(col,a),QPointF(col,b),QPointF(col,l)]
            return [cur] if cur else []
        for x,y in zip(q.x,q.y):
            if y is None or not math.isfinite(y):
                if cur: segs.append(cur); cur=[]
            else: cur.append(QPointF(fx(x),fy(y)))
        if cur: segs.append(cur)
        return segs
    def _leg(s,p,r,rows,hh):
        o=s.o; p.setRenderHint(QPainter.Antialiasing,False); o.shadow and p.fillRect(r.translated(3,3),QColor('#808080')); p.setPen(QPen(QColor('black'),1) if o.legendframe else Qt.NoPen); p.setBrush(Qt.NoBrush if o.legendclear else QColor(o.legendcolor)); p.drawRect(r); y=r.top()+3
        w0=s.sw; p.setFont(qf(o.lfont))
        for row in rows:
            x=r.left()+4
            for q,w in row:
                x0=x; c=QColor(q.color or o.colors[s.series.index(q)%6]); m=y+hh/2+1
                if o.legcheck:
                    k=QRectF(x+1,m-5,10,10); s.boxes.append((k.adjusted(-2,-2,2,2),q)); p.setPen(QPen(QColor('black'),1)); p.setBrush(QColor('white')); p.drawRect(k); x+=16
                    if q.on: p.setPen(QPen(QColor('black'),2)); p.drawPolyline(QPolygonF([QPointF(k.left()+2,m),QPointF(k.left()+4,m+3),QPointF(k.left()+8,m-3)]))
                if q.kind in('bar','area'): p.setPen(QPen(QColor(q.edge or c.darker()),1) if q.evis else Qt.NoPen); p.setBrush(QBrush(c,FILL[q.fill])); p.drawRect(QRectF(x+2,y+2,w0-4,hh-3))
                else:
                    if q.visible and q.kind!='point': p.setPen(QPen(c,q.width,[Qt.SolidLine,Qt.DashLine,Qt.DotLine,Qt.DashDotLine,Qt.DashDotDotLine][q.style])); p.drawLine(QPointF(x+2,m),QPointF(x+w0,m))
                    if q.pvis: pc=QColor(q.pcolor or c); p.setPen(pc); p.setBrush(pc); s._mark(p,QPointF(x+w0/2+1,m),q.psize,q.pstyle)
                p.setPen(QColor('black')); p.drawText(QPointF(x+w0+5,y+hh*.8),q.title); x=x0+w
            y+=hh+3
        p.setFont(qf(o.afont))
    def mousePressEvent(s,e):
        for b,q in getattr(s,'boxes',()):
            if e.button()==Qt.LeftButton and b.contains(e.position()): q.on=not q.on; s.update(); return
        if e.button()==Qt.LeftButton and not s.lock: s.p0=e.position(); s.p1=None
    def mouseMoveEvent(s,e):
        if s.p0: s.p1=e.position(); s.update()
    def mouseReleaseEvent(s,e):
        a,b=s.p0,s.p1; s.p0=s.p1=None
        if a and b and s.R.width()>20:
            if b.x()<a.x()-5: s.zoom=None                      # drag to the left resets, as TeeChart does
            elif b.x()-a.x()>8 and abs(b.y()-a.y())>8 and not s.ylog:
                G,rg=s.R,s.rg; X=lambda x:rg[0][0]+((G.right()-x) if s.xinv else (x-G.left()))/G.width()*(rg[0][1]-rg[0][0]); Y=lambda y,i:rg[i][0]+((G.bottom()-y) if not(s.o.inverted and i==1) else (y-G.top()))/G.height()*(rg[i][1]-rg[i][0]); y=sorted((Y(a.y(),1),Y(b.y(),1))); y2=sorted((Y(a.y(),2),Y(b.y(),2))); s.zoom=(*sorted((X(a.x()),X(b.x()))),*y,*y2)
        s.update()
    def mouseDoubleClickEvent(s,e): s.zoom=None; s.update()
    def table_text(s):
        o=[s.title.replace('\n',' ')]
        for q in s.series:
            o.append(''); o.append(f'{s.o.titles[0] or "X"}\t{q.title or s.o.titles[2 if q.right else 1] or "Y"}'); o+=[(f'{dt.datetime(2000,1,1)+dt.timedelta(seconds=x):%m/%d/%Y %H:%M:%S}' if s.xdate else f'{x:.5g}')+f'\t{y:.5g}' for x,y in zip(q.x,q.y)]
        return '\n'.join(o)

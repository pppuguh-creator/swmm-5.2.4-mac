"""Report windows shown inside the MDI area: status report, summary results, graphs, tables, profile and statistics."""
import math, datetime as dt, html, os
from PySide6.QtCore import *; from PySide6.QtGui import *; from PySide6.QtWidgets import *
from .dfm import prj_icon, Form, COLORS
from .dialogs import AForm
from .project import *
from .results import SUB,NODE,LINK,SYS,VARS,QUAL,TOPICS,var_units,var_name,status_text
from .plot import Chart, Series, Options, DEFAULTS, DFMT, scale
from .tools import chart_job, calib_series, error
from .stats import Stats
OBJN=['Subcatch','Node','Link','System']; TEXTCOLS={0:(0,),1:(0,1),2:(0,),3:(0,),4:(0,1),5:(0,1),6:(0,1),7:(0,),10:(0,4,5),11:(0,1)}
def units(k,v,P): u=var_units(k,v,P); return f'({u})' if u else ''
# ================================================================ table widget with frozen left columns
class Model(QAbstractTableModel):
    def __init__(s,g): super().__init__(g); s.g=g
    def rowCount(s,p=QModelIndex()): return 0 if p.isValid() else s.g.n
    def columnCount(s,p=QModelIndex()): return 0 if p.isValid() else max(0,len(s.g.heads)-s.g.nf)
    def data(s,i,r=Qt.DisplayRole):
        if r==Qt.DisplayRole: return s.g.cell(i.row(),i.column()+s.g.nf)
        if r==Qt.TextAlignmentRole: return int((Qt.AlignLeft if i.column()+s.g.nf in s.g.left else Qt.AlignRight)|Qt.AlignVCenter)
    def headerData(s,i,o,r=Qt.DisplayRole):
        if o==Qt.Horizontal and r==Qt.DisplayRole and i+s.g.nf<len(s.g.heads): return s.g.heads[i+s.g.nf]
        if o==Qt.Horizontal and r==Qt.FontRole: f=QFont(s.g.font()); f.setBold(i+s.g.nf==s.g.bold); return f
class Frozen(QHeaderView):
    def __init__(s,g): super().__init__(Qt.Vertical,g); s.g=g; s.setSectionsClickable(True)
    def sizeHint(s): return QSize(sum(s.g.fw),100)
    def paintSection(s,p,r,i):
        p.save(); p.setFont(s.g.font()); x=0
        for c,w in enumerate(s.g.fw):
            q=QRect(x,r.y(),w,r.height()); p.fillRect(q,QColor('#f0f0f0')); p.setPen(QColor('#c8c8c8')); p.drawLine(q.topRight(),q.bottomRight()); p.drawLine(q.bottomLeft(),q.bottomRight()); p.setPen(QColor('black')); p.drawText(q.adjusted(6,0,-7,0),(Qt.AlignLeft if c in s.g.left else Qt.AlignRight)|Qt.AlignVCenter,s.g.cell(i,c)); x+=w
        p.restore()
class Corner(QWidget):
    def __init__(s,g): super().__init__(g); s.g=g
    def paintEvent(s,e):
        p=QPainter(s); p.fillRect(s.rect(),QColor('#f0f0f0')); x=0; h=s.height()
        for c,w in enumerate(s.g.fw):
            f=QFont(s.g.font()); f.setBold(c==s.g.bold); p.setFont(f); p.setPen(QColor('#c8c8c8')); p.drawLine(x+w-1,0,x+w-1,h); p.drawLine(x,h-1,x+w,h-1); p.setPen(QColor('black')); p.drawText(QRect(x,0,w,h),Qt.AlignCenter,s.g.heads[c] if c<len(s.g.heads) else ''); x+=w
    def mousePressEvent(s,e):
        x=0
        for c,w in enumerate(s.g.fw):
            if x<=e.position().x()<x+w: s.g.headclick.emit(c); return
            x+=w
class Grid(QTableView):
    """read only table; the first `nf` columns stay visible when scrolling, as in EPA SWMM's grids"""
    headclick=Signal(int)
    def __init__(s,parent=None):
        super().__init__(parent); s.n=0; s.nf=1; s.heads=[]; s.cell=lambda r,c:''; s.left=(0,); s.fw=[90]; s.bold=-1; s.cw=90; s.setVerticalHeader(Frozen(s)); s.verticalHeader().setDefaultSectionSize(20); s.verticalHeader().setMinimumSectionSize(16); s.verticalHeader().setSectionResizeMode(QHeaderView.Fixed); s.co=Corner(s); s.m=Model(s); s.setModel(s.m)
        s.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel); h=s.horizontalHeader(); h.setHighlightSections(False); h.setSectionsClickable(True); h.sectionClicked.connect(lambda i:s.headclick.emit(i+s.nf)); s.setWordWrap(False); s.setEditTriggers(QAbstractItemView.NoEditTriggers)
    def show_data(s,heads,n,cell,nf=1,left=(0,),fw=None,cw=90):
        s.m.beginResetModel(); s.heads=heads; s.n=n; s.cell=cell; s.nf=nf; s.left=left; s.fw=fw or [90]*nf; s.cw=cw; s.m.endResetModel(); h=s.horizontalHeader(); fm=s.fontMetrics(); h.setFixedHeight(fm.height()*max([x.count('\n')+1 for x in heads] or [1])+8); s.verticalHeader().setFixedWidth(sum(s.fw)); s.verticalHeader().setMinimumWidth(sum(s.fw))
        for i in range(max(0,len(heads)-nf)): s.setColumnWidth(i,max(cw,max(fm.horizontalAdvance(t) for t in heads[i+nf].split('\n'))+14))
        s._co(); s.scrollToTop()
    def _co(s): f=s.frameWidth(); s.co.setGeometry(f,f,sum(s.fw),s.horizontalHeader().height()); s.co.raise_(); s.co.update()
    def resizeEvent(s,e): super().resizeEvent(e); s._co()
    def showEvent(s,e): super().showEvent(e); s._co()
    def setbold(s,c): s.bold=c; s.horizontalHeader().viewport().update(); s.co.update(); s.m.headerDataChanged.emit(Qt.Horizontal,0,max(0,len(s.heads)-1))
    def _sel(s):
        q=s.selectionModel().selection()
        if q.isEmpty(): return range(s.n),range(len(s.heads))
        return range(min(x.top() for x in q),max(x.bottom() for x in q)+1),[*range(s.nf),*range(min(x.left() for x in q)+s.nf,max(x.right() for x in q)+s.nf+1)]
    def text(s,title):
        R,C=s._sel(); k=max(h.count('\n')+1 for h in s.heads); o=[title]; H=[[' ']*(k-h.count('\n')-1)+h.split('\n') for h in s.heads]
        for l in range(k): o.append('\t'.join(H[c][l] for c in C))
        o+=['\t'.join(s.cell(r,c) for c in C) for r in R]; return '\n'.join(o)
    def html(s,title,limit=20000):
        e=html.escape; W=8; o=[f'<h3 align="center">{e(title)}</h3>']; F=list(range(s.nf)); rest=list(range(s.nf,len(s.heads))) or [None]
        for a in range(0,len(rest),W):
            C=F+[c for c in rest[a:a+W] if c is not None]; o.append('<table border="1" cellspacing="0" cellpadding="2" align="center"><tr>'+''.join('<th>'+e(s.heads[c]).replace('\n','<br>')+'</th>' for c in C)+'</tr>'); o+=['<tr>'+''.join(f'<td align="{"left" if c in s.left else "right"}">{e(s.cell(r,c))}</td>' for c in C)+'</tr>' for r in range(min(s.n,limit))]; o.append('</table><br>')
        return ''.join(o)
    def keyPressEvent(s,e):
        if e.matches(QKeySequence.Copy): QApplication.clipboard().setText(s.text(s.window().windowTitle()))
        else: super().keyPressEvent(e)
# ================================================================ status report, summary results
MONO='QPlainTextEdit{font-family:"Courier New";font-size:12px;border:0;background:#fff}'
class StatusView(QWidget):
    keep=True
    def __init__(s,app):
        super().__init__(); s.app=app; s.setWindowTitle('Status Report'); s.e=QPlainTextEdit(); s.e.setReadOnly(True); s.e.setLineWrapMode(QPlainTextEdit.NoWrap); s.e.setStyleSheet(MONO); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); L.addWidget(s.e); s.refresh()
    def refresh(s): s.e.setPlainText(status_text(s.app.rpt) if s.app.rpt else 'There is no Status Report to view.')
    def print_job(s): return 'html','<pre>'+html.escape(s.copy_text())+'</pre>'
    def copy_text(s): c=s.e.textCursor(); return c.selectedText().replace('\u2029','\n') if c.hasSelection() else s.e.toPlainText()
    def select_all(s): s.e.selectAll()
    def find_text(s):
        t,ok=QInputDialog.getText(s,'Find Text','Find what:',text=getattr(s,'last',''))
        if ok and t:
            s.last=t
            if not s.e.find(t):
                s.e.moveCursor(QTextCursor.Start)
                if not s.e.find(t): QMessageBox.information(s,'SWMM',f'Cannot find "{t}"')
class SummaryView(QWidget):
    def __init__(s,app):
        super().__init__(); s.app=app; s.setWindowTitle('Summary Results'); top=QWidget(); top.setFixedHeight(33); H=QHBoxLayout(top); H.setContentsMargins(8,0,8,0); H.addWidget(QLabel('Topic:')); s.box=QComboBox(); s.box.setFixedWidth(197); H.addWidget(s.box); H.addSpacing(16); s.lab=QLabel(); H.addWidget(s.lab,1); s.g=Grid(); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); L.setSpacing(0); L.addWidget(top); L.addWidget(s.g)
        s.box.currentIndexChanged.connect(s.topic); s.g.headclick.connect(s.sort); s.refresh()
    def refresh(s):
        r=s.app.res; cur=s.box.currentText(); s.tp=r.topics(); s.box.blockSignals(True); s.box.clear(); s.box.addItems([TOPICS[i] for i in s.tp]); s.box.setCurrentIndex(max(0,s.box.findText(cur))); s.box.blockSignals(False); s.topic()
    def topic(s,*_):
        i=s.box.currentIndex()
        if i<0: s.g.show_data([],0,lambda r,c:''); return
        t=s.t=s.tp[i]; s.lab.setText('Click a column header to sort the column.'+('  Flow class frequencies are fraction of all time steps.' if t==12 else '')); h,R=s.app.res.table(t); s.rows=[list(r) for r in R]; s.asc=True; s.g.bold=-1; k=max(x.count('\n') for x in h); fw=max([s.fontMetrics().horizontalAdvance(r[0]) for r in R[:3000]]+[90])+16
        s.g.show_data(h,len(R),lambda r,c:s.rows[r][c] if c<len(s.rows[r]) else '',1,TEXTCOLS.get(t,(0,)),[min(fw,220)],78)
    def sort(s,c):
        if not s.g.n: return
        s.asc=not s.asc if s.g.bold==c else c==0 or c in s.g.left           # numbers: largest first
        def key(r):
            v=r[c] if c<len(r) else ''; v=v[:-4] if v.endswith((' gal',' ltr')) else v
            try: return (1,float(v),'') if ':' not in v else (1,sum(float(q)/60**i for i,q in enumerate(v.split(':'))),'')
            except ValueError: return (0,0,v.lower()) if v else (-1,0,'')
        s.rows.sort(key=key,reverse=not s.asc); s.g.setbold(c); s.g.viewport().update(); s.g.verticalHeader().viewport().update()
    def title(s): return 'Summary Results - '+s.box.currentText()
    def print_job(s): return 'html',s.g.html(s.title())
    def copy_text(s): return s.g.text(s.title())
    def select_all(s): s.g.selectAll()
# ================================================================ graphs
class ChartView(QWidget):
    def __init__(s,app):
        super().__init__(); s.app=app; s.chart=Chart(s); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); L.addWidget(s.chart); s.chart.setContextMenuPolicy(Qt.CustomContextMenu); s.chart.customContextMenuRequested.connect(lambda *_:s.customize())
    def print_job(s): return chart_job(s.chart)
    def customize(s): ChartOptions(s.app,s.chart,parent=s.window()).exec(); s.chart.update()
def times(r,p0,p1,date):
    """x values; returns (values, axis title, factor hours->x)"""
    if date: b=(r.date(p0)-dt.datetime(2000,1,1)).total_seconds(); return [b+i*r.step for i in range(p1-p0+1)],'',None
    f=1 if round((p1-p0)*r.step/86400)<=7 else 1/24; return [r.hours(p)*f for p in range(p0,p1+1)],('Elapsed Time (hours)' if f==1 else 'Elapsed Time (days)'),f
class GraphView(ChartView):
    """items: list of dicts kind,id,v,right,legend ; days = first/last day index (end exclusive)"""
    def __init__(s,app,items,d0,d1,date):
        super().__init__(app); s.items=items; s.d0,s.d1,s.date=d0,d1,date; s.styles=None; c=s.chart; b=s.lock=QToolButton(c); b.setCheckable(True); b.setIcon(prj_icon(6)); b.setToolTip('Lock/Unlock'); b.setGeometry(1,1,23,22); b.setStyleSheet('QToolButton{border:0}QToolButton:checked{background:#cce4f7}'); b.toggled.connect(lambda v:b.setIcon(prj_icon(7 if v else 6))); P=app.proj
        names=[i['legend'] or s.name(i) for i in items]; s.setWindowTitle('Graph - '+names[0]+('...' if len(items)>1 else '')); n=[set(),set()]; t=['','']
        for i in items: a=int(i['right']); n[a].add((i['kind'],i['v'])); t[a]=(var_name(i['kind'],i['v'],P)+' '+units(i['kind'],i['v'],P)).strip()
        c.o.titles=['',t[0] if len(n[0])==1 else '',t[1] if len(n[1])==1 else '']; c.o.legend=True; s.refresh()
    def name(s,i): return ('System' if i['kind']==SYS else ('Subcatch','Node','Link')[i['kind']]+' '+i['id'])+' '+var_name(i['kind'],i['v'],s.app.proj)
    def refresh(s):
        if s.lock.isChecked() and s.chart.series: return
        r=s.app.res; P=s.app.proj; c=s.chart; old=[(q.color,q.width,q.style,q.visible,q.pvis,q.pstyle,q.psize,q.pcolor,q.title) for q in c.series]; c.clear(); p0,p1=r.day_period(s.d0),r.day_period(s.d1); X,t,f=times(r,p0,p1,s.date); c.xdate=s.date; c.o.titles[0]=t
        for i in s.items:
            if not r.has(i['kind'],i['id']) or i['v']>=QUAL.get(i['kind'],99)+len(r.pollut): continue
            Y=list(r.series(i['kind'],i['id'],i['v'],p0,p1)); rain=len(Y)<36000 and (i['kind']==SUB and i['v']==K.RAINFALL or i['kind']==SYS and i['v']==1); q=Series(X,Y,i['legend'] or (s.name(i)+' '+units(i['kind'],i['v'],P)),right=i['right'],kind='area' if rain else 'line'); q.width=2 if len(Y)<36000 else 1; q.item=i
            if rain: q.color=c.o.areacolor; q.x=[v for x in X for v in(x,x)][1:]+[X[-1]+(X[1]-X[0] if len(X)>1 else 0)]; q.y=[v for y in Y for v in(y,y)]
            c.series.append(q)
        if len(s.items)==1 and c.series:
            i=s.items[0]; D=calib_series(s.app,i['kind'],i['id'],i['v']); a,b=r.date(p0),r.date(p1); D=[(d,y) for d,y in D if a<=d<=b]; z=r.date(0)-dt.timedelta(seconds=r.step)
            if D: q=Series([(d-dt.datetime(2000,1,1)).total_seconds() if s.date else (d-z).total_seconds()/3600*f for d,_ in D],[y for _,y in D],'Observed',c.o.colors[1],kind='point'); c.series.append(q)
        if len(old)==len(c.series):
            for q,o in zip(c.series,old): q.color,q.width,q.style,q.visible,q.pvis,q.pstyle,q.psize,q.pcolor,q.title=o
        c.update()
class ScatterView(ChartView):
    def __init__(s,app,x,y,d0,d1):
        super().__init__(app); s.xy=x,y; s.d0,s.d1=d0,d1; P=app.proj; n=lambda i:(OBJN[i[0]]+' '+i[1]+' '+var_name(i[0],i[2],P)); c=s.chart; c.title=n(y)+' v. '+n(x); s.setWindowTitle('Graph - '+c.title); c.o.titles=[(n(x)+' '+units(x[0],x[2],P)).strip(),(n(y)+' '+units(y[0],y[2],P)).strip(),'']; c.o.legend=False; s.refresh()
    def refresh(s):
        r=s.app.res; p0,p1=r.day_period(s.d0),r.day_period(s.d1); c=s.chart; old=c.series[0] if c.series else None; c.clear(); (a,i,v),(b,j,w)=s.xy; q=Series(list(r.series(a,i,v,p0,p1)),list(r.series(b,j,w,p0,p1)),'',kind='point')
        if old: q.color,q.pstyle,q.psize,q.pcolor=old.color,old.pstyle,old.psize,old.pcolor
        c.series=[q] if len(q.x)==len(q.y) and q.x else []; c.update()
# ================================================================ time series tables
class TableView(QWidget):
    """by variable: cols=[(kind,id,v)...] of one variable ; by object: several variables of one object"""
    def __init__(s,app,cols,byvar,d0,d1,date):
        super().__init__(); s.app=app; s.cols=cols; s.byvar=byvar; s.d0,s.d1,s.date=d0,d1,date; s.g=Grid(); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); L.addWidget(s.g); k,i,v=cols[0]; P=app.proj; s.setWindowTitle('Table - '+(OBJN[k]+' '+var_name(k,v,P) if byvar else 'System Results' if k==SYS else OBJN[k]+' '+i)); s.refresh(); s.g.headclick.connect(s.pick)
    def refresh(s):
        r=s.app.res; P=s.app.proj; p0,p1=r.day_period(s.d0),r.day_period(s.d1); C=s.cols=[c for c in s.cols if r.has(c[0],c[1]) and c[2]<QUAL.get(c[0],99)+len(r.pollut)]; H=[' \nDate',' \nTime'] if s.date else ['Elapsed\nDays','Elapsed\nHours']
        H+=[OBJN[k]+'\n'+i if s.byvar else var_name(k,v,P)+'\n'+(units(k,v,P) or ' ') for k,i,v in C]; app=s.app
        def cell(n,c):
            p=p0+n
            if c<2:
                if s.date: d=r.date(p); return f'{d:%m/%d/%Y}' if c==0 else f'{d:%H:%M:%S}'
                h=(p+1)*r.step; return str(h//86400) if c==0 else f'{h%86400//3600:02d}:{h%3600//60:02d}:{h%60:02d}'
            k,i,v=C[c-2]; x=r.value(k,i,v,p); return 'N/A' if x is None else f'{x:.2f}' if k==SYS else app.fmtval(k,x,v)
        s.g.show_data(H,p1-p0+1,cell,2,(),[84 if s.date else 62,70],100)
    def pick(s,c):
        if c<2: s.g.selectAll()
        else: s.g.selectColumn(c-2)
    def print_job(s): return 'html',s.g.html(s.windowTitle())
    def copy_text(s): return s.g.text('\n'.join(s.app.proj.title[:1]+[s.windowTitle()]))
    def select_all(s): s.g.selectAll()
# ================================================================ statistics
class StatsView(QWidget):
    def __init__(s,app,st):
        super().__init__(); s.app=app; s.st=st; s.tab=QTabWidget(); s.memo=QPlainTextEdit(); s.memo.setReadOnly(True); s.memo.setLineWrapMode(QPlainTextEdit.NoWrap); s.memo.setStyleSheet(MONO); s.g=Grid(); s.h=Chart(); s.f=Chart(); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); L.addWidget(s.tab)
        for w,t in((s.memo,'Summary'),(s.g,'Events'),(s.h,'Histogram'),(s.f,'Frequency Plot')): s.tab.addTab(w,t)
        for c in(s.h,s.f): c.o.legend=False; c.setContextMenuPolicy(Qt.CustomContextMenu); c.customContextMenuRequested.connect(lambda *_:s.customize())
        s.refresh(); s.setWindowTitle(f'Statistics - {OBJN[st.kind]} {st.id} {st.name}')
    def refresh(s):
        st=s.st; QApplication.setOverrideCursor(Qt.WaitCursor)
        try: st.run(s.app.res,s.app.proj)
        finally: QApplication.restoreOverrideCursor()
        s.memo.setPlainText(st.text()); s.g.show_data(st.heads(),len(st.ev),st.cell,1,(0,),[60],120); t=f'{OBJN[st.kind]} {st.id} {st.name}'; x,y,w=st.histogram(); h,f=s.h,s.f; h.clear(); f.clear(); h.title=f.title=t; h.o.titles=[st.axis(),'Percent of Total','']; f.o.titles=[st.axis(),'Exceedance Frequency (%)','']; h.bars=w; f.ylog=True
        if x: h.series=[Series(x,y,'Computed',h.o.areacolor,kind='bar')]; X,Y=st.frequency(); f.series=[Series(X[::-1],Y[::-1],'Computed','#8080ff',kind='area')]
        h.update(); f.update()
    @property
    def cur(s): return s.tab.currentWidget()
    def __getattr__(s,n):                               # `chart` exists only while a chart page is shown
        if n=='chart' and 'tab' in s.__dict__ and isinstance(s.tab.currentWidget(),Chart): return s.tab.currentWidget()
        raise AttributeError(n)
    def customize(s):
        if isinstance(s.cur,Chart): ChartOptions(s.app,s.cur,parent=s.window()).exec(); s.cur.update()
    def print_job(s): return chart_job(s.cur) if isinstance(s.cur,Chart) else ('html',s.g.html(s.windowTitle())) if s.cur is s.g else ('html','<pre>'+html.escape(s.memo.toPlainText())+'</pre>')
    def copy_text(s): return s.g.text(s.windowTitle()) if s.cur is s.g else s.memo.toPlainText()
    def select_all(s): isinstance(s.cur,Chart) or s.cur.selectAll()
# ================================================================ profile plot
class ProfOpt:
    def __init__(s): s.conduit='#ffffff'; s.water='#00ffff'; s.onaxis=True; s.onplot=False; s.arrow=10; s.fsize=8; s.width=1
    def copy(s): n=ProfOpt(); n.__dict__.update(s.__dict__); return n
PDEF=ProfOpt()
class ProfileView(ChartView):
    def __init__(s,app,links):
        super().__init__(app); s.links=[l for l in links if app.proj.find_link(l)]; s.po=PDEF.copy(); s.hgl=True; s.ground=True; s.auto=True; c=s.chart; c.o.legend=False; c.o.back=c.o.back2; c.extra=s.draw; c.over=s.labels; b=QToolButton(c); b.setText('\u21bb'); b.setToolTip('Refresh'); b.setGeometry(1,1,24,24); b.clicked.connect(s.refresh); s.btn=b
        N=s.path(); t='Node '+N[0][0].id+' - '+N[-1][1].id; u=T['BaseLinkUnits'][1][app.proj.metric()] ; u={'FEET':'ft','METERS':'m'}.get(str(u).upper(),u); c.title='Water Elevation Profile: '+t; c.o.titles=[f'Distance ({u})',f'Elevation ({u})','']; s.setWindowTitle('Profile: '+t); s.refresh()
    def path(s):
        """[(upstream node, downstream node, link, reversed)] along the profile"""
        P=s.app.proj; L=[P.find_link(i) for i in s.links]; L=[l for l in L if l]; n=L[0].n1; o=[]
        if len(L)>1 and n in(L[1].n1,L[1].n2): n=L[0].n2
        for l in L: a,b=(l.n1,l.n2) if l.n1 is n else (l.n2,l.n1); o.append((a,b,l,l.n1 is not a)); n=b
        return o
    def node(s,n):
        r=s.app.res
        if r and r.has(NODE,n.id): return r.fixed(NODE,n.id)
        j={JUNCTION:K.JUNCTION_MAX_DEPTH_INDEX,DIVIDER:K.DIVIDER_MAX_DEPTH_INDEX,STORAGE:K.STORAGE_MAX_DEPTH_INDEX}.get(n.cat); return num(n.data[K.NODE_INVERT_INDEX]),num(n.data[j]) if j else 0
    def link(s,l):
        r=s.app.res; P=s.app.proj; elev=P.options['LINK_OFFSETS']=='ELEVATION'
        def z(i,n): v=l.data[i]; return (0 if v.strip() in('*','') else max(0,num(v)-num(n.data[K.NODE_INVERT_INDEX]))) if elev else num(v)
        if r and r.has(LINK,l.id): a,b,d,L=r.fixed(LINK,l.id)
        else:
            a=b=d=L=0
            if l.cat==CONDUIT: a,b,d,L=z(K.CONDUIT_INLET_HT_INDEX,l.n1),z(K.CONDUIT_OUTLET_HT_INDEX,l.n2),num(l.data[K.CONDUIT_GEOM1_INDEX]),num(l.data[K.CONDUIT_LENGTH_INDEX])
            elif l.cat in(ORIFICE,WEIR,OUTLET): a=z({ORIFICE:K.ORIFICE_BOTTOM_HT_INDEX,WEIR:K.WEIR_CREST_INDEX,OUTLET:K.OUTLET_CREST_INDEX}[l.cat],l.n1)
        if l.cat!=CONDUIT: b=d=0
        return a,b,d,L or (1.524 if P.metric() else 5)
    def refresh(s):
        c=s.chart; s.links=[l for l in s.links if s.app.proj.find_link(l)]
        if not s.links: c.clear(); c.update(); return
        x=0; s.seg=[]; IX,IY,CX,CY,GX,GY,NX=[],[],[],[],[],[],[]; s.names=[]
        for a,b,l,rev in s.path():
            z1,z2,d,L=s.link(l); z1,z2=(z2,z1) if rev else (z1,z2); (ia,da),(ib,db)=s.node(a),s.node(b); s.seg.append((x,x+L,a,b,l,ia+z1,ib+z2,d,z1,z2,ia,da,ib,db))
            IX+=[x,x+L]; IY+=[ia+z1,ib+z2]; CX+=[x,x+L]; CY+=[ia+z1+d,ib+z2+d]; GX.append(x); GY.append(max(ia+da,ia+z1+d)); s.names.append((x,a.id,GY[-1])); x+=L; last=(x,b,ib,db,z2,d)
        GX.append(x); GY.append(max(last[2]+last[3],last[2]+last[4]+d)); s.names.append((x,last[1].id,GY[-1])); F=s.app.proj; xs=[n.x for a,b,_,_ in s.path() for n in(a,b) if n.x is not None]; c.xinv=bool(xs) and xs[0]>xs[-1]
        S=[Series(GX,GY,'Ground','#008000'),Series(IX,IY,'Invert','#000000'),Series(CX,CY,'Crown','#000000')]; g=S[0]; g.visible=s.hgl and s.ground
        for q in S: q.width=s.po.width
        c.series=S; s.gy=GY; s.period_changed(s.app.period)
    def val(s,k,id,name):
        r=s.app.res
        if not r or not r.has(k,id): return None
        v=next(i for i,x in enumerate(VARS[k]) if x['Name']==name and i>={NODE:K.NODEOUTVAR1,LINK:K.LINKOUTVAR1}[k]); return r.value(k,id,v,s.app.period)
    def period_changed(s,p):
        c=s.chart; r=s.app.res
        if not c.series: return
        if s.auto:
            lo=min(c.series[1].y+[q[10] for q in s.seg]+[s.seg[-1][12]]); hi=max(s.gy); h=[s.val(NODE,n.id,'Head') for q in s.seg for n in(q[2],q[3])]; hi=max([hi]+[x for x in h if x is not None]); hi+=.1*(hi-lo); lo,hi=math.floor(lo),math.ceil(hi); st=scale(lo,hi)[2]; c.o.ranges[1]=(lo,max(hi,lo+1),st)
        W=c.series[1].x; c.o.ranges[0]=None; fm=QFontMetricsF(s.font_()); c.topm=max([fm.horizontalAdvance(n) for _,n,_ in s.names])+8 if s.po.onaxis else 0; c.foot=f'{r.date(p):%m/%d/%Y %H:%M:%S}' if r else ''; c.update()
    def font_(s): f=QFont('Arial'); f.setPixelSize(round(s.po.fsize*4/3)); f.setBold(s.chart.o.afont[2]); f.setItalic(s.chart.o.afont[3]); return f
    def draw(s,p,fx,fy,G):
        c=s.chart; dyn=s.app.proj.options['FLOW_ROUTING']=='DYNWAVE'; con,wat=QColor(s.po.conduit),QColor(s.po.water); dep={}
        if not c.series: return
        def nd(n):
            if n.id not in dep: dep[n.id]=s.val(NODE,n.id,'Depth')
            return dep[n.id]
        p.setRenderHint(QPainter.Antialiasing,False)
        for x1,x2,a,b,l,e1,e2,d,z1,z2,ia,da,ib,db in s.seg:
            P=lambda x,y:QPointF(fx(x),fy(y)); p.setPen(Qt.NoPen); p.setBrush(con); p.drawPolygon(QPolygonF([P(x1,e1),P(x1,e1+d),P(x2,e2+d),P(x2,e2)]))
            if dyn: h1,h2=(None if nd(n) is None else i+nd(n) for n,i in((a,ia),(b,ib)))
            else: q=s.val(LINK,l.id,'Depth'); h1,h2=(None,None) if q is None else (e1+q,e2+q)
            if h1 is None or h2 is None: continue
            # water polygon: heads limited to the space between invert and crown, split where they cross
            T_=[0,1]
            for u,v in((h1-e1,h2-e2),(h1-e1-d,h2-e2-d)):
                if (u<0)!=(v<0) and u!=v: T_.append(u/(u-v))
            T_.sort(); top=[]; bot=[]
            for t in T_: i=e1+(e2-e1)*t; h=h1+(h2-h1)*t; X=x1+(x2-x1)*t; top.append(P(X,min(max(h,i),i+d))); bot.append(P(X,i))
            if h1>e1 or h2>e2:
                p.setBrush(wat); p.drawPolygon(QPolygonF(top+bot[::-1]))
                if s.hgl:                               # hydraulic grade line where there is water
                    g=[(t,h1+(h2-h1)*t) for t in T_ if h1+(h2-h1)*t>=e1+(e2-e1)*t-1e-9]
                    if len(g)>1: p.setPen(QPen(QColor('#0000ff'),1)); p.drawPolyline(QPolygonF([P(x1+(x2-x1)*t,h) for t,h in g]))
        for q in c.series[1:3]:                         # inverts and crowns are redrawn above the fill
            p.setPen(QPen(QColor(q.color or '#000'),s.po.width)); 
            for i in range(0,len(q.x),2): p.drawLine(QPointF(fx(q.x[i]),fy(q.y[i])),QPointF(fx(q.x[i+1]),fy(q.y[i+1])))
        if not s.hgl: return
        L=[(q[0],q[2],q[10],q[11],q[8],q[7]) for q in s.seg]; q=s.seg[-1]; L.append((q[1],q[3],q[12],q[13],q[9],q[7]))
        for x,n,i,md,z,d in L:
            X=round(fx(x))-3; y=min(nd(n) or 0,md) if md>0 else nd(n) or 0; cr=max(md,z+d); p.setPen(QColor('black')); p.setBrush(con); p.drawRect(QRectF(QPointF(X,fy(i+cr)),QPointF(X+6,fy(i)))); p.setBrush(wat); y>0 and p.drawRect(QRectF(QPointF(X,fy(i+y)),QPointF(X+6,fy(i))))
    def labels(s,p,fx,fy,G):
        if not s.chart.series: return
        p.setFont(s.font_()); fm=QFontMetricsF(s.font_()); p.setPen(QColor('black')); last=-99
        for x,n,g in sorted(s.names,key=lambda k:fx(k[0])):
            X=fx(x)
            if s.po.onaxis and G.left()-1<=X<=G.right()+1 and X-last>=fm.height()*.75: p.save(); p.translate(X+fm.ascent()/2-1,G.top()-5); p.rotate(-90); p.drawText(QPointF(0,0),n); p.restore(); last=X
            if s.po.onplot and s.ground and G.contains(QPointF(X,G.center().y())):
                Y=fy(g)-s.po.arrow; w=fm.horizontalAdvance(n)+4; p.drawLine(QPointF(X,Y),QPointF(X,fy(g))); r=QRectF(X-w/2,Y-fm.height(),w,fm.height()); p.fillRect(r,QColor(s.chart.o.back)); p.drawText(r,Qt.AlignCenter,n)
    def customize(s): ProfileOptions(s.app,s,parent=s.window()).exec()
# ================================================================ option dialogs
def fontdlg(parent,f,col=None):
    ok,q=QFontDialog.getFont(QFont(f[0],round(f[1]),QFont.Bold if f[2] else QFont.Normal,f[3]),parent); return (q.family(),q.pointSize(),q.bold(),q.italic()) if ok else f
def flt(e,d=None):
    try: return float(e.text())
    except ValueError: return d
class ChartOptions(AForm):
    """Graph Options dialog"""
    form='Dchart'
    def init(s):
        c=s.c=s.a[0]; o=s.o2=c.o.copy(); s.PanelColorBox.setColor(o.panel); s.BackColorBox1.setColor(o.back); s.BackColorBox2.setColor(o.back2); s.GraphTitleBox.setText(c.title); s.tf,s.af=o.tfont,o.afont
        s.View3DBox.setChecked(o.v3d); s.Pct3DEdit.setValue(o.pct3d) if hasattr(s.Pct3DEdit,'setValue') else s.Pct3DEdit.setText(str(o.pct3d))
        s.GraphTitleFontLabel.linkActivated.connect(lambda _:setattr(s,'tf',fontdlg(s,s.tf))); s.AxisFontLabel.linkActivated.connect(lambda _:setattr(s,'af',fontdlg(s,s.af)))
        # axes
        s.ax=0; s.R=[c.rg[i] if hasattr(c,'rg') and i<len(c.rg) else (0,1,1) for i in range(3)]; s.auto=[o.ranges[i] is None for i in range(3)]; s.AxisBtn3.setVisible(any(q.right for q in c.series)); s.XFormatLabel.move(s.XIncrementLabel.pos()); s.DateFmtCombo.move(s.Xinc.pos()); s.DateFmtCombo.addItems(['Automatic']+DFMT); s.DateFmtCombo.setCurrentIndex(DFMT.index(o.fmt)+1 if o.fmt in DFMT else 0)
        for i in range(3): s.reg[f'AxisBtn{i+1}'].clicked.connect(lambda _=0,i=i:s.axis(i))
        s.AxisBtn1.setChecked(True); s.axis(0,False); s.Xauto.linkActivated.connect(s.autoscale); s.InvertedBox.setChecked(o.inverted)
        # legend
        s.LegendPosBox.addItems(['Left','Right','Top','Bottom']); s.LegendPosBox.setCurrentIndex(o.legendpos); s.LegendColorBox.setColor(o.legendcolor); s.LegendFrameBox.setChecked(o.legendframe); s.LegendVisibleBox.setChecked(o.legend); s.LegendTransparentBox.setChecked(o.legendclear); s.LegendShadowBox.setChecked(o.shadow)
        s.LegendCheckBox.setChecked(o.legcheck); s.lf=o.lfont; s.LegendFontLabel.linkActivated.connect(lambda _:setattr(s,'lf',fontdlg(s,s.lf))); s.LegendWidthSpinner.setValue(o.legwidth)
        # styles
        s.LineStyleBox.addItems(['Solid','Dash','Dot','DashDot','DashDotDot']); s.MarkStyleBox.addItems(['Rectangle','Circle','Up Triangle','Down Triangle','Cross','Diagonal Cross','Star','Diamond']); s.AreaFillStyleBox.addItems(['Solid','Clear','Horizontal','Vertical','Forward Diagonal','Back Diagonal','Cross','Diagonal Cross']); s.StackStyleBox.addItems(['None','Side','Stacked','Stacked 100%']); s.LabelsStyleBox.addItems(['Value','Percent','Label','Label & %','Label & Value','Legend','% Total','Label & % Total','X Value']); s.S=[dict(q.__dict__) for q in c.series]; s.k=-1; s.SeriesComboBox.addItems([f'Series{i+1}' for i in range(len(s.S))]); s.pages=[(s.PageControl2.widget(i),s.PageControl2.tabText(i)) for i in range(s.PageControl2.count())]; s.SeriesComboBox.currentIndexChanged.connect(s.series); s.series(0); s.PageControl1.setCurrentIndex(0)
    def axis(s,i,save=True):
        if save: s.saveaxis()
        s.ax=i; a,b,st=s.o2.ranges[i] or s.R[i]; d=i==0 and s.c.xdate; lo,hi=s.c.axis_range(i)
        for w,v in((s.Xmin,a),(s.Xmax,b),(s.Xinc,st)): w.setText('' if d else f'{v:.6g}'); w.setEnabled(not d)
        s.XDataMinLabel.setText('' if d else f'({lo:.4g})'); s.XDataMaxLabel.setText('' if d else f'({hi:.4g})'); [l.setFixedWidth(100) for l in(s.XDataMinLabel,s.XDataMaxLabel)]
        for w in(s.XFormatLabel,s.DateFmtCombo): w.setVisible(d)
        for w in(s.XIncrementLabel,s.Xinc): w.setVisible(not d)
        s.Xgrid.setChecked(s.o2.grid[i]); s.Xtitle.setText(s.o2.titles[i]); s.InvertedBox.setVisible(i==1); s.Xauto.setVisible(not d); s.orig=(s.Xmin.text(),s.Xmax.text(),s.Xinc.text())
    def saveaxis(s):
        i=s.ax; s.o2.grid[i]=s.Xgrid.isChecked(); s.o2.titles[i]=s.Xtitle.text()
        if i==0 and s.c.xdate: return True
        t=(s.Xmin.text(),s.Xmax.text(),s.Xinc.text())
        if t!=s.orig:
            a,b,q=(flt(w) for w in(s.Xmin,s.Xmax,s.Xinc))
            if a is not None and b is not None and b>a: s.o2.ranges[i]=(a,b,q if q and q>0 else scale(a,b)[2])
        return True
    def autoscale(s,*_):
        i=s.ax; lo,hi=s.c.axis_range(i); a,b,q=scale(min(0,lo) if i and lo<.5*hi and lo>=0 else lo,hi,6 if i else 8); s.o2.ranges[i]=None
        for w,v in((s.Xmin,a),(s.Xmax,b),(s.Xinc,q)): w.setText(f'{v:.6g}')
        s.orig=(s.Xmin.text(),s.Xmax.text(),s.Xinc.text())
    def series(s,k):
        s.saveseries(); s.k=k
        if not 0<=k<len(s.S): return
        q=s.S[k]; s.SeriesTitle.setText(q['title']); s.LineStyleBox.setCurrentIndex(q['style']); d=s.o2.colors[k%6]; c=q['color'] or d; s.LineColorBox.setColor(c); s.LineVisibleBox.setChecked(q['visible']); s.LineSizeEdit.setValue(q['width']); s.MarkStyleBox.setCurrentIndex(q['pstyle']); s.MarkColorBox.setColor(q['pcolor'] or c); s.MarkVisibleBox.setChecked(q['pvis']); s.MarkSizeEdit.setValue(q['psize']); s.AreaColorBox.setColor(c); P=s.PageControl2; keep={'line':(0,1,4),'point':(1,4),'area':(2,0,4),'bar':(2,0,4)}[q['kind']]; s.AreaFillStyleBox.setCurrentIndex(q['fill']); s.AreaFillStyleBox.setEnabled(q['kind']=='bar'); s.StackStyleBox.setCurrentIndex(q['stack']); s.LabelsVisibleBox.setChecked(q['labels']); s.LabelsStyleBox.setCurrentIndex(q['lstyle']); s.LabelsBackColorBox.setColor(q['lback']); s.LabelsTransparentBox.setChecked(q['lclear'])
        if q['kind'] in('area','bar'): s.LineColorBox.setColor(q['edge'] or ('#000000' if q['kind']=='bar' else QColor(c).darker().name())); s.LineVisibleBox.setChecked(q['evis']); s.LineSizeEdit.setValue(q['ewidth']); s.LineStyleBox.setCurrentIndex(q['estyle'])
        P.clear(); [P.addTab(*s.pages[i]) for i in keep]
    def saveseries(s):
        if not 0<=s.k<len(s.S): return
        q=s.S[s.k]; q['title']=s.SeriesTitle.text(); q.update(labels=s.LabelsVisibleBox.isChecked(),lstyle=s.LabelsStyleBox.currentIndex(),lback=s.LabelsBackColorBox.color(),lclear=s.LabelsTransparentBox.isChecked())
        if q['kind'] in('area','bar'): q.update(color=s.AreaColorBox.color(),fill=max(0,s.AreaFillStyleBox.currentIndex()),stack=max(0,s.StackStyleBox.currentIndex()),edge=s.LineColorBox.color(),evis=s.LineVisibleBox.isChecked(),ewidth=max(1,s.LineSizeEdit.value()),estyle=s.LineStyleBox.currentIndex()); return
        if q['kind']=='line': q.update(style=s.LineStyleBox.currentIndex(),color=s.LineColorBox.color(),visible=s.LineVisibleBox.isChecked(),width=max(1,s.LineSizeEdit.value()))
        q.update(pstyle=s.MarkStyleBox.currentIndex(),pcolor=s.MarkColorBox.color(),pvis=s.MarkVisibleBox.isChecked(),psize=max(1,s.MarkSizeEdit.value()))
    def ok(s):
        s.saveaxis(); s.saveseries(); c,o=s.c,s.o2; o.panel=s.PanelColorBox.color(); o.back=s.BackColorBox1.color(); o.back2=s.BackColorBox2.color(); c.title=s.GraphTitleBox.text(); o.tfont,o.afont=s.tf,s.af; o.inverted=s.InvertedBox.isChecked(); i=s.DateFmtCombo.currentIndex(); o.fmt=DFMT[i-1] if i>0 else ''
        o.legendpos=s.LegendPosBox.currentIndex(); o.legendcolor=s.LegendColorBox.color(); o.legendframe=s.LegendFrameBox.isChecked(); o.legend=s.LegendVisibleBox.isChecked(); o.legendclear=s.LegendTransparentBox.isChecked(); o.shadow=s.LegendShadowBox.isChecked(); o.legcheck=s.LegendCheckBox.isChecked(); o.legwidth=s.LegendWidthSpinner.value(); o.lfont=s.lf; o.v3d=s.View3DBox.isChecked(); o.pct3d=max(1,min(100,s.Pct3DEdit.value() if hasattr(s.Pct3DEdit,'value') else int(flt(s.Pct3DEdit,25))))
        if not o.legcheck: [setattr(q,'on',True) for q in c.series]
        for q,d in zip(c.series,s.S): q.__dict__.update(d)
        c.o=o; c.zoom=None
        if s.DefaultBox.isChecked():
            d=o.copy(); d.titles=['','','']; d.ranges=[None]*3; d.inverted=False; d.legend=True; colors=list(d.colors)
            for i,q in enumerate(c.series[:6]):
                if q.kind=='line' and q.color: colors[i]=q.color
                if q.kind in('area','bar'): d.areacolor=q.color
            d.colors=colors; DEFAULTS.__dict__.update(d.__dict__); save_defaults(s.app)
        s.accept()
class ProfileOptions(AForm):
    form='Dproplot'
    def init(s):
        v=s.v=s.a[0]; o,p=v.chart.o,v.po; s.ColorBox1.setColor(o.panel); s.ColorBox2.setColor(o.back); s.ColorBox3.setColor(p.conduit); s.ColorBox4.setColor(p.water); s.CheckBox1.setChecked(not v.hgl); s.CheckBox2.setChecked(p.width>1); s.CheckBox3.setChecked(v.ground); s.MainTitleEdit.setText(v.chart.title); s.HorizAxisEdit.setText(o.titles[0]); s.VertAxisEdit.setText(o.titles[1]); s.HorizGridBox.setChecked(o.grid[1]); s.VertGridBox.setChecked(o.grid[0]); s.tf,s.af=o.tfont,o.afont
        s.MainTitleFontLabel.linkActivated.connect(lambda _:setattr(s,'tf',fontdlg(s,s.tf))); s.AxisFontLabel.linkActivated.connect(lambda _:setattr(s,'af',fontdlg(s,s.af))); a,b,q=o.ranges[1] or (0,1,1); s.YminEdit.setText(f'{a:g}'); s.YmaxEdit.setText(f'{b:g}'); s.YincEdit.setText(f'{q:g}'); s.AutoScaleCheckBox.setChecked(v.auto); r=v.chart.axis_range(1); s.YminLabel.setText(f'({r[0]:.2f})'); s.YmaxLabel.setText(f'({r[1]:.2f})'); [l.setFixedWidth(100) for l in(s.YminLabel,s.YmaxLabel)]
        s.LabelsOnAxisBox.setChecked(p.onaxis); s.LabelsOnPlotBox.setChecked(p.onplot); s.ArrowLengthSpin.setValue(p.arrow); s.LabelSizeSpin.setValue(p.fsize); s.PageControl1.setCurrentIndex(0)
        for e in(s.YminEdit,s.YmaxEdit,s.YincEdit): e.textEdited.connect(lambda _:s.AutoScaleCheckBox.setChecked(False))
    def ok(s):
        v=s.v; o,p=v.chart.o,v.po; o.panel=s.ColorBox1.color(); o.back=o.back2=s.ColorBox2.color(); p.conduit=s.ColorBox3.color(); p.water=s.ColorBox4.color(); v.hgl=not s.CheckBox1.isChecked(); p.width=2 if s.CheckBox2.isChecked() else 1; v.ground=s.CheckBox3.isChecked(); v.chart.title=s.MainTitleEdit.text(); o.titles[:2]=[s.HorizAxisEdit.text(),s.VertAxisEdit.text()]; o.grid[1]=s.HorizGridBox.isChecked(); o.grid[0]=s.VertGridBox.isChecked(); o.tfont,o.afont=s.tf,s.af; v.auto=s.AutoScaleCheckBox.isChecked()
        if not v.auto:
            a,b,q=flt(s.YminEdit),flt(s.YmaxEdit),flt(s.YincEdit)
            if a is None or b is None or b<=a: return s.warn('The vertical scale is not valid.',s.YminEdit)
            o.ranges[1]=(a,b,q if q and q>0 else scale(a,b)[2])
        p.onaxis=s.LabelsOnAxisBox.isChecked(); p.onplot=s.LabelsOnPlotBox.isChecked(); p.arrow=s.ArrowLengthSpin.value(); p.fsize=s.LabelSizeSpin.value()
        if s.DefaultBox.isChecked():
            PDEF.__dict__.update(p.__dict__)
            for k in('panel','back','tfont','afont'): setattr(DEFAULTS,k,getattr(o,k))
            DEFAULTS.grid=list(o.grid); save_defaults(s.app)
        v.refresh(); s.accept()
def save_defaults(app): app.prefs['graph']=dict(DEFAULTS.__dict__); app.prefs['profile']=dict(PDEF.__dict__); app.save_prefs()
def load_defaults(app):
    for o,k in((DEFAULTS,'graph'),(PDEF,'profile')):
        for n,v in (app.prefs.get(k) or {}).items():
            if n in o.__dict__: setattr(o,n,tuple(v) if n in('tfont','afont','lfont') else v)

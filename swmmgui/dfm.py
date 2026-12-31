"""Builds Qt widgets from the converted SWMM 5.2.4 form definitions (res/forms.json), so dialogs keep the original layout."""
import json, pathlib, re, sys
from PySide6.QtCore import Qt, QRect, QSize, Signal, QDate, QTime, QRegularExpression, QPoint, QEvent, QTimer, SIGNAL
from PySide6.QtGui import QFont, QColor, QPixmap, QIcon, QPainter, QPen, QRegularExpressionValidator, QImage, QKeySequence, QAction, QBitmap, QGuiApplication, QPalette
from PySide6.QtWidgets import *
RES=pathlib.Path(__file__).parent/'res'; IMG=RES/'img'
FORMS=json.loads((RES/'forms.json').read_text(encoding='utf-8'))
FONT='Segoe UI","Tahoma'; PX=12      # Segoe UI when the user has it, else Tahoma (both are Windows fonts; macOS ships Tahoma)
CLR={'clBtnFace':'#f0f0f0','clWhite':'#ffffff','clWindow':'#ffffff','clBlack':'#000000','clWindowText':'#000000','clBtnShadow':'#a0a0a0','clInfoBk':'#ffffe1',
     'clGrayText':'#6d6d6d','clBlue':'#0000ff','clLime':'#00ff00','clRed':'#ff0000','clNavy':'#000080','clSilver':'#c0c0c0','clGray':'#808080'}
def color(v,d=None):
    if isinstance(v,int):
        v&=0xffffff; return QColor(v&255,v>>8&255,v>>16&255)
    return QColor(CLR[v]) if v in CLR else d
QSS='''
* { font-family:"%s"; font-size:%dpx; color:#000; }
QMainWindow,QDialog,QMdiSubWindow { background:#f0f0f0; }
QPushButton,QToolButton#btn { background:#e1e1e1; border:1px solid #adadad; padding:0 3px; border-radius:0; }
QPushButton:hover { background:#e5f1fb; border-color:#0078d7; } QPushButton:pressed { background:#cce4f7; border-color:#005499; }
QPushButton:default,QPushButton:focus { border:1px solid #0078d7; } QPushButton:disabled { color:#a0a0a0; background:#f0f0f0; border-color:#cfcfcf; }
QMessageBox QLabel { font-weight:normal; } QDialogButtonBox QPushButton { min-width:68px; min-height:21px; }
QPushButton[flat="true"] { background:transparent; border:none; }
QLineEdit,QPlainTextEdit,QListWidget,QTreeWidget,QAbstractSpinBox { background:#fff; border:1px solid #7a7a7a; selection-background-color:#0078d7; selection-color:#fff; }
QLineEdit:focus,QAbstractSpinBox:focus { border-color:#0078d7; } QLineEdit:disabled,QAbstractSpinBox:disabled { background:#f0f0f0; color:#6d6d6d; border-color:#ccc; }
QLineEdit[readOnly="true"] { background:#f0f0f0; }
QComboBox { background:#fff; border:1px solid #7a7a7a; padding-left:3px; } QComboBox:disabled { background:#f0f0f0; color:#6d6d6d; border-color:#ccc; }
QComboBox::drop-down { border:none; width:17px; } QComboBox::down-arrow { image:url("%s"); width:9px; height:5px; }
QComboBox QAbstractItemView { background:#fff; border:1px solid #7a7a7a; selection-background-color:#0078d7; selection-color:#fff; outline:0; }
QGroupBox { border:1px solid #dcdcdc; margin-top:7px; } QGroupBox::title { subcontrol-origin:margin; left:8px; padding:0 2px; }
QTabWidget::pane { border:1px solid #dcdcdc; background:#fff; } QTabWidget QTabBar::tab,QTabBar::tab { background:#f0f0f0; border:1px solid #d9d9d9; padding:3px 7px; margin-top:2px; }
QTabBar::tab:selected { background:#fff; border-bottom-color:#fff; margin-top:0; }
QHeaderView::section { background:#f0f0f0; border:0; border-right:1px solid #c8c8c8; border-bottom:1px solid #c8c8c8; padding:1px 3px; }
QTableWidget { background:#fff; gridline-color:#d0d0d0; border:1px solid #828790; selection-background-color:#0078d7; selection-color:#fff; } QTableCornerButton::section { background:#f0f0f0; border:0; border-right:1px solid #c8c8c8; border-bottom:1px solid #c8c8c8; }
QMenuBar { background:#fff; } QMenuBar::item { padding:3px 8px; background:transparent; } QMenuBar::item:selected { background:#cce8ff; }
QMenu { background:#f2f2f2; border:1px solid #ccc; } QMenu::item { padding:4px 26px 4px 26px; } QMenu::item:selected { background:#91c9f7; } QMenu::item:disabled { color:#6d6d6d; } QMenu::separator { height:1px; background:#d7d7d7; margin:3px 0 3px 28px; }
QToolTip { background:#ffffe1; color:#000; border:1px solid #767676; }
QProgressBar { border:1px solid #bcbcbc; background:#e6e6e6; } QProgressBar::chunk { background:#06b025; }
QListWidget::indicator,QTreeWidget::indicator,QTableWidget::indicator { width:11px; height:11px; border:1px solid #333; background:#fff; } QListWidget::indicator:checked,QTreeWidget::indicator:checked,QTableWidget::indicator:checked { image:url("@check.png"); }
QCheckBox::indicator,QRadioButton::indicator { width:11px; height:11px; border:1px solid #333; background:#fff; } QRadioButton::indicator { border-radius:6px; }
QCheckBox::indicator:checked { image:url("@check.png"); } QRadioButton::indicator:checked { image:url("@dot.png"); } QCheckBox::indicator:disabled,QRadioButton::indicator:disabled { border-color:#bbb; background:#f0f0f0; } QCheckBox:disabled,QRadioButton:disabled,QLabel:disabled { color:#8a8a8a; }
QTabBar QToolButton { background:#f0f0f0; border:1px solid #c0c0c0; }
QTreeWidget::item:selected,QListWidget::item:selected { background:#0078d7; color:#fff; }
''' % (FONT,PX,(IMG/'arrow_down.png').as_posix())
QSS=QSS.replace('@',IMG.as_posix()+'/')

def txt(s): return s.replace('&&','\0').replace('&','').replace('\0','&') if s else ''
def pix(name,transparent=False):
    p=QPixmap(str(IMG/name))
    if transparent and not p.isNull() and not p.hasAlphaChannel():
        im=p.toImage().convertToFormat(QImage.Format_ARGB32); c=im.pixelColor(0,im.height()-1); p.setMask(p.createMaskFromColor(c,Qt.MaskInColor))
    return p
def icon(coll,i): 
    import glob
    f=glob.glob(str(IMG/f'{coll}_{i}_0.*')); return QIcon(str(f[0])) if f else QIcon()
def btn_icon(i): return icon('Fmain_BtnImageCollection',i)
def prj_icon(i): return icon('Fmain_ProjectImageCollection',i)
NUMRX={'esNumber':r'[-+]?\d*\.?\d*([eE][-+]?\d+)?','esPosNumber':r'\d*\.?\d*([eE][-+]?\d+)?','esNoSpace':r'[^\s"]*',
       'emNumber':r'[-+]?\d*\.?\d*([eE][-+]?\d+)?','emPosNumber':r'\d*\.?\d*([eE][-+]?\d+)?','emNoSpace':r'[^\s"]*','emAlphaNum':r'.*'}
def set_mask(e,m):
    if m in NUMRX and NUMRX[m]!='.*': e.setValidator(QRegularExpressionValidator(QRegularExpression(NUMRX[m]),e))
    else: e.setValidator(None)

class Box(QFrame):
    """container with Delphi Align / Anchors handling"""
    def __init__(s,parent=None):
        super().__init__(parent); s.al=[]; s.anch=[]; s.base=None; s.pad=(0,0,0,0); s.top0=0
    def relayout(s):
        L,T,R,B=s.pad; T+=s.top0; r=QRect(L,T,max(0,s.width()-L-R),max(0,s.height()-T-B))
        vis=[(w,a) for w,a in s.al if not w.isHidden()]
        for al in('alTop','alBottom','alLeft','alRight','alClient'):
            it=[w for w,a in vis if a==al]; it.sort(key=lambda w:getattr(w,'ord',0)*(1 if al in('alTop','alLeft') else -1))
            for w in it:
                h,wd=w.height(),w.width()
                if al=='alTop': w.setGeometry(r.left(),r.top(),r.width(),h); r.setTop(r.top()+h)
                elif al=='alBottom': w.setGeometry(r.left(),r.top()+r.height()-h,r.width(),h); r.setHeight(max(0,r.height()-h))
                elif al=='alLeft': w.setGeometry(r.left(),r.top(),wd,r.height()); r.setLeft(r.left()+wd)
                elif al=='alRight': w.setGeometry(r.left()+r.width()-wd,r.top(),wd,r.height()); r.setWidth(max(0,r.width()-wd))
                else: w.setGeometry(r)
        if s.base:
            dx,dy=s.width()-s.base[0],s.height()-s.base[1]
            for w,g,a in s.anch:
                x,y,wd,h=g
                if 'akRight' in a: 
                    if 'akLeft' in a: wd+=dx
                    else: x+=dx
                if 'akBottom' in a:
                    if 'akTop' in a: h+=dy
                    else: y+=dy
                w.setGeometry(x,y,max(1,wd),max(1,h))
    def resizeEvent(s,e): s.relayout(); super().resizeEvent(e)
class Splitter(QFrame):
    def __init__(s,parent,align):
        super().__init__(parent); s.align=align; s.setCursor(Qt.SplitVCursor if align in('alTop','alBottom') else Qt.SplitHCursor); s.p0=None
    def mousePressEvent(s,e): s.p0=e.globalPosition().toPoint(); s.t=s.target(); s.s0=(s.t.width(),s.t.height()) if s.t else None
    def target(s):
        c=[w for w,a in s.parent().al if a==s.align and w is not s and not isinstance(w,Splitter)]
        return min(c,key=lambda w:min(abs(w.y()+w.height()-s.y()),abs(w.y()-s.y()-s.height())) if s.align in('alTop','alBottom') else abs(w.x()+w.width()-s.x())) if c else None
    def mouseMoveEvent(s,e):
        if s.p0 and s.t:
            d=e.globalPosition().toPoint()-s.p0; k=1 if s.align in('alTop','alLeft') else -1
            if s.align in('alTop','alBottom'): s.t.resize(s.t.width(),max(20,s.s0[1]+k*d.y()))
            else: s.t.resize(max(40,s.s0[0]+k*d.x()),s.t.height())
            s.parent().relayout()
class RadioGroup(QGroupBox):
    changed=Signal(int)
    def __init__(s,parent,cap,items,cols=1): super().__init__(txt(cap),parent); s.cols=cols; s.setItems(items)
    def setItems(s,items):
        for b in getattr(s,'btn',[]): b.deleteLater()
        s.btn=[QRadioButton(txt(t),s) for t in items]
        for i,b in enumerate(s.btn): b.toggled.connect(lambda on,i=i:on and s.changed.emit(i)); b.show()
        s.place()
    def place(s):
        n=len(s.btn); rows=-(-n//s.cols) if n else 1; h=(s.height()-18)/rows
        for i,b in enumerate(s.btn): b.setGeometry(8+(i//rows)*((s.width()-12)//s.cols),int(15+(i%rows)*h+(h-19)/2),(s.width()-14)//s.cols,19)
    def resizeEvent(s,e): s.place(); super().resizeEvent(e)
    def itemIndex(s): return next((i for i,b in enumerate(s.btn) if b.isChecked()),-1)
    def setItemIndex(s,i):
        if 0<=i<len(s.btn): s.btn[i].setChecked(True)
class TabControl(Box):
    changed=Signal(int)
    def __init__(s,parent,tabs):
        super().__init__(parent); s.bar=QTabBar(s); [s.bar.addTab(t) for t in tabs]; s.bar.setGeometry(0,0,600,24); s.bar.setExpanding(False); s.bar.setDrawBase(False); s.bar.currentChanged.connect(s.changed); s.top0=26; s.pad=(4,0,4,4)
    def paintEvent(s,e): p=QPainter(s); p.setPen(QColor('#dcdcdc')); p.setBrush(QColor('#fff')); p.drawRect(0,23,s.width()-1,s.height()-24)
COLORS=[('Default','#f0f0f0'),('Black','#000000'),('Maroon','#800000'),('Green','#008000'),('Olive','#808000'),('Navy','#000080'),('Purple','#800080'),('Teal','#008080'),('Gray','#808080'),('Silver','#c0c0c0'),
 ('Red','#ff0000'),('Lime','#00ff00'),('Yellow','#ffff00'),('Blue','#0000ff'),('Fuchsia','#ff00ff'),('Aqua','#00ffff'),('White','#ffffff'),('Money Green','#c0dcc0'),('Sky Blue','#a6caf0'),('Cream','#fffbf0'),('Medium Gray','#a0a0a4')]
def swatch(c,w=16,h=12):
    p=QPixmap(w,h); p.fill(QColor(c)); q=QPainter(p); q.setPen(QColor('black')); q.drawRect(0,0,w-1,h-1); q.end(); return QIcon(p)
class ColorBox(QComboBox):
    def __init__(s,parent=None):
        super().__init__(parent)
        for n,c in COLORS: s.addItem(swatch(c),n,c)
        s.addItem('Custom...',''); s.activated.connect(s._act)
    def _act(s,i):
        if s.itemText(i)=='Custom...':
            c=QColorDialog.getColor(QColor(getattr(s,'last','#ffffff')),s)
            s.setColor(c.name() if c.isValid() else getattr(s,'last','#ffffff'))
        else: s.last=s.itemData(i)
    def setColor(s,c):
        c=QColor(c).name(); s.last=c; i=s.findData(c)
        if i<0: s.insertItem(s.count()-1,swatch(c),c,c); i=s.findData(c)
        s.setCurrentIndex(i)
    def color(s): return s.currentData() or getattr(s,'last','#ffffff')
class Shape(QFrame):
    clicked=Signal()
    def __init__(s,parent=None): super().__init__(parent); s.c='#ffffff'; s.shape='rect'
    def setColor(s,c): s.c=QColor(c).name(); s.update()
    def paintEvent(s,e):
        p=QPainter(s); p.setBrush(QColor(s.c)); r=s.rect().adjusted(0,0,-1,-1)
        p.drawEllipse(r) if s.shape=='stCircle' else p.drawRoundedRect(r,4,4) if s.shape=='stRoundRect' else p.drawRect(r)
    def mousePressEvent(s,e): s.clicked.emit()

class GridEdit(QTableWidget):
    """editable grid with cut/copy/paste/insert/delete row, like the GridEdit frame"""
    edited=Signal()
    def __init__(s,parent=None):
        super().__init__(parent); s.verticalHeader().setDefaultSectionSize(20); s.verticalHeader().setMinimumSectionSize(16); s.horizontalHeader().setHighlightSections(False); s.verticalHeader().setHighlightSections(False)
        s.mask='esNumber'; s.itemChanged.connect(lambda *_:s.edited.emit()); s.setContextMenuPolicy(Qt.CustomContextMenu); s.customContextMenuRequested.connect(s._menu); s.fit=True; s.fixedrows=False; s.widths=None
        s.setEditTriggers(QAbstractItemView.AllEditTriggers); s.setItemDelegate(_Dlg(s)); s.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    def setup(s,heads,nrows,rows=None,widths=None,left=None):
        s.setColumnCount(len(heads)); s.setRowCount(nrows); s.setHorizontalHeaderLabels(heads); s.widths=widths; s.fixedrows=rows is not None
        s.horizontalHeader().setFixedHeight(18*max(h.count('\n')+1 for h in heads)+3)
        if rows is None: s.verticalHeader().hide()
        else: s.verticalHeader().show(); s.setVerticalHeaderLabels(rows); s.verticalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
        if left:s.verticalHeader().setFixedWidth(left)
        s._fit()
    def _fit(s):
        n=s.columnCount()
        if n and s.fit:
            W=s.viewport().width(); w=s.widths or [1]*n; T=sum(w)
            for i in range(n): s.setColumnWidth(i,int(W*w[i]/T))
    def resizeEvent(s,e): super().resizeEvent(e); s._fit()
    def set(s,r,c,v):
        it=s.item(r,c)
        if not it: it=QTableWidgetItem(); s.setItem(r,c,it)
        it.setText('' if v is None else str(v))
    def get(s,r,c): it=s.item(r,c); return it.text().strip() if it else ''
    def fill(s,data):
        s.blockSignals(True)
        if len(data)+20>s.rowCount() and not s.fixedrows: s.setRowCount(len(data)+100)
        for r in range(s.rowCount()):
            for c in range(s.columnCount()): s.set(r,c,data[r][c] if r<len(data) and c<len(data[r]) else '')
        s.blockSignals(False)
    def data(s): return [[s.get(r,c) for c in range(s.columnCount())] for r in range(s.rowCount())]
    def commit(s):
        e=s.focusWidget() if s.state()==QAbstractItemView.EditingState else None
        s.setCurrentCell(s.currentRow(),s.currentColumn())
        if isinstance(e,QLineEdit): s.set(s.currentRow(),s.currentColumn(),e.text())
    def _menu(s,p):
        m=QMenu(s); A=m.addAction
        A('Cut',s.cut);A('Copy',s.copy);A('Paste',s.paste);m.addSeparator()
        if not s.fixedrows:A('Insert Row',s.insrow);A('Delete Row',s.delrow)
        m.exec(s.viewport().mapToGlobal(p))
    def copy(s):
        r=s.selectedRanges()
        if r: r=r[0]; QApplication.clipboard().setText('\n'.join('\t'.join(s.get(i,j) for j in range(r.leftColumn(),r.rightColumn()+1)) for i in range(r.topRow(),r.bottomRow()+1)))
    def cut(s): s.copy(); s.clearsel()
    def clearsel(s):
        for i in s.selectedItems():
            if i.flags()&Qt.ItemIsEditable:i.setText('')
    def paste(s):
        t=QApplication.clipboard().text().replace('\r','').rstrip('\n'); r0,c0=max(0,s.currentRow()),max(0,s.currentColumn())
        rows=[l.split('\t') if '\t' in l else re.split(r'[ ,;]+',l.strip()) for l in t.split('\n')]
        if r0+len(rows)>s.rowCount() and not s.fixedrows: s.setRowCount(r0+len(rows)+50)
        for i,l in enumerate(rows):
            for j,v in enumerate(l):
                if r0+i<s.rowCount() and c0+j<s.columnCount(): s.set(r0+i,c0+j,v.strip())
    def insrow(s): s.insertRow(max(0,s.currentRow())); s.edited.emit()
    def delrow(s):
        for r in sorted({i.row() for i in s.selectedIndexes()},reverse=True): s.removeRow(r)
        if s.rowCount()<20: s.setRowCount(100)
        s.edited.emit()
    def keyPressEvent(s,e):
        if e.matches(QKeySequence.Copy): s.copy()
        elif e.matches(QKeySequence.Paste): s.paste()
        elif e.matches(QKeySequence.Cut): s.cut()
        elif e.key() in(Qt.Key_Delete,Qt.Key_Backspace): s.clearsel()
        elif e.key() in(Qt.Key_Return,Qt.Key_Enter): s.setCurrentCell(min(s.rowCount()-1,s.currentRow()+1),s.currentColumn())
        else: super().keyPressEvent(e)
class CellEdit(QLineEdit):
    """editor of a table cell. It opens with its text selected; the first click keeps that selection, so typing replaces the old value, the next click puts the cursor"""
    def __init__(s,parent=None): super().__init__(parent); s.fresh=True; s.textEdited.connect(lambda _:setattr(s,'fresh',False))
    def mouseReleaseEvent(s,e):
        super().mouseReleaseEvent(e)
        if s.fresh and e.button()==Qt.LeftButton: s.fresh=False; s.hasSelectedText() or s.selectAll()
class _Dlg(QStyledItemDelegate):
    def createEditor(s,p,o,i):
        e=CellEdit(p); e.setStyleSheet('border:0;padding:0 1px'); m=s.parent().mask; set_mask(e,m[i.column()] if isinstance(m,(list,tuple)) else m); return e

class PropEditor(QTableWidget):
    """two column property / value editor. props: dicts Name, Style, Mask, List"""
    changed=Signal(int,str); button=Signal(int); hint=Signal(int)
    def __init__(s,parent=None,validate=None):
        super().__init__(0,2,parent); s.props=[]; s.vals=[]; s.ed=None; s.edrow=-1; s.validate=validate; s.busy=False
        s.setHorizontalHeaderLabels(['Property','Value']); s.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter); s.horizontalHeader().setFixedHeight(22); s.horizontalHeader().setHighlightSections(False)
        s.verticalHeader().hide(); s.verticalHeader().setDefaultSectionSize(21); s.setEditTriggers(QAbstractItemView.NoEditTriggers); s.setSelectionMode(QAbstractItemView.NoSelection); s.setFocusPolicy(Qt.StrongFocus)
        s.currentCellChanged.connect(lambda r,c,pr,pc:s._row(r)); s.ratio=.5; s.horizontalHeader().sectionResized.connect(s._sect); s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); s.cellDoubleClicked.connect(lambda r,c:s._dbl())
    def _sect(s,i,o,n):
        if i==0 and not s.busy: s.ratio=n/max(1,s.viewport().width()); s._fit()
    def _fit(s): s.busy=True; W=s.viewport().width(); s.setColumnWidth(0,int(W*s.ratio)); s.setColumnWidth(1,W-int(W*s.ratio)); s.busy=False
    def resizeEvent(s,e): super().resizeEvent(e); s._fit()
    def load(s,props,vals,row=None):
        s.commit(); s._drop(); s.props=props; s.vals=vals; s.blockSignals(True); s.setRowCount(len(props))
        for r,p in enumerate(props):
            h=p['Style']=='esHeading'
            for c in(0,1):
                it=QTableWidgetItem(p['Name'] if c==0 else ('' if h and not vals[r] else s.show_val(r))); it.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable)
                if h: it.setBackground(QColor('#f0f0f0'))
                elif c: it.setForeground(QColor('#000080')); p['Style']=='esReadOnly' and it.setBackground(QColor('#f0f0f0'))
                s.setItem(r,c,it)
        s.blockSignals(False); s._fit()
        if row is None: row=next((i for i,p in enumerate(props) if p['Style']!='esHeading'),0)
        if props: s.setCurrentCell(min(row,len(props)-1),1); s._row(s.currentRow())
    def show_val(s,r): return str(s.vals[r]).split('\n')[0]
    def setValue(s,r,v):
        s.vals[r]=v; it=s.item(r,1)
        if it: it.setText(s.show_val(r))
        if r==s.edrow and s.ed: s._settext(v)
    def _settext(s,v):
        w=s.ed.edit
        if isinstance(w,QComboBox):
            i=next((k for k in range(w.count()) if w.itemText(k).upper()==str(v).upper()),-1)
            w.setCurrentIndex(i) if not w.isEditable() else (w.setEditText(str(v)),w.lineEdit().selectAll())
        else: w.setText(str(v).split('\n')[0]); w.selectAll()
    def _drop(s):
        if s.edrow>=0 and s.edrow<s.rowCount(): s.removeCellWidget(s.edrow,1)
        s.ed=None; s.edrow=-1
    def _row(s,r):
        if r==s.edrow and s.ed: return
        if not s.commit(): return
        s._drop()
        if not(0<=r<len(s.props)): return
        p=s.props[r]; s.hint.emit(r)
        if p['Style'] in('esHeading','esReadOnly'): return
        b=Box(); b.setStyleSheet('background:#fff'); s.edrow=r; s.ed=b; st=p['Style']
        if st in('esComboList','esComboEdit'):
            w=QComboBox(b); L=p.get('List') or ''; w.addItems([x for x in (L if isinstance(L,list) else L.replace('\n','\r').split('\r'))]); st=='esComboEdit' and w.setLineEdit(CellEdit()); w.setStyleSheet('QComboBox{border:0}'); w.activated.connect(lambda *_:s.commit())
        else:
            w=CellEdit(b); w.setStyleSheet('border:0;background:#fff'); set_mask(w,p.get('Mask'))
            if st=='esButton':
                w.setReadOnly(p.get('ButtonOnly',True)); q=QPushButton('...',b); q.setFocusPolicy(Qt.NoFocus); b.q=q; q.clicked.connect(lambda:s._click(r))
        b.edit=w; w.setFocusPolicy(Qt.StrongFocus)
        def rs(e,b=b,w=w): n=20 if hasattr(b,'q') else 0; w.setGeometry(1,0,b.width()-n-1,b.height()); n and b.q.setGeometry(b.width()-n,0,n,b.height()-1)
        b.resizeEvent=rs; s.setCellWidget(r,1,b); s._settext(s.vals[r]); w.installEventFilter(s)
        if w.isEditable() if isinstance(w,QComboBox) else False: w.lineEdit().installEventFilter(s)
        if s.hasFocus() or s.isAncestorOf(QApplication.focusWidget() or s.window()): w.setFocus()
    def _click(s,r): s.commit(); s.button.emit(r)
    def _dbl(s):
        if s.ed and hasattr(s.ed,'q'): s._click(s.edrow)
    def eventFilter(s,o,e):
        if e.type()==QEvent.KeyPress and s.ed:
            k=e.key(); combo=isinstance(s.ed.edit,QComboBox)
            if k in(Qt.Key_Return,Qt.Key_Enter):
                if hasattr(s.ed,'q'): s._click(s.edrow)
                else: s.move(1)
                return True
            if k==Qt.Key_Escape: s._settext(s.vals[s.edrow]); return True
            if k==Qt.Key_Tab: s.move(1); return True
            if k in(Qt.Key_Up,Qt.Key_Down) and not combo: s.move(1 if k==Qt.Key_Down else -1); return True
        elif e.type()==QEvent.FocusOut and s.ed and e.reason()!=Qt.PopupFocusReason: s.commit()
        elif e.type()==QEvent.Wheel: return True
        elif e.type()==QEvent.MouseButtonDblClick and s.ed and s.props[s.edrow]['Style']=='esComboEdit': s.button.emit(s.edrow); return True
        return False
    def move(s,d):
        r=s.edrow+d
        while 0<=r<len(s.props) and s.props[r]['Style'] in('esHeading','esReadOnly'): r+=d
        if 0<=r<len(s.props): s.setCurrentCell(r,1); s.ed and s.ed.edit.setFocus()
        else: s.commit()
    def text(s):
        w=s.ed.edit; return (w.currentText() if isinstance(w,QComboBox) else w.text()).strip()
    def commit(s):
        if not s.ed or s.busy or (hasattr(s.ed,'q') and s.ed.edit.isReadOnly()): return True
        r=s.edrow; v=s.text(); old=s.vals[r]
        if v==str(old): return True
        s.busy=True
        try:
            m=s.validate(r,v) if s.validate else None
            if m:
                QMessageBox.critical(s,'SWMM',m); s._settext(old); return False
            s.vals[r]=v; s.item(r,1).setText(s.show_val(r))
        finally: s.busy=False
        s.changed.emit(r,v); return True

GLYPH={'edit':2,'edit pattern':2,'edit the time series':2,'edit storage curve':2,'edit time series':2,'edit time pattern':2,'edit uh group':2,'edit the recovery pattern':2,'add item':0,'insert link':0,'add':0,'delete':1,
 'remove item':1,'remove link':1,'move item up':3,'move link up':3,'move selected series up':3,'move item down':4,'move link down':4,'move selected series down':4,'clear all links':13,'clear file selection':1,'select file':14,'select a file':14,'browse':14}
def glyph(p):
    h=(p.get('Hint') or '').lower(); c=(p.get('Caption') or '').lower()
    if h in GLYPH: return GLYPH[h]
    if p.get('Name','').lower()=='editbtn': return 2
    if h.startswith('remove'): return 1
    if h.startswith('add'): return 0 if 'macro' not in h else None
    if c in('add','edit','delete'): return {'add':0,'edit':2,'delete':1}[c]
    return None
ALIAS={'P':'TPanel'}
def geom(p): return p.get('Left',0),p.get('Top',0),p.get('Width',75),p.get('Height',23)
class _T:
    pass
def build(o,parent,reg,form):
    c,p,n=o['c'],o['p'],o['n']; w=None; kids=o['k']; st=p.get('Style'); cap=p.get('Caption')
    x,y,W,H=geom(p); W=p.get('Width',4) if c=='TSplitter' else W
    if c in('TLabel','TStaticText'):
        w=QLabel(txt(cap),parent); w.setWordWrap(bool(p.get('WordWrap'))); a={'taCenter':Qt.AlignHCenter,'taRightJustify':Qt.AlignRight}.get(p.get('Alignment'),Qt.AlignLeft); w.setAlignment(a|(Qt.AlignVCenter if p.get('Layout')=='tlCenter' or not p.get('WordWrap') else Qt.AlignTop))
        if not p.get('WordWrap') and p.get('AutoSize',True) and not p.get('Align') and a==Qt.AlignLeft: w.auto=True; W=max(W,int(w.sizeHint().width())+3)
        if p.get('Align') and p.get('WordWrap'): w.setContentsMargins(3,2,3,2)
    elif c=='TLinkLabel':
        t=(cap or '').replace('<a>','<a href="#">'); w=QLabel(t,parent); w.setTextFormat(Qt.RichText); W=max(W,w.sizeHint().width()+4)
    elif c in('TButton','TBitBtn','TSpeedButton'):
        w=QPushButton(txt(cap),parent); w.setAutoDefault(False)
        if p.get('Default') or p.get('ModalResult')==1: w.setDefault(True)
        g=glyph(dict(p,Name=n)) if c=='TBitBtn' else None
        if isinstance(p.get('Glyph.Data'),dict): w.setIcon(QIcon(pix(p['Glyph.Data']['img'],True)))
        elif g is not None: w.setIcon(prj_icon(g))
        elif c=='TBitBtn' and not cap: w.setIcon(prj_icon(9))
        if n in('BtnHelp','HelpBtn') or txt(cap)=='Help': w.setProperty('help',True); w.clicked.connect(lambda:form.help())
        elif p.get('ModalResult')==2 or p.get('Cancel'): w.clicked.connect(form.reject)
        elif p.get('ModalResult')==1: w.clicked.connect(form.ok)
    elif c in('TEdit','TNumEdit','TMaskEdit'):
        w=QLineEdit(p.get('Text') or '',parent); w.setReadOnly(bool(p.get('ReadOnly')))
        if c=='TNumEdit': set_mask(w,st)
        if c=='TMaskEdit': w.setText('')
        if p.get('MaxLength'): w.setMaxLength(p['MaxLength'])
        if p.get('NumbersOnly'): set_mask(w,'esPosNumber')
    elif c=='TComboBox':
        w=QComboBox(parent); w.setEditable(st not in('csOwnerDrawFixed','csOwnerDrawVariable','csDropDownList')); w.addItems(p.get('Items.Strings') or []); w.setMaxVisibleItems(16)
        if p.get('ItemIndex',-1)>=0: w.setCurrentIndex(p['ItemIndex'])
        elif w.isEditable(): w.setEditText(p.get('Text') or '')
        if w.isEditable(): w.setInsertPolicy(QComboBox.NoInsert); w.completer() and w.completer().setCompletionMode(QCompleter.PopupCompletion)
        H=max(H,22) if c else H
    elif c=='TColorBox': w=ColorBox(parent)
    elif c=='TCheckBox':
        w=(LeftCheck if p.get('Alignment')=='taLeftJustify' else QCheckBox)(txt(cap),parent); w.setChecked(bool(p.get('Checked')) or p.get('State')=='cbChecked')
        if isinstance(w,LeftCheck): pass
        else: W=max(W,w.sizeHint().width()+2)
        if p.get('WordWrap'): t=txt(cap); w.setText(t)
    elif c=='TRadioButton': w=QRadioButton(txt(cap),parent); w.setChecked(bool(p.get('Checked'))); W=max(W,w.sizeHint().width()+2)
    elif c=='TGroupBox': w=QGroupBox(txt(cap),parent)
    elif c=='TRadioGroup':
        w=RadioGroup(parent,cap,p.get('Items.Strings') or [],p.get('Columns',1)); w.resize(W,H); w.setItemIndex(p.get('ItemIndex',-1))
    elif c=='TPageControl':
        w=QTabWidget(parent); w.setDocumentMode(False); w.tabBar().setExpanding(False); w.setUsesScrollButtons(True)
        if p.get('Style')=='tsButtons': w.tabBar().hide(); w.setStyleSheet('QTabWidget::pane{border:0;background:#f0f0f0}')
        w.resize(W,H); hid=w.tabBar().isHidden()
        for k in kids:
            b=Box(w); reg[k['n']]=b; b.setObjectName('tab'); b.resize(W-4,H-(4 if hid else 28)); w.addTab(b,txt(k['p'].get('Caption')) or ' '); children(k,b,reg,form); b.base=(W-4,H-(4 if hid else 28))
        i=next((i for i,k in enumerate(kids) if k['n']==p.get('ActivePage')),0); w.setCurrentIndex(i if hid else 0); kids=[]
    elif c=='TTabControl': w=TabControl(parent,p.get('Tabs.Strings') or [])
    elif c in('TNotebook','TCardPanel'):
        w=QStackedWidget(parent); w.resize(W,H)
        for k in kids:
            b=Box(w); reg[k['n'] if c=='TCardPanel' else k['p'].get('Caption') or k['n']]=b; w.addWidget(b); b.resize(W,H); children(k,b,reg,form)
        w.setCurrentIndex(p.get('PageIndex',0)); kids=[]
    elif c=='TUpDnEditBox':
        s=next(k for k in kids if k['c']=='TUpDown')['p']; e=next(k for k in kids if k['c']=='TEdit')['p']; w=QSpinBox(parent); w.setRange(s.get('Min',0),s.get('Max',100)); w.setSingleStep(s.get('Increment',1)); w.setValue(int(e.get('Text') or 0)); kids=[]; H=23
    elif c=='TGridEditFrame':
        g=next((k['p'] for k in kids if k['n']=='Grid'),{}); w=GridEdit(parent); eb=[q for k in kids for q in k['k'] if q['n']=='EditBox']; w.mask=eb[0]['p'].get('Style','esNumber') if eb else 'esNumber'
        w.setColumnCount(g.get('ColCount',5)); w.setRowCount(g.get('RowCount',5)); kids=[]
    elif c in('TStringGrid','TDrawGrid','TValueListEditor'): w=GridEdit(parent); w.setColumnCount(p.get('ColCount',5)); w.setRowCount(p.get('RowCount',5)); w.setEditTriggers(QAbstractItemView.NoEditTriggers if 'goEditing' not in (p.get('Options') or []) else QAbstractItemView.AllEditTriggers)
    elif c=='TMemo':
        w=QPlainTextEdit('\n'.join(p.get('Lines.Strings') or []),parent); w.setReadOnly(bool(p.get('ReadOnly'))); w.setLineWrapMode(QPlainTextEdit.WidgetWidth if p.get('WordWrap',True) else QPlainTextEdit.NoWrap)
        if p.get('Color')=='clBtnFace' or p.get('ParentColor'): w.setStyleSheet('QPlainTextEdit{background:#f0f0f0}')
        if p.get('BorderStyle')=='bsNone': w.setFrameShape(QFrame.NoFrame); w.setStyleSheet(w.styleSheet()+'QPlainTextEdit{border:0}')
        w.setTabChangesFocus(True)
    elif c in('TListBox','TCheckListBox','TColorListBox'):
        w=QListWidget(parent)
        for t in p.get('Items.Strings') or []:
            it=QListWidgetItem(t,w)
            if c=='TCheckListBox': it.setFlags(it.flags()|Qt.ItemIsUserCheckable); it.setCheckState(Qt.Unchecked)
    elif c=='TListView':
        if p.get('ViewStyle')=='vsReport':
            w=QTreeWidget(parent); w.setRootIsDecorated(False); w.setHeaderLabels([k.get('Caption','') for k in p['Columns']])
        else: w=QListWidget(parent)
    elif c=='TTreeView': w=QTreeWidget(parent); w.setHeaderHidden(True)
    elif c=='TDateTimePicker':
        f=p.get('Format')
        if p.get('Kind')!='dtkTime': w=DateEdit(parent); w.setDisplayFormat(f or 'MM/dd/yyyy'); w.setCalendarPopup(p.get('DateMode')!='dmUpDown')
        elif f=='m': w=QSpinBox(parent); w.setRange(0,999)
        else: w=TimeEdit(parent); w.setDisplayFormat(f or 'HH:mm')
        if f and 'dd' in f: W=max(W,70)
    elif c=='TUpDown':
        a=p.get('Associate'); e=reg.get(a)
        if e is not None:
            r=e.geometry(); q=QSpinBox(e.parentWidget()); q.setRange(p.get('Min',0),p.get('Max',100)); q.setSingleStep(p.get('Increment',1)); q.setValue(int(e.text() or 0)); q.setGeometry(r.x(),r.y(),r.width()+W,r.height()); e.hide(); e.deleteLater(); reg[a]=q; reg[n]=q; q.show(); return None
        w=QFrame(parent)
    elif c=='TTrackBar': w=QSlider(Qt.Horizontal,parent); w.setRange(0,p.get('Max',10)); w.setValue(p.get('Position',0))
    elif c=='TProgressBar': w=QProgressBar(parent); w.setTextVisible(False)
    elif c=='TScrollBar': w=QScrollBar(Qt.Horizontal,parent)
    elif c=='TBevel':
        w=QFrame(parent); s=p.get('Shape','bsBox'); w.setFrameShape(QFrame.HLine if s in('bsTopLine','bsBottomLine') else QFrame.VLine if s in('bsLeftLine','bsRightLine') else QFrame.StyledPanel); w.setFrameShadow(QFrame.Sunken)
        if s=='bsBottomLine': y+=H-2
        if s in('bsTopLine','bsBottomLine'): H=2
        if s in('bsLeftLine','bsRightLine'): W=2
    elif c=='TShape': w=Shape(parent); w.shape=p.get('Shape','rect'); w.setColor(color(p.get('Brush.Color'),QColor('white')))
    elif c=='TImage':
        w=QLabel(parent); d=p.get('Picture.Data')
        if isinstance(d,dict) and 'img' in d: w.setPixmap(pix(d['img'],bool(p.get('Transparent'))))
        if p.get('Center'): w.setAlignment(Qt.AlignCenter)
        else: w.setAlignment(Qt.AlignTop|Qt.AlignLeft)
    elif c=='TSplitter': w=Splitter(parent,p.get('Align','alLeft'))
    elif c=='TStatusBar': w=QLabel((p.get('Panels') or [{}])[0].get('Text',''),parent); p=dict(p,Align='alBottom'); H=max(19,p.get('Height',19))
    elif c in('TPanel','TScrollBox','TPaintBox','TChart','TMapFrame','TCard','TOpenDialogPlaceholder'):
        w=Box(parent); l,t,r,b=(p.get('Padding.'+k,0) for k in('Left','Top','Right','Bottom')); bw=p.get('BorderWidth',0); w.pad=(l+bw,t+bw,r+bw,b+bw)
        bg=color(p.get('Color')) if p.get('Color')!='clBtnFace' else None; s=[]
        if bg: s.append(f'background:{bg.name()}')
        if p.get('BorderStyle')=='bsSingle' or p.get('BevelOuter')=='bvLowered' or p.get('BevelKind') not in(None,'bkNone'): s.append('border:1px solid #a0a0a0'); w.pad=tuple(v+1 for v in w.pad)
        w.setObjectName(n+'_'); s and w.setStyleSheet('#%s_{%s}'%(n,';'.join(s)))
        if cap and c=='TPanel' and cap!=n and not any(k['c']=='TPanel' and k['p'].get('Align')=='alClient' for k in kids):
            q=QLabel(txt(cap),w); q.setGeometry(4,0,max(W-8,20),H); q.setAlignment(Qt.AlignVCenter|({'taLeftJustify':Qt.AlignLeft}.get(p.get('Alignment'),Qt.AlignHCenter))); w.cap=q; reg[n+'_cap']=q
    else: return None
    reg[n]=w; w.setObjectName(w.objectName() or n)
    w.resize(W,H)
    if p.get('Hint') and p.get('ShowHint',True): w.setToolTip(p['Hint'])
    f=p.get('Font.Style'); fh=p.get('Font.Height'); fn=p.get('Font.Name'); fc=color(p.get('Font.Color')); ss=[]
    if f:
        if 'fsBold' in f: ss.append('font-weight:bold')
        if 'fsItalic' in f: ss.append('font-style:italic')
        if 'fsUnderline' in f: ss.append('text-decoration:underline')
    if fh and abs(fh)!=12 and fh<0: ss.append(f'font-size:{abs(fh)}px')
    if fn and 'Courier' in fn: ss.append('font-family:"Courier New";font-size:12px')
    if fc and fc.name()!='#000000': ss.append('color:'+fc.name())
    if ss and p.get('ParentFont')!=True: w.setStyleSheet((w.styleSheet()+' ' if w.styleSheet() else '')+(type(w).__name__+'{'+';'.join(ss)+'}'))
    if ss and getattr(w,'auto',False): w.ensurePolished(); W=max(W,w.sizeHint().width()+3); w.resize(W,H)
    if p.get('Enabled') is False: w.setEnabled(False)
    if p.get('Visible') is False: w.hide()
    w.move(x,y); w.g0=(x,y,W,H)
    if kids: children(o,w,reg,form)
    return w
class AlignFilter(Box): pass
def children(o,parent,reg,form):
    ks=o['k']; made=[]
    for k in sorted(ks,key=lambda k:k['c']=='TUpDown'):
        p=k['p']; w=build(k,parent,reg,form)
        if w is None: continue
        made.append((p.get('TabOrder',999),w))
        a=p.get('Align') if k['c']!='TStatusBar' else 'alBottom'
        if k['c']=='TSplitter' and not a: a='alLeft'
        w.ord=p.get('Top' if a in('alTop','alBottom') else 'Left',0)
        if isinstance(parent,Box):
            if a and a!='alCustom': parent.al.append((w,a))
            elif p.get('Anchors') and p['Anchors']!=['akLeft','akTop']: parent.anch.append((w,w.g0,p['Anchors']))
        elif a=='alClient': w.setGeometry(4,16,parent.width()-8,parent.height()-20)
        if a in('alClient',): w.lower() if isinstance(w,Splitter) else None
    made.sort(key=lambda t:t[0])
    for (_,a),(_,b) in zip(made,made[1:]): QWidget.setTabOrder(a,b)
    if isinstance(parent,Box): parent.base=(parent.width(),parent.height()); parent.relayout()

def join_space(w):
    """macOS: a secondary window follows the user to the desktop (Space) or full screen area in use, instead of staying on the one it was first opened on"""
    if sys.platform!='darwin' or QGuiApplication.platformName()!='cocoa': return
    try:
        import ctypes as c; V=c.c_void_p; U=c.c_ulong; o=c.CDLL('/usr/lib/libobjc.A.dylib'); o.sel_registerName.restype=V; o.sel_registerName.argtypes=[c.c_char_p]; S=o.sel_registerName
        win=c.CFUNCTYPE(V,V,V)(('objc_msgSend',o))(V(int(w.winId())),S(b'window'))
        if not win: return
        b=c.CFUNCTYPE(U,V,V)(('objc_msgSend',o))(win,S(b'collectionBehavior')); b=b&~(1|1<<4|1<<7|1<<9)|1<<1|1<<8     # MoveToActiveSpace + FullScreenAuxiliary
        c.CFUNCTYPE(None,V,V,U)(('objc_msgSend',o))(win,S(b'setCollectionBehavior:'),b)
    except (OSError,AttributeError): pass
def front(w):
    """show a modeless window in front of the main window, wherever it was left"""
    g=w.pos() if w.isVisible() and QGuiApplication.platformName()=='cocoa' else None; g is not None and w.hide()
    if w.isMinimized(): w.showNormal()
    join_space(w); w.show()
    if g is not None and w.pos()!=g: w.move(g)             # macOS lowers a window that was never moved by the height of its title bar
    w.raise_(); w.activateWindow(); return w
class Picker:
    """as in Windows, a click on a part of a date or a time selects that part, so typing replaces it"""
    def __init__(s,parent=None): super().__init__(parent); s.lineEdit().installEventFilter(s)
    def eventFilter(s,o,e):
        if o is s.lineEdit() and e.type()==QEvent.MouseButtonRelease and e.button()==Qt.LeftButton: o.deselect(); QTimer.singleShot(0,s,s.pick)
        return super().eventFilter(o,e)
    def pick(s): s.setSelectedSection(s.currentSection())
class DateEdit(Picker,QDateEdit): pass
class TimeEdit(Picker,QTimeEdit): pass
class LeftCheck(QCheckBox):
    """check box with its text at the left edge and its box at the right one; the whole row reacts to a click"""
    def hitButton(s,p): return s.rect().contains(p)
    def paintEvent(s,e):
        o=QStyleOptionButton(); s.initStyleOption(o); p=QPainter(s); y=s.style(); W=y.pixelMetric(QStyle.PM_IndicatorWidth,o,s); H=y.pixelMetric(QStyle.PM_IndicatorHeight,o,s); r=QRect(o.rect)
        o.rect=QRect(r.right()-W,r.center().y()-H//2,W,H); y.drawPrimitive(QStyle.PE_IndicatorCheckBox,o,p,s)
        t=QRect(r.left(),r.top(),r.width()-W-4,r.height()); y.drawItemText(p,t,Qt.AlignLeft|Qt.AlignVCenter|Qt.TextShowMnemonic,s.palette(),s.isEnabled(),s.text(),QPalette.WindowText)
        if s.hasFocus() and o.state&QStyle.State_KeyboardFocusChange: o.rect=y.itemTextRect(s.fontMetrics(),t,Qt.AlignLeft|Qt.AlignVCenter,True,s.text()); f=QStyleOptionFocusRect(); f.rect=o.rect.adjusted(-1,0,1,0); y.drawPrimitive(QStyle.PE_FrameFocusRect,f,p,s)
class WinStyle(QProxyStyle):
    """Fusion with flat, Windows-like title bars for MDI child windows"""
    def __init__(s): super().__init__('Fusion')
    def pixelMetric(s,m,o=None,w=None): return 26 if m==QStyle.PM_TitleBarHeight else 4 if m==QStyle.PM_MdiSubWindowFrameWidth else 16 if m in(QStyle.PM_TitleBarButtonIconSize,) else super().pixelMetric(m,o,w)
    def drawComplexControl(s,c,o,p,w=None):
        if c!=QStyle.CC_TitleBar or not isinstance(o,QStyleOptionTitleBar): return super().drawComplexControl(c,o,p,w)
        act=bool(o.titleBarState&int(QStyle.State_Active.value)) ; r=o.rect; p.save(); p.fillRect(r,QColor('#ffffff' if act else '#f3f3f3')); p.setPen(QColor('#b8b8b8')); p.drawLine(r.bottomLeft(),r.bottomRight()); x=r.left()+6
        if not o.icon.isNull(): o.icon.paint(p,QRect(x,r.center().y()-7,16,16)); x+=22
        R=s.subControlRect(c,o,QStyle.SC_TitleBarLabel,w); p.setPen(QColor('#000' if act else '#888')); f=p.font(); f.setBold(False); f.setPixelSize(PX); p.setFont(f); p.drawText(QRect(x,r.top(),R.right()-x,r.height()),Qt.AlignVCenter,p.fontMetrics().elidedText(o.text,Qt.ElideRight,R.right()-x)); p.setRenderHint(QPainter.Antialiasing,False)
        for k in(QStyle.SC_TitleBarMinButton,QStyle.SC_TitleBarMaxButton,QStyle.SC_TitleBarNormalButton,QStyle.SC_TitleBarCloseButton):
            if not o.subControls&k: continue
            b=s.subControlRect(c,o,k,w)
            if not b.isValid(): continue
            hot=bool(o.activeSubControls&k) and bool(o.state&(QStyle.State_MouseOver|QStyle.State_Sunken)); cl=k==QStyle.SC_TitleBarCloseButton
            if hot: p.fillRect(b.adjusted(-2,-1,2,1),QColor('#e81123' if cl else '#dcdcdc'))
            p.setPen(QPen(QColor('#fff' if hot and cl else '#222'),1)); m=b.center(); q=4
            if cl: p.drawLine(m.x()-q,m.y()-q,m.x()+q,m.y()+q); p.drawLine(m.x()-q,m.y()+q,m.x()+q,m.y()-q)
            elif k==QStyle.SC_TitleBarMinButton: p.drawLine(m.x()-q,m.y(),m.x()+q,m.y())
            elif k==QStyle.SC_TitleBarMaxButton: p.drawRect(m.x()-q,m.y()-q,2*q,2*q)
            else: p.drawRect(m.x()-q,m.y()-q+2,6,6); p.drawLine(m.x()-q+2,m.y()-q,m.x()+q,m.y()-q); p.drawLine(m.x()+q,m.y()-q,m.x()+q,m.y()+2)
        p.restore()
class FileDialog(QFileDialog):
    """open and save windows laid out like those of Windows; same static functions as QFileDialog"""
    @classmethod
    def _run(c,parent,title,path,flt,save):
        import os
        from PySide6.QtCore import QUrl, QStandardPaths as S, QStorageInfo
        d=c(parent,title); d.setOption(QFileDialog.DontUseNativeDialog,True); d.setNameFilters([f for f in (flt or 'All files (*)').split(';;') if f]); d.setViewMode(QFileDialog.Detail); d.resize(760,470); path=str(path or '')
        home=S.writableLocation(S.HomeLocation); p=os.path.dirname(path) if path and not os.path.isdir(path) else path; d.setDirectory(p if p and os.path.isdir(p) else c.last or S.writableLocation(S.DocumentsLocation)); U=[S.writableLocation(k) for k in(S.DesktopLocation,S.DocumentsLocation,S.DownloadLocation)]+[home]+[v.rootPath() for v in QStorageInfo.mountedVolumes() if v.rootPath().startswith('/Volumes/')]+['/']; d.setSidebarUrls([QUrl.fromLocalFile(u) for u in U])
        d.setLabelText(QFileDialog.LookIn,'Save in:' if save else 'Look in:'); d.setLabelText(QFileDialog.FileName,'File name:'); d.setLabelText(QFileDialog.FileType,'Save as type:' if save else 'Files of type:')
        z=d.findChild(QSplitter); z and z.setSizes([130,620])
        if save:
            def suf(f): m=re.search(r'\*\.(\w+)',f); d.setDefaultSuffix(m[1] if m else '')
            d.setAcceptMode(QFileDialog.AcceptSave); d.setFileMode(QFileDialog.AnyFile); d.filterSelected.connect(suf); suf(d.selectedNameFilter())
        else: d.setFileMode(QFileDialog.ExistingFile)
        if path and not os.path.isdir(path): d.selectFile(os.path.basename(path))
        if not d.exec() or not d.selectedFiles(): return '',''
        f=d.selectedFiles()[0]; c.last=os.path.dirname(f); return f,d.selectedNameFilter()
    last=''
    @staticmethod
    def getOpenFileName(parent=None,title='Open',path='',flt=''): return FileDialog._run(parent,title,path,flt,False)
    @staticmethod
    def getSaveFileName(parent=None,title='Save As',path='',flt=''): return FileDialog._run(parent,title,path,flt,True)
class Form(QDialog):
    """dialog built from a converted form; components are attributes: self.OKBtn ..."""
    form=None; helptopic=None
    def __init__(s,parent=None,name=None):
        super().__init__(parent); s.reg={}; o=FORMS[name or s.form]; s.o=o; p=o['p']; s.setWindowTitle(p.get('Caption') or 'SWMM')
        W,H=p.get('ClientWidth') or p.get('Width') or 300,p.get('ClientHeight') or p.get('Height') or 200
        s.body=Box(s); s.body.resize(W,H); s.resize(W,H); bw=p.get('BorderWidth',0); s.body.pad=(bw,)*4; children(o,s.body,s.reg,s); s.body.base=(W,H)
        if p.get('BorderStyle') in('bsDialog','bsSizeToolWin','bsSingle',None) and p.get('BorderStyle')=='bsDialog': s.setFixedSize(W,H)
        else: s.setMinimumSize(120,80)
        c=color(p.get('Color')); s.modified=False
        rad={}                                            # Qt's automatic groups also count radio buttons of nested boxes; make one real group per box
        for b in s.findChildren(QRadioButton):
            if b.group() is None: rad.setdefault(id(b.parentWidget()),[]).append(b)
        for L in rad.values():
            g=QButtonGroup(s); [g.addButton(b) for b in L]
        s.init()
        for b in s.findChildren(QPushButton):               # buttons whose action is in the code of the original, not in the form
            k=b.text().replace('&','').strip().lower()
            if k in('ok','cancel','close') and not b.receivers(SIGNAL('clicked(bool)'))+b.receivers(SIGNAL('clicked()')): b.clicked.connect((lambda *_:s.ok()) if k=='ok' else (lambda *_:s.reject()))
    def __getattr__(s,n):
        r=s.__dict__.get('reg')
        if r is not None and n in r: return r[n]
        raise AttributeError(n)
    def resizeEvent(s,e): s.body.resize(s.size()); super().resizeEvent(e)
    def init(s): pass
    def ok(s): s.accept()
    def help(s):
        from . import helptext; helptext.show(s,s.form)
    def put(s,name,w,margin=0):
        """replace the content of a placeholder container with a custom widget"""
        b=s.reg[name]; w.setParent(b); w.show(); b.al=[(w,'alClient')]+[(x,a) for x,a in b.al if a!='alClient']; b.relayout(); return w
    def warn(s,m,w=None):
        QMessageBox.critical(s,'SWMM',m)
        if w is not None: w.setFocus(); isinstance(w,QLineEdit) and w.selectAll()
        return False
def ask(parent,m): return QMessageBox.question(parent,'SWMM',m)==QMessageBox.Yes

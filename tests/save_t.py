"""change one control of a dialog at a time with mouse and keyboard, click OK with the mouse: the change must reach the project (or a message must say why not)"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
import faulthandler; faulthandler.dump_traceback_later(int(os.environ.get('LIMIT','280')),exit=True)
from swmmgui import dialogs as D
a,w=app('m_full.inp'); BASE=w.proj.dumps(); msgs=[]; only=sys.argv[1:]; bad=[]; n_ok=n_msg=0
for k in('critical','information','warning'): setattr(QMessageBox,k,staticmethod(lambda *a,**k:msgs.append(a[2])))
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.Yes)
sys.excepthook=lambda t,v,b:(bad.append('exc'),print('EXC',cur,repr(v)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(b)][-4:],flush=True))
def reject():      # nested dialogs
    m=a.activeModalWidget(); m and m.reject() if isinstance(m,QDialog) else None
P=lambda:w.proj; first=lambda c:next(iter(P()[c].values()),None); T=[]
for c in D.FORMS_: T.append((D.FORMS_[c].__name__,lambda c=c:D.FORMS_[c](w,first(c))))
for c in CURVE_CATS: T.append((f'Curve{c}',lambda c=c:D.CurveForm(w,first(c),c)))
T+=[('Notes',lambda:D.NotesForm(w)),('Controls',lambda:D.ControlsForm(w,0)),('Gw',lambda:D.GwForm(w,first(SUBCATCH))),('Events',lambda:D.EventsForm(w))]
T+=[(f'Climate{i}',lambda i=i:D.ClimateForm(w,i)) for i in range(6)]+[(f'Options{i}',lambda i=i:D.OptionsForm(w,i)) for i in range(5)]
def fields(d):
    L=[]
    for x in d.findChildren(QWidget):
        if not x.isVisibleTo(d) or not x.isEnabled(): continue
        if isinstance(x,dfm.PropEditor): L+=[(x,('prop',i)) for i,p in enumerate(x.props) if p['Style'] not in('esHeading','esReadOnly','esButton') and not x.isRowHidden(i)]
        elif isinstance(x,QTableView) and x.model() and x.model().rowCount() and x.model().columnCount(): L+=[(x,('cell',k)) for k in range(x.model().columnCount()) if not x.isColumnHidden(k)]
        elif isinstance(x,(QCheckBox,QRadioButton,QComboBox,QPlainTextEdit,QTextEdit,QDateTimeEdit,QSpinBox,QDoubleSpinBox)): L.append((x,('w',0)))
        elif isinstance(x,QLineEdit) and not x.isReadOnly() and not isinstance(x.parent(),(QAbstractSpinBox,QComboBox,QAbstractItemView)) and not isinstance(x.parent() and x.parent().parent(),(QAbstractItemView,)): L.append((x,('w',0)))
    return L
def lc(x,p=None): QTest.mouseClick(x,Qt.LeftButton,Qt.NoModifier,p or x.rect().center()); pump(1)
def newval(t):
    t=t.strip()
    try: float(t); return '0.5' if t!='0.5' else '0.7'
    except ValueError: return 'Q'+t[:6].replace(' ','_') if t else '1'
def change(x,h):
    """returns a description, or None if there was nothing to change"""
    kind,i=h
    if kind=='prop':
        q=x.model().index(i,1); x.scrollTo(q); lc(x.viewport(),x.visualRect(q).center()); e=x.ed and x.ed.edit
        if e is None: return None
        if isinstance(e,QComboBox) and not e.isEditable():
            if e.count()<2: return None
            e.setCurrentIndex((e.currentIndex()+1)%e.count()); e.activated.emit(e.currentIndex()); return x.props[i]['Name']
        e=e.lineEdit() if isinstance(e,QComboBox) else e
        if e.isReadOnly(): return None
        v=newval(e.text()); e.setFocus(); e.selectAll(); QTest.keyClicks(e,v); return f"{x.props[i]['Name']}={v}" if e.text()==v else None
    if kind=='cell':
        q=x.model().index(0,i); x.scrollTo(q); old=str(q.data() or ''); lc(x.viewport(),x.visualRect(q).center()); v=newval(old); f=a.focusWidget() or x; QTest.keyClicks(f,v[0]); f=a.focusWidget() or x; QTest.keyClicks(f,v[1:]); return f'cell {i} {old!r}->{v}'
    if isinstance(x,QRadioButton):
        if x.isChecked(): return None
        lc(x,QPoint(8,x.height()//2)); return x.text() if x.isChecked() else 'NOT CHECKED '+x.text()
    if isinstance(x,QCheckBox): o=x.isChecked(); lc(x,QPoint(8,x.height()//2)); return x.text() if x.isChecked()!=o else 'NOT TOGGLED '+x.text()
    if isinstance(x,QComboBox):
        if x.count()<2: return None
        x.setCurrentIndex((x.currentIndex()+1)%x.count()); x.activated.emit(x.currentIndex()); return x.objectName()+'='+x.currentText()
    if isinstance(x,(QPlainTextEdit,QTextEdit)):
        if x.isReadOnly(): return None
        lc(x.viewport()); QTest.keyClicks(x,'Zz'); return 'text'
    if isinstance(x,QAbstractSpinBox): x.setFocus(); x.stepUp(); return x.objectName()+' '+x.text()
    v=newval(x.text()); lc(x); x.selectAll(); QTest.keyClicks(x,v); return f'{x.objectName()}={v}' if x.text()==v else None
SEL=('Enter time series data','MonthsCombo','Use title line','=Aq1','StartDatePicker 0','EndDatePicker 0','StartTimePicker 0','EndTimePicker 0','TempSeriesCombo=TempTS','Start Reading File','Degrees','SweepEndPicker 12/31','DxParamCombo','DxSFactorEdit','DxPatCombo','DwParamCombo','DwPatCombo','SewerAreaEdit','ComboBox1=StCurve','NodeVarBox','LinkVarBox','SubcatchVarBox','ID Increment',"cell ")      # choosers, values equal to the old ones, or values without effect until another field is filled in
real=lambda L:[s for s in L if s.startswith('STILL') or not any(k in s for k in SEL)]
for n,mk in T:
    if only and not any(o.lower() in n.lower() for o in only): continue
    i=0; lost=[]; quiet=[]
    while 1:
        w.proj.dumps()==BASE or w.open_file(str(ROOT/'tests/m_full.inp')); d=mk(); d.show(); pump(3); F=fields(d); tabs=d.findChildren(QTabBar); extra=[]
        if i>=len(F): d.reject(); break
        x,h=F[i]; i+=1; msgs.clear(); cur=n; before=P().dumps(); k0=len(bad); t=QTimer(); t.timeout.connect(lambda:a.activeModalWidget() not in(None,d) and reject()); t.start(20)
        try: s=change(x,h)
        except Exception as e: print('ERR',n,h,repr(e)[:200],[(q.name,q.lineno) for q in traceback.extract_tb(sys.exc_info()[2])][-3:]); bad.append(n); s=None
        if s is None: t.stop(); d.reject(); continue
        ok=next(b for b in d.findChildren(QPushButton) if b.text().replace('&','').lower()=='ok' and b.isVisibleTo(d)); lc(ok); pump(2); t.stop(); after=P().dumps()
        if s.startswith('NOT '): lost.append(s)
        elif msgs: n_msg+=1
        elif d.isVisible(): lost.append('STILL OPEN '+s)
        elif after==before: lost.append(s)
        else: n_ok+=1
        d.isVisible() and d.reject(); d.deleteLater()
    lost=real(lost)
    if lost: bad.append(n); print('LOST',n,lost[:14],flush=True)
print('saved',n_ok,'explained by a message',n_msg,'problems',len(bad),flush=True); os._exit(1 if bad else 0)

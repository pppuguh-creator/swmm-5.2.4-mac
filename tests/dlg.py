"""opens each dialog on tests/m_full.inp, saves a screenshot, presses OK; the project text must stay the same.  usage: dlg.py [names]"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import dialogs as D
a,w=app('m_full.inp'); P=w.proj; base=P.dumps(); want=sys.argv[1:]; first=lambda c:next(iter(P[c].values()),None); T=[]
for c in D.FORMS_: T+=[(D.FORMS_[c].__name__,lambda c=c:D.FORMS_[c](w,first(c))),(D.FORMS_[c].__name__+'_new',lambda c=c:D.FORMS_[c](w,None))]
for c in CURVE_CATS: T.append((f'Curve{c}',lambda c=c:D.CurveForm(w,first(c),c)))
s=first(SUBCATCH); con=first(CONDUIT); nd=first(JUNCTION); st=first(STORAGE)
T+=[('Notes',lambda:D.NotesForm(w)),('Controls',lambda:D.ControlsForm(w,0)),('Gw',lambda:D.GwForm(w,s)),('GwEqn',lambda:D.GwEqn(w,0,'x')),('Infil',lambda:D.InfilForm(w,s,s.data[18],s.infil)),('Seep',lambda:D.InfilForm(w,st,None,st.infil)),('Loads',lambda:D.LoadsForm(w,s)),('Sub',lambda:D.SubLand(w,s)),('Treat',lambda:D.TreatForm(w,nd)),('Inflows',lambda:D.InflowsForm(w,nd)),('Storage',lambda:D.StorageForm(w,st.data)),('Xsect',lambda:D.XsectForm(w,con.data)),('Culvert',lambda:D.CulvertForm(w,'5')),('Arch',lambda:D.ArchForm(w,20)),('InletUse',lambda:D.InletUsageForm(w,con,['x'])),('LidGroup',lambda:D.LidGroup(w,s)),('LidUse',lambda:D.LidUsage(w,s,None)),('Events',lambda:D.EventsForm(w)),('Reporting',lambda:D.ReportingForm(w))]
T+=[(f'Climate{i}',lambda i=i:D.ClimateForm(w,i)) for i in range(6)]+[(f'Options{i}',lambda i=i:D.OptionsForm(w,i)) for i in range(5)]
msgs=[]; Form=D.Form; Form.warn=lambda s,m,x=None:msgs.append(m) or False; sheets=[]; bad=0
import swmmgui.dialogs; D.ask=lambda *a:True
for n,f in T:
    if want and n not in want: continue
    try:
        os.environ.get("TRACE") and print("@",n,flush=True)
        d=f(); d.show(); pump(15); g=d.grab(); g.setDevicePixelRatio(1); sheets.append((n,g)); msgs.clear(); before=P.dumps(); d.ok() if not n.startswith('Reporting') else None; d.close()
        if msgs: print(n,'->',msgs)
        elif not n.endswith('_new') and P.dumps()!=before:
            import difflib; df=[l for l in difflib.unified_diff(before.splitlines(),P.dumps().splitlines(),lineterm='',n=0) if not l.startswith(('---','+++','@@'))]; print(n,'CHANGED',df[:6]); P.loads(base) if False else None
        if n.endswith('_new'):
            r=d.__dict__.get('res'); r is not None and P.delete(r)
    except Exception: bad+=1; print('ERR',n); e=sys.exc_info(); print('   ',repr(e[1])[:300],[(f.name,f.lineno) for f in traceback.extract_tb(e[2])][-3:])
x=y=h=k=0; W,H=1500,1150; im=QPixmap(W,H); im.fill('gray'); p=QPainter(im)
for n,g in sheets:
    if x+g.width()>W: x=0; y+=h+16; h=0
    if y+g.height()+14>H: p.end(); im.save(str(OUT/f'dlg{k}.png')); k+=1; im=QPixmap(W,H); im.fill('gray'); p=QPainter(im); x=y=h=0
    p.drawPixmap(x,y+14,g); p.setPen(QColor('yellow')); p.drawText(x+2,y+11,n); x+=g.width()+6; h=max(h,g.height())
p.end(); im.save(str(OUT/f'dlg{k}.png')); print('sheets',k+1,'errors',bad)

"""Object editors (ports of the D*.pas dialogs). Every edit_* function returns True / a name when something changed."""
import math, os, re
from PySide6.QtCore import Qt, QSize, QTimer, QDate, QTime
from PySide6.QtGui import QColor, QIcon, QPixmap, QPainter, QPen, QPolygonF, QFont
from PySide6.QtWidgets import *
from .project import *
from .dfm import FileDialog as QFileDialog, Form, PropEditor, GridEdit, pix, icon, ask, set_mask, Box
from .plot import Chart, Series, SERIES, scale
P_=lambda n,st='esEdit',mask='emNone',lst=None:{'Name':n,'Style':st,'Mask':mask,'List':lst}
def bad_id(app,cat,old,new,what):
    P=app.proj
    if not new or ' ' in new or '"' in new: return f'Invalid {what} name.'
    x=P.find(P.group(cat),new)
    if x and (old is None or x is not old): return f'Duplicate {what} name.'
def store(app,cat,o,name):
    P=app.proj
    if o is None: return P.add(cat,name)
    P.rename(o,name); return o
class CommentForm(QDialog):
    def __init__(s,parent,title,text):
        super().__init__(parent); s.setWindowTitle(title); s.resize(420,200); L=QVBoxLayout(s); s.e=QPlainTextEdit(text); L.addWidget(s.e); H=QHBoxLayout(); H.addStretch(); L.addLayout(H)
        for t,f in(('OK',s.accept),('Cancel',s.reject)): b=QPushButton(t); b.setFixedSize(75,25); b.clicked.connect(f); H.addWidget(b)
def edit_comment(app,title,text,parent=None):
    f=CommentForm(parent or app,'Description of '+title,text or ''); return f.e.toPlainText().rstrip() if f.exec() else None
def comment_btn(form,btn,edit,title):
    """multi-line description field: edit shows the first line, the button opens the full text"""
    form.full=edit.text()
    def go():
        t=edit_comment(form.app,title,form.full,form)
        if t is not None: setcomment(form,edit,t)
    btn.clicked.connect(go); edit.textEdited.connect(lambda t:setattr(form,'full','\n'.join([t]+form.full.split('\n')[1:])))
def setcomment(form,edit,t): form.full=t or ''; edit.setText(form.full.split('\n')[0])
class AForm(Form):
    def __init__(s,app,*a,parent=None): s.app=app; s.P=app.proj; s.a=a; super().__init__(parent or app)
class PForm(AForm):
    """form with a property grid in container `panel` and hints in HintLabel"""
    panel='Panel1'
    def grid(s,props,vals,hints,panel=None,validate=None):
        if 'ed' in s.__dict__: s.ed.hide(); s.ed.deleteLater()
        s.ed=PropEditor(None,validate); s.hints=hints; s.vals=vals; s.put(panel or s.panel,s.ed); s.ed.hint.connect(lambda r:s.HintLabel.setText(s.hints[r] if r<len(s.hints) else '')); s.HintLabel.setWordWrap(True); s.HintLabel.setAlignment(Qt.AlignTop|Qt.AlignLeft); s.ed.load(props,vals); s.ed.setFocus()
# ---------------------------------------------------------------- notes, controls
class NotesForm(AForm):
    form='Dnotes'
    def init(s): s.Memo1.setPlainText('\n'.join(s.P.title)); s.CheckHeader.setChecked(s.app.prefs.get('titleheader',False))
    def ok(s): s.P.title=s.Memo1.toPlainText().rstrip().split('\n'); s.app.prefs['titleheader']=s.CheckHeader.isChecked(); s.accept()
class ControlsForm(AForm):
    form='Dcontrol'
    def init(s):
        s.Memo1.setPlainText('\n'.join(s.P.controls)); s.Memo1.setStyleSheet('font-family:"Courier New";font-size:12px'); s.resize(640,440); s.Memo1.setLineWrapMode(QPlainTextEdit.NoWrap); r=s.a[0] if s.a and s.a[0] is not None else 0; n=-1
        s.Memo1.cursorPositionChanged.connect(s.showpos); s.showpos()
        for i,l in enumerate(s.P.controls):
            if l.strip().upper().startswith('RULE '):
                n+=1
                if n==r: c=s.Memo1.textCursor(); c.setPosition(s.Memo1.document().findBlockByNumber(i).position()); s.Memo1.setTextCursor(c); s.Memo1.centerCursor()
    def showpos(s): c=s.Memo1.textCursor(); s.StatusBar1.setText(f'   Line {c.blockNumber()+1}   Column {c.columnNumber()+1}')
    def ok(s): s.P.controls=s.Memo1.toPlainText().rstrip().split('\n') if s.Memo1.toPlainText().strip() else []; s.accept()
# ---------------------------------------------------------------- aquifer, pollutant, land use
AQ=['Aquifer Name','Porosity','Wilting Point','Field Capacity','Conductivity','Conductivity Slope','Tension Slope','Upper Evap. Fraction','Lower Evap. Depth','Lower GW Loss Rate','Bottom Elevation','Water Table Elevation','Unsat. Zone Moisture','Upper Evap. Pattern']
AQH=['User-assigned aquifer name','Volume of voids / total soil volume','Residual moisture content of a completely dry soil (fraction)','Soil moisture content after all free water has drained off (fraction)',"Soil's saturated hydraulic conductivity (in/hr or mm/hr)",'Slope of log(conductivity) v. soil moisture deficit curve','Slope of soil tension v. soil moisture content curve','Fraction of total evaporation available for upper unsaturated zone','Depth into saturated zone over which evaporation can occur (ft or m)','Rate of seepage to deep groundwater when aquifer is completely saturated (in/hr or mm/hr)','Elevation of the bottom of the aquifer (ft or m)','Initial water table elevation (ft or m)','Initial moisture content of the unsaturated upper zone (fraction)','Monthly pattern of adjustments to upper evaporation fraction (optional)']
class AquiferForm(PForm):
    form='Daquifer'
    def init(s): s.o=s.a[0]; o=s.o; pats=['']+[p.id for p in s.P[PATTERN].values() if p.extra['type']=='MONTHLY']; s.grid([P_(AQ[0],mask='emNoSpace')]+[P_(n,mask='emNumber' if i in(9,10) else 'emPosNumber') for i,n in enumerate(AQ[1:13])]+[P_(AQ[13],'esComboEdit','emNoSpace',pats)],[o.id if o else '']+(list(o.data) if o else list(DEF_AQUIFER)),AQH)
    def ok(s):
        if not s.ed.commit(): return
        m=bad_id(s.app,AQUIFER,s.o,s.vals[0],'aquifer')
        if m: return s.warn(m)
        for i in range(1,13):
            if s.vals[i]=='': s.ed.setCurrentCell(i,1); return s.warn('This data field cannot be blank.')
        o=store(s.app,AQUIFER,s.o,s.vals[0]); o.data=s.vals[1:]; s.res=o; s.accept()
PO=[P_('Name',mask='emNoSpace'),P_('Units','esComboList',lst=['MG/L','UG/L','#/L']),*[P_(n,mask='emPosNumber') for n in('Rain Concen.','GW Concen.','I&I Concen.','DWF Concen.','Init. Concen.','Decay Coeff.')],P_('Snow Only','esComboList',lst=['NO','YES']),P_('Co-Pollutant',mask='emNoSpace'),P_('Co-Fraction',mask='emPosNumber')]
POH=['User-assigned name of the pollutant.','Concentration units for the pollutant.','Concentration of the pollutant in rain water.','Concentration of the pollutant in ground water.','Concentration of the pollutant in infiltration/inflow flow.','Concentration of the pollutant in dry weather sanitary flow.','Initial concentration of the pollutant throughout the conveyance system.','First-order decay coefficient of the pollutant (1/days).','Does the pollutant build up only during snowfall events?',"Name of another pollutant to whose runoff concentration the current pollutant is dependent on.","Fraction of the co-pollutant's runoff concentration that becomes the current pollutant's runoff concentration."]
class PollutForm(PForm):
    form='Dpollut'
    def init(s): s.o=s.a[0]; s.grid(PO,[s.o.id if s.o else '']+list(s.o.data if s.o else DEF_POLLUT),POH)
    def ok(s):
        if not s.ed.commit(): return
        m=bad_id(s.app,POLLUTANT,s.o,s.vals[0],'pollutant') or ('Invalid pollutant name.' if s.vals[0].upper()=='FLOW' else None)
        if m: return s.warn(m)
        for i in range(1,9):
            if s.vals[i]=='': return s.warn('This data field cannot be blank.')
        c=s.vals[9]
        if c and (c==s.vals[0] or not s.P.find((POLLUTANT,),c)): return s.warn(f'There is no other pollutant named {c}.')
        o=store(s.app,POLLUTANT,s.o,s.vals[0]); o.data=s.vals[1:]; s.res=o; s.app.themes(); s.accept()
LU=[P_('Land Use Name',mask='emNoSpace'),P_('Description','esButton'),P_('STREET SWEEPING','esHeading'),P_('  Interval',mask='emPosNumber'),P_('  Availability',mask='emPosNumber'),P_('  Last Swept',mask='emPosNumber')]
LUH=['User assigned name of land use.','Optional comment or description of the land use (click to edit).','','Days between street sweeping within the land use (0 for no sweeping).','Fraction of pollutant buildup that is available for removal by sweeping.','Number of days since land use was last swept at the start of the simulation.']
BF=['NONE','POW','EXP','SAT','EXT']; BU1=[P_('Function','esComboList',lst=BF),P_('Max. Buildup',mask='emPosNumber'),P_('Rate Constant',mask='emNumber'),P_('Power/Sat. Constant',mask='emNumber'),P_('Normalizer','esComboList',lst=['AREA','CURB'])]
BUH=['Buildup function: POW = power, EXP = exponential, SAT = saturation, EXT = external time series.','Maximum possible buildup (lbs (kg) per unit of normalizer variable).','Rate constant of buildup function (lbs (kg) per normalizer per day for power buildup or 1/days for exponential buildup.','Time exponent for power buildup or half saturation constant (days) for saturation buildup.','Subcatchment variable to which buildup is normalized: area (acres or hectares) or curb length (any units).']
BUH2=BUH[:2]+['Scaling factor used to modify loading rates by a fixed ratio.','Name of Time Series containing loading rates (lbs (kg) per normalizer per day).']+BUH[4:]
WO=[P_('Function','esComboList',lst=['NONE','EXP','RC','EMC']),P_('Coefficient',mask='emPosNumber'),P_('Exponent',mask='emNumber'),P_('Cleaning Effic.',mask='emPosNumber'),P_('BMP Effic.',mask='emPosNumber')]
WOH=['Washoff function: EXP = exponential, RC = rating curve, EMC = event mean concentration.','Washoff coefficient or Event Mean Concentration (EMC).','Runoff exponent in washoff function.','Street cleaning removal efficiency (percent) for the pollutant.','Removal efficiency (percent) associated with any Best Management Practice utilized.']
class LanduseForm(PForm):
    form='Dlanduse'
    def init(s):
        o=s.o=s.a[0]; s.gen=[o.id if o else '',o.comment if o else '','']+list(o.data if o else ['0','0','0']); p=list(s.P[POLLUTANT]); s.PollutCombo.addItems(p); s.bu={x:list(o.extra['buildup'].get(x,DEF_BUILDUP) if o else DEF_BUILDUP) for x in p}; s.wo={x:list(o.extra['washoff'].get(x,DEF_WASHOFF) if o else DEF_WASHOFF) for x in p}
        s.ed=PropEditor(None); s.TabControl1.al=[a for a in s.TabControl1.al]; s.ed.setParent(s.TabControl1); s.TabControl1.al.append((s.ed,'alClient')); s.HintLabel.setWordWrap(True); s.ed.hint.connect(lambda r:s.HintLabel.setText(s.hints[r])); s.ed.button.connect(s.desc); s.ed.changed.connect(s.chg); s.TabControl1.changed.connect(lambda i:s.page()); s.PollutCombo.currentIndexChanged.connect(lambda i:s.page()); s.page()
    def desc(s,r):
        t=edit_comment(s.app,'Land Use',s.gen[1],s)
        if t is not None: s.ed.setValue(1,t)
    def page(s):
        s.ed.commit(); i=s.TabControl1.bar.currentIndex(); s.PollutPanel.setVisible(i>0); s.TabControl1.relayout(); p=s.PollutCombo.currentText()
        if i and not p: s.ed.load([],[]); s.HintLabel.setText('There are no pollutants defined for this project.'); return
        if i==0: s.hints=LUH; s.ed.load(LU,s.gen)
        elif i==1: s.bupage()
        else: s.hints=WOH; s.ed.load(WO,s.wo[p])
    def bupage(s):
        v=s.bu[s.PollutCombo.currentText()]
        if v[0]=='EXT': s.hints=BUH2; pr=[dict(x) for x in BU1]; pr[2]=P_('Scaling Factor',mask='emPosNumber'); pr[3]=P_('Time Series','esComboEdit','emNoSpace',['']+list(s.P[TIMESERIES]))
        else: s.hints=BUH; pr=BU1
        s.ed.load(pr,v,0)
    def chg(s,r,v):
        if s.TabControl1.bar.currentIndex()==1 and r==0: d=s.bu[s.PollutCombo.currentText()]; (v=='EXT')!=(isnum(d[3]) is False) and d.__setitem__(3,'' if v=='EXT' else '0.0'); QTimer.singleShot(0,s.bupage)
    def ok(s):
        if not s.ed.commit(): return
        m=bad_id(s.app,LANDUSE,s.o,s.gen[0],'land use')
        if m: s.TabControl1.bar.setCurrentIndex(0); return s.warn(m)
        o=store(s.app,LANDUSE,s.o,s.gen[0]); o.comment=s.gen[1]; o.data=s.gen[3:]; f=lambda v:[x or '0.0' for x in v]
        o.extra['buildup']={k:f(v) for k,v in s.bu.items()}; o.extra['washoff']={k:f(v) for k,v in s.wo.items()}; s.res=o; s.accept()
# ---------------------------------------------------------------- subcatchment sub-editors
GWN=['Aquifer Name','Receiving Node','Surface Elevation','A1 Coefficient','B1 Exponent','A2 Coefficient','B2 Exponent','A3 Coefficient','Surface Water Depth','Threshold Water Table Elev.','Aquifer Bottom Elevation','Initial Water Table Elev.','Unsat. Zone Moisture','Custom Lateral Flow Equation','Custom Deep Flow Equation']
GWH=['Name of Aquifer object that lies below subcatchment. Leave blank for no groundwater.','Name of node that receives groundwater flow.','Elevation of the ground surface (ft or m).','Groundwater influence multiplier.','Groundwater influence exponent.','Tailwater influence multiplier.','Tailwater influence exponent.','Combined groundwater/tailwater influence multiplier.','Depth of surface water above channel bottom (ft or m). Enter 0 to use depth from flow routing.',"Minimum water table elevation for flow to occur (ft or m). Leave blank to use node's invert elevation.",'Elevation of aquifer bottom (ft or m). Leave blank to use Aquifer value.','Initial water table elevation (ft or m). Leave blank to use Aquifer value.','Initial moisture content of the unsaturated upper zone (fraction). Leave blank to use Aquifer value.','Click to supply a custom equation for lateral GW flow.','Click to supply a custom equation for deep GW flow.']
class GwForm(PForm):
    form='Dgwater'; panel='Panel2'
    def init(s):
        o=s.o=s.a[0]; s.eq=[o.gwlat,o.gwdeep]; v=(list(o.gw)+['']*13)[:13] if o.gw else ['','*','0','0','0','0','0','0','0','','','','']; m=['emNoSpace']*2+['emNumber']*11
        s.setWindowTitle('Groundwater Flow Editor for Subcatchment '+o.id); s.grid([P_(GWN[0],'esComboEdit','emNoSpace',['']+list(s.P[AQUIFER]))]+[P_(n,mask=m[i+1]) for i,n in enumerate(GWN[1:13])]+[P_(n,'esButton') for n in GWN[13:]],v+['Yes' if e else 'No' for e in s.eq],GWH); s.ed.button.connect(s.btn); s.ed.ratio=.62; s.ed._fit()
    def btn(s,r):
        if r==0:
            n=edit_ref(s.app,AQUIFER,s.ed.text(),s)
            if n: s.ed.props[0]['List']=['']+list(s.P[AQUIFER]); s.ed.setValue(0,n)
        if r<13: return
        k=r-13; f=GwEqn(s.app,k,s.eq[k],parent=s)
        if f.exec(): s.eq[k]=f.Edit1.toPlainText().replace('\n',' ').strip(); s.ed.setValue(r,'Yes' if s.eq[k] else 'No')
    def ok(s):
        if not s.ed.commit(): return
        v=s.vals; o=s.o
        if v[0]:
            if not s.P.find((AQUIFER,),v[0]): return s.warn(f'There is no aquifer named {v[0]}.')
            if v[1] not in('','*') and not s.P.node(v[1]): return s.warn(f'There is no node named {v[1]}.')
            for i in range(2,9): v[i]=v[i] or '0'
            v[1]=v[1] or '*'; o.gw=v[:13]
        else: o.gw=[]
        o.gwlat,o.gwdeep=s.eq; s.accept()
class GwEqn(AForm):
    form='Dgweqn'
    def init(s):
        k=s.a[0]; s.setWindowTitle(f'Custom {"Deep" if k else "Lateral"} Groundwater Flow Equation Editor'); s.Label1.setText(['Enter an expression to use in addition to the standard equation for lateral groundwater flow','Enter an expression to use for flow to deep groundwater'][k]); s.Label2.setText(['(leave blank to use only the standard equation):',"(leave blank to use the aquifer's lower groundwater loss rate):"][k]); s.Label2.resize(480,15); s.Edit1.setPlainText(s.a[1]); s.Memo1.setReadOnly(True); s.Memo1.setTabStopDistance(60)
        s.Memo1.setPlainText(['The result of evaluating your custom equation will be added onto the result of the standard equation. To replace the standard equation completely set all of its coefficients to 0. Remember that groundwater flow units are cfs/acre for US units and cms/ha for metric units.','The units of flow to deep groundwater are in/hr for US units and mm/hr for metric units.'][k]+'\n\nYou can use the following symbols in your expression:\n'+'\n'.join(f'   {a}\t({b})' for a,b in(('Hgw','height of the groundwater table above aquifer bottom, ft or m'),('Hsw','height of the surface water above aquifer bottom, ft or m'),('Hcb','height of the channel bottom above aquifer bottom, ft or m'),('Hgs','height of the ground surface above aquifer bottom, ft or m'),('Ks','saturated hydraulic conductivity, in/hr or mm/hr'),('K','unsaturated hydraulic conductivity, in/hr or mm/hr'),('Theta','moisture content of unsaturated upper zone, fraction'),('Phi','soil porosity, fraction'),('Fi','surface infiltration rate, in/hr or mm/hr'),('Fu','upper soil zone percolation rate, in/hr or mm/hr'),('A','subcatchment area, ac or ha')))+'\n\nUse the STEP function to have flow only when the groundwater level is above a certain threshold. For example, the expression:\n   0.001 * (Hgw - 5) * STEP(Hgw - 5)\nwould generate flow only when Hgw was above 5.')
HO=['Max. Infil. Rate','Min. Infil. Rate','Decay Constant','Drying Time','Max. Volume']; HOH=['Maximum rate on the Horton infiltration curve (in/hr or mm/hr)','Minimum rate on the Horton infiltration curve (in/hr or mm/hr)','Decay constant for the Horton infiltration curve (1/hr)','Time for a fully saturated soil to completely dry (days)','Maximum infiltration volume possible (inches or mm, 0 if not applicable)']
GA=['Suction Head','Conductivity','Initial Deficit']; GAH=['Soil capillary suction head (inches or mm)','Soil saturated hydraulic conductivity (in/hr or mm/hr)','Difference between soil porosity and initial moisture content (a fraction)']; STH=['Capillary suction head (inches or mm).','Saturated hydraulic conductivity (in/hr or mm/hr). Enter 0 for no seepage.','Difference between porosity and initial moisture content. Enter 0 for constant seepage equal to conductivity.']
CN=['Curve Number','Conductivity','Drying Time']; CNH=['SCS runoff curve number','This property has been deprecated and its value is ignored.','Time for a fully saturated soil to completely dry (days)']
class InfilForm(PForm):
    form='Dinfil'
    def init(s):
        o,model,data=s.a; s.sto=model is None; s.Panel1.al=[]; s.GridEdit.hide(); s.data=(list(data)+['']*6)[:6]; s.models=T['InfilOptions']; s.keep={}
        if s.sto: s.setWindowTitle('Seepage Editor'); s.Panel2.hide(); s.model='GREEN_AMPT'; s.body.relayout()
        else: s.model=model; s.ComboBox1.addItems(s.models); s.ComboBox1.setCurrentIndex(s.models.index(model) if model in s.models else 0); s.ComboBox1.currentIndexChanged.connect(s.chg)
        s.keep[s.kind()]=s.data; s.show_()
    def kind(s): return 'H' if 'HORTON' in s.model else 'G' if 'GREEN' in s.model else 'C'
    def show_(s):
        k=s.kind(); n,h={'H':(HO,HOH),'G':(GA,STH if s.sto else GAH),'C':(CN,CNH)}[k]; s.grid([P_(x,mask='emPosNumber') for x in n],s.data,h); s.n=len(n)
    def chg(s,i):
        s.ed.commit(); s.keep[s.kind()]=s.data; s.model=s.models[i]
        if s.kind() not in s.keep: s.keep[s.kind()]=(list(s.app.defaults['infil'][s.model])+['']*6)[:6]
        s.data=s.keep[s.kind()]; s.show_()
    def ok(s):
        if not s.ed.commit(): return
        v=s.data=s.ed.vals; k=s.kind(); v[:s.n]=[x or '0' for x in v[:s.n]]
        if k=='H' and num(v[1])>num(v[0]): return s.warn('Min. Infil. Rate cannot be greater than Max. Infil. Rate.')
        if k=='G' and num(v[2])>1: return s.warn('Initial Deficit must be a fraction.')
        if k=='C' and num(v[0])>100: return s.warn('Curve Number cannot exceed 100')
        s.accept()
def edit_infil(app,o):
    if o.cat==STORAGE:
        f=InfilForm(app,o,None,o.infil)
        if f.exec(): o.infil=f.data[:3]; return True
    else:
        f=InfilForm(app,o,o.data[K.SUBCATCH_INFIL_INDEX],o.infil)
        if f.exec(): o.data[K.SUBCATCH_INFIL_INDEX]=f.model; o.infil=f.data; return True
    return False
def edit_groundwater(app,o): return bool(GwForm(app,o).exec())
class LoadsForm(AForm):
    form='Dloads'
    def init(s):
        o=s.o=s.a[0]; p=list(s.P[POLLUTANT]); s.g=GridEdit(); s.g.mask='esPosNumber'; s.put('Panel1',s.g); s.g.setup(['Initial Buildup'+(' (kg/ha)' if s.P.metric() else ' (lbs/ac)')],len(p),p,left=110); s.g.fill([[o.loadings.get(x,'')] for x in p]); s.HintLabel.setText('Enter initial buildup of pollutants on Subcatchment '+o.id); s.HintLabel.setWordWrap(True); s.p=p
    def ok(s): s.g.commit(); s.o.loadings={x:s.g.get(i,0) for i,x in enumerate(s.p) if num(s.g.get(i,0))>0}; s.accept()
def edit_loadings(app,o):
    if not app.proj[POLLUTANT]: QMessageBox.information(app,'SWMM','There are no pollutants defined for this project.'); return False
    return bool(LoadsForm(app,o).exec())
class SubLand(AForm):
    form='Dsubland'
    def init(s):
        o=s.o=s.a[0]; p=s.p=list(s.P[LANDUSE]); s.setWindowTitle('Land Use Assignment'); s.g=GridEdit(); s.g.mask='esPosNumber'; s.put('Panel1',s.g); s.g.setup(['% of Area'],len(p),p,left=140); s.g.fill([[o.landuses.get(x,'')] for x in p])
    def ok(s):
        s.g.commit(); d={x:s.g.get(i,0) for i,x in enumerate(s.p) if num(s.g.get(i,0))>0}
        if sum(map(num,d.values()))>100.0001: return s.warn('Percentages exceed 100%.')
        s.o.landuses=d; s.accept()
def edit_sub_landuses(app,o):
    if not app.proj[LANDUSE]: QMessageBox.information(app,'SWMM','There are no land uses defined for this project.'); return False
    return bool(SubLand(app,o).exec())
# ---------------------------------------------------------------- node sub-editors
class TreatForm(AForm):
    form='Dtreat'
    def init(s):
        o=s.o=s.a[0]; p=s.p=list(s.P[POLLUTANT]); s.setWindowTitle('Treatment Editor for Node '+o.id); g=s.Grid; g.setEditTriggers(QAbstractItemView.AllEditTriggers); g.mask='none'; g.setup(['Treatment Expression'],len(p),p,left=110); g.fill([[o.treat.get(x,'')] for x in p]); s.HintMemo.setReadOnly(True)
        s.HintMemo.setPlainText('Treatment expressions have the general form:\n  R = f(P, R_P, V)\nor\n  C = f(P, R_P, V)\nwhere:\n  R = fractional removal,\n  C = outlet concentration,\n  P = one or more pollutant names,\n  R_P = one or more pollutant removals\n        (prepend R_ to pollutant name),\n  V = one or more process variables:\n        FLOW (inflow rate)\n        DEPTH (water depth)\n        HRT (hydraulic residence time)\n        DT (time step in seconds)\n        AREA (surface area).\nSome example expressions are:\n  C = BOD * exp(-0.05*HRT)\n  R = 0.75 * R_TSS')
    def ok(s): s.Grid.commit(); s.o.treat={x:s.Grid.get(i,0) for i,x in enumerate(s.p) if s.Grid.get(i,0)}; s.accept()
def edit_treatment(app,o):
    if not app.proj[POLLUTANT]: QMessageBox.information(app,'SWMM','There are no pollutants defined for this project.'); return False
    return bool(TreatForm(app,o).exec())
class InflowsForm(AForm):
    form='Dinflows'
    def init(s):
        o=s.o=s.a[0]; P=s.P; s.setWindowTitle('Inflows for Node '+o.id); pol=['FLOW']+list(P[POLLUTANT]); import copy; s.dx={p:list(o.dxf.get(p,['','FLOW' if p=='FLOW' else 'CONCEN','1.0','1.0','',''])) for p in pol}; s.dw={p:list(o.dwf.get(p,['']*5)) for p in pol}
        for p in pol[1:]:
            if p not in o.dwf and num(P[POLLUTANT][p].data[4])>0 and o.dwf: s.dw[p][0]=P[POLLUTANT][p].data[4]
        s.lists(); s.DxParamCombo.addItems(pol); s.DwParamCombo.addItems(pol); s.ix=s.iw='FLOW'; s.showx(); s.showw()
        s.DxParamCombo.currentTextChanged.connect(lambda t:(s.savex(),setattr(s,'ix',t),s.showx())); s.DwParamCombo.currentTextChanged.connect(lambda t:(s.savew(),setattr(s,'iw',t),s.showw()))
        s.TseriesBtn1.clicked.connect(lambda:s.ref(TIMESERIES,s.DxSeriesCombo)); s.TseriesBtn2.clicked.connect(lambda:s.DxSeriesCombo.setEditText('')); s.DxBaseDelBtn.clicked.connect(s.DxBaseEdit.clear); s.DxPatBtn1.clicked.connect(lambda:s.ref(PATTERN,s.DxPatCombo)); s.DxPatBtn2.clicked.connect(lambda:s.DxPatCombo.setEditText('')); s.DwAvgDelBtn.clicked.connect(s.DwAvgEdit.clear)
        for i in range(1,5): c=s.reg[f'DwPatCombo{i}']; s.reg[f'PatternBtn{i}'].clicked.connect(lambda _=0,c=c:s.ref(PATTERN,c)); s.reg[f'PatternBtn{i+4}'].clicked.connect(lambda _=0,c=c:c.setEditText(''))
        s.UHBtn.clicked.connect(lambda:s.ref(HYDROGRAPH,s.UHGroupCombo)); s.UHDelBtn.clicked.connect(lambda:s.UHGroupCombo.setEditText('')); s.AreaUnitsLabel.setText('Sewershed Area\n(hectares)' if P.metric() else 'Sewershed Area\n(acres)')
        if o.rdii: s.UHGroupCombo.setEditText(o.rdii[0]); s.SewerAreaEdit.setText(o.rdii[1])
        H=['If Baseline or Time Series is left blank its value is 0. If Baseline Pattern is left blank its value is 1.0.','If Average Value is left blank its value is 0. Any Time Pattern left blank defaults to a constant value of 1.0.','Leave the Unit Hydrograph Group field blank to remove any RDII inflow at this node.']; s.HintLabel.setWordWrap(True); s.HintLabel.setAlignment(Qt.AlignTop); s.PageControl1.currentChanged.connect(lambda i:s.HintLabel.setText(H[i])); s.HintLabel.setText(H[0])
    def lists(s):
        P=s.P
        for c,k in [(s.DxSeriesCombo,TIMESERIES),(s.DxPatCombo,PATTERN),(s.UHGroupCombo,HYDROGRAPH)]+[(s.reg[f'DwPatCombo{i}'],PATTERN) for i in range(1,5)]: t=c.currentText(); c.clear(); c.addItems(['']+list(P[k])); c.setEditText(t)
    def ref(s,cat,c):
        n=edit_ref(s.app,cat,c.currentText().strip(),s)
        if n: s.lists(); c.setEditText(n)
    def savex(s):
        d=s.dx[s.ix]; b=s.DxBaseEdit.text(); d[4]=b; d[5]=s.DxPatCombo.currentText().strip() if b else ''; d[0]=s.DxSeriesCombo.currentText().strip(); d[3]=s.DxSFactorEdit.text() or '1.0'
        if s.ix!='FLOW': d[1]=s.DxTypeCombo.currentText(); d[2]=s.DxCFactorEdit.text() or '1.0'
    def showx(s):
        d=s.dx[s.ix]; q=s.ix!='FLOW'
        for w in(s.DxTypeCombo,s.DxCFactorEdit,s.Label3,s.Label4): w.setVisible(q)
        s.DxBaseEdit.setText(d[4]); s.DxPatCombo.setEditText(d[5]); s.DxSeriesCombo.setEditText(d[0]); s.DxSFactorEdit.setText(d[3])
        if q: s.DxTypeCombo.setCurrentText(d[1] if d[1] in('CONCEN','MASS') else 'CONCEN'); s.DxCFactorEdit.setText(d[2])
    def savew(s): s.dw[s.iw]=[s.DwAvgEdit.text()]+[s.reg[f'DwPatCombo{i}'].currentText().strip() for i in range(1,5)]
    def showw(s):
        d=s.dw[s.iw]; s.DwAvgEdit.setText(d[0]); [s.reg[f'DwPatCombo{i}'].setEditText(d[i]) for i in range(1,5)]; s.DwUnitsLabel.setText('('+(s.P.options['FLOW_UNITS'] if s.iw=='FLOW' else s.P[POLLUTANT][s.iw].data[0])+')')
    def ok(s):
        s.savex(); s.savew(); P=s.P
        for p,d in s.dx.items():
            if d[0] and not P.find((TIMESERIES,),d[0]) and not ask(s,f'Time series {d[0]} does not exist. Use it anyway?'): return
        u=s.UHGroupCombo.currentText().strip(); o=s.o; o.dxf={p:d for p,d in s.dx.items() if d[0] or d[4]}; o.dwf={p:d for p,d in s.dw.items() if d[0]}; o.rdii=[u,s.SewerAreaEdit.text() or '0'] if u else []; s.accept()
def edit_inflows(app,o): return bool(InflowsForm(app,o).exec())
STO=['CYLINDRICAL','CONICAL','PARABOLIC','PYRAMIDAL','FUNCTIONAL','TABULAR']; S1=['Elliptical or Circular Cylinder','Truncated Elliptical Cone','Elliptical Paraboloid','Rectangular Pyramid or Box (for side slope of 0)']
S2=[('Major Axis Length','Minor Axis Length','','Use Functional shape if only area is known.'),('Base Major Axis Length','Base Minor Axis Length','Side Slope (run/rise)','Side slope is in plane of major axis.'),('Major Axis Length','Minor Axis Length','Height of Axis Surface','Use Functional shape if only area is known.'),('Base Length','Base Width','Side Wall Slope (run/rise)','Each side wall is sloped at same angle from vertical.')]
def storage_area_volume(geom,c0,c1,c2,D,curve=None):
    pi=math.pi; L,W,Z=c1,c2,c0
    if geom=='FUNCTIONAL': return c0+(c1*D**c2 if D>0 or c2>0 else c1 if c2==0 else 0),c0*D+c1/(c2+1)*D**(c2+1)
    if geom=='TABULAR':
        if not curve: return None
        p=[(num(a),num(b)) for a,b in curve]; V=0; d1,a1=p[0]
        if len(p)==1: return a1,a1*D
        if D<=d1: return (a1,0) if d1<1e-6 else (a1*D/d1,a1*D/d1*D/2)
        V=a1*d1/2; sl=0
        for d2,a2 in p[1:]:
            sl=(a2-a1)/(d2-d1) if d2>d1 else 0
            if D<=d2: a=a1+sl*(D-d1); return a,V+(a1+a)/2*(D-d1)
            V+=(a1+a2)/2*(d2-d1); d1,a1=d2,a2
        a=max(0,a1+(sl if sl>0 else 0)*(D-d1)); return a,V+(a1+a)/2*(D-d1)
    a={'CYLINDRICAL':(pi*L*W/4,0,0),'CONICAL':(pi*L*W/4,pi*W*Z,pi*W/L*Z*Z if L else 0),'PARABOLIC':(0,pi*L*W/Z/4 if Z else 0,0),'PYRAMIDAL':(L*W,2*(L+W)*Z,4*Z*Z)}[geom]; return a[0]+D*(a[1]+a[2]*D),D*(a[0]+D*(a[1]/2+D*a[2]/3))
class StorageForm(AForm):
    form='Dstorage'
    def init(s):
        d=s.d=list(s.a[0]); s.TitleLabel.setText('Select a type of storage unit shape and provide its parameters:'); m=s.P.metric(); u='m' if m else 'ft'; [l.setText(f'({u})') for l in(s.UnitsLabel1,s.UnitsLabel2,s.UnitsLabel3)]; s.AreaUnitsLabel.setText(u+'²'); s.DepthLabel.setText(f'Depth ({u})'); s.AreaLabel.setText(f'Area ({u}²)'); s.VolumeLabel.setText(f'Volume ({u}³)'); [l.resize(110,15) for l in(s.DepthLabel,s.AreaLabel,s.VolumeLabel)]; s.AreaLabel.setMinimumWidth(100)
        [w.setFixedWidth(170) for w in(s.ParamLabel1,s.ParamLabel2,s.ParamLabel3)]; [w.setFixedWidth(330) for w in(s.ShapeLabel,s.NoteLabel)]; s.ParamLabel1.move(48,40); s.ParamLabel2.move(48,80); s.ParamLabel3.move(48,120)
        L=s.ListView1; L.setViewMode(QListView.IconMode); L.setMovement(QListView.Static); L.setIconSize(QSize(91,59)); L.setGridSize(QSize(132,98)); L.setSpacing(0); 
        for i,t in enumerate(('Cylindrical','Conical','Parabolic','Pyramidal','Functional','Tabular')): L.addItem(QListWidgetItem(icon('Dstorage_ImageCollection1',i),t))
        s.FuncEdit1.setText('1000'); s.FuncEdit2.setText('0'); s.FuncEdit3.setText('0'); [e.setText('0') for e in(s.ParamEdit1,s.ParamEdit2,s.ParamEdit3)]; s.ComboBox1.addItems(['']+list(s.P[STORAGECURVE])); g=STO.index(d[13]) if d[13] in STO else 4
        if g==4: s.FuncEdit1.setText(d[14]); s.FuncEdit2.setText(d[15]); s.FuncEdit3.setText(d[16])
        elif g==5: s.ComboBox1.setEditText(d[17])
        else: s.ParamEdit1.setText(d[15]); s.ParamEdit2.setText(d[16]); s.ParamEdit3.setText(d[14])
        L.currentRowChanged.connect(s.shape); L.setCurrentRow(g); s.shape(g); s.EditBitBtn.clicked.connect(s.curve); s.calc=False; s.CalcLinkLabel.setText('<a href="#">Show Volume Calculator</a>'); s.CalcLinkLabel.adjustSize(); s.CalcLinkLabel.linkActivated.connect(lambda *_:s.toggle()); s.DepthNumEdit.textChanged.connect(s.vol)
        for n in('AreaPanel','VolumePanel'): q=QLabel('',s.reg[n]); q.setAlignment(Qt.AlignCenter); q.setGeometry(0,0,89,23); setattr(s,n[0]+'lab',q)
    def shape(s,i):
        s.calc=False
        if i==5: s.CardPanel1.setCurrentWidget(s.TabularCard)
        elif i==4: s.CardPanel1.setCurrentWidget(s.FunctionalCard)
        else: s.ShapeLabel.setText(S1[i]); s.ParamLabel1.setText(S2[i][0]); s.ParamLabel2.setText(S2[i][1]); s.ParamLabel3.setText(S2[i][2]); s.NoteLabel.setText(S2[i][3]); s.ParamEdit3.setVisible(i!=0); s.UnitsLabel3.setVisible(i==2); s.CardPanel1.setCurrentWidget(s.ShapeCard)
        s.CalcLinkLabel.setText('<a href="#">Show Volume Calculator</a>')
    def get(s):
        d=list(s.d); i=s.ListView1.currentRow(); d[13]=STO[i]; t=lambda e:e.text() or '0'
        if i==4: d[14],d[15],d[16]=t(s.FuncEdit1),t(s.FuncEdit2),t(s.FuncEdit3)
        elif i==5: d[17]=s.ComboBox1.currentText().strip()
        else: d[15],d[16],d[14]=t(s.ParamEdit1),t(s.ParamEdit2),t(s.ParamEdit3) if i else '0'
        return d
    def curve(s):
        n=edit_ref(s.app,STORAGECURVE,s.ComboBox1.currentText().strip(),s)
        if n: s.ComboBox1.clear(); s.ComboBox1.addItems(['']+list(s.P[STORAGECURVE])); s.ComboBox1.setEditText(n)
    def toggle(s):
        if s.calc: s.shape(s.ListView1.currentRow()); return
        d=s.get(); c=s.P[STORAGECURVE].get(d[17])
        if d[13]=='TABULAR' and not(c and c.points): QMessageBox.information(s,'SWMM','Storage curve does not exist or has invalid data.'); return
        s.calc=True; s.CalcLinkLabel.setText('<a href="#">Show Shape Selection</a>'); s.DepthNumEdit.clear(); s.vol(); s.CardPanel1.setCurrentWidget(s.VolumeCard); s.DepthNumEdit.setFocus()
    def vol(s,*_):
        t=s.DepthNumEdit.text(); s.Alab.setText(''); s.Vlab.setText('')
        if isnum(t):
            d=s.get(); c=s.P[STORAGECURVE].get(d[17]); r=storage_area_volume(d[13],num(d[14]),num(d[15]),num(d[16]),float(t),c.points if c else None)
            if r: s.Alab.setText(f'{r[0]:.1f}'); s.Vlab.setText(f'{r[1]:.1f}')
    def ok(s):
        d=s.get()
        if d[13]=='TABULAR' and not d[17]: return s.warn('Curve name cannot be blank')
        s.d=d; s.accept()
def edit_storage(app,o):
    f=StorageForm(app,o.data)
    if f.exec(): o.data=f.d; return True
    return False
# ================================================================ curves, series, patterns, transects
class PreviewForm(QDialog):
    """plot preview used by the curve, time series and transect editors"""
    def __init__(s,app,caption,title,series,xt,yt,xl=True,yl=True,ranges=None):
        super().__init__(app); s.app=app; s.setWindowTitle(caption); s.resize(560,380); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); s.c=Chart(); L.addWidget(s.c,1); c=s.c; c.title=title; c.series=series; c.o.legend=False; c.o.titles=[xt,yt,'']; c.o.grid=[xl,yl,False]
        if ranges:
            for i,r in enumerate(ranges):
                if r: lo,hi=(min(v for q in series for v in(q.y if i else q.x)),max(v for q in series for v in(q.y if i else q.x))); c.o.ranges[i]=scale(lo if r[0] is None else r[0],hi if r[1] is None else r[1])
        H=QHBoxLayout(); H.setContentsMargins(8,4,8,8); H.addStretch(); L.addLayout(H)
        for t,f in(('Copy To...',s.copy),('Print',s.prn),('Close',s.accept)): b=QPushButton(t); b.setFixedSize(80,25); b.clicked.connect(f); H.addWidget(b)
    def copy(s): from . import tools; tools.copy_chart(s.app,s.c,s)
    def prn(s): from . import tools; tools.print_widget(s.app,s.c,s)
flat=lambda h:h.replace('\n',' ')
CLAB=['Control','Diversion','Pump','Rating','Shape','Storage','Tidal','Weir']; CX=['Controller','Inflow','','Head','Depth /','Depth','Hour','Head']; CY=['Control','Outflow','Flow','Outflow','Width /','Area','Stage','Coefficient']
CXU=[('Value',)*2,('','') ,('',''),('(ft)','(m)'),('Full Depth',)*2,('(ft)','(m)'),('of Day',)*2,('(ft)','(m)')]; CYU=[('Setting',)*2,('CFS',''),('',''),('',''),('Full Depth',)*2,('(ft²)','(m²)'),('(ft)','(m)'),('','')]
XP=['Volume','Depth','Head','Depth','Head']; XPU=[('(ft³)','(m³)')]+[('(ft)','(m)')]*4
class CurveForm(AForm):
    form='Dcurve'
    def init(s):
        o,cat=s.a; s.o=o; s.cat=cat; k=s.k=cat-CONTROLCURVE; s.setWindowTitle(CLAB[k]+' Curve Editor'); s.CurveTypeLabel.setVisible(cat==PUMPCURVE); s.CurveTypeCombo.setVisible(cat==PUMPCURVE); set_mask(s.CurveName,'esNoSpace'); s.CurveTypeCombo.addItems([f'TYPE{i}' for i in range(1,6)]); s.namew=s.CurveName
        if o: s.CurveName.setText(o.id); cat==PUMPCURVE and s.CurveTypeCombo.setCurrentIndex(int(o.extra['type'][-1])-1)
        setcomment(s,s.Comment,o.comment if o else ''); comment_btn(s,s.EditBtn,s.Comment,CLAB[k]+' Curve'); s.heads(); s.GridEdit.fill(o.points if o else []); s.CurveTypeCombo.currentIndexChanged.connect(lambda i:s.heads())
        s.BtnLoad.clicked.connect(s.load); s.BtnSave.clicked.connect(s.save); s.BtnView.clicked.connect(s.view)
    def heads(s):
        m=int(s.P.metric()); k=s.k; fu='('+s.P.options['FLOW_UNITS']+')'; i=s.CurveTypeCombo.currentIndex(); x,xu=(XP[i],XPU[i][m]) if s.cat==PUMPCURVE else (CX[k],fu if k==1 else CXU[k][m]); y,yu=CY[k],fu if k in(1,2,3) else CYU[k][m]
        if k==7: yu=''
        s.H=[f'{x}\n{xu}',f'{y}\n{yu}']; n=max(100,s.GridEdit.rowCount()); s.GridEdit.setup(s.H,n,[str(i+1) for i in range(n)],left=34); s.GridEdit.fixedrows=False
    def rows(s): s.GridEdit.commit(); return [r for r in s.GridEdit.data() if isnum(r[0]) and isnum(r[1])]
    def view(s):
        d=[(num(a),num(b)) for a,b in s.rows()]; k=s.k; t=f'{CLAB[k]} Curve {s.CurveName.text()}'
        if not d: return
        if s.cat==SHAPECURVE or s.cat==STORAGECURVE:
            r=[(y,x/2 if s.cat==SHAPECURVE else math.sqrt(max(0,x)/math.pi)) for y,x in d]; X=[-x for _,x in r[::-1]]+([0] if r[0][0] else [])+[x for _,x in r]; Y=[y for y,_ in r[::-1]]+([0] if r[0][0] else [])+[y for y,_ in r]
            if s.cat==SHAPECURVE: X+=[0] if r[-1][0]<1 else []; Y+=[1] if r[-1][0]<1 else []; X.append(X[0]); Y.append(Y[0])
            PreviewForm(s.app,CLAB[k]+' Curve Viewer',t,[Series(X,Y,'','#ff0000')],'',flat(s.H[0]) if s.cat==STORAGECURVE else '',xl=False,yl=s.cat==STORAGECURVE).exec(); return
        stairs=s.cat==PUMPCURVE and s.CurveTypeCombo.currentIndex() in(0,1); X=[a for a,_ in d]; Y=[b for _,b in d]; xt,yt=map(flat,s.H)
        if stairs: q=0; A=[];B=[]; [ (A.extend((q0,x)),B.extend((y,y))) for q0,x,y in zip([0]+X,X,Y)]; X,Y=A,B
        if s.cat==PUMPCURVE and s.CurveTypeCombo.currentIndex() in(2,4): X,Y,xt,yt=Y,X,yt,xt
        PreviewForm(s.app,'Curve Viewer',t,[Series(X,Y,'','#ff0000')],xt,yt).exec()
    def load(s):
        f,_=QFileDialog.getOpenFileName(s,'Open a Curve','','Data files (*.dat *.DAT);;All files (*)')
        if not f: return
        L=open(f,encoding='utf-8',errors='replace').read().splitlines(); setcomment(s,s.Comment,L[1] if len(L)>1 and L[0].startswith('EPASWMM') else ''); s.GridEdit.fill([re.split(r'[\s,]+',l.strip())[:2] for l in L if isnum(re.split(r'[\s,]+',l.strip())[0])])
    def save(s):
        f,_=QFileDialog.getSaveFileName(s,'Save Curve As',s.CurveName.text()+'.dat','Data files (*.dat);;All files (*)')
        if f: open(f,'w',encoding='utf-8').write('\n'.join(['EPASWMM Curve Data',s.Comment.text()]+[f'{a}  {b}' for a,b in s.rows()])+'\n')
    def ok(s):
        n=s.CurveName.text().strip(); x=s.P.curve(n)
        if not n: return s.warn('No curve name supplied.',s.CurveName)
        if x and x is not s.o: return s.warn('Curve name already in use.',s.CurveName)
        d=s.rows(); X=[num(a) for a,_ in d]
        if any(b<a for a,b in zip(X,X[1:])) and not ask(s,flat(s.H[0])+' values are not in ascending order. Accept data anyway?'): return
        o=store(s.app,s.cat,s.o,n); o.points=d; o.comment=s.full
        if s.cat==PUMPCURVE: o.extra['type']=f'PUMP{s.CurveTypeCombo.currentIndex()+1}'
        s.res=o; s.accept()
def pdate(t):
    m=re.match(r'^(\d+)[/-](\d+)[/-](\d{2,4})$',t or '')
    if not m: return None
    y=int(m[3]); y+=2000 if y<50 else 1900 if y<100 else 0; d=QDate(y,int(m[1]),int(m[2])); return d if d.isValid() else None
def series_points(pts,t0=None):
    """(hours since first date, value) pairs of a time series table"""
    d0=d=None; X=[];Y=[]
    for a,t,v in pts:
        if not isnum(v): continue
        q=pdate(a)
        if q: d=q; d0=d0 or q
        try: h=hms(t)/3600 if ':' in t else float(t)
        except ValueError: continue
        X.append((d0.daysTo(d)*24 if d else 0)+h); Y.append(float(v))
    return X,Y,d0
class SeriesForm(AForm):
    form='Dtseries'
    def init(s):
        o=s.o=s.a[0]; s.namew=s.SeriesName; set_mask(s.SeriesName,'esNoSpace'); g=s.GridEdit; g.mask='none'; g.setup(['Date\n(M/D/Y)','Time\n(H:M)','\nValue'],1000,None); s.SeriesName.setText(o.id if o else ''); setcomment(s,s.Comment,o.comment if o else ''); comment_btn(s,s.EditBtn,s.Comment,'Time Series'); g.fill(o.points if o else [])
        B=QButtonGroup(s); B.addButton(s.UseTableCheckBox); B.addButton(s.UseFileCheckBox); B.setExclusive(True); f=o.extra['file'] if o else ''; s.FileNameEdit.setText(f); (s.UseFileCheckBox if f else s.UseTableCheckBox).setChecked(True); s.UseFileCheckBox.toggled.connect(s.sw); s.sw(bool(f)); s.FindFileBtn.clicked.connect(s.find_file); s.BtnView.clicked.connect(s.view)
        m=QMenu(s); m.addAction('Load from File...',s.load); m.addAction('Save to File...',s.save); s.setContextMenuPolicy(Qt.CustomContextMenu); s.customContextMenuRequested.connect(lambda p:m.exec(s.mapToGlobal(p)))
    def sw(s,f): s.FileNameEdit.setEnabled(f); s.FindFileBtn.setEnabled(f); s.GridEdit.setEnabled(not f); s.Label3.setEnabled(not f)
    def find_file(s):
        f,_=QFileDialog.getOpenFileName(s,'Open a Time Series','','Time series files (*.dat *.DAT);;All files (*)')
        if f: s.FileNameEdit.setText(f)
    def rows(s): s.GridEdit.commit(); return [r for r in s.GridEdit.data() if r[1] or r[2]]
    def load(s):
        f,_=QFileDialog.getOpenFileName(s,'Open a Time Series','','Time series files (*.dat *.DAT);;All files (*)')
        if f: d=read_series(f); s.GridEdit.fill(d); s.UseTableCheckBox.setChecked(True)
    def save(s):
        f,_=QFileDialog.getSaveFileName(s,'Save Time Series As',s.SeriesName.text()+'.dat','Time series files (*.dat);;All files (*)')
        if f: open(f,'w',encoding='utf-8').write('\n'.join(['EPASWMM Time Series Data',s.Comment.text()]+['  '.join(x for x in r if x) for r in s.rows()])+'\n')
    def view(s):
        if s.UseFileCheckBox.isChecked():
            try: d=read_series(s.FileNameEdit.text())
            except OSError: return s.warn('External data file does not exist.')
        else: d=s.rows()
        X,Y,_=series_points(d)
        if X: PreviewForm(s.app,'Time Series Viewer','Time Series '+s.SeriesName.text(),[Series(X,Y,'','#ff0000')],'Elapsed Time (hours)','',ranges=[None,(0,None) if min(Y)>=0 and max(Y)<=100 else None]).exec()
    def ok(s):
        n=s.SeriesName.text().strip(); x=s.P.find((TIMESERIES,),n)
        if not n: return s.warn('No time series name supplied.',s.SeriesName)
        if x and x is not s.o: return s.warn('Time series name already in use.',s.SeriesName)
        f=''; d=s.rows()
        if s.UseFileCheckBox.isChecked():
            f=s.FileNameEdit.text().strip()
            if not os.path.isfile(f): return s.warn('External data file does not exist.')
        else:
            for i,r in enumerate(d):
                if not isnum(r[2]) or not (isnum(r[1]) or re.match(r'^\d+:\d+(:\d+)?$',r[1])) or (r[0] and not pdate(r[0])): s.GridEdit.selectRow(i); return s.warn('Illegal numeric value.' if not isnum(r[2]) else f'Illegal date or time value: {r[0]} {r[1]}')
            X=series_points(d)[0]
            if any(b<=a for a,b in zip(X,X[1:])): s.GridEdit.selectRow(next(i for i,(a,b) in enumerate(zip(X,X[1:])) if b<=a)+1); return s.warn('Time values are out of order.')
        o=store(s.app,TIMESERIES,s.o,n); o.points=d; o.extra['file']=f; o.comment=s.full; s.res=o; s.accept()
def read_series(f):
    R=[]
    for l in open(f,encoding='utf-8',errors='replace'):
        l=l.split(';')[0]; t=re.split(r'[\s,]+',l.strip())
        if len(t)>=2 and isnum(t[-1]): R.append(['']*(3-len(t))+t[:3] if len(t)<=3 else [t[0],t[1],t[-1]])
    return R
class PatternForm(AForm):
    form='Dpattern'
    def init(s):
        o=s.o=s.a[0]; s.namew=s.NameEdit; s.PatternTypeCombo.addItems(T['PatternTypes']); s.NameEdit.setText(o.id if o else ''); s.PatternTypeCombo.setCurrentText(o.extra['type'] if o else 'MONTHLY'); setcomment(s,s.CommentEdit,o.comment if o else ''); comment_btn(s,s.EditBtn,s.CommentEdit,'Time Pattern'); s.GridEdit1.resize(152,173); s.GridEdit1.mask='esPosNumber'; s.lab(o.points if o else []); s.PatternTypeCombo.currentIndexChanged.connect(lambda i:s.lab([r[0] for r in s.GridEdit1.data()]))
    def lab(s,v):
        t=s.PatternTypeCombo.currentText(); H=[f'{12 if h%12==0 else h%12} {"AM" if h<12 else "PM"}' for h in range(24)]; R={'MONTHLY':MONTHS[1:],'DAILY':['Sun','Mon','Tue','Wed','Thu','Fri','Sat']}.get(t,H); s.GridEdit1.setup([''],len(R),R,left=60); s.GridEdit1.horizontalHeader().hide(); s.GridEdit1.fill([[x] for x in (list(v)+['1.0']*24)[:len(R)]])
    def ok(s):
        n=s.NameEdit.text().strip(); m=bad_id(s.app,PATTERN,s.o,n,'pattern'); s.GridEdit1.commit(); v=[r[0] for r in s.GridEdit1.data()]
        if m: return s.warn(m,s.NameEdit)
        if not all(map(isnum,v)): return s.warn('Invalid multiplier value.')
        o=store(s.app,PATTERN,s.o,n); o.points=v; o.extra['type']=s.PatternTypeCombo.currentText(); o.comment=s.full; s.res=o; s.accept()
TS=[P_('Roughness:','esHeading'),*[P_(n,mask='emPosNumber') for n in('  Left Bank','  Right Bank','  Channel')],P_('Bank Stations:','esHeading'),P_('  Left',mask='emNumber'),P_('  Right',mask='emNumber'),P_('Modifiers:','esHeading'),P_('  Stations',mask='emPosNumber'),P_('  Elevations',mask='emNumber'),P_('  Meander',mask='emPosNumber')]
class TransectForm(AForm):
    form='Dtsect'
    def init(s):
        o=s.o=s.a[0]; s.namew=s.NameEdit; u='(m)' if s.P.metric() else '(ft)'; d=o.data if o else ['0.0','0.0','0.0','','','0.0','0.0','0.0']; s.v=['',d[0],d[1],d[2],'',d[3],d[4],'',d[5],d[6],d[7]]; s.ed=PropEditor(None); s.put('Panel1',s.ed); s.ed.load(TS,s.v,1); set_mask(s.NameEdit,'esNoSpace')
        n=max(1500,len(o.points)+20 if o else 0); s.GridEdit.setup(['Station\n'+u,'Elevation\n'+u],n,[str(i+1) for i in range(n)],left=36); s.GridEdit.fixedrows=False; s.GridEdit.fill(o.points if o else []); s.u=u
        s.NameEdit.setText(o.id if o else ''); setcomment(s,s.CommentEdit,o.comment if o else ''); comment_btn(s,s.EditBtn,s.CommentEdit,'Transect'); s.BtnView.clicked.connect(s.view)
    def rows(s): s.GridEdit.commit(); return [r for r in s.GridEdit.data() if r[0] or r[1]]
    def view(s):
        s.ed.commit(); d=[(num(a),num(b)) for a,b in s.rows() if isnum(a) and isnum(b)]; xf=num(s.v[8]) or 1; yf=num(s.v[9])
        if len(d)<2: return
        l,r=num(s.v[5]),num(s.v[6]); X=[a*xf for a,_ in d]; Y=[b+yf for _,b in d]; bk=lambda v,df:next((i for i,(a,_) in enumerate(d) if abs(a-v)<1e-6),df) if v else df; i,j=bk(l,0),bk(r,len(d)-1); f=PreviewForm(s.app,'Transect Viewer','Transect '+s.NameEdit.text(),[Series(X,Y,'',('#c0dcc0'),kind='area'),Series(X,Y,'Overbank','#008000'),Series(X[i:j+1],Y[i:j+1],'Channel','#ff0000')],'Station '+s.u,'Elevation '+s.u); f.c.o.legend=True; f.c.o.legendpos=2; f.resize(619,380); f.exec()
    def ok(s):
        if not s.ed.commit(): return
        n=s.NameEdit.text().strip(); m=bad_id(s.app,TRANSECT,s.o,n,'transect')
        if m: return s.warn(m,s.NameEdit)
        if num(s.v[3])<=0: return s.warn("No value supplied for main channel Manning's N.")
        d=s.rows()
        for i,(a,b) in enumerate(d):
            bad='Invalid Station value.' if not isnum(a) else 'Invalid Elevation value.' if not isnum(b) else 'Stations are out of order.' if i and num(a)<num(d[i-1][0]) else ''
            if bad: s.GridEdit.selectRow(i); return s.warn(bad)
        o=store(s.app,TRANSECT,s.o,n); v=[x or '0.0' for x in s.v]; o.data=[v[1],v[2],v[3],v[5],v[6],v[8],v[9],v[10]]; o.points=d; o.comment=s.full; s.res=o; s.accept()
MN=['All Months','January','February','March','April','May','June','July','August','September','October','November','December']
class UHForm(AForm):
    form='Dunithyd'
    def init(s):
        o=s.o=s.a[0]; s.namew=s.UHName; set_mask(s.UHName,'esNoSpace'); s.RGname.addItems(list(s.P[RAINGAGE])); s.uh={k:list(v) for k,v in o.extra['uh'].items()} if o else {}; s.UHName.setText(o.id if o else ''); s.RGname.setEditText(o.extra['gage'] if o else ''); m=int(s.P.metric()); R=['Short-Term','Medium-Term','Long-Term']
        for g,h in((s.UHGridEdit,['R','T','K']),(s.IAGridEdit,['Dmax\n'+('(inches)','(mm)')[m],'Drec\n'+('(in/day)','(mm/day)')[m],'Do\n'+('(inches)','(mm)')[m]])): g.mask='esPosNumber'; g.setup(h,3,R,left=92)
        s.MonthsCombo.addItems(MN); s.m=next((i for i in range(13) if s.has(i)),0); s.star(); s.MonthsCombo.setCurrentIndex(s.m); s.show_(); s.MonthsCombo.currentIndexChanged.connect(s.chg)
    def has(s,m): return any((m,r) in s.uh and any(s.uh[m,r][:3]) for r in range(3))
    def star(s): [s.MonthsCombo.setItemText(i,MN[i]+(' (*)' if s.has(i) else '')) for i in range(13)]
    def show_(s): D=[s.uh.get((s.m,r),['']*6) for r in range(3)]; s.UHGridEdit.fill([d[:3] for d in D]); s.IAGridEdit.fill([d[3:] for d in D])
    def keep(s):
        s.UHGridEdit.commit(); s.IAGridEdit.commit()
        for r in range(3):
            v=[s.UHGridEdit.get(r,c) for c in range(3)]+[s.IAGridEdit.get(r,c) for c in range(3)]
            if any(v): s.uh[s.m,r]=v
            else: s.uh.pop((s.m,r),None)
    def chg(s,i):
        if i>=0 and i!=s.m: s.keep(); s.m=i; s.star(); s.show_()
    def ok(s):
        s.keep(); n=s.UHName.text().strip(); x=s.P.find((HYDROGRAPH,),n)
        if not n: return s.warn('No hydrograph name supplied.',s.UHName)
        if x and x is not s.o: return s.warn('Hydrograph name already in use.',s.UHName)
        if not s.RGname.currentText().strip(): return s.warn('No rain gage name supplied.',s.RGname)
        o=store(s.app,HYDROGRAPH,s.o,n); o.extra={'gage':s.RGname.currentText().strip(),'uh':{k:[x or '0' for x in v] for k,v in s.uh.items()}}; s.res=o; s.accept()
PK=['Min. Melt Coeff.','Max. Melt Coeff.','Base Temperature','Fraction Free Water Capacity','Initial Snow Depth','Initial Free Water','Depth at 100% Cover']; PKU=[(' (in/hr/deg F)',' (mm/hr/deg C)')]*2+[(' (deg F)',' (deg C)'),('','')]+[(' (in)',' (mm)')]*3
class SnowForm(AForm):
    form='Dsnow'
    def init(s):
        o=s.o=s.a[0]; s.namew=s.NameEdit; m=int(s.P.metric()); g=s.PackGrid; g.setup(['Plowable','Impervious','Pervious'],7,[a+b[m] for a,b in zip(PK,PKU)],left=228); g.verticalHeader().setDefaultSectionSize(23); x=o.extra if o else Project().add(SNOWPACK,'x').extra; g.fill([[(x['data'][c]+[''])[r] for c in range(3)] for r in range(7)]); s.FracPlowableEdit.setText(x['plow'])
        it=g.item(6,0); it.setFlags(Qt.NoItemFlags); it.setBackground(QColor('#f0f0f0'))
        for i in range(6): s.reg[f'NumEdit{i+1}'].setText(x['removal'][i])
        s.SubcatchNameEdit.setText(x['removal'][6]); s.NameEdit.setText(o.id if o else ''); s.Label4.setText(f"Depth at which snow removal begins ({'mm' if m else 'in'})")
    def ok(s):
        n=s.NameEdit.text().strip(); m=bad_id(s.app,SNOWPACK,s.o,n,'snow pack'); g=s.PackGrid; g.commit()
        if m: return s.warn(m,s.NameEdit)
        if not 0<=num(s.FracPlowableEdit.text())<=1: s.PageControl1.setCurrentIndex(0); return s.warn('Invalid Fraction of Impervious Area Plowable.',s.FracPlowableEdit)
        D=[[g.get(r,c) or '0.0' for r in range(6 if c==0 else 7)] for c in range(3)]
        for c in D:
            if num(c[0])>num(c[1]): return s.warn('Min. Melt Coeff. cannot be greater than Max. Melt Coeff..')
        r=[s.reg[f'NumEdit{i+1}'].text() or '0.0' for i in range(6)]; sc=s.SubcatchNameEdit.text().strip()
        if sum(map(num,r[1:]))>1.0001: s.PageControl1.setCurrentIndex(1); return s.warn('Invalid snow removal fractions.')
        if num(r[5])>0 and not sc: s.PageControl1.setCurrentIndex(1); return s.warn('No subcatchment was named for snow removal.',s.SubcatchNameEdit)
        o=store(s.app,SNOWPACK,s.o,n); o.extra={'data':D,'plow':s.FracPlowableEdit.text() or '0.0','removal':r+[sc]}; s.res=o; s.accept()
# ================================================================ cross-sections
import json as _j
from .dfm import RES
TREES=_j.loads((RES/'trees.json').read_text())
XS=[('RECT_OPEN','Bottom Width','',''),('TRAPEZOIDAL','Bottom Width','Left Slope','Right Slope'),('TRIANGULAR','Top Width','',''),('PARABOLIC','Top Width','',''),('POWER','Top Width','Power',''),('STREET','','',''),('IRREGULAR','','',''),('CIRCULAR','','',''),('FORCE_MAIN','Roughness*','',''),('FILLED_CIRCULAR','Filled Depth','',''),('RECT_CLOSED','Bottom Width','',''),('HORIZ_ELLIPSE','Maximum Width','Size Code','Standard Sizes'),('VERT_ELLIPSE','Maximum Width','Size Code','Standard Sizes'),('ARCH','Maximum Width','Size Code','Standard Sizes'),('RECT_TRIANGULAR','Top Width','Triangle Height',''),('RECT_ROUND','Top Width','Bottom Radius',''),('MODBASKETHANDLE','Bottom Width','Top Radius',''),*[(n,'','','') for n in('EGG','HORSESHOE','GOTHIC','CATENARY','SEMIELLIPTICAL','BASKETHANDLE','SEMICIRCULAR','CUSTOM','DUMMY')]]
XN=['Rectangular','Trapezoidal','Triangular','Parabolic','Power','Street','Irregular','Circular','Force Main','Filled Circular','Closed Rectangular','Horizontal Elliptical','Vertical Elliptical','Arch','Rectangular Triangular','Rectangular Round','Modified Baskethandle','Egg','Horseshoe','Gothic','Catenary','Semi-Elliptical','Baskethandle','Semi-Circular','Custom','Dummy']
_std='Select a standard size or "Custom" to enter a custom height and width.'
XT=['Open rectangular channel. Sidewalls can be removed for 2-D modeling.','Open trapezoidal channel. Slopes are horizontal / vertical.','Open triangular channel.','Open parabolic channel where depth varies with top width squared.','Open channel where depth varies with top width to some power.','Open street cross section, either one or two sided','Open irregular natural channel described by transect coordinates.','Standard circular pipe.','Circular pipe with a special friction loss equation for pressurized flow.','Circular pipe partly filled with sediment.','Closed rectangular box conduit.','Closed horizontal elliptical pipe. '+_std,'Closed vertical elliptical pipe. '+_std,'Closed arch pipe. '+_std,'Closed rectangular top with triangular bottom.','Closed rectangular top with circular bottom.','Rectangular bottom with closed circular top.','Classic Phillips Standard Egg sewer shape.','Classic Boston Horseshoe sewer shape.','Classic Gothic sewer shape.','Classic Catenary sewer shape (i.e., inverted egg).','Classic Louisville Semi-Elliptical sewer shape.','Classic Baskethandle sewer shape.','Classic Semi-Circular sewer shape.','Closed custom shape described by a user-supplied shape curve.','There are no parameters for a dummy cross-section.']
EMN=[14,19,22,24,27,29,32,34,38,43,48,53,58,63,68,72,77,82,87,92,97,106,116]; EMJ=[23,30,34,38,42,45,49,53,60,68,76,83,91,98,106,113,121,128,136,143,151,166,180]
EMNM=[356,483,559,610,686,737,813,864,965,1092,1219,1346,1473,1600,1727,1829,1956,2083,2210,2337,2464,2692,2946]; EMJM=[584,762,864,965,1067,1143,1245,1346,1524,1727,1930,2108,2311,2489,2692,2870,3073,3251,3454,3632,3835,4216,4572]
class ArchForm(AForm):
    form='Darchpipe'
    def init(s):
        t=s.TreeView1; s.code=s.a[0]; r=QTreeWidgetItem(t,['Custom']); r.setData(0,Qt.UserRole,0); n=0; sel=r
        for g,k in TREES['arch']:
            q=QTreeWidgetItem(t,[g]); q.setData(0,Qt.UserRole,-1)
            for i in range(n,n+k):
                c=QTreeWidgetItem(q,[f"{TREES['arch_h'][i]} x {TREES['arch_w'][i]}"]); c.setData(0,Qt.UserRole,i+1)
                if i+1==s.code: sel=c
            n+=k
        t.setCurrentItem(sel); t.scrollToItem(sel); t.itemDoubleClicked.connect(lambda i,_:i.data(0,Qt.UserRole)>=0 and s.ok())
        for b in(s.Button1,s.Button2): b.setAutoDefault(False)
    def ok(s):
        i=s.TreeView1.currentItem(); k=i.data(0,Qt.UserRole) if i else -1
        if k<0: return
        s.code=k; s.accept()
class XsectForm(AForm):
    form='Dxsect'
    def init(s):
        d=s.d=list(s.a[0]); st=pix('xsect_shapes.png'); L=s.ShapeListView; L.setViewMode(QListView.IconMode); L.setMovement(QListView.Static); L.setIconSize(QSize(74,50)); L.setGridSize(QSize(92,88)); L.setWordWrap(True); L.setSpacing(0); m=s.m=s.P.metric(); s.pt=s.pi=''
        for i,n in enumerate(XN): L.addItem(QListWidgetItem(QIcon(st.copy(i%4*74,i//4*50,74,50)),n))
        [w.setFixedWidth(150) for w in(s.Label1,s.Label2,s.Label3,s.Label4,s.TsectLabel)]; s.SpecialNote.setWordWrap(True); s.SpecialNote.setAlignment(Qt.AlignTop); s.SpecialNote.setFixedSize(397,36)
        s.UnitsLabel.setText(f"Dimensions are {'meters' if m else 'feet'} unless otherwise stated."); s.UnitsLabel.adjustSize(); s.ForceMainNote.setText('*Hazen-Williams C-factor' if s.P.options['FORCE_MAIN_EQUATION']=='H-W' else '*Darcy-Weisbach roughness height'+(' (mm)' if m else ' (inches)')); sh=d[5]; i=next((i for i,x in enumerate(XS) if x[0]==sh),7)
        g=[d[6],d[20],d[21],d[22]]
        if sh=='STREET': s.pt=d[24]
        if sh=='IRREGULAR': s.pi=d[24]
        if i==0: s.SidewallsCombo.setCurrentIndex(min(2,max(0,int(num(g[2])))))
        if i in(11,12,13) and num(g[0])==int(num(g[0]))>0 and num(g[1])==0: g=['','',str(int(num(g[0]))),'']
        for k in range(4): s.reg[f'NumEdit{k+1}'].setText('' if g[k]=='N/A' else g[k])
        s.BarrelsEdit.setRange(1,100); s.BarrelsEdit.setValue(max(1,int(num(d[23],1)))); s.TsectCombo.setEditText(d[24]); s.i=i; L.setCurrentRow(i); L.scrollToItem(L.item(i)); L.currentRowChanged.connect(s.pick); s.SizesCombo.activated.connect(s.stdsize); s.TsectBtn.clicked.connect(s.ref); s.archb=QPushButton('...',s.SizesCombo.parentWidget()); s.archb.setGeometry(s.SizesCombo.geometry()); s.archb.clicked.connect(s.arch); s.archb.setStyleSheet('text-align:left;padding-left:6px'); s.setup()
    def pick(s,i):
        if s.i==5: s.pt=s.TsectCombo.currentText()
        if s.i==6: s.pi=s.TsectCombo.currentText()
        s.i=i; s.setup()
    def setup(s):
        i=s.i; x=XS[i]; s.SpecialNote.setText(XT[i]); E=[s.NumEdit1,s.NumEdit2,s.NumEdit3,s.NumEdit4]; L=[s.Label1,s.Label2,s.Label3,s.Label4]; std=i in(11,12,13); tx=i in(5,6,24); one=i not in(5,6,25)
        for k in range(4): v=(one if k==0 else bool(x[k])); L[k].setText('Maximum Height' if k==0 else x[k]); L[k].setVisible(v); E[k].setVisible(v); E[k].setEnabled(True)
        if i==0: E[2].hide()
        s.SidewallsLabel.setVisible(i==0); s.SidewallsCombo.setVisible(i==0); s.ForceMainNote.setVisible(i==8); s.UnitsLabel.setVisible(i!=25); [w.setVisible(one) for w in(s.BarrelsLabel,s.BarrelsEdit)]; [w.setVisible(tx) for w in(s.TsectLabel,s.TsectCombo,s.TsectBtn)]; s.SizesCombo.setVisible(std and i!=13); s.archb.setVisible(i==13)
        if tx:
            c,l,t=[(STREET,'Street Section Name',s.pt),(TRANSECT,'Transect Name',s.pi),(SHAPECURVE,'Shape Curve Name',s.TsectCombo.currentText())][(5,6,24).index(i)]; s.tc=c; s.TsectCombo.clear(); s.TsectCombo.addItems(list(s.P[c])); s.TsectCombo.setEditText(t); s.TsectLabel.setText(l); y=s.Label2.y() if i==24 else s.BarrelsLabel.y(); s.TsectLabel.move(s.TsectLabel.x(),y); s.TsectCombo.move(s.TsectCombo.x(),y+19); s.TsectBtn.move(s.TsectBtn.x(),y+19)
        if std:
            E[2].setEnabled(False); E[3].hide(); L[3].setText('Standard Sizes'+(' (mm)' if s.m and i!=13 else ' (inches)')); k=int(num(E[2].text()))
            if i==13: s.archset(k if k<=102 else 0,False)
            else:
                a,b=(EMNM,EMJM) if s.m else (EMN,EMJ); a,b=(a,b) if i==11 else (b,a); s.std=(a,b); s.SizesCombo.clear(); s.SizesCombo.addItems(['Custom']+[f'{p} x {q}' for p,q in zip(a,b)]); k=k if k<=23 else 0; s.SizesCombo.setCurrentIndex(k); s.stdsize(k)
    def stdsize(s,k):
        s.NumEdit3.setText(str(k)); [e.setEnabled(k==0) for e in(s.NumEdit1,s.NumEdit2)]; cf=1000 if s.m else 12
        if k: s.NumEdit1.setText(f'{s.std[0][k-1]/cf:.3f}'); s.NumEdit2.setText(f'{s.std[1][k-1]/cf:.3f}')
    def archset(s,k,upd=True):
        s.NumEdit3.setText(str(k)); [e.setEnabled(k==0) for e in(s.NumEdit1,s.NumEdit2)]; h,w=(TREES['arch_h'][k-1],TREES['arch_w'][k-1]) if k else ('',''); s.archb.setText(f'{h} x {w}' if k else 'Custom')
        cf=1000/25.4 if s.m else 12
        if k: s.NumEdit1.setText(f'{float(h)/cf:.3f}'); s.NumEdit2.setText(f'{float(w)/cf:.3f}')
    def arch(s):
        f=ArchForm(s.app,int(num(s.NumEdit3.text())),parent=s)
        if f.exec(): s.archset(f.code)
    def ref(s):
        n=edit_ref(s.app,s.tc,s.TsectCombo.currentText().strip(),s)
        if n: s.TsectCombo.clear(); s.TsectCombo.addItems(list(s.P[s.tc])); s.TsectCombo.setEditText(n)
    def ok(s):
        i=s.i; E=[s.NumEdit1,s.NumEdit2,s.NumEdit3,s.NumEdit4]; L=[s.Label1,s.Label2,s.Label3,s.Label4]
        for k,e in enumerate(E):
            if e.isHidden() or not e.isEnabled(): continue
            if num(e.text())==0 and not((k==2 and i in(16,1)) or (k==3 and i==1)): return s.warn(L[k].text()+' is invalid. Please re-enter a value.',e)
        t=s.TsectCombo.currentText().strip(); H,W=num(E[0].text()),num(E[1].text())
        if i==9 and W>=H: return s.warn('Filled depth must be less than full height.',E[1])
        if i in(5,6,24) and not t: return s.warn({5:'Street name cannot be blank.',6:'Transect name cannot be blank.',24:'Shape curve name cannot be blank.'}[i],s.TsectCombo)
        if i in(11,12,13) and num(E[2].text())==0:
            if i==12 and W>H: return s.warn('Shape must have height greater than width.')
            if i!=12 and H>W: return s.warn('Shape must have width greater than height.')
        d=s.d; g=[e.text() or '0' if not e.isHidden() else '0' for e in E]
        if i==0: g[2]=str(s.SidewallsCombo.currentIndex())
        d[5]=XS[i][0]; d[6],d[20],d[21],d[22]=g; d[23]=str(s.BarrelsEdit.value()) if i not in(5,6,25) else '1'; d[24]=t if i in(5,6,24) else ''
        s.accept()
def edit_xsection(app,o):
    f=XsectForm(app,o.data)
    if f.exec():
        o.data=f.d
        if o.data[5]!='STREET' and o.inlet: 
            x=app.proj[INLET].get(o.inlet[0]); ty=x.extra['type'] if x else 0
            if not(ty==6 or ty in(4,5) and o.data[5] in('RECT_OPEN','TRAPEZOIDAL')): o.inlet=None
        return True
    return False
class CulvertForm(AForm):
    form='Dculvert'
    def init(s):
        c=s.a[0]; t=s.TreeView1; s.Edit1.setText(c)
        for g,L in TREES['culvert']:
            q=QTreeWidgetItem(t,[g])
            for x in L:
                k=QTreeWidgetItem(q,[x])
                if x.split(')')[0]==c: t.setCurrentItem(k); t.scrollToItem(k)
        t.itemSelectionChanged.connect(s.pick); t.itemDoubleClicked.connect(lambda i,_:i.parent() and s.ok()); set_mask(s.Edit1,'esPosNumber')
    def pick(s): i=s.TreeView1.currentItem(); i and i.parent() and s.Edit1.setText(i.text(0).split(')')[0])
    def ok(s):
        t=s.Edit1.text().strip()
        if t and not 0<=num(t,-1)<=57: return s.warn('Invalid culvert code.')
        s.code='' if num(t)==0 else str(int(num(t))); s.accept()
def edit_culvert(app,o):
    f=CulvertForm(app,o.data[18])
    if f.exec(): o.data[18]=f.code; return True
    return False
# ================================================================ streets and inlets
class StreetForm(AForm):
    form='Dstreet'
    def init(s):
        o=s.o=s.a[0]; s.namew=s.NameEdit; d=o.data if o else T['DefStreet']; s.Image1.setPixmap(pix('Dstreet_ImageCollection1_0_0.bmp')); u='m' if s.P.metric() else 'ft'; [s.reg[f'UnitLabel{i}'].setText(u) for i in range(1,6)]; s.NameEdit.setText(o.id if o else '')
        for i in range(10):
            if i!=6: s.reg[f'NumEdit{i}'].setText(d[i])
        (s.RadioButton1 if d[6]=='1' else s.RadioButton2).setChecked(True); s.Button3.clicked.connect(lambda:None)
    def ok(s):
        n=s.NameEdit.text().strip(); x=s.P.find((STREET,),n)
        if not n: return s.warn('Name field cannot be left blank.',s.NameEdit)
        if x and x is not s.o: return s.warn('A Street Section with this name already exists.',s.NameEdit)
        for i in range(4):
            e=s.reg[f'NumEdit{i}']
            if not e.text(): return s.warn('Required field cannot be left blank.',e)
            if num(e.text())==0: return s.warn('Required value cannot be 0.',e)
        o=store(s.app,STREET,s.o,n); o.data=[('1' if s.RadioButton1.isChecked() else '2') if i==6 else s.reg[f'NumEdit{i}'].text() or '0' for i in range(10)]; s.res=o; s.accept()
class InletForm(AForm):
    form='Dinlet'
    def init(s):
        o=s.o=s.a[0]; s.namew=s.NameEdit; d=o.data if o else DEF_INLET; ty=o.extra['type'] if o else 0; u='m' if s.P.metric() else 'ft'; [s.reg[f'UnitLabel{i}'].setText(u) for i in range(1,7)]; s.SplashUnits.setText(u+'/s'); s.InletTypeCombo.addItems(INLET_TYPES); s.GrateTypeCombo.addItems(['P_BAR-50','P_BAR-50x100','P_BAR-30','CURVED_VANE','TILT_BAR-45','TILT_BAR-30','RETICULINE','GENERIC']); s.ThroatTypeCombo.addItems(['HORIZONTAL','INCLINED','VERTICAL'])
        s.NameEdit.setText(o.id if o else ''); s.InletTypeCombo.setCurrentIndex(ty); s.GrateTypeCombo.setCurrentText(d[0]); s.ThroatTypeCombo.setCurrentText(d[7])
        for i in(1,2,3,4,5,6,8,9): s.reg[f'NumEdit{i}'].setText(d[i])
        c=d[10] or d[11]; rat=bool(d[11]) or (s.P.curve(c) is not None and s.P.curve(c).cat==RATINGCURVE); (s.RatingRB if rat else s.DiversionRB).setChecked(True); s.curves(); s.CurveCombo.setEditText(c); s.RatingRB.toggled.connect(lambda *_:s.curves()); s.CurveBtn.clicked.connect(s.ref)
        s.InletTypeCombo.currentIndexChanged.connect(s.typ); s.GrateTypeCombo.currentTextChanged.connect(lambda t:s.grate()); s.typ(ty); s.grate(); s.Image1.setAlignment(Qt.AlignCenter); s.Panel1.setStyleSheet('#Panel1_{background:white;border:1px solid #a0a0a0}')
    def curves(s): t=s.CurveCombo.currentText(); s.CurveCombo.clear(); s.CurveCombo.addItems(list(s.P[RATINGCURVE if s.RatingRB.isChecked() else DIVERSIONCURVE])); s.CurveCombo.setEditText(t)
    def ref(s):
        n=edit_ref(s.app,RATINGCURVE if s.RatingRB.isChecked() else DIVERSIONCURVE,s.CurveCombo.currentText().strip(),s)
        if n: s.curves(); s.CurveCombo.setEditText(n)
    def grate(s): v=s.GrateTypeCombo.currentText()=='GENERIC'; [s.reg[n].setVisible(v) for n in('Label_3','Label_4','NumEdit3','NumEdit4','SplashUnits')]
    def typ(s,i):
        s.Image1.setPixmap(pix(f'Dinlet_ImageCollection1_{i}_0.bmp').scaled(263,143,Qt.KeepAspectRatio,Qt.SmoothTransformation)); sh=[(0,),(1,),(0,1),(2,),(0,),(1,),(3,)][i]; P=s.PageControl1
        for k in range(4): P.setTabVisible(k,k in sh)
        P.setTabText(0,'Drop Grate Inlet' if i==4 else 'Grate Inlet'); P.setTabText(1,'Drop Curb Inlet' if i==5 else 'Curb Opening Inlet'); P.setTabText(2,'Slotted Drain Inlet'); P.setTabText(3,'Custom Inlet'); P.setCurrentIndex(sh[0]); s.Label13.setVisible(i!=5); s.ThroatTypeCombo.setVisible(i!=5)
    def ok(s):
        n=s.NameEdit.text().strip(); x=s.P.find((INLET,),n); ty=s.InletTypeCombo.currentIndex(); c=s.CurveCombo.currentText().strip(); rat=s.RatingRB.isChecked()
        if not n: return s.warn('Inlet name field cannot be left blank.',s.NameEdit)
        if x and x is not s.o: return s.warn('An Inlet with this name already exists.',s.NameEdit)
        if ty==6:
            q=s.P.curve(c)
            if not c: return s.warn('No Capture Curve name was supplied.',s.CurveCombo)
            if q and q.cat!=(RATINGCURVE if rat else DIVERSIONCURVE): return s.warn(f"Curve {c} exists but is not a {'Rating' if rat else 'Diversion'} curve.")
        o=store(s.app,INLET,s.o,n); d=list(o.data); d[0]=s.GrateTypeCombo.currentText(); d[7]=s.ThroatTypeCombo.currentText()
        for i in(1,2,3,4,5,6,8,9): d[i]=s.reg[f'NumEdit{i}'].text() or '0'
        if ty==6: d[10],d[11]=('',c) if rat else (c,'')
        o.data=d; o.extra['type']=ty; s.res=o; s.accept()
IUH=['Name of inlet structure to use. Select blank entry to remove inlet.','Node that receives flow captured by the inlet. Click on Map or Browser to select it.','Number of inlets placed on each side of street or in channel.','Percentage to which the inlet is clogged.','Maximum flow that can be captured per inlet (flow units). Enter 0 for no flow restriction.','Height of local gutter depression (ft or m). Enter 0 for no local depression.','Width of local gutter depression (ft or m). Enter 0 for no local depression.','Whether inlet is placed on-grade or on-sag. AUTOMATIC lets network topography decide.']
class InletUsageForm(PForm):
    form='Dinletusage'; panel='Panel2'
    def init(s):
        o,L=s.a; s.o=o; s.setWindowTitle('Inlet Selector for Conduit '+o.id); s.Image1.setPixmap(pix('Dinletusage_ImageCollection1_0_0.bmp')); s.Image1.setAlignment(Qt.AlignCenter); s.Image1.setStyleSheet('background:white'); s.setWindowFlag(Qt.Tool)
        s.grid([P_('Inlet Structure','esComboList',lst=['']+L),P_('Capture Node',mask='emNoSpace'),P_('Number of Inlets','esComboEdit','emPosNumber',list('12345')),*[P_(n,mask='emPosNumber') for n in('Percent Clogged','Flow Restriction','Depression Height','Depression Width')],P_('Inlet Placement','esComboList',lst=['AUTOMATIC','ON_GRADE','ON_SAG'])],list(o.inlet) if o.inlet else ['','','1','0','0','0','0','AUTOMATIC'],IUH)
    def object_selected(s,o):
        if o.cat in NODE_CATS: s.ed.commit(); s.ed.setValue(1,o.id)
    def ok(s):
        if not s.ed.commit(): return
        v=s.vals; n=s.P.node(v[1])
        if v[0]:
            if not v[1]: return s.warn('No capture node was specified.')
            if not n: return s.warn(f'There is no node named {v[1]}.')
            if n in(s.o.n1,): return s.warn("Capture node cannot be the conduit's own inlet node.")
        if s.P.find((CONDUIT,),s.o.id) is s.o: s.o.inlet=[v[0],n.id]+[x or '0' for x in v[2:8]] if v[0] else None; s.app.touch(); s.app.canvas.redraw(); s.app.refresh_editor()
        s.accept()
def edit_inlet_usage(app,o):
    sh=o.data[5]; k=1 if sh=='STREET' else 2 if sh in('TRAPEZOIDAL','RECT_OPEN') else 3; L=[x.id for x in app.proj[INLET].values() if (2 if x.extra['type'] in(4,5) else 3 if x.extra['type']==6 else 1) in(k,3)]
    if not L: QMessageBox.information(app,'SWMM','No compatible inlet designs have been\ndefined yet for this type of conduit'); return False
    w=app.forms.pop('inletusage',None); w and w.close(); f=InletUsageForm(app,o,L); app.forms['inletusage']=f; f.show(); return False
# ================================================================ LID controls
class LidForm(AForm):
    form='Dlid'; LY=(('SURFACE','Surface',5),('PAVEMENT','Pavement',7),('SOIL','Soil',7),('STORAGE','Storage',4),('DRAIN','Drain',6),('DRAINMAT','DrainMat',3))
    def init(s):
        o=s.o=s.a[0]; s.namew=s.NameEdit; s.TypeCombo.addItems(LID_LONG); x=o.extra if o else Project().add(LID,'x').extra; s.NameEdit.setText(o.id if o else ''); Y=x['layers']; s.PageControl1.tabBar().setUsesScrollButtons(True); s.PageControl1.setUsesScrollButtons(True)
        for k,n,c in s.LY:
            for i in range(c): s.reg[f'{n}Edit{i+1}'].setText(Y[k][i])
        s.CoveredCheckBox.setChecked(len(Y['STORAGE'])>4 and Y['STORAGE'][4]=='YES'); s.DrainCombo1.addItems(['']+list(s.P[CONTROLCURVE])); s.DrainCombo1.setEditText(Y['DRAIN'][6] if len(Y['DRAIN'])>6 else ''); s.RoofDrainEdit1.setText(Y['DRAIN'][0]); p=s.p=list(s.P[POLLUTANT]); g=s.RemovalsEditor; g.setup(['% Removal'],len(p),p,left=110); g.mask='esPosNumber'; g.setEditTriggers(QAbstractItemView.AllEditTriggers); g.fill([[x['removals'].get(q,'')] for q in p]); s.RemovalsHintLabel.setText('Percent of pollutant removed from water leaving through the drain.'); s.RemovalsHintLabel.setWordWrap(True)
        s.DrainAdvisorLabel.linkActivated.connect(lambda *_:DrainAdvisor(s.app,s).exec()); s.LIDImage.setAlignment(Qt.AlignCenter); s.TypeCombo.setCurrentIndex(x['type']); s.TypeCombo.currentIndexChanged.connect(s.typ); s.Label47.setWordWrap(True); s.typ(x['type'])
    def typ(s,t):
        s.LIDImage.setPixmap(pix(f'Dlid_LIDImageCollection_{t}_0.png').scaled(249,144,Qt.KeepAspectRatio,Qt.SmoothTransformation)); dr=t in(0,3,4,5); show=(t!=5,t==4,t in(0,1,2,4),t not in(2,6,7),dr,t==2,t==6,dr and bool(s.p)); P=s.PageControl1
        for i,v in enumerate(show): P.setTabVisible(i,v)
        s.OptionalLabel.setVisible(t in(0,4,3)); P.setTabText(2,'Soil*' if t==4 else 'Soil'); P.setTabText(4,'Drain*' if t in(0,3,4) else 'Drain'); rd=t==6; s.Label4.setText('Storage Depth' if rd else 'Berm Height'); s.Label4.adjustSize(); [w.setVisible(not rd) for w in(s.Label5,s.Label34,s.SurfaceEdit2)]
        rb=t==5; s.StoragePanel.setVisible(not rb); s.CoveredCheckBox.setVisible(rb); s.DrainEdit4.setVisible(rb); s.DrainDelayLabel.setVisible(rb); s.StorageHeightLabel.setText('Barrel Height' if rb else 'Thickness'); s.StorageHeightLabel.adjustSize(); rg=t==1; [w.setEnabled(not rg) for w in(s.StorageEdit1,s.StorageEdit2,s.StorageEdit4)]; rg and s.StorageEdit1.setText('0'); [w.setVisible(t==7) for w in(s.SlopeLabel1,s.SlopeLabel2,s.SurfaceEdit5)]; P.setCurrentIndex(3 if rb else 0)
    def ok(s):
        n=s.NameEdit.text().strip(); m=bad_id(s.app,LID,s.o,n,'LID control'); t=s.TypeCombo.currentIndex(); g=s.RemovalsEditor; g.commit()
        if m: return s.warn(m,s.NameEdit)
        rem={q:g.get(i,0) for i,q in enumerate(s.p) if num(g.get(i,0))>0}
        if any(num(v)>100 for v in rem.values()): return s.warn('% removal must be between 0 and 100.')
        Y={k:[s.reg[f'{nm}Edit{i+1}'].text() or '0' for i in range(c)] for k,nm,c in s.LY}; A=LID_LAYERS[t]; E=None
        q=lambda k,i:num(Y[k][i]); err=lambda tab,msg:(s.PageControl1.setCurrentIndex(tab),s.warn(msg))[1]
        if 'SURFACE' in A and q('SURFACE',1)>=1: return err(0,'Vegetation Volume Fraction must be less than 1.')
        if 'SOIL' in A and not(t==4 and q('SOIL',0)==0):
            if q('SOIL',0)<=0: return err(2,'Soil Thickness must be greater than 0.')
            if not q('SOIL',1)>q('SOIL',2)>q('SOIL',3): return err(2,'Soil Porosity must be greater than Field Capacity which must be greater than Wilting Point.')
        if t==4 and q('PAVEMENT',0)<=0: return err(1,'Pavement Thickness must be greater than 0.')
        if t in(3,5) and q('STORAGE',0)<=0: return err(3,('Barrel Height' if t==5 else 'Storage Thickness')+' must be greater than 0.')
        Y['STORAGE'].append('YES' if s.CoveredCheckBox.isChecked() else 'NO'); Y['DRAIN'].append(s.DrainCombo1.currentText().strip())
        if t==6: Y['DRAIN'][0]=s.RoofDrainEdit1.text() or '0'
        o=store(s.app,LID,s.o,n); o.extra={'type':t,'layers':Y,'removals':rem}; s.res=o; s.accept()
class DrainAdvisor(QDialog):
    def __init__(s,app,p):
        super().__init__(p); s.p=p; s.setWindowTitle('Drain Advisor'); m=app.proj.metric(); s.m=m; F=QFormLayout(s); u='mm' if m else 'in'; s.t=QComboBox(); s.t.addItems(['Drain a full layer in a given time','Orifice / underdrain pipe']); F.addRow('Method',s.t); s.w=[]
        for n,v in((f'Height of stored water ({u})',p.StorageEdit1.text()),('Time to drain it (hours)','24'),(f'Drain diameter ({u})','6' if not m else '150'),(f"LID area per drain ({'m²' if m else 'sq ft'})",'100')): e=QLineEdit(v); set_mask(e,'esPosNumber'); F.addRow(n,e); s.w.append((e,F.labelForField(e)))
        s.r=QLabel(); F.addRow('Flow Coefficient',s.r); F.addRow(QLabel('Assumes a flow exponent of 0.5.\nTime option: C = 2·D^0.5 / T.   Orifice option: C = 0.6·(Adrain/Alid)·(2g)^0.5.')); H=QHBoxLayout(); F.addRow(H); H.addStretch()
        for t,f in(('Apply',s.app_),('Close',s.reject)): b=QPushButton(t); b.clicked.connect(f); H.addWidget(b)
        s.t.currentIndexChanged.connect(s.calc); [e.textChanged.connect(s.calc) for e,_ in s.w]; s.calc()
    def calc(s,*_):
        i=s.t.currentIndex(); [w.setVisible((k<2)==(i==0)) for k,q in enumerate(s.w) for w in q]; a=[num(e.text()) for e,_ in s.w]
        if i==0: c=2*math.sqrt(a[0])/a[1] if a[1] else 0
        else:      # q[len/hr] = C*h^0.5 with h in in/mm
            if s.m: c=.6*(math.pi*(a[2]/1000)**2/4/a[3] if a[3] else 0)*math.sqrt(2*9.81/1000)*1000*3600
            else: c=.6*(math.pi*(a[2]/12)**2/4/a[3] if a[3] else 0)*math.sqrt(2*32.2/12)*12*3600
        s.c=c; s.r.setText(f'{c:.4f}')
    def app_(s): s.p.DrainEdit1.setText(f'{s.c:.4f}'); s.p.DrainEdit2.setText('0.5'); s.accept()
def sub_area(P,o): return num(o.data[K.SUBCATCH_AREA_INDEX])*(10000 if P.metric() else 43560)
def pct_area(P,o,n,a): A=sub_area(P,o); return f'{num(n)*num(a)/A*100:.3f}' if A>0 else '0.00'
class LidUsage(AForm):
    form='Dlidusage'
    def init(s):
        o,d=s.a; s.o=o; d=list(d) if d else ['','1','0','0','0','0','0','','','0'] ; s.setWindowTitle('LID Usage Editor'); s.ComboBox1.addItems(list(s.P[LID])); s.ComboBox1.setCurrentIndex(max(0,list(s.P[LID]).index(d[0]) if d[0] in s.P[LID] else 0)); s.NumUnitsEdit.setRange(1,100000); s.NumUnitsEdit.setValue(int(num(d[1],1))); s.UnitAreaEdit.setText(d[2]); s.UnitWidthEdit.setText(d[3]); s.InitSatEdit.setText(d[4]); s.FromImpervEdit.setText(d[5]); s.DrainOutletCheckBox.setChecked(d[6]=='1'); s.RptFileEdit.setText(d[7]); s.DrainOutletEdit.setText(d[8]); s.FromPervEdit.setText(d[9]); m=s.P.metric(); s.Label2.setText(f"Area of Each Unit ({'sq m' if m else 'sq ft'})"); s.Label8.setText(f"Surface Width per Unit ({'m' if m else 'ft'})")
        s.NumUnitsEdit.valueChanged.connect(s.pct); s.UnitAreaEdit.textChanged.connect(s.pct); s.FullAreaCheckBox.toggled.connect(s.full_); s.ComboBox1.currentIndexChanged.connect(s.img); s.PcntAreaLabel.setFixedWidth(60); s.pct(); s.img(); s.BrowseBtn.clicked.connect(s.browse); s.ClearBtn.clicked.connect(s.RptFileEdit.clear)
    def pct(s,*_):
        if s.FullAreaCheckBox.isChecked() and s.sender() is s.NumUnitsEdit: s.UnitAreaEdit.setText(f'{sub_area(s.P,s.o)/s.NumUnitsEdit.value():.2f}')
        s.PcntAreaLabel.setText(pct_area(s.P,s.o,s.NumUnitsEdit.value(),s.UnitAreaEdit.text()))
    def full_(s,on):
        if on: s.UnitAreaEdit.setText(f'{sub_area(s.P,s.o)/s.NumUnitsEdit.value():.2f}')
        s.UnitAreaEdit.setEnabled(not on)
    def img(s,*_): x=s.P[LID].get(s.ComboBox1.currentText()); t=x.extra['type'] if x else -1; s.Notebook1.setCurrentIndex(5 if t<0 else {4:4,3:1,5:2,7:3}.get(t,0))
    def browse(s):
        f,_=QFileDialog.getSaveFileName(s,'LID Report File',s.RptFileEdit.text() or 'lid_report.txt','LID Report Files (*.txt);;All files (*)')
        if f: s.RptFileEdit.setText(f)
    def ok(s):
        if not s.ComboBox1.currentText(): return s.warn('LID Control Name cannot be left blank.')
        if num(s.PcntAreaLabel.text())>100.001: return s.warn('LID area exceeds subcatchment area')
        to=s.DrainOutletEdit.text().strip()
        if to and not s.P.node(to) and not s.P.subcatch(to): return s.warn(f'There is no node or subcatchment named {to}.',s.DrainOutletEdit)
        z=lambda e:e.text() or '0'; s.d=[s.ComboBox1.currentText(),str(s.NumUnitsEdit.value()),z(s.UnitAreaEdit),z(s.UnitWidthEdit),z(s.InitSatEdit),z(s.FromImpervEdit),'1' if s.DrainOutletCheckBox.isChecked() else '0',s.RptFileEdit.text().strip(),to,z(s.FromPervEdit)]; s.accept()
class LidGroup(AForm):
    form='Dlidgroup'
    def init(s): 
        o=s.o=s.a[0]; s.setWindowTitle('LID Controls for Subcatchment '+o.id); s.L=[list(x) for x in o.lids]; g=s.StringGrid1; g.setSelectionBehavior(QAbstractItemView.SelectRows); g.setSelectionMode(QAbstractItemView.SingleSelection); s.BtnAdd.clicked.connect(s.add); s.BtnEdit.clicked.connect(s.edit_); s.BtnDelete.clicked.connect(s.dele); g.cellDoubleClicked.connect(lambda *_:s.edit_()); s.fill(0)
    def fill(s,r):
        g=s.StringGrid1; g.setup(['Control Name','LID Type','% of Area','% From Imperv','% From Perv','Report File'],len(s.L)); g.setEditTriggers(QAbstractItemView.NoEditTriggers)
        D=[]
        for d in s.L: x=s.P[LID].get(d[0]); D.append([d[0],['Bio-Cell','Rain Garden','Green Roof','Infil. Trench','Perm. Pavement','Rain Barrel','Roof Disconn.','Veg. Swale'][x.extra['type']] if x else 'N/A',pct_area(s.P,s.o,d[1],d[2]),d[5],d[9],os.path.basename(d[7])])
        g.blockSignals(True); g.setRowCount(len(D)); [g.set(i,j,v) for i,q in enumerate(D) for j,v in enumerate(q)]; g.blockSignals(False)
        if D: g.selectRow(min(max(r,0),len(D)-1))
        s.BtnEdit.setEnabled(bool(D)); s.BtnDelete.setEnabled(bool(D))
    def add(s):
        f=LidUsage(s.app,s.o,None,parent=s)
        if f.exec(): s.L.append(f.d); s.fill(len(s.L)-1)
    def edit_(s):
        r=s.StringGrid1.currentRow()
        if 0<=r<len(s.L):
            f=LidUsage(s.app,s.o,s.L[r],parent=s)
            if f.exec(): s.L[r]=f.d; s.fill(r)
    def dele(s):
        r=s.StringGrid1.currentRow()
        if 0<=r<len(s.L): s.L.pop(r); s.fill(r)
    def ok(s):
        t=lambda f:sum(f(d) for d in s.L)
        if t(lambda d:num(pct_area(s.P,s.o,d[1],d[2])))>100.01: return s.warn('Total LID area exceeds that of subcatchment.')
        if t(lambda d:num(d[5]))>100.01: return s.warn('Percent of impervious area treated exceeds 100.')
        if t(lambda d:num(d[9]))>100.01: return s.warn('Percent of pervious area treated exceeds 100.')
        s.o.lids=s.L; s.accept()
def edit_lid_group(app,o):
    if not app.proj[LID]: QMessageBox.information(app,'SWMM','No LID controls have been defined for this project.'); return False
    return bool(LidGroup(app,o).exec())
# ================================================================ climatology
class ClimateForm(AForm):
    form='Dclimate'
    def init(s):
        P=s.P; c=P.climate; m=P.metric(); s.B=B=[QButtonGroup(s) for _ in range(3)]
        for g,L in zip(B,((s.RadioButton1,s.RadioButton2,s.RadioButton3),(s.RadioButton4,s.RadioButton5,s.RadioButton6),(s.RadioButton9,s.RadioButton8))): [g.addButton(b,i) for i,b in enumerate(L)]
        s.lists(); B[0].button(c.temp_src).setChecked(True); s.TempSeriesCombo.setEditText(c.temp_ts); s.TempFileEdit.setText(c.temp_file); s.TempFileEdit.setReadOnly(True); s.TempStartDateBox.setChecked(bool(c.temp_start)); s.TempStartDateEdit.setText(c.temp_start or P.options['START_DATE']); B[1].button(['C10','C','F'].index(c.temp_units)).setChecked(True); s.TempFileBtn.clicked.connect(s.tfile); s.TempFileDelBtn.clicked.connect(s.TempFileEdit.clear); s.TempTseriesBtn.clicked.connect(lambda:s.ref(TIMESERIES,s.TempSeriesCombo)); s.TempSeriesCombo.editTextChanged.connect(lambda t:t and s.RadioButton2.setChecked(True))
        M=MONTHS[1:]; s.pan=list(c.pan); s.ev=list(c.evap); s.eu='(mm/day)' if m else '(in/day)'
        for a,b in((s.EvapGrid1,s.EvapGrid2),(s.WindGrid1,s.WindGrid2)): [(g.setup(q,1),setattr(g,'fixedrows',True),setattr(g,'mask','esPosNumber')) for g,q in((a,M[:6]),(b,M[6:]))]
        s.EvapSeriesBtn.move(316,51); s.EvapSeriesCombo.move(159,51); s.EvapTempLabel.move(16,54); s.EvapTempLabel.setText('Evaporation rates will be computed using temperatures from the Climate File selected on the Temperature page.'); s.EvapGridLabel.setFixedWidth(180); s.SoilRecoveryLabel.setFixedSize(137,35)
        s.es=['CONSTANT','TIMESERIES','FILE','MONTHLY','TEMPERATURE'].index(c.evap_type); s.EvapSourceCombo.setCurrentIndex(s.es); s.EvapValueEdit.setText(c.evap[0]); s.EvapSeriesCombo.setEditText(c.evap_ts); s.EvapSourceCombo.currentIndexChanged.connect(s.evch); s.evshow(); s.EvapSeriesBtn.clicked.connect(lambda:s.ref(TIMESERIES,s.EvapSeriesCombo)); s.RecoveryCombo.setEditText(c.recovery); s.RecoveryBtn1.clicked.connect(lambda:s.ref(PATTERN,s.RecoveryCombo)); s.RecoveryBtn2.clicked.connect(lambda:s.RecoveryCombo.setEditText('')); s.DryOnlyCheckBox.setChecked(c.dry_only=='YES')
        B[2].button(1 if c.wind_type=='FILE' else 0).setChecked(True); s.WindSpeedLabel.setText('Monthly Wind Speed ('+('km/hr' if m else 'mph')+')'); s.WindGrid1.fill([c.wind[:6]]); s.WindGrid2.fill([c.wind[6:]]); f=lambda on:[w.setEnabled(not on) for w in(s.WindGrid1,s.WindGrid2,s.WindSpeedLabel)]; s.RadioButton8.toggled.connect(f); f(s.RadioButton8.isChecked())
        for i in range(6): s.reg[f'NumEdit{i+1}'].setText(c.snow[i])
        s.SnowTempUnitsLabel.setText('(degrees C)' if m else '(degrees F)'); s.ElevUnitsLabel.setText('(meters)' if m else '(feet)'); s.ElevUnitsLabel.adjustSize()
        g=s.ADCGrid; g.setup(['Impervious','Pervious'],10,[f'{i/10}' for i in range(10)],left=98); g.setCornerButtonEnabled(False); g.mask='esPosNumber'; g.fill(list(zip(*c.adc)))
        for b,k,v in((s.NoADBtn1,0,'1.0'),(s.NoADBtn2,1,'1.0'),(s.NatADBtn1,0,None),(s.NatADBtn2,1,None)): b.clicked.connect(lambda _=0,k=k,v=v:[g.set(r,k,v or T['NatADCurve'][r]) for r in range(10)])
        a=s.AdjustGrid; a.setup(['Temp','Evap','Rain','Cond'],12,M,left=70); a.mask='esNumber'; a.fill(list(zip(*c.adj.values()))); s.Label2.setText("Temp\t temperature adjustment (+- deg F or deg C)\nEvap\t evaporation adjustment (+- in/day or mm/day)\nRain\t rainfall multiplier\nCond\t soil conductivity multiplier"); s.Label2.setAlignment(Qt.AlignTop); s.ClearBtn.clicked.connect(lambda:a.fill([]))
        s.PageControl1.setCurrentIndex(s.a[0] or 0)
    def lists(s):
        for c,k in((s.TempSeriesCombo,TIMESERIES),(s.EvapSeriesCombo,TIMESERIES),(s.RecoveryCombo,PATTERN)): t=c.currentText(); c.clear(); c.addItems(list(s.P[k])); c.setEditText(t)
    def ref(s,k,c):
        n=edit_ref(s.app,k,c.currentText().strip(),s)
        if n: s.lists(); c.setEditText(n)
    def tfile(s):
        f,_=QFileDialog.getOpenFileName(s,'Select a Climatological File','','Data files (*.dat *.DAT);;Text files (*.txt *.TXT);;All files (*)')
        if f: s.TempFileEdit.setText(f); s.RadioButton3.setChecked(True)
    def evkeep(s):
        if s.es in(2,3):
            for g in(s.EvapGrid1,s.EvapGrid2): g.commit()
            v=[g.get(0,j) or '0.0' for g in(s.EvapGrid1,s.EvapGrid2) for j in range(6)]
            if s.es==2: s.pan=v
            else: s.ev=v
    def evch(s,i): s.evkeep(); s.es=i; s.evshow()
    def evshow(s):
        i=s.es; s.EvapValueEdit.setVisible(i==0); [w.setVisible(i==1) for w in(s.EvapSeriesCombo,s.EvapSeriesBtn)]; [w.setVisible(i in(2,3)) for w in(s.EvapGrid1,s.EvapGrid2)]; s.EvapGridLabel.setVisible(i<4); s.EvapTempLabel.setVisible(i==4); s.EvapGridLabel.setText(['Daily Evaporation '+s.eu,'Name of Time Series','Pan Coefficients','Monthly Evaporation '+s.eu,''][i])
        if i in(2,3): v=s.pan if i==2 else s.ev; s.EvapGrid1.fill([v[:6]]); s.EvapGrid2.fill([v[6:]])
    def ok(s):
        s.evkeep(); c=s.P.climate; src=s.B[0].checkedId(); wf=s.B[2].checkedId()==1; ts=s.TempSeriesCombo.currentText().strip(); tf=s.TempFileEdit.text(); pg=s.PageControl1.setCurrentIndex
        if src==1 and not ts: pg(0); return s.warn('No time series was specified for temperature.')
        if src==2 and not tf: pg(0); return s.warn('No climate file was specified.')
        if wf and src!=2: pg(2); return s.warn('Wind speed from a climate file requires a climate file on the Temperature page.')
        if s.es in(2,4) and src!=2: pg(1); return s.warn('This evaporation option requires a climate file on the Temperature page.')
        if s.es==1 and not s.EvapSeriesCombo.currentText().strip(): pg(1); return s.warn('No time series was specified for evaporation.')
        sd=s.TempStartDateEdit.text().strip()
        if src==2 and s.TempStartDateBox.isChecked() and not pdate(sd): pg(0); return s.warn('Invalid start date.')
        c.temp_src=src; c.temp_ts=ts; c.temp_file=tf; c.temp_start=sd if s.TempStartDateBox.isChecked() else ''; c.temp_units=['C10','C','F'][s.B[1].checkedId()]; c.evap_type=['CONSTANT','TIMESERIES','FILE','MONTHLY','TEMPERATURE'][s.es]; c.evap_ts=s.EvapSeriesCombo.currentText().strip(); c.pan=s.pan; c.evap=list(s.ev)
        if s.es==0: c.evap[0]=s.EvapValueEdit.text() or '0.0'
        c.recovery=s.RecoveryCombo.currentText().strip(); c.dry_only='YES' if s.DryOnlyCheckBox.isChecked() else 'NO'; c.wind_type='FILE' if wf else 'MONTHLY'; [g.commit() for g in(s.WindGrid1,s.WindGrid2,s.ADCGrid,s.AdjustGrid)]; c.wind=[g.get(0,j) or '0.0' for g in(s.WindGrid1,s.WindGrid2) for j in range(6)]; c.snow=[s.reg[f'NumEdit{i+1}'].text() or '0' for i in range(6)]; c.adc=[[s.ADCGrid.get(r,k) or '1.0' for r in range(10)] for k in(0,1)]; c.adj={k:[s.AdjustGrid.get(r,j) for r in range(12)] for j,k in enumerate(c.adj)}; s.accept()
# ================================================================ simulation options
def todate(t): return pdate(t) or QDate(2000,1,1)
def totime(t): v=int(hms(t))%86400; return QTime(v//3600,v//60%60,v%60)
FEXT=['rff','rof','rdf','hsf','txt','txt']
class IfaceForm(AForm):
    form='Diface'
    def init(s):
        d=s.a[0]; s.FileTypeCombo.addItems(T['IfaceFileTypes']); s.FileTypeCombo.setCurrentText(d[1] if d else 'RAINFALL'); (s.UseBtn if d and d[0]=='USE' else s.SaveBtn).setChecked(True); s.FileNameEdit.setText(d[2] if d else ''); s.FileTypeCombo.currentIndexChanged.connect(s.typ); s.typ(s.FileTypeCombo.currentIndex()); s.BrowseBtn.clicked.connect(s.browse)
    def typ(s,i):
        s.SaveBtn.setEnabled(i!=4); s.UseBtn.setEnabled(i!=5)
        if i==4: s.UseBtn.setChecked(True)
        if i==5: s.SaveBtn.setChecked(True)
    def browse(s):
        e=FEXT[s.FileTypeCombo.currentIndex()]; a=(s,s.FileTypeCombo.currentText()+' Interface File',s.FileNameEdit.text(),f'Interface files (*.{e});;All files (*)'); f,_=(QFileDialog.getOpenFileName if s.UseBtn.isChecked() else QFileDialog.getSaveFileName)(*a)
        if f: s.FileNameEdit.setText(f)
    def ok(s):
        f=s.FileNameEdit.text().strip()
        if not f: return s.warn('Invalid file name.')
        if s.UseBtn.isChecked() and not os.path.isfile(f): return s.warn(f+' does not exist.')
        s.d=['USE' if s.UseBtn.isChecked() else 'SAVE',s.FileTypeCombo.currentText(),f]; s.accept()
IGN=(('RainfallBox','IGNORE_RAINFALL'),('RDIIBox','IGNORE_RDII'),('SnowMeltBox','IGNORE_SNOWMELT'),('GroundwaterBox','IGNORE_GROUNDWATER'),('FlowRoutingBox','IGNORE_ROUTING'),('WaterQualityBox','IGNORE_QUALITY'))
class OptionsForm(AForm):
    form='Doptions'
    def init(s):
        P=s.P; O=P.options; m=s.m=P.metric(); s.InfilModelsGroup.setItemIndex(T['InfilOptions'].index(O['INFILTRATION'])); s.RoutingMethodsGroup.setItemIndex(T['RoutingOptions'].index(O['FLOW_ROUTING'])); en=[bool(P[RAINGAGE]),bool(P[RAINGAGE] and P[HYDROGRAPH]),bool(P[SNOWPACK]),bool(P[AQUIFER]),any(True for _ in P.links()),bool(P[POLLUTANT])]
        for (w,k),e in zip(IGN,en): b=s.reg[w]; b.setEnabled(e); b.setChecked(e and O[k]!='YES')
        s.AllowPondingBox.setChecked(O['ALLOW_PONDING']=='YES'); s.MinSlopeEdit.setText(O['MIN_SLOPE'])
        for w,a in((s.StartDatePicker,'START_DATE'),(s.RptDatePicker,'REPORT_START_DATE'),(s.EndDatePicker,'END_DATE')): w.setDate(todate(O[a]))
        for w,a in((s.StartTimePicker,'START_TIME'),(s.RptTimePicker,'REPORT_START_TIME'),(s.EndTimePicker,'END_TIME'),(s.RuleStepPicker,'RULE_STEP')): w.setDisplayFormat('HH:mm' if w is not s.RuleStepPicker else 'HH:mm:ss'); w.setTime(totime(O[a]))
        for w,a in((s.SweepStartPicker,'SWEEP_START'),(s.SweepEndPicker,'SWEEP_END')): w.setDisplayFormat('MM/dd'); w.setCalendarPopup(False); w.setDate(todate(O[a]+'/2001'))
        for d,w,a in((s.RptDaysPicker,s.RptStepPicker,'REPORT_STEP'),(s.DryDaysPicker,s.DryStepPicker,'DRY_STEP'),(s.WetDaysPicker,s.WetStepPicker,'WET_STEP')): v=int(hms(O[a])); d.setValue(v//86400); w.setDisplayFormat('HH:mm:ss'); w.setTime(totime(O[a]))
        s.DryDaysEdit.setText(O['DRY_DAYS']); s.RouteStepEdit.setText(O['ROUTING_STEP']); s.SysFlowTolSpinner.setValue(int(num(O['SYS_FLOW_TOL'],5))); s.LatFlowTolSpinner.setValue(int(num(O['LAT_FLOW_TOL'],5))); s.SkipSteadyBox.setChecked(O['SKIP_STEADY_STATE']=='YES')
        s.InertialTermsCombo.setCurrentIndex({'NONE':0,'FULL':2}.get(O['INERTIAL_DAMPING'],1)); s.NormalFlowCombo.setCurrentIndex({'SLOPE':0,'FROUDE':1,'NONE':3}.get(O['NORMAL_FLOW_LIMITED'],2)); s.ForceMainCombo.setCurrentIndex(0 if O['FORCE_MAIN_EQUATION']=='H-W' else 1); s.SurchargeCombo.setCurrentIndex(0 if O['SURCHARGE_METHOD']=='EXTRAN' else 1); u='square meters' if m else 'square feet'; s.MinSurfAreaLabel.setText(f'Minimum Nodal Surface Area ({u})'); s.MinSurfAreaLabel.adjustSize(); s.HeadTolLabel.setText('Head Convergence Tolerance ('+('meters' if m else 'feet')+')'); s.HeadTolLabel.adjustSize()
        v=int(round(num(O['VARIABLE_STEP']))); s.VarStepEdit.setRange(10,200); s.VarStepEdit.setSingleStep(5); s.VarStepEdit.setValue(v if v>=10 else 75); s.VarTimeStepBox.setChecked(v>=10); f=lambda on:[w.setEnabled(on) for w in(s.VarStepEdit,s.MinTimeStepEdit,s.MinTimeStepLabel)]; s.VarTimeStepBox.toggled.connect(f); f(v>=10); s.MinTimeStepEdit.setText(O['MINIMUM_STEP']); s.LengthenStepEdit.setText(O['LENGTHENING_STEP']); s.MinSurfAreaEdit.setText(O['MIN_SURFAREA'] if num(O['MIN_SURFAREA']) else s.dsa()); s.HeadTolEdit.setText(O['HEAD_TOLERANCE'] if num(O['HEAD_TOLERANCE']) else s.dht()); s.MaxTrialsEdit.setRange(2,100); s.MaxTrialsEdit.setValue(int(num(O['MAX_TRIALS'])) or 8); s.EditBox.setRange(1,os.cpu_count() or 1); s.EditBox.setValue(int(num(O['THREADS'],1)) or 1)
        s.ThreadsButton.clicked.connect(lambda:QMessageBox.information(s,'SWMM',f'Your computer has {os.cpu_count()} processor cores.')); s.DefaultsLabel.linkActivated.connect(s.defaults); s.F=[list(x) for x in P.files]; s.AddBtn.clicked.connect(lambda:s.iface(None)); s.EditBtn.clicked.connect(lambda:s.iface(s.FileListBox.currentRow())); s.DeleteBtn.clicked.connect(s.fdel); s.FileListBox.itemDoubleClicked.connect(lambda _:s.iface(s.FileListBox.currentRow())); s.files(0); s.PageControl1.setCurrentIndex(max(0,min(4,s.a[0] or 0)))
        sf=lambda i:s.PageControl1.setTabEnabled(3,i==2); s.RoutingMethodsGroup.changed.connect(lambda *_:None)
    def dsa(s): return '1.167' if s.m else '12.566'
    def dht(s): return '0.0015' if s.m else '0.005'
    def defaults(s,*_):
        s.InertialTermsCombo.setCurrentIndex(1); s.NormalFlowCombo.setCurrentIndex(2); s.ForceMainCombo.setCurrentIndex(0); s.SurchargeCombo.setCurrentIndex(0); s.VarTimeStepBox.setChecked(True); s.VarStepEdit.setValue(75); s.MinTimeStepEdit.setText('0.5'); s.LengthenStepEdit.setText('0'); s.MinSurfAreaEdit.setText(s.dsa()); s.MaxTrialsEdit.setValue(8); s.HeadTolEdit.setText(s.dht()); s.EditBox.setValue(1)
    def files(s,r):
        s.FileListBox.clear(); s.FileListBox.addItems([f'{a} {b} "{c}"' for a,b,c in s.F]); s.EditBtn.setEnabled(bool(s.F)); s.DeleteBtn.setEnabled(bool(s.F)); s.F and s.FileListBox.setCurrentRow(min(r,len(s.F)-1))
    def iface(s,i):
        f=IfaceForm(s.app,s.F[i] if i is not None and i>=0 else None,parent=s)
        if f.exec():
            if i is None: s.F.append(f.d); i=len(s.F)-1
            else: s.F[i]=f.d
            s.files(i)
    def fdel(s):
        i=s.FileListBox.currentRow()
        if i>=0: s.F.pop(i); s.files(i)
    def ok(s):
        O=dict(s.P.options); ds=lambda w:w.date().toString('MM/dd/yyyy'); ts=lambda w:w.time().toString('HH:mm:ss'); yn=lambda b:'YES' if b.isChecked() else 'NO'
        O['START_DATE'],O['REPORT_START_DATE'],O['END_DATE']=ds(s.StartDatePicker),ds(s.RptDatePicker),ds(s.EndDatePicker); O['START_TIME'],O['REPORT_START_TIME'],O['END_TIME'],O['RULE_STEP']=ts(s.StartTimePicker),ts(s.RptTimePicker),ts(s.EndTimePicker),ts(s.RuleStepPicker); O['SWEEP_START'],O['SWEEP_END']=(w.date().toString('MM/dd') for w in(s.SweepStartPicker,s.SweepEndPicker)); O['DRY_DAYS']=s.DryDaysEdit.text() or '0'
        for d,w,a in((s.RptDaysPicker,s.RptStepPicker,'REPORT_STEP'),(s.DryDaysPicker,s.DryStepPicker,'DRY_STEP'),(s.WetDaysPicker,s.WetStepPicker,'WET_STEP')):
            O[a]=tstr(d.value()*86400+QTime(0,0).secsTo(w.time()))
            if hms(O[a])==0: s.PageControl1.setCurrentIndex(2); return s.warn('Time step cannot be zero.',w)
        if num(s.RouteStepEdit.text())<=0: s.PageControl1.setCurrentIndex(2); return s.warn('Routing step must be greater than zero.',s.RouteStepEdit)
        if (s.EndDatePicker.date(),s.EndTimePicker.time())<=(s.StartDatePicker.date(),s.StartTimePicker.time()): s.PageControl1.setCurrentIndex(1); return s.warn('End of analysis must come after its start.',s.EndDatePicker)
        O['ROUTING_STEP']=s.RouteStepEdit.text(); O['SYS_FLOW_TOL']=str(s.SysFlowTolSpinner.value()); O['LAT_FLOW_TOL']=str(s.LatFlowTolSpinner.value()); O['SKIP_STEADY_STATE']=yn(s.SkipSteadyBox); O['ALLOW_PONDING']=yn(s.AllowPondingBox); O['MIN_SLOPE']=s.MinSlopeEdit.text() or '0'; O['FLOW_ROUTING']=T['RoutingOptions'][s.RoutingMethodsGroup.itemIndex()]
        for w,k in IGN:
            if s.reg[w].isEnabled(): O[k]='NO' if s.reg[w].isChecked() else 'YES'
        O['INERTIAL_DAMPING']=['NONE','PARTIAL','FULL'][s.InertialTermsCombo.currentIndex()]; O['NORMAL_FLOW_LIMITED']=['SLOPE','FROUDE','BOTH','NONE'][s.NormalFlowCombo.currentIndex()]; O['FORCE_MAIN_EQUATION']=['H-W','D-W'][s.ForceMainCombo.currentIndex()]; O['SURCHARGE_METHOD']=['EXTRAN','SLOT'][s.SurchargeCombo.currentIndex()]
        if s.VarTimeStepBox.isChecked(): O['VARIABLE_STEP']=str(s.VarStepEdit.value()); O['MINIMUM_STEP']=s.MinTimeStepEdit.text() or '0'
        else: O['VARIABLE_STEP']='0'
        O['LENGTHENING_STEP']=s.LengthenStepEdit.text() or '0'; O['MIN_SURFAREA']=s.MinSurfAreaEdit.text() or '0'; O['MAX_TRIALS']=str(s.MaxTrialsEdit.value()); O['HEAD_TOLERANCE']=s.HeadTolEdit.text() or '0'; O['THREADS']=str(s.EditBox.value()); old,new=O['INFILTRATION'],T['InfilOptions'][s.InfilModelsGroup.itemIndex()]
        if old!=new:
            O['INFILTRATION']=new; fam=lambda x:x.replace('MODIFIED_','')
            if s.P[SUBCATCH] and ask(s,f'You have changed the default infiltration method from {old} to {new}.\nShould all subcatchments using {old} infiltration switch to {new}?'):
                for x in s.P[SUBCATCH].values():
                    if x.data[K.SUBCATCH_INFIL_INDEX]==old:
                        x.data[K.SUBCATCH_INFIL_INDEX]=new
                        if fam(old)!=fam(new): x.infil=list(s.app.defaults['infil'][new])
        s.P.options.clear(); s.P.options.update(O); s.P.files=s.F; s.accept()
class EventsForm(AForm):
    form='Devents'
    def init(s):
        s.E=[list(e) for e in s.P.events]; L=s.ListView1; L.setColumnCount(4); L.setHeaderLabels(['Start Date','Start Time','End Date','End Time']); L.setSelectionMode(QAbstractItemView.SingleSelection); [L.setColumnWidth(i,92) for i in range(4)]; L.currentItemChanged.connect(lambda *_:s.pick()); s.ReplaceBtn.clicked.connect(s.rep); s.DeleteBtn.clicked.connect(s.dele); s.DeleteAllBtn.clicked.connect(lambda:(s.E.clear(),s.fill(0)))
        for w in(s.StartTimePicker,s.EndTimePicker): w.setDisplayFormat('HH:mm')
        O=s.P.options
        for w in(s.StartDatePicker,s.EndDatePicker): w.setDate(todate(O['START_DATE']))
        s.fill(0)
    def fill(s,r):
        L=s.ListView1; L.blockSignals(True); L.clear(); [QTreeWidgetItem(L,e) for e in s.E]; QTreeWidgetItem(L,['','','','']); L.blockSignals(False); L.setCurrentItem(L.topLevelItem(min(r,len(s.E))))
    def row(s): return s.ListView1.indexOfTopLevelItem(s.ListView1.currentItem())
    def pick(s):
        r=s.row(); new=r>=len(s.E); s.ReplaceBtn.setText('Add Event' if new else 'Replace Event'); s.DeleteBtn.setEnabled(not new); s.GroupBox1.setTitle('Add a New Event' if new else 'Modify the Selected Event')
        if not new and r>=0: e=s.E[r]; s.StartDatePicker.setDate(todate(e[0])); s.StartTimePicker.setTime(totime(e[1])); s.EndDatePicker.setDate(todate(e[2])); s.EndTimePicker.setTime(totime(e[3]))
    def rep(s):
        a,b,c,d=s.StartDatePicker.date(),s.StartTimePicker.time(),s.EndDatePicker.date(),s.EndTimePicker.time(); r=s.row()
        if (c,d)<=(a,b): return s.warn('Event end must come after its start.')
        e=[a.toString('MM/dd/yyyy'),b.toString('HH:mm'),c.toString('MM/dd/yyyy'),d.toString('HH:mm')]
        if r>=len(s.E): s.E.append(e); r+=1
        else: s.E[r]=e
        s.fill(r)
    def dele(s):
        r=s.row()
        if 0<=r<len(s.E): s.E.pop(r); s.fill(r)
    def ok(s): s.P.events=sorted(s.E,key=lambda e:(todate(e[0]),hms(e[1]))); s.accept()
class ReportingForm(AForm):
    form='Dreporting'; KEYS=('SUBCATCHMENTS','NODES','LINKS')
    def init(s):
        s.setWindowFlag(Qt.Tool); s.cur=s.app.cur; P=s.P; s.O=P.options
        for i,k in enumerate(s.KEYS): v=P.report[k]; s.reg[f'AllCheckBox{i+1}'].setChecked(v=='ALL'); isinstance(v,list) and s.reg[f'ListBox{i+1}'].addItems(v); s.reg[f'AllCheckBox{i+1}'].toggled.connect(s.save)
        s.ReportInputBox.setChecked(s.O['REPORT_INPUT']=='YES'); s.ReportControlsBox.setChecked(s.O['REPORT_CONTROLS']=='YES'); s.ReportAveragesBox.setChecked(P.averages=='YES'); [b.toggled.connect(s.save) for b in(s.ReportInputBox,s.ReportControlsBox,s.ReportAveragesBox)]
        s.BtnAdd.clicked.connect(s.add); s.BtnRemove.clicked.connect(lambda:(s.lb().takeItem(s.lb().currentRow()),s.save())); s.BtnClear.clicked.connect(lambda:(s.lb().clear(),s.save())); s.BtnClose.clicked.connect(s.close)
    def lb(s): return s.reg[f'ListBox{s.PageControl1.currentIndex()+1}']
    def object_selected(s,o):
        s.cur=o; i=0 if o.cat==SUBCATCH else 1 if o.cat in NODE_CATS else 2 if o.cat in LINK_CATS else -1
        if i>=0: s.PageControl1.setCurrentIndex(i)
    def add(s):
        i=s.PageControl1.currentIndex(); o=s.cur; ok=o and o.cat in ((SUBCATCH,),NODE_CATS,LINK_CATS)[i]
        if not ok: return s.warn(['No subcatchment has been selected.','No node has been selected.','No link has been selected.'][i])
        if not s.lb().findItems(o.id,Qt.MatchExactly): s.lb().addItem(o.id); s.lb().setCurrentRow(s.lb().count()-1); s.save()
    def save(s,*_):
        if s.P is not s.app.proj: return
        for i,k in enumerate(s.KEYS): L=s.reg[f'ListBox{i+1}']; s.P.report[k]='ALL' if s.reg[f'AllCheckBox{i+1}'].isChecked() else [L.item(j).text() for j in range(L.count())] or 'NONE'
        yn=lambda b:'YES' if b.isChecked() else 'NO'; s.P.options['REPORT_INPUT']=yn(s.ReportInputBox); s.P.options['REPORT_CONTROLS']=yn(s.ReportControlsBox); s.P.averages=yn(s.ReportAveragesBox); s.app.touch()
# ================================================================ dispatch
FORMS_={AQUIFER:AquiferForm,POLLUTANT:PollutForm,LANDUSE:LanduseForm,TIMESERIES:SeriesForm,PATTERN:PatternForm,TRANSECT:TransectForm,HYDROGRAPH:UHForm,SNOWPACK:SnowForm,LID:LidForm,STREET:StreetForm,INLET:InletForm}
def edit(app,cat,x,parent=None,name=''):
    if cat==NOTES: return bool(NotesForm(app).exec())
    if cat==CONTROL: return bool(ControlsForm(app,x).exec())
    if cat==CLIMATE: return bool(ClimateForm(app,x).exec())
    if cat==OPTION:
        if x==5: w=app.forms.pop('reporting',None); w and w.close(); f=app.forms['reporting']=ReportingForm(app); f.show(); return False
        return bool((EventsForm(app) if x==6 else OptionsForm(app,x)).exec())
    f=CurveForm(app,x,cat,parent=parent) if cat in CURVE_CATS else FORMS_[cat](app,x,parent=parent)
    if x is None and name and name!='*':
        if 'namew' in f.__dict__: f.namew.setText(name)
        elif 'ed' in f.__dict__: f.ed.setValue(0,name)
    return f.res if f.exec() else None
def edit_ref(app,cat,name,parent=None):
    """edit (or create) the object a property refers to; returns its name, or None when cancelled"""
    P=app.proj; o=P.curve(name) if cat in CURVE_CATS else P.find((cat,),name)
    r=edit(app,o.cat if o else cat,o,parent or app,name)
    if not r: return None
    app.touch(); app.curcat==r.cat and app.refresh_items(); return r.id

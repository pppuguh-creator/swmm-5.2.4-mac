"""Event statistics - a port of Ustats.pas / Fstats.pas."""
import math, datetime as dt
from .results import SUB,NODE,LINK,SYS,VARS,QUAL,OUT1,FLOWS,var_name,var_units
QMLD=(2.446589,0.005451,3.785414,86.4,0.0864,1.0); QDAY=(86400.0,1440.0,1.0,86400.0,86400.0,1.0)
PERIOD=['Event','Daily','Monthly','Annual']; PERIOD2=['Variable','Daily','Monthly','Annual']
NOTE=['  *Fraction of all reporting periods belonging to an event.','  *Fraction of all days containing an event.','  *Fraction of all months containing an event.','  *Fraction of all years containing an event.']
TYPE=['Mean','Peak','Total','Duration','Inter-Event Time','Mean Concen.','Peak Concen.','Mean Loading','Peak Loading','Total Load']
RAINV=['(in)']*3+['(mm)']*3; FLOWV=['(ft3)','(gal)','(Mgal)','(m3)','(liters)','(Mliters)']; DELTAU=['(hours)','(days)','(months)','(years)']
OBJ=['Subcatch','Node','Link','System']
def outname(kind,v): return VARS[kind][v]['Name'] if v<QUAL[kind] else 'Quality'
def groups(kind,v):
    """index of the statistic choices: 0 basic, 1 flow, 2 quality; and whether an event volume applies"""
    if kind==SUB: return (2 if v>=QUAL[SUB] else 1),True
    if kind==NODE:
        if v>=QUAL[NODE] or outname(NODE,v) in('Depth','Head'): return 0,False
        return 1,True
    if kind==LINK: return (2 if v>=QUAL[LINK] else 1 if outname(LINK,v)=='Flow' else 0),True
    return (0 if v in(2,13) else 1),True
CHOICES=[['Mean','Peak'],['Mean','Peak','Total','Duration','Inter-Event Time'],['Mean Concen.','Peak Concen.','Mean Load','Peak Load','Total Load']]
class Stats:
    def __init__(s,kind,id,v,period,stype,minval,minvol,mindelta):
        s.kind,s.id,s.v,s.tp,s.st,s.minval,s.minvol,s.mindelta=kind,id,v,period,stype,minval,minvol,mindelta; s.rain=False; s.qual=kind!=SYS and v>=QUAL[kind]; s.fv=None; n=None if s.qual or kind==SYS else outname(kind,v)
        if kind==SUB: s.rain=n in('Precipitation','Evaporation','Infiltration'); s.fv=next(i for i,x in enumerate(VARS[SUB]) if x['Name']=='Runoff' and i>=OUT1[SUB]) if s.qual else v
        elif kind==NODE: s.fv=v if n in('Total Inflow','Flooding') else None
        elif kind==LINK: s.fv=next(i for i,x in enumerate(VARS[LINK]) if x['Name']=='Flow' and i>=OUT1[LINK])
        else: s.rain=v in(1,3,13); s.fv=v
        if s.fv is None: s.minvol=-1
    def labels(s,P):
        q=FLOWS.index(P.options['FLOW_UNITS']); s.name=var_name(s.kind,s.v,P); u=var_units(s.kind,s.v,P); s.units=f' ({u})' if u else ''; s.volu=RAINV[q] if s.rain else FLOWV[q]
        x=s.units
        if s.st==2: x=s.volu
        elif s.st==3: x='(hours)'
        elif s.st==4: x=DELTAU[s.tp]
        elif s.st in(7,8): x={'ug/L':'(g/day)','#/L':'(million/day)'}.get(u,'(kg/day)')
        elif s.st==9: x={'ug/L':'(grams)','#/L':'(millions)'}.get(u,'(kg)')
        s.su=x.strip()
    def run(s,r,P):
        s.labels(P); qi=FLOWS.index(P.options['FLOW_UNITS']); s.r=r; D=r.step/86400; T0=r.t0; day=lambda t:T0+dt.timedelta(days=t); s.t1=T0; s.t2=r.date(r.n-1)
        L=(r.n-1)*D; mon=math.floor(L/(365/12)+.5); yr=math.floor(L/365+.5); s.months=yr<3; s.dur=mon if s.months else yr
        Y=r.series(s.kind,s.id,s.v); Q=Y if s.fv==s.v else r.series(s.kind,s.id,s.fv) if s.fv is not None else None; E=s.ev=[]; tot=per=0.0; ws=we=de=0.0; ys=ym=vs=0.0; nw=0; tp=s.tp; CF=24 if s.rain else QDAY[qi]
        key={1:lambda d:d.toordinal(),2:lambda d:d.month,3:lambda d:d.year}.get(tp)
        def add(now):
            nonlocal per,ws,we,de,ys,ym,vs,nw
            if tp==0: new=24*(de-we)>=s.mindelta-1e-9
            elif tp==1: new=day(now).date()>day(ws).date()
            else: new=key(day(now))!=key(day(ws))
            if not(new and nw>0 and vs>s.minvol): return
            if tp==0: du=24*(we-ws); per+=(we-ws)/D
            else: du=nw*24*D; per+=1
            st=s.st
            if st==4:
                a,b=(E[-1][0],E[-1][0]+E[-1][1]/24) if E else (0.0,0.0); A,W=day(a),day(ws)
                val=24*((ws-a)+(we-b))/2 if tp==0 else (W.month-A.month)%12 if tp==2 else W.year-A.year if tp==3 else W.toordinal()-A.toordinal()
            else: val=ys/nw if st in(0,5,7) else ym if st in(1,6,8) else vs if st==2 else du if st==3 else ys*D
            E.append([ws,du,val,0]); ws=we=de=now; ys=ym=vs=0.0; nw=0
        for i in range(r.n):
            a=i*D; b=a+D
            if tp==0 or key(day(a))!=key(day(b)): tot+=1
            if nw: add(a)
            y=Y[i]; q=Q[i] if Q is not None else 0; de=b
            if y>s.minval:
                q=abs(q); y=abs(y); vs+=q*D*CF
                if s.qual and s.st>=7: y*=q*QMLD[qi]
                if nw==0: ws=a
                nw+=1; we=b; ys+=y; ym=max(ym,y)
        de=s.mindelta/24+we+1; add((r.n-1)*D); tot=tot or 1
        E.sort(key=lambda e:-e[2]); n=len(E)
        for i in range(n-1,-1,-1): E[i][3]=E[i+1][3] if i<n-1 and E[i][2]==E[i+1][2] else i+1
        s.freq=per/tot if n else 0; X=[e[2] for e in E]; s.mean=s.sd=s.skew=0.0
        if n:
            a1=sum(X); a2=sum(x*x for x in X); a3=sum(x**3 for x in X); t1=a3-3*a1*a2/n+2/n/n*a1**3; t2=max(0,a2/n-(a1/n)**2)**1.5; s.skew=t1/t2/n if t2 else 0; s.sd=math.sqrt(max(0,a2-a1*a1/n)/(n-1 if n>1 else n)); s.mean=a1/n
        return s
    def text(s):
        o=['','  S U M M A R Y   S T A T I S T I C S','  ===================================',f'  Object  .............. {OBJ[s.kind]} {s.id}',f'  Variable ............. {s.name} {s.units}',f'  Event Period ......... {PERIOD2[s.tp]}',f'  Event Statistic ...... {TYPE[s.st]} {s.su}']
        if s.minval>=0: o.append(f'  Event Threshold ...... {s.name} > {s.minval:.4f} {s.units}')
        if s.minvol>=0: o.append(f'  Event Threshold ...... Event Volume > {s.minvol:.4f} {s.volu}')
        if s.tp==0 and s.mindelta>0: o.append(f'  Event Threshold ...... Separation Time >= {s.mindelta:.1f}  (hr)')
        o+=[f'  Period of Record ..... {s.t1:%m/%d/%Y} to {s.t2:%m/%d/%Y}',' ',f'  Number of Events ..... {len(s.ev)}',f'  Event Frequency*...... {s.freq:.3f}']
        if s.ev: o+=[f'  Minimum Value ........ {s.ev[-1][2]:.3f}',f'  Maximum Value ........ {s.ev[0][2]:.3f}',f'  Mean Value ........... {s.mean:.3f}',f'  Std. Deviation ....... {s.sd:.3f}',f'  Skewness Coeff. ...... {s.skew:.3f}']
        return '\n'.join(o+['',NOTE[s.tp]])
    def heads(s):
        t=PERIOD[s.tp]; a,b=('Inter-Event','Time') if s.st==4 else (t,TYPE[s.st]); return [' \n \nRank',' \n \nStart Date',f'{t}\nDuration\n(hours)',f'{a}\n{b}\n{s.su}','Exceedance\nFrequency\n(percent)','Return\nPeriod\n'+('(months)' if s.months else '(years)')]
    def cell(s,i,j):
        w,d,v,k=s.ev[i]
        return str(k) if j==0 else f'{s.r.t0+dt.timedelta(days=w):%m/%d/%Y}' if j==1 else f'{d:.1f}' if j==2 else f'{v:.3f}' if j==3 else f'{100*k/(len(s.ev)+1):.2f}' if j==4 else f'{(s.dur+1)/k:.2f}'
    def axis(s): return f'{PERIOD[s.tp]} {TYPE[s.st]} {s.su}' if s.st in(3,4) else f'{PERIOD[s.tp]} {TYPE[s.st]} {s.name} {s.su}'
    def histogram(s):
        """(bin centres, percent of events, bin width)"""
        n=len(s.ev)
        if not n: return [],[],1
        nb=10 if n<10 else 20 if n<20 else 50; hi,lo=s.ev[0][2],s.ev[-1][2]; w=round_scale((hi-lo)/nb); lo=w*math.floor(lo/w); nb=math.ceil((hi-lo)/w)
        if lo+nb*w<=hi: nb+=1
        nb=min(nb,50); c=[0]*nb
        for e in s.ev:
            k=math.floor((e[2]-lo)/w)
            if k<nb: c[k]+=1
        return [lo+i*w+w/2 for i in range(nb)],[100*x/n for x in c],w
    def frequency(s): m=len(s.ev)//50 or 1; E=s.ev[::m]; return [e[2] for e in E],[100*e[3]/len(s.ev) for e in E]
def round_scale(x):
    if x<=0: return 1
    e=10**math.floor(math.log10(x)); return next((k*e for k in(2,4,5,8,10) if x/e<=k),e)

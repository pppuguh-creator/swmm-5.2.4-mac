"""Reader for the SWMM 5.2 binary results file and the summary tables of the report file."""
import struct, mmap, os, re, datetime as dt, array
from .project import T, K
SUB,NODE,LINK,SYS=range(4)
VARS={SUB:T['SubcatchVariable'],NODE:T['NodeVariable'],LINK:T['LinkVariable']}
QUAL={SUB:K.SUBCATCHQUAL,NODE:K.NODEQUAL,LINK:K.LINKQUAL}; OUT1={SUB:K.SUBCATCHOUTVAR1,NODE:K.NODEOUTVAR1,LINK:K.LINKOUTVAR1}
RPT1={SUB:6,NODE:2,LINK:4}
UNITS={SUB:T['BaseSubcatchUnits'],NODE:T['BaseNodeUnits'],LINK:T['BaseLinkUnits']}
FLOWS=['CFS','GPM','MGD','CMS','LPS','MLD']; EPOCH=dt.datetime(1899,12,30)
def to_dt(d): return EPOCH+dt.timedelta(seconds=round(d*86400))
TOPICS=['Subcatchment Runoff','LID Performance','Groundwater','Subcatchment Washoff','Node Depth','Node Inflow','Node Surcharge','Node Flooding','Storage Volume','Outfall Loading','Street Flow',
        'Link Flow','Flow Classification','Conduit Surcharge','Pumping','Link Pollutant Load']
def var_units(kind,v,project):
    m=project.metric()
    if kind==SYS:
        f=project.options['FLOW_UNITS']; return {0:('deg F','deg C')[m],1:('in/hr','mm/hr')[m],2:('in','mm')[m],3:('in/hr','mm/hr')[m],12:('ft³','m³')[m],13:('in/day','mm/day')[m],14:('in/day','mm/day')[m]}.get(v,f)
    q=v-QUAL[kind]
    if q>=0:
        P=list(project[26].values()); return {'MG/L':'mg/L','UG/L':'ug/L','#/L':'#/L'}.get(P[q].data[0],P[q].data[0]) if q<len(P) else ''
    u=UNITS[kind][v][m]; return project.options['FLOW_UNITS'] if u in('CFS','CMS') else u
def var_name(kind,v,project):
    if kind==SYS: return T['SysViewNames'][v]
    q=v-QUAL[kind]
    if q>=0:
        P=list(project[26]); return P[q] if q<len(P) else 'Quality'
    return VARS[kind][v]['Name']
def n_vars(kind,project): return 15 if kind==SYS else QUAL[kind]+(len(project[26]) if project.options['IGNORE_QUALITY']!='YES' else 0)

class Results:
    def __init__(s,out,rpt):
        s.out=out; s.rpt=rpt; s.f=open(out,'rb'); size=os.path.getsize(out)
        if size<14*4: raise ValueError('results file is empty')
        s.m=mmap.mmap(s.f.fileno(),0,access=mmap.ACCESS_READ); u=struct.unpack_from
        magic,ver,s.flow,ns,nn,nl,np_=u('<7i',s.m,0); ids,s.props,s.off,s.n,err,m2=u('<6i',s.m,size-24)
        if magic!=516114522 or m2!=magic: raise ValueError('not a valid SWMM results file')
        s.err=err; s.version=ver; s.count=(ns,nn,nl); p=ids; s.ids=[]; 
        def names(k,p):
            r=[]
            for _ in range(k): n,=u('<i',s.m,p); r.append(s.m[p+4:p+4+n].decode('utf-8','replace')); p+=4+n
            return r,p
        for k in(ns,nn,nl,np_): a,p=names(k,p); s.ids.append(a)
        s.pollut=s.ids[3]; s.ix=[{n:i for i,n in enumerate(a)} for a in s.ids[:3]]
        s.nv=(8+np_,6+np_,5+np_); s.base=(0,ns*s.nv[0],ns*s.nv[0]+nn*s.nv[1],ns*s.nv[0]+nn*s.nv[1]+nl*s.nv[2]); s.rec=8+4*(s.base[3]+15)
        s.start,=u('<d',s.m,s.off-12); s.step,=u('<i',s.m,s.off-4)
        s.t0=to_dt(s.start)+dt.timedelta(seconds=s.step)      # first reported date
        s.tab={}; s.flags=None
    def close(s):
        try: s.m.close(); s.f.close()
        except Exception: pass
    def date(s,p): return s.t0+dt.timedelta(seconds=s.step*p)
    def hours(s,p): return (p+1)*s.step/3600
    def fixed(s,kind,id):
        """node: (invert,max depth); link: (z1,z2,max depth,length) as used by the engine"""
        ns,nn,nl=s.count; p=s.props+8+4*ns
        if kind==NODE: return struct.unpack_from('<2f',s.m,p+16+12*s.ix[1][id]+4)
        return struct.unpack_from('<4f',s.m,p+16+12*nn+24+20*s.ix[2][id]+4)
    def day_period(s,i):
        """period at the start of day i (0 = first reported day)"""
        return max(0,min(s.n-1,round((dt.datetime.combine(s.t0.date(),dt.time())+dt.timedelta(days=i)-s.t0).total_seconds()/s.step)))
    def period(s,d): return max(0,min(s.n-1,round((d-s.t0).total_seconds()/s.step)))
    def src(s,kind,v): return v if kind==SYS else (VARS[kind][v]['SourceIndex'] if v<QUAL[kind] else VARS[kind][QUAL[kind]]['SourceIndex']+v-QUAL[kind])
    def has(s,kind,id): return kind==SYS or id in s.ix[kind]
    def _pos(s,kind,id,v): return s.base[3]+v if kind==SYS else s.base[kind]+s.ix[kind][id]*s.nv[kind]+s.src(kind,v)
    def value(s,kind,id,v,p):
        if kind!=SYS and (id not in s.ix[kind] or s.src(kind,v)>=s.nv[kind]): return None
        return struct.unpack_from('<f',s.m,s.off+p*s.rec+8+4*s._pos(kind,id,v))[0]
    def series(s,kind,id,v,p0=0,p1=None):
        p1=s.n-1 if p1 is None else p1
        if kind!=SYS and id not in s.ix[kind]: return array.array('f')
        o=s.off+8+4*s._pos(kind,id,v); g=struct.Struct('<f').unpack_from
        return array.array('f',(g(s.m,o+p*s.rec)[0] for p in range(p0,p1+1)))
    def all(s,kind,v,p):
        n=s.count[kind]
        if not n or p>=s.n or s.src(kind,v)>=s.nv[kind]: return {}
        o=s.off+p*s.rec+8+4*s.base[kind]; a=struct.unpack_from(f'<{n*s.nv[kind]}f',s.m,o); return dict(zip(s.ids[kind],a[s.src(kind,v)::s.nv[kind]]))
    # ---- summary tables
    def lines(s):
        if not hasattr(s,'_L'): s._L=open(s.rpt,encoding='utf-8',errors='replace').read().replace('�','³').split('\n') if os.path.exists(s.rpt) else []
        return s._L
    def topics(s): return [i for i in range(16) if s.table(i)[1]]
    def table(s,t):
        if t in s.tab: return s.tab[t]
        L=s.lines(); key=TOPICS[t]+' Summary'; rows=[]; head=[]
        i=next((i for i,l in enumerate(L) if l.strip()==key),None)
        if i is not None:
            j=i+1; n=0
            while j<len(L) and not re.match(r'^  ------',L[j]):
                if re.match(r'^  \*{6}',L[j]) and j>i+1: break
                j+=1
            if j<len(L) and L[j].startswith('  ---'):
                k=j+1
                while not re.match(r'^  ------',L[k]): head.append(L[k]); k+=1
                k+=1
                while k<len(L) and L[k].strip():
                    if not L[k].strip().startswith('---'):
                        r=L[k].split()
                        if t==11 and len(r)==6: r=r[:5]+['','',r[5]]
                        if t==5 and len(r)>9: r=r[:8]+[' '.join(r[8:])]            # small volumes: '0.002 gal'
                        rows.append(r)
                    k+=1
        H=s.heads(t,head); rows=[r+['']*(len(H)-len(r)) for r in rows]; s.tab[t]=(H,rows); return s.tab[t]
    def heads(s,t,H):
        g=lambda l,a,n:(H[l][a-1:a-1+n].strip() if l<len(H) else ''); a=[x.split() for x in H]
        if not H: return []
        u=H[-1].split()
        if t==0: x,y,z=g(2,32,2),'10^6 gal' if 'gal' in H[2] else '10^6 ltr',u[-1]; return ['Subcatchment']+[f'{h}\n{x}' for h in('Total\nPrecip','Total\nRunon','Total\nEvap','Total\nInfil','Imperv\nRunoff','Perv\nRunoff','Total\nRunoff')]+[f'Total\nRunoff\n{y}',f'Peak\nRunoff\n{z}','Runoff\nCoeff']
        if t==1: x=u[3]; return ['Subcatchment','LID Control']+[f'{h}\n{x}' for h in('Total\nInflow','Evap\nLoss','Infil\nLoss','Surface\nOutflow','Drain\nOutflow','Initial\nStorage','Final\nStorage')]+['Continuity\nError\n%']
        if t==2: x,q,y=u[1],u[5],u[6]; return ['Subcatchment',f'Total\nInfil\n{x}',f'Total\nEvap\n{x}',f'Total\nLower\nSeepage\n{x}',f'Total\nLateral\nOutflow\n{x}',f'Maximum\nLateral\nOutflow\n{q}','Average\nUpper\nMoisture',f'Average\nWater\nTable\n{y}','Final\nUpper\nMoisture',f'Final\nWater\nTable\n{y}']
        if t in(3,15): return [a[1][0]]+[f'{n}\n{x}' for n,x in zip(a[0],a[1][1:])]
        if t==4: x=u[2]; return ['Node','Type',f'Average\nDepth\n{x}',f'Maximum\nDepth\n{x}',f'Maximum\nHGL\n{x}','Day of\nMaximum\nDepth','Hour of\nMaximum\nDepth',f'Maximum\nReported\nDepth\n{x}']
        if t==5: x=u[2]; y='10^6 gal' if 'gal' in H[-1] else '10^6 ltr'; return ['Node','Type',f'Maximum\nLateral\nInflow\n{x}',f'Maximum\nTotal\nInflow\n{x}','Day of\nMaximum\nInflow','Hour of\nMaximum\nInflow',f'Lateral\nInflow\nVolume\n{y}',f'Total\nInflow\nVolume\n{y}','Flow\nBalance\nError\n%']
        if t==6: x=u[-1]; return ['Node','Type','Hours\nSurcharged',f'Max Height\nAbove\nCrown\n{x}',f'Min Depth\nBelow\nRim\n{x}']
        if t==7: y='10^6 gal' if 'gal' in H[-1] else '10^6 ltr'; return ['Node','Hours\nFlooded',f'Maximum\nRate\n{u[2]}','Day of\nMaximum\nFlooding','Hour of\nMaximum\nFlooding',f'Total\nFlood\nVolume\n{y}',f'Maximum\nPonded\n{H[-2].split()[-1]}\n'+(' '.join(u[-2:]) if u[-1].endswith('³') else u[-1])]
        if t==8: x='1000 '+('ft³' if 'ft' in H[-1] else 'm³'); return ['Storage\nUnit',f'Average\nVolume\n{x}','Average\nPercent\nFull','Evaporation\nLoss\n%','Exfiltration\nLoss\n%',f'Maximum\nVolume\n{x}','Maximum\nPercent\nFull','Day of\nMaximum\nVolume','Hour of\nMaximum\nVolume',f'Maximum\nOutflow\n{u[-1]}']
        if t==9: y='10^6 gal' if 'gal' in H[-1] else '10^6 ltr'; return ['Outfall Node','Flow\nFrequency\n%',f'Average\nFlow\n{u[3]}',f'Maximum\nFlow\n{u[4]}',f'Total\nVolume\n{y}']+[f'Total\n{n}\n{x}' for n,x in zip(a[1][4:],u[7:])]
        if t==10: x,y=u[2],u[3]; return ['Street Conduit',f'Peak\nFlow\n{x}',f'Max\nSpread\n{y}',f'Max\nDepth\n{y}','Inlet\nStructure','Inlet\nLocation','Inlet\nCount','Peak Flow\nCapture\nPercent','Avg. Flow\nCapture\nPercent','Bypass\nFrequency\nPercent','Backflow\nFrequency\nPercent',f'Peak\nCapture\nPer Inlet\n{x}',f'Peak\nBypass\nFlow\n{x}']
        if t==11: return ['Link','Type',f'Maximum\n|Flow|\n{u[2]}','Day of\nMaximum\nFlow','Hour of\nMaximum\nFlow',f'Maximum\n|Velocity|\n{u[5]}','Max /\nFull\nFlow','Max /\nFull\nDepth']
        if t==12: return ['Conduit','Adjusted/\nActual\nLength','Fully\nDry','Upstrm\nDry','Dnstrm\nDry','Sub\nCritical','Super\nCritical','Upstrm\nCritical','Dnstrm\nCritical','Normal\nFlow\nLimited','Inlet\nControl']
        if t==13: return ['Conduit','Hours\nBoth Ends\nFull','Hours\nUpstream\nFull','Hours\nDownstream\nFull','Hours\nAbove\nNormal\nFlow','Hours\nCapacity\nLimited']
        if t==14: x=u[3]; y='10^6 gal' if 'gal' in H[-1] else '10^6 ltr'; return ['Pump','Percent\nUtilized','Number of\nStart-Ups',f'Minimum\nFlow\n{x}',f'Average\nFlow\n{x}',f'Maximum\nFlow\n{x}',f'Total\nVolume\n{y}','Power\nUsage\nKw-hr','% Time\nBelow\nPump\nCurve','% Time\nAbove\nPump\nCurve']
    def report_values(s,kind,v):
        """values of the 'report' map variables (max. depth, peak runoff ...) taken from the summary tables"""
        if kind==SUB: t=0
        elif kind==NODE: t=4 if v in(K.MAX_DEPTH,3) else 5 if v in(K.MAX_LATFLOW,K.TOT_LATFLOW) else 7
        else: t=13 if v in(7,8) else 11
        c=VARS[kind][v]['SourceIndex']; r={}
        for row in s.table(t)[1]:
            try: r[row[0]]=float(row[c])
            except (ValueError,IndexError): pass
        if t in(7,13):
            for i in s.ids[kind]: r.setdefault(i,0.0)
        return r
    def status_text(s): return status_text(s.rpt)
def status_text(p):
    if not os.path.exists(p): return ' No status report available.'
    L=open(p,encoding='utf-8',errors='replace').read().split('\n'); o=[]; skip=False
    for i,l in enumerate(L):
        if not skip and ('Subcatchment Runoff Summary' in l or 'Node Depth Summary' in l):
            skip=True
            while o and (not o[-1].strip() or o[-1].strip().startswith('***')): o.pop()
            o.append('')
        elif skip and 'Analysis begun' in l: skip=False
        if not skip: o.append(l)
    return '\n'.join(o)

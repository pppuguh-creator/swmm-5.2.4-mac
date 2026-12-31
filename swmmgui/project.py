"""SWMM 5.2 project data model with .inp reader / writer (mirrors Uproject/Uimport/Uexport.pas)."""
import json, os, re, datetime as dt, pathlib, math
RES=pathlib.Path(__file__).parent/'res'
_P=json.loads((RES/'props.json').read_text(encoding='utf-8'))
C=_P['consts']; T=_P['tables']
class K: pass
for _k,_v in C.items(): setattr(K,_k,_v)
(NOTES,OPTION,RAINGAGE,SUBCATCH,JUNCTION,OUTFALL,DIVIDER,STORAGE,CONDUIT,PUMP,ORIFICE,WEIR,OUTLET,MAPLABEL,
 CONTROLCURVE,DIVERSIONCURVE,PUMPCURVE,RATINGCURVE,SHAPECURVE,STORAGECURVE,TIDALCURVE,WEIRCURVE,TIMESERIES,PATTERN,
 TRANSECT,HYDROGRAPH,POLLUTANT,LANDUSE,AQUIFER,CONTROL,CLIMATE,SNOWPACK,LID,STREET,INLET)=range(35)
NODE_CATS=(JUNCTION,OUTFALL,DIVIDER,STORAGE); LINK_CATS=(CONDUIT,PUMP,ORIFICE,WEIR,OUTLET)
CURVE_CATS=tuple(range(CONTROLCURVE,WEIRCURVE+1)); LABELS=T['ObjectLabels']
CURVE_KEYS={CONTROLCURVE:'Control',DIVERSIONCURVE:'Diversion',PUMPCURVE:'Pump',RATINGCURVE:'Rating',SHAPECURVE:'Shape',
            STORAGECURVE:'Storage',TIDALCURVE:'Tidal',WEIRCURVE:'Weir'}
PROPS={RAINGAGE:'Raingage',SUBCATCH:'Subcatch',JUNCTION:'Junction',OUTFALL:'Outfall',DIVIDER:'Divider',STORAGE:'Storage',
       CONDUIT:'Conduit',PUMP:'Pump',ORIFICE:'Orifice',WEIR:'Weir',OUTLET:'Outlet'}
OPT=T['OptionLabels']; MONTHS=T['MonthLabels']
LID_LONG=['Bio-Retention Cell','Rain Garden','Green Roof','Infiltration Trench','Permeable Pavement','Rain Barrel','Rooftop Disconnection','Vegetative Swale']
LID_SHORT=['BC','RG','GR','IT','PP','RB','RD','VS']
LID_DEF={'SURFACE':['0.0','0.0','0.1','1.0','5'],'PAVEMENT':['0','0.15','0','100','0','0','0'],'SOIL':['0','0.5','0.2','0.1','0.5','10.0','3.5'],
         'STORAGE':['0','0.75','0.5','0','NO'],'DRAIN':['0','0.5','6','6','0','0',''],'DRAINMAT':['3','0.5','0.1']}
LID_LAYERS=[('SURFACE','SOIL','STORAGE','DRAIN'),('SURFACE','SOIL','STORAGE'),('SURFACE','SOIL','DRAINMAT'),('SURFACE','STORAGE','DRAIN'),
            ('SURFACE','PAVEMENT','SOIL','STORAGE','DRAIN'),('STORAGE','DRAIN'),('SURFACE','DRAIN'),('SURFACE',)]
INLET_TYPES=['GRATE','CURB OPENING','COMBINATION','SLOTTED DRAIN','DROP GRATE','DROP CURB','CUSTOM']
DEF_INLET=['P_BAR-50','2','2','0.8','0','2','0.5','VERTICAL','4','0.5','','']
DEF_AQUIFER=['0.5','0.15','0.30','5.0','10.0','15.0','0.35','14.0','0.002','0.0','10.0','0.30','']
DEF_POLLUT=['MG/L','0.0','0.0','0.0','0.0','0.0','0.0','NO','','']
DEF_BUILDUP=['NONE','0.0','0.0','0.0','AREA']; DEF_WASHOFF=['EMC','0.0','0.0','0.0','0.0']

def num(s,d=0.0):
    try:
        v=float(s); return v if math.isfinite(v) else d
    except (TypeError,ValueError): return d
def isnum(s):
    try: return math.isfinite(float(s))
    except (TypeError,ValueError): return False
def fmt(v,n=3): return f'{v:.{n}f}'

class Obj:
    __slots__=('id','cat','data','x','y','verts','n1','n2','dwf','dxf','rdii','treat','infil','gw','gwlat','gwdeep','landuses',
               'loadings','lids','inlet','comment','extra','points')
    def __init__(s,cat,id,data=None):
        s.id=id; s.cat=cat; s.data=data; s.x=s.y=None; s.verts=[]; s.n1=s.n2=None; s.dwf={}; s.dxf={}; s.rdii=[]; s.treat={}
        s.infil=[]; s.gw=[]; s.gwlat=s.gwdeep=''; s.landuses={}; s.loadings={}; s.lids=[]; s.inlet=None; s.comment=''; s.extra={}; s.points=[]

def new_defaults():
    d={c:list(T['Def'+n]) for c,n in PROPS.items()}
    d['infil']={'HORTON':list(T['DefHortonInfil']),'GREEN_AMPT':[x.strip() for x in T['DefGreenAmptInfil']],'CURVE_NUMBER':[x.strip() for x in T['DefCurveNumInfil']]}
    for k,b in(('MODIFIED_HORTON','HORTON'),('MODIFIED_GREEN_AMPT','GREEN_AMPT')): d['infil'][k]=d['infil'][b]
    d['prefix']={RAINGAGE:'',SUBCATCH:'',JUNCTION:'',OUTFALL:'',DIVIDER:'',STORAGE:'',CONDUIT:'',PUMP:'',ORIFICE:'',WEIR:'',OUTLET:''}
    d['increment']=1
    return d

class Climate:
    def __init__(s):
        s.temp_src=0; s.temp_ts=''; s.temp_file=''; s.temp_start=''; s.temp_units='C10'
        s.evap_type='CONSTANT'; s.evap_ts=''; s.evap=['0.0']*12; s.pan=['1.0']*12; s.recovery=''; s.dry_only='NO'
        s.wind_type='MONTHLY'; s.wind=['0.0']*12; s.snow=list(T['DefSnowMelt']); s.adc=[list(T['DefADCurve']),list(T['DefADCurve'])]
        s.adj={k:['']*12 for k in('TEMPERATURE','EVAPORATION','RAINFALL','CONDUCTIVITY')}

class Project:
    def __init__(s,defaults=None):
        s.defaults=defaults or new_defaults(); s.clear()
    def clear(s):
        s.lists={c:{} for c in range(RAINGAGE,INLET+1)}
        s.title=[]; s.options=dict(zip(OPT,T['DefOptions'])); s.opt_extra=[]
        s.options.update(s.defaults.get('options',{}))
        t=dt.date.today().strftime('%m/%d/%Y')
        for k in('START_DATE','REPORT_START_DATE','END_DATE'): s.options[k]=t
        s.options['START_TIME']=s.options['REPORT_START_TIME']='00:00:00'
        s.climate=Climate(); s.controls=[]; s.events=[]; s.files=[]; s.profiles={}
        s.report={'SUBCATCHMENTS':'ALL','NODES':'ALL','LINKS':'ALL'}; s.averages='NO'; s.report_extra=[]
        s.dims=[0.0,0.0,10000.0,10000.0]; s.map_units='None'; s.backdrop=None; s.unknown={}; s.path=None; s.warnings=[]
    # ---- access
    def __getitem__(s,cat): return s.lists[cat]
    def nodes(s):
        for c in NODE_CATS: yield from s.lists[c].values()
    def links(s):
        for c in LINK_CATS: yield from s.lists[c].values()
    def find_node(s,id): return s.find(NODE_CATS,id)
    def find_link(s,id): return s.find(LINK_CATS,id)
    def find(s,cats,id):
        if not id: return None
        for c in cats:
            o=s.lists[c].get(id)
            if o: return o
        u=id.upper()
        for c in cats:
            for k,o in s.lists[c].items():
                if k.upper()==u: return o
    def node(s,id): return s.find(NODE_CATS,id)
    def link(s,id): return s.find(LINK_CATS,id)
    def subcatch(s,id): return s.find((SUBCATCH,),id)
    def curve(s,id): return s.find(CURVE_CATS,id)
    def group(s,cat): return NODE_CATS if cat in NODE_CATS else LINK_CATS if cat in LINK_CATS else CURVE_CATS if cat in CURVE_CATS else (cat,)
    def duration(s):
        """simulation length in days (0 if the dates are not valid) and hours"""
        o=s.options
        def f(d,h):
            m,dd,y=(int(x) for x in re.split('[/-]',d)); q=[float(x) for x in h.split(':')]+[0,0]; return dt.datetime(y,m,dd)+dt.timedelta(hours=q[0],minutes=q[1],seconds=q[2])
        try: x=(f(o['END_DATE'],o['END_TIME'])-f(o['START_DATE'],o['START_TIME'])).total_seconds(); return x/86400,x/3600
        except (ValueError,KeyError,IndexError): return 0,0
    def metric(s): return s.options['FLOW_UNITS'] in('CMS','LPS','MLD')
    def new_id(s,cat):
        pre=s.defaults['prefix'].get(cat,''); inc=max(1,int(s.defaults.get('increment',1))); i=1
        # one counter per prefix, like the EPA GUI
        while s.find(s.group(cat),f'{pre}{i}'): i+=inc
        return f'{pre}{i}'
    def add(s,cat,id,data=None):
        o=Obj(cat,id); base=s.defaults.get(cat)
        o.data=list(data if data is not None else base or [])
        if o.data and cat in PROPS: o.data[0]=id
        if cat==SUBCATCH:
            o.data[K.SUBCATCH_INFIL_INDEX]=s.options['INFILTRATION']; o.infil=list(s.defaults['infil'][s.options['INFILTRATION']])
        elif cat==STORAGE: o.infil=['','','']
        elif cat==LID: o.extra={'type':0,'layers':{k:list(v) for k,v in LID_DEF.items()},'removals':{}}
        elif cat==LANDUSE: o.data=['0','0','0']; o.extra={'buildup':{},'washoff':{}}
        elif cat==AQUIFER: o.data=list(data or DEF_AQUIFER)
        elif cat==POLLUTANT: o.data=list(data or DEF_POLLUT)
        elif cat==STREET: o.data=list(data or T['DefStreet'])
        elif cat==INLET: o.data=list(data or DEF_INLET); o.extra={'type':0}
        elif cat==TRANSECT: o.data=list(data or T['DefTransect'])
        elif cat==HYDROGRAPH: o.extra={'gage':'','uh':{}}      # uh[(month,resp)]=[R,T,K,Dmax,Drec,D0]
        elif cat==PATTERN: o.extra={'type':'MONTHLY'}; o.points=['1.0']*12
        elif cat==TIMESERIES: o.extra={'file':''}
        elif cat==PUMPCURVE: o.extra={'type':'PUMP1'}
        elif cat==SNOWPACK:
            d=list(T['DefSnowpack']); o.extra={'data':[list(d[:6]),list(d[:6])+['0.0'] ,list(d[:6])+['0.0']],'plow':'0.0','removal':['1.0','0.0','0.0','0.0','0.0','0.0','']}
        elif cat==MAPLABEL: o.extra={'text':id,'anchor':'','font':'Arial','size':10,'bold':False,'italic':False}
        s.lists[cat][id]=o; return o
    # ---- editing helpers
    def delete(s,o):
        s.lists[o.cat].pop(o.id,None)
        if o.cat in NODE_CATS:
            for l in [l for l in s.links() if o in(l.n1,l.n2)]: s.delete(l)
            for c in s.lists[SUBCATCH].values():
                if c.data[K.SUBCATCH_OUTLET_INDEX]==o.id: c.data[K.SUBCATCH_OUTLET_INDEX]='*'
            for l in s.lists[CONDUIT].values():
                if l.inlet and l.inlet[1]==o.id: l.inlet=None
        elif o.cat==SUBCATCH:
            for c in s.lists[SUBCATCH].values():
                if c.data[K.SUBCATCH_OUTLET_INDEX]==o.id: c.data[K.SUBCATCH_OUTLET_INDEX]='*'
            for n in s.lists[OUTFALL].values():
                if n.data[K.OUTFALL_ROUTETO_INDEX]==o.id: n.data[K.OUTFALL_ROUTETO_INDEX]=''
        elif o.cat==LID:
            for c in s.lists[SUBCATCH].values(): c.lids=[u for u in c.lids if u[0]!=o.id]
        elif o.cat==LANDUSE:
            for c in s.lists[SUBCATCH].values(): c.landuses.pop(o.id,None)
        elif o.cat==POLLUTANT:
            for n in s.nodes(): n.dwf.pop(o.id,None); n.dxf.pop(o.id,None); n.treat.pop(o.id,None)
            for c in s.lists[SUBCATCH].values(): c.loadings.pop(o.id,None)
            for l in s.lists[LANDUSE].values(): l.extra['buildup'].pop(o.id,None); l.extra['washoff'].pop(o.id,None)
            for l in s.lists[LID].values(): l.extra['removals'].pop(o.id,None)
        elif o.cat==INLET:
            for l in s.lists[CONDUIT].values():
                if l.inlet and l.inlet[0]==o.id: l.inlet=None
        elif o.cat==AQUIFER:
            for c in s.lists[SUBCATCH].values():
                if c.gw and c.gw[0]==o.id: c.gw=[]
        for sec,grp in(('SUBCATCHMENTS',(SUBCATCH,)),('NODES',NODE_CATS),('LINKS',LINK_CATS)):
            if o.cat in grp and isinstance(s.report[sec],list): s.report[sec]=[i for i in s.report[sec] if i!=o.id]
        for k in list(s.profiles): s.profiles[k]=[i for i in s.profiles[k] if not(o.cat in LINK_CATS and i==o.id)]
    def rename(s,o,new):
        old=o.id
        if new==old: return
        d=s.lists[o.cat]; items=[(new if k==old else k,v) for k,v in d.items()]; d.clear(); d.update(items); o.id=new
        if o.cat in PROPS: o.data[0]=new
        rep=lambda x:new if x==old else x
        subs=s.lists[SUBCATCH].values(); nodes=list(s.nodes()); links=list(s.links())
        def di(objs,i):
            for x in objs: x.data[i]=rep(x.data[i])
        c=o.cat
        if c in NODE_CATS or c==SUBCATCH: di(subs,K.SUBCATCH_OUTLET_INDEX)
        if c in NODE_CATS:
            for x in subs:
                if len(x.gw)>1: x.gw[1]=rep(x.gw[1])
            for l in links:
                if l.inlet: l.inlet[1]=rep(l.inlet[1])
        if c==SUBCATCH:
            di(s.lists[OUTFALL].values(),K.OUTFALL_ROUTETO_INDEX)
            for p in s.lists[SNOWPACK].values(): p.extra['removal'][6]=rep(p.extra['removal'][6])
        if c in NODE_CATS or c==SUBCATCH:
            for x in subs:
                for u in x.lids: u[8]=rep(u[8])
            for l in s.lists[MAPLABEL].values(): l.extra['anchor']=rep(l.extra['anchor'])
        if c in LINK_CATS:
            di(s.lists[DIVIDER].values(),K.DIVIDER_LINK_INDEX)
            for k in s.profiles: s.profiles[k]=[rep(i) for i in s.profiles[k]]
        if c==RAINGAGE:
            di(subs,K.SUBCATCH_RAINGAGE_INDEX)
            for h in s.lists[HYDROGRAPH].values(): h.extra['gage']=rep(h.extra['gage'])
        if c==TIMESERIES:
            di(s.lists[RAINGAGE].values(),K.GAGE_SERIES_NAME); di(s.lists[OUTFALL].values(),K.OUTFALL_TIME_SERIES_INDEX)
            for n in nodes:
                for v in n.dxf.values(): v[0]=rep(v[0])
            s.climate.temp_ts=rep(s.climate.temp_ts); s.climate.evap_ts=rep(s.climate.evap_ts)
            for l in s.lists[LANDUSE].values():
                for b in l.extra['buildup'].values(): b[3]=rep(b[3])
        if c==PATTERN:
            for i in(K.SUBCATCH_N_PERV_PAT_INDEX,K.SUBCATCH_DS_PAT_INDEX,K.SUBCATCH_INFIL_PAT_INDEX): di(subs,i)
            for n in nodes:
                for v in n.dwf.values(): v[1:]=[rep(x) for x in v[1:]]
                for v in n.dxf.values(): v[5]=rep(v[5])
            di(s.lists[AQUIFER].values(),12); s.climate.recovery=rep(s.climate.recovery)
        if c in CURVE_CATS:
            di(s.lists[STORAGE].values(),K.STORAGE_ATABLE_INDEX); di(s.lists[OUTFALL].values(),K.OUTFALL_TIDE_TABLE_INDEX)
            di(s.lists[DIVIDER].values(),K.DIVIDER_TABLE_INDEX); di(s.lists[PUMP].values(),K.PUMP_CURVE_INDEX)
            di(s.lists[OUTLET].values(),K.OUTLET_QTABLE_INDEX); di(s.lists[WEIR].values(),K.WEIR_COEFF_CURVE_INDEX)
            di(s.lists[INLET].values(),10); di(s.lists[INLET].values(),11); di(s.lists[CONDUIT].values(),K.CONDUIT_TSECT_INDEX)
            for l in s.lists[LID].values(): l.extra['layers']['DRAIN'][6]=rep(l.extra['layers']['DRAIN'][6])
        if c in(TRANSECT,STREET): di(s.lists[CONDUIT].values(),K.CONDUIT_TSECT_INDEX)
        if c==SNOWPACK: di(subs,K.SUBCATCH_SNOWPACK_INDEX)
        if c==AQUIFER:
            for x in subs:
                if x.gw: x.gw[0]=rep(x.gw[0])
        if c==LID:
            for x in subs:
                for u in x.lids: u[0]=rep(u[0])
        if c==HYDROGRAPH:
            for n in nodes:
                if n.rdii: n.rdii[0]=rep(n.rdii[0])
        if c==INLET:
            for l in links:
                if l.inlet: l.inlet[0]=rep(l.inlet[0])
        rk=lambda d:{rep(k):v for k,v in d.items()}
        if c==POLLUTANT:
            for n in nodes: n.dwf,n.dxf,n.treat=rk(n.dwf),rk(n.dxf),rk(n.treat)
            for x in subs: x.loadings=rk(x.loadings)
            for l in s.lists[LANDUSE].values(): l.extra['buildup'],l.extra['washoff']=rk(l.extra['buildup']),rk(l.extra['washoff'])
            for l in s.lists[LID].values(): l.extra['removals']=rk(l.extra['removals'])
            di(s.lists[POLLUTANT].values(),8)
        if c==LANDUSE:
            for x in subs: x.landuses=rk(x.landuses)
        for sec,grp in(('SUBCATCHMENTS',(SUBCATCH,)),('NODES',NODE_CATS),('LINKS',LINK_CATS)):
            if c in grp and isinstance(s.report[sec],list): s.report[sec]=[rep(i) for i in s.report[sec]]
    def convert(s,o,cat):
        """convert node/link to another type keeping shared properties"""
        n=Obj(cat,o.id); n.data=list(s.defaults[cat])
        for a in('x','y','verts','n1','n2','dwf','dxf','rdii','treat','comment'): setattr(n,a,getattr(o,a))
        shared=8 if cat in NODE_CATS else 5
        n.data[:shared]=o.data[:shared]
        if cat==STORAGE: n.infil=['','','']
        if o.cat in(JUNCTION,DIVIDER,STORAGE) and cat in(JUNCTION,DIVIDER,STORAGE): n.data[8:11]=o.data[8:11]
        del s.lists[o.cat][o.id]; s.lists[cat][o.id]=n
        for l in s.links():
            if l.n1 is o:l.n1=n
            if l.n2 is o:l.n2=n
        return n
    # ---- geometry
    def centroid(s,o):
        if o.verts:
            p=o.verts
            if len(p)>=3:
                A=cx=cy=0; x0,y0=p[0]
                for (x1,y1),(x2,y2) in zip(p,p[1:]+p[:1]):
                    k=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0); A+=k; cx+=(x1+x2-2*x0)*k; cy+=(y1+y2-2*y0)*k
                if abs(A)>1e-12: return x0+cx/(3*A),y0+cy/(3*A)
            return sum(a for a,_ in p)/len(p),sum(b for _,b in p)/len(p)
        return (o.x,o.y) if o.x is not None else None
    def length_factor(s):
        u=s.map_units; m=s.metric()
        return {'Feet':0.3048 if m else 1.0,'Meters':1.0 if m else 3.281}.get(u,1.0)
    def calc_length(s,l):
        pts=[(l.n1.x,l.n1.y)]+l.verts+[(l.n2.x,l.n2.y)]
        if None in pts[0] or None in pts[-1]: return None
        if s.map_units=='Degrees':
            r=6371000*(1 if s.metric() else 3.281); t=0
            for (a,b),(c,d) in zip(pts,pts[1:]):
                p1,p2=math.radians(b),math.radians(d); h=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(c-a)/2)**2
                t+=2*r*math.asin(math.sqrt(h))
            return t
        return sum(math.dist(a,b) for a,b in zip(pts,pts[1:]))*s.length_factor()
    def calc_area(s,o):
        p=o.verts
        if len(p)<3: return None
        A=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
        if s.map_units=='Degrees':
            la=math.radians(sum(b for _,b in p)/len(p)); A*=(111195**2)*math.cos(la); return A*(0.0001 if s.metric() else 24.71e-5)
        if s.map_units=='Meters': return A*(0.0001 if s.metric() else 24.71e-5)
        return A*(0.92903e-5 if s.metric() else 2.2956e-5)
    def extent(s):
        pts=[(o.x,o.y) for c in(*NODE_CATS,RAINGAGE,MAPLABEL) for o in s.lists[c].values() if o.x is not None]
        for c in(SUBCATCH,STORAGE,*LINK_CATS):
            for o in s.lists[c].values(): pts+=o.verts
        if not pts: return None
        xs,ys=zip(*pts); return min(xs),min(ys),max(xs),max(ys)
    # ================= READ ==================
    def load(s,path):
        raw=pathlib.Path(path).read_bytes()
        try: text=raw.decode('utf-8-sig')
        except UnicodeDecodeError: text=raw.decode('cp1252','replace')
        s.clear(); s.path=str(path); s.loads(text,os.path.dirname(os.path.abspath(path))); return s
    def loads(s,text,base=''):
        s.base=base; o=s.options
        s.options.update(START_DATE='',END_DATE='',REPORT_START_DATE='',START_TIME='00:00:00',END_TIME='00:00:00',REPORT_START_TIME='')
        secs=[]; cur=None
        for line in text.splitlines():
            t=line.strip()
            if t.startswith('['):
                name=t.strip('[]').split(']')[0].strip().upper(); cur=(name,[]); secs.append(cur); continue
            if cur: cur[1].append(line)
        merged={}
        for n,l in secs: merged.setdefault(match_section(n),[]).extend(l)
        if not merged: raise ValueError('This file does not contain any SWMM input sections.')
        s.report={'SUBCATCHMENTS':'NONE','NODES':'NONE','LINKS':'NONE'}
        order=[x for x in ORDER if x in merged]; handled=set()
        for n in order:
            handled.add(n); fn=getattr(s,'_r_'+n.lower().replace('-','_'),None)
            if n in('TITLE','CONTROLS'): fn(merged[n]); continue
            desc=[]
            for i,line in enumerate(merged[n]):
                t=line.strip()
                if not t: continue
                if t.startswith(';'):
                    if not t.startswith(';;'): desc.append(t[1:])
                    continue
                tok=tokens(line)
                if not tok: continue
                s._desc='\n'.join(desc); desc=[]
                try: fn(tok,line)
                except (IndexError,ValueError,KeyError) as e: s.warnings.append(f'[{n}] {line.strip()}   ({e})')
        for n,l in merged.items():
            if n not in handled: s.unknown[n]=l
        if not o['START_DATE']: o['START_DATE']='01/01/2004'
        if not o['END_DATE']: o['END_DATE']=o['START_DATE']
        if not o['REPORT_START_DATE']: o['REPORT_START_DATE']=o['START_DATE']
        if not o['REPORT_START_TIME']: o['REPORT_START_TIME']=o['START_TIME']
        mth=o['INFILTRATION']
        s._autoplace()
    def _autoplace(s):
        pass
    def _path(s,p):
        p=p.strip('"')
        if p and not os.path.isabs(p) and not re.match(r'^[A-Za-z]:[\\/]',p):
            q=os.path.normpath(os.path.join(s.base,p.replace('\\','/'))); return q
        return p
    def _r_title(s,L):
        while L and not L[-1].strip(): L.pop()
        s.title=[l for l in L if not l.startswith(';;')]
    def _r_options(s,t,_):
        k=t[0].upper(); v=t[1] if len(t)>1 else ''
        U=v.upper()
        if k=='ROUTING_STEP' and ':' in v: v=fmtnum(hms(v))
        elif k in('REPORT_STEP','WET_STEP','DRY_STEP','RULE_STEP'): v=tstr(hms(v) if ':' in v else num(v))
        elif k=='VARIABLE_STEP': v=fmtnum(num(v)*100)
        elif k=='FLOW_ROUTING': v={'KW':'KINWAVE','DW':'DYNWAVE','UF':'STEADY','NF':'STEADY','EKW':'KINWAVE'}.get(U,U)
        elif k=='INERTIAL_DAMPING': v={'NO':'NONE','YES':'PARTIAL'}.get(U,U)
        elif k=='NORMAL_FLOW_LIMITED': v={'YES':'SLOPE','NO':'BOTH'}.get(U,U)
        elif k in('START_DATE','END_DATE','REPORT_START_DATE'): v=v.replace('-','/')
        elif k=='IGNORE_RDII' or k.startswith(('IGNORE','ALLOW','SKIP')) or k in('FLOW_UNITS','INFILTRATION','LINK_OFFSETS','FORCE_MAIN_EQUATION','SURCHARGE_METHOD'): v=U
        if k=='TEMPDIR': return
        if k in s.options: s.options[k]=v
        elif k=='SLOPE_WEIGHTING' or k=='COMPATIBILITY': pass
        else: s.opt_extra.append((t[0],' '.join(t[1:])))
    def _r_report(s,t,_):
        k=t[0].upper()
        if k in('INPUT','CONTROLS'): s.options['REPORT_'+k]=t[1].upper()
        elif k=='AVERAGES': s.averages=t[1].upper()
        elif k.startswith(('SUBC','NODE','LINK')):
            n='SUBCATCHMENTS' if k[0]=='S' else 'NODES' if k[0]=='N' else 'LINKS'
            if t[1].upper() in('ALL','NONE'): s.report[n]=t[1].upper()
            else:
                if not isinstance(s.report[n],list): s.report[n]=[]
                s.report[n]+=t[1:]
        else: s.report_extra.append(' '.join(q(x) for x in t))
    def _r_files(s,t,_): s.files.append([t[0].upper(),t[1].upper(),s._path(t[2])])
    def _r_events(s,t,_): s.events.append((t+['']*4)[:4])
    def _r_evaporation(s,t,_):
        c=s.climate;k=t[0].upper()
        if k=='CONSTANT': c.evap_type=k; c.evap[0]=t[1]
        elif k=='MONTHLY': c.evap_type=k; c.evap=(t[1:13]+['0.0']*12)[:12]
        elif k=='TIMESERIES': c.evap_type=k; c.evap_ts=t[1]
        elif k=='FILE': c.evap_type=k; c.pan=(t[1:13]+['1.0']*12)[:12]
        elif k=='TEMPERATURE': c.evap_type=k
        elif k=='RECOVERY': c.recovery=t[1]
        elif k=='DRY_ONLY': c.dry_only=t[1].upper()
    def _r_temperature(s,t,_):
        c=s.climate;k=t[0].upper()
        if k=='TIMESERIES': c.temp_src=1; c.temp_ts=t[1]
        elif k=='FILE':
            c.temp_src=2; c.temp_file=s._path(t[1]); c.temp_start='' if len(t)<3 or t[2]=='*' else t[2]
            if len(t)>3: c.temp_units=t[3].upper()
        elif k=='WINDSPEED':
            c.wind_type=t[1].upper()
            if c.wind_type=='MONTHLY': c.wind=(t[2:14]+['0.0']*12)[:12]
        elif k=='SNOWMELT': c.snow=(t[1:7]+c.snow[len(t)-1:])[:6]
        elif k=='ADC': c.adc[0 if t[1].upper().startswith('IMP') else 1]=(t[2:12]+['1.0']*10)[:10]
    def _r_adjustments(s,t,_):
        k=t[0].upper()
        if k.startswith('TEMP'):k='TEMPERATURE'
        elif k.startswith('EVAP'):k='EVAPORATION'
        elif k.startswith('RAIN'):k='RAINFALL'
        elif k.startswith('COND'):k='CONDUCTIVITY'
        if k in s.climate.adj: s.climate.adj[k]=(t[1:13]+['']*12)[:12]
        else:
            c=s.subcatch(t[1]); i={'N-PERV':K.SUBCATCH_N_PERV_PAT_INDEX,'DSTORE':K.SUBCATCH_DS_PAT_INDEX,'INFIL':K.SUBCATCH_INFIL_PAT_INDEX}[k]
            c.data[i]=t[2]
    def _new(s,cat,id,data=None):
        o=s.add(cat,id,data); 
        if s._desc and len(o.data)>3 and cat in PROPS: o.data[3]=s._desc
        else: o.comment=s._desc
        return o
    def _r_raingages(s,t,_):
        o=s._new(RAINGAGE,t[0]);d=o.data; d[5],d[6],d[7],d[8]=t[1].upper(),t[2],t[3],t[4].upper()
        if d[8]=='FILE':
            d[12]=s._path(t[5]); d[13]=t[6] if len(t)>6 else '*'; d[14]=t[7].upper() if len(t)>7 else 'IN'
        else: d[8]='TIMESERIES'; d[10]=t[5]
    def _r_subcatchments(s,t,_):
        o=s._new(SUBCATCH,t[0]);d=o.data; d[5],d[6],d[7],d[10],d[8],d[9]=t[1:7]
        d[24]=t[7] if len(t)>7 else '0'; d[20]=t[8] if len(t)>8 else ''
    def _r_subareas(s,t,_):
        d=s._req(SUBCATCH,t[0]).data; d[11:16]=t[1:6]; d[16]=t[6].upper() if len(t)>6 else 'OUTLET'; d[17]=t[7] if len(t)>7 else '100'
        d[16]={'PERV':'PERVIOUS','IMPERV':'IMPERVIOUS'}.get(d[16],d[16])
    def _req(s,cat,id):
        o=s.find((cat,) if isinstance(cat,int) else cat,id)
        if not o: raise KeyError(f'undefined object {id}')
        return o
    def _r_infiltration(s,t,_):
        o=s._req(SUBCATCH,t[0]); m=s.options['INFILTRATION']; v=t[1:]
        if v and v[-1].upper() in T['InfilOptions']: m=v.pop().upper()
        n=5 if 'HORTON' in m else 3
        o.data[K.SUBCATCH_INFIL_INDEX]=m; o.infil=(v+['']*6)[:n]+['']*(6-n)
    def _r_lid_controls(s,t,_):
        o=s.lists[LID].get(t[0])
        if not o or len(t)==2:
            o=s._new(LID,t[0]); o.extra['type']=LID_SHORT.index(t[1].upper()); return
        k=t[1].upper()
        if k=='REMOVALS': o.extra['removals'].update(zip(t[2::2],t[3::2])); return
        d=LID_DEF[k]; o.extra['layers'][k]=(t[2:]+d[len(t)-2:])[:len(d)]; o.extra.setdefault('seen',set()).add(k)
    def _r_lid_usage(s,t,_):
        c=s._req(SUBCATCH,t[0]); g=lambda i,d:t[i] if len(t)>i else d
        f=g(8,''); f='' if f=='*' else s._path(f); dr=g(9,''); fp=g(10,'0')
        c.lids.append([t[1],t[2],t[3],t[4],t[5],t[6],g(7,'0'),f,'' if dr=='*' else dr,'0' if fp=='*' else fp])  # id,num,area,width,sat,fromimp,toperv,rpt,drainto,fromperv
    def _r_aquifers(s,t,_): s._new(AQUIFER,t[0],(t[1:14]+DEF_AQUIFER[len(t)-1:])[:13])
    def _r_groundwater(s,t,_):
        c=s._req(SUBCATCH,t[0]); v=t[1:]+['*']*13; c.gw=[v[0],v[1]]+v[2:9]+['' if x=='*' else x for x in v[9:13]]
        c.gw[2:9]=['0' if x=='*' else x for x in c.gw[2:9]]
    def _r_gwf(s,t,line):
        c=s._req(SUBCATCH,t[0]); e=line.split(None,2)[2].split(';')[0].strip()
        if t[1].upper()=='DEEP': c.gwdeep=e
        else: c.gwlat=e
    def _r_snowpacks(s,t,_):
        o=s.lists[SNOWPACK].get(t[0]) or s._new(SNOWPACK,t[0]); k=t[1].upper(); v=t[2:]
        if k=='PLOWABLE': o.extra['data'][0]=v[:6]; o.extra['plow']=v[6]
        elif k=='IMPERVIOUS': o.extra['data'][1]=v[:7]
        elif k=='PERVIOUS': o.extra['data'][2]=v[:7]
        elif k=='REMOVAL': o.extra['removal']=(v+['']*7)[:7]
    def _r_junctions(s,t,_):
        d=s._new(JUNCTION,t[0]).data; v=t[1:6]; d[7:7+len(v)]=v
    def _r_outfalls(s,t,_):
        d=s._new(OUTFALL,t[0]).data; d[7]=t[1]; ty=t[2].upper(); d[10]=ty; i=3
        if ty in('FIXED','TIDAL','TIMESERIES'): d[{'FIXED':12,'TIDAL':14,'TIMESERIES':16}[ty]]=t[3]; i=4
        if len(t)>i: d[8]=t[i].upper()
        if len(t)>i+1: d[9]=t[i+1]
    def _r_dividers(s,t,_):
        d=s._new(DIVIDER,t[0]).data; d[7],d[12]=t[1],t[2]; ty=t[3].upper(); d[13]=ty; i=4
        if ty=='CUTOFF': d[15]=t[4];i=5
        elif ty=='TABULAR': d[17]=t[4];i=5
        elif ty=='WEIR': d[19:22]=t[4:7];i=7
        v=t[i:i+4]; d[8:8+len(v)]=v
    def _r_storage(s,t,_):
        o=s._new(STORAGE,t[0]);d=o.data; d[7],d[8],d[9]=t[1:4]; g=t[4].upper(); d[13]=g
        if g=='TABULAR': d[17]=t[5];i=6
        else: d[15],d[16],d[14]=t[5],t[6],(t[7] if len(t)>7 else '0'); i=8
        if len(t)>i: d[10]=t[i]
        if len(t)>i+1: d[11]=t[i+1]
        v=t[i+2:i+5]
        if len(v)==3: o.infil=v
        elif len(v)==1: o.infil=['0',v[0],'0']
        d[12]='YES' if num(o.infil[1])>0 else 'NO'
    def _lk(s,cat,t):
        a,b=s.node(t[1]),s.node(t[2])
        if not a or not b: raise KeyError(f'undefined node {t[1] if not a else t[2]}')
        o=s._new(cat,t[0]); o.n1,o.n2=a,b; o.data[1],o.data[2]=a.id,b.id; return o
    def _r_conduits(s,t,_):
        d=s._lk(CONDUIT,t).data; v=t[3:9]; d[7:7+len(v)]=v
    def _r_pumps(s,t,_):
        d=s._lk(PUMP,t).data; v=t[3:7]; d[5:5+len(v)]=v; d[6]=d[6].upper()
    def _r_orifices(s,t,_):
        d=s._lk(ORIFICE,t).data; d[5],d[9],d[10]=t[3].upper(),t[4],t[5]
        if len(t)>6:d[11]=t[6].upper()
        if len(t)>7:d[12]=t[7]
    def _r_weirs(s,t,_):
        d=s._lk(WEIR,t).data; d[5]=t[3].upper(); d[9],d[10]=t[4],t[5]
        for i,j in((6,11),(7,12),(8,13),(9,14)):
            if len(t)>i: d[j]=t[i].upper()
        if len(t)>11 and t[10]!='*': d[17],d[18]=t[10],t[11].upper()
        if len(t)>12: d[15]=t[12]
        k=T['WeirTypes']; d[19]=T['WeirShapes'][k.index(d[5])] if d[5] in k else 'RECT_OPEN'
    def _r_outlets(s,t,_):
        d=s._lk(OUTLET,t).data; d[5]=t[3]; ty=t[4].upper()
        if ty in('FUNCTIONAL','TABULAR'): ty+='/DEPTH'
        d[7]=ty
        if ty.startswith('FUNC'): d[9],d[10]=t[5],t[6]; i=7
        else: d[12]=t[5]; i=6
        if len(t)>i: d[6]=t[i].upper()
    def _r_xsections(s,t,_):
        l=s.link(t[0]); sh=t[1].upper()
        if not l: raise KeyError(f'undefined link {t[0]}')
        d=l.data; v=t[2:]+['0']*7
        if l.cat==CONDUIT:
            d[5]=sh; d[23]=v[4] if len(t)>6 and num(v[4])>=1 else '1'; d[18]=t[7] if len(t)>7 else ''
            if sh in('IRREGULAR','STREET'):
                d[24]=t[2]; d[6]=d[20]=d[21]=d[22]='0'; d[23]='1'
            else:
                d[6],d[20],d[21],d[22]=v[:4]
                if sh=='CUSTOM': d[24]=t[3]
        elif l.cat==ORIFICE: d[6],d[7],d[8]=sh,v[0],v[1]
        elif l.cat==WEIR: d[19],d[6],d[7],d[8]=sh,v[0],v[1],v[2]
    def _r_transects(s,t,_):
        k=t[0].upper()
        if k=='NC':
            v=t[1:4]; s._nc=[v[i] if num(v[i])>0 else getattr(s,'_nc',['0']*3)[i] for i in range(3)]; s._nd=s._desc
        elif k=='X1':
            s._desc=s._desc or getattr(s,'_nd',''); s._nd=''
            o=s._new(TRANSECT,t[1]); nc=getattr(s,'_nc',['0.0','0.0','0.01']); g=lambda i:t[i] if len(t)>i else '0.0'
            o.data=[nc[0],nc[1],nc[2],g(3),g(4),g(8),g(9),g(7)]; s._tr=o
        elif k=='GR': s._tr.points+=[[b,a] for a,b in zip(t[1::2],t[2::2])]      # stored (station,elev)
    def _r_streets(s,t,_): s._new(STREET,t[0],(t[1:11]+T['DefStreet'][len(t)-1:])[:10])
    def _r_inlets(s,t,_):
        o=s.lists[INLET].get(t[0]); k=t[1].upper(); new=o is None
        if new:o=s._new(INLET,t[0])
        d=o.data;g=lambda i,x:t[i] if len(t)>i else x
        if k in('GRATE','DROP_GRATE'):
            d[1],d[2],d[0]=t[2],t[3],t[4]; d[3],d[4]=g(5,d[3]),g(6,d[4]); o.extra['type']=(2 if not new else 0) if k=='GRATE' else 4
        elif k in('CURB','DROP_CURB'): d[5],d[6]=t[2],t[3]; d[7]=g(4,'VERTICAL').upper(); o.extra['type']=(2 if not new else 1) if k=='CURB' else 5
        elif k=='SLOTTED': d[8],d[9]=t[2],t[3]; o.extra['type']=3
        elif k=='CUSTOM': o.extra['type']=6; d[10]=t[2]
    def _r_inlet_usage(s,t,_):
        l=s._req(CONDUIT,t[0]); v=t[3:]+[None]*6; df=['1','0','0','0','0','AUTOMATIC']
        l.inlet=[t[1],t[2]]+[v[i] or df[i] for i in range(6)]
    def _r_losses(s,t,_):
        d=s._req(CONDUIT,t[0]).data; d[13:16]=t[1:4]
        if len(t)>4:d[17]=t[4].upper()
        if len(t)>5:d[16]=t[5]
    def _r_controls(s,L):
        while L and not L[0].strip():L.pop(0)
        while L and not L[-1].strip():L.pop()
        s.controls=[l.rstrip() for l in L if not l.startswith(';;')]
    def _r_pollutants(s,t,_):
        g=lambda i,x:t[i] if len(t)>i else x; f=lambda x:'' if x=='*' else x
        s._new(POLLUTANT,t[0],[t[1].upper(),t[2],t[3],t[4],g(9,'0.0'),g(10,'0.0'),g(5,'0.0'),g(6,'NO').upper(),f(g(7,'')),f(g(8,''))])
    def _r_landuses(s,t,_):
        o=s._new(LANDUSE,t[0]); v=t[1:4]; o.data[:len(v)]=v
    def _r_coverages(s,t,_): s._req(SUBCATCH,t[0]).landuses.update(zip(t[1::2],t[2::2]))
    def _r_loadings(s,t,_): s._req(SUBCATCH,t[0]).loadings.update(zip(t[1::2],t[2::2]))
    def _r_buildup(s,t,_): 
        v=(t[2:7]+DEF_BUILDUP[len(t)-2:])[:5]; v[0]=v[0].upper(); v[4]={'AREA':'AREA'}.get(v[4].upper()[:4],'CURB'); s._req(LANDUSE,t[0]).extra['buildup'][t[1]]=v
    def _r_washoff(s,t,_):
        v=(t[2:7]+DEF_WASHOFF[len(t)-2:])[:5]; v[0]=v[0].upper(); s._req(LANDUSE,t[0]).extra['washoff'][t[1]]=v
    def _r_treatment(s,t,line): s._req(NODE_CATS,t[0]).treat[t[1]]=line.split(None,2)[2].split(';')[0].strip()
    def _r_inflows(s,t,_):
        g=lambda i,x:t[i] if len(t)>i else x
        s._req(NODE_CATS,t[0]).dxf[t[1].upper() if t[1].upper()=='FLOW' else t[1]]=[t[2],g(3,'FLOW').upper(),g(4,'1.0'),g(5,'1.0'),g(6,''),g(7,'')]
    def _r_dwf(s,t,_): s._req(NODE_CATS,t[0]).dwf['FLOW' if t[1].upper()=='FLOW' else t[1]]=(t[2:7]+['']*5)[:5]
    def _r_hydrographs(s,t,_):
        o=s.lists[HYDROGRAPH].get(t[0]) or s._new(HYDROGRAPH,t[0])
        if len(t)==2: o.extra['gage']=t[1]; return
        m=[x.upper() for x in MONTHS].index(t[1][:3].upper())
        if t[2].upper()[:1] in 'SML' and not isnum(t[2]): o.extra['uh'][(m,'SML'.index(t[2][0].upper()))]=(t[3:9]+['0']*6)[:6]
        else:
            for r in range(3):
                v=t[2+3*r:5+3*r]
                if len(v)==3:o.extra['uh'][(m,r)]=v+(t[11:14]+['0']*3)[:3]
    def _r_rdii(s,t,_): s._req(NODE_CATS,t[0]).rdii=[t[1],t[2]]
    def _r_curves(s,t,_):
        o=s.curve(t[0]); v=t[1:]
        if not o:
            k=t[1].upper(); cat=next((c for c,n in CURVE_KEYS.items() if k.startswith(n.upper())),None)
            if cat is None: raise ValueError('unknown curve type')
            o=s._new(cat,t[0]); v=t[2:]
            if cat==PUMPCURVE:o.extra['type']=k
        elif v and not isnum(v[0]): v=v[1:]
        o.points+=[[a,b] for a,b in zip(v[::2],v[1::2])]
    def _r_timeseries(s,t,_):
        o=s.lists[TIMESERIES].get(t[0]) or s._new(TIMESERIES,t[0])
        if t[1].upper()=='FILE': o.extra['file']=s._path(t[2]); return
        i=1
        while i<len(t):
            d=''
            if '/' in t[i] or re.match(r'^[A-Za-z0-9]+-[A-Za-z0-9]+-\d+$',t[i]): d=t[i].replace('-','/'); i+=1
            if i+1>=len(t): break
            o.points.append([d,t[i],t[i+1]]); i+=2
    def _r_patterns(s,t,_):
        o=s.lists[PATTERN].get(t[0]); v=t[1:]
        if not o:
            o=s._new(PATTERN,t[0]); o.points=[]
            if v and v[0].upper() in T['PatternTypes']: o.extra['type']=v.pop(0).upper()
        o.points+=v
    def _r_map(s,t,_):
        if t[0].upper()=='DIMENSIONS': s.hasdims=True; s.dims=[float(x) for x in t[1:5]]
        elif t[0].upper()=='UNITS': s.map_units={'F':'Feet','M':'Meters','D':'Degrees'}.get(t[1][0].upper(),'None')
    def _r_coordinates(s,t,_):
        n=s.node(t[0])
        if n:n.x,n.y=float(t[1]),float(t[2]); n.data[1],n.data[2]=t[1],t[2]
    def _r_vertices(s,t,_):
        l=s.link(t[0])
        if l:l.verts.append((float(t[1]),float(t[2])))
    def _r_polygons(s,t,_):
        o=s.subcatch(t[0]) or s.lists[STORAGE].get(t[0])
        if o:o.verts.append((float(t[1]),float(t[2])))
    def _r_symbols(s,t,_):
        o=s.find((RAINGAGE,),t[0])
        if o:o.x,o.y=float(t[1]),float(t[2]); o.data[1],o.data[2]=t[1],t[2]
    def _r_labels(s,t,_):
        i=str(len(s.lists[MAPLABEL])+1); o=s.add(MAPLABEL,i); o.x,o.y=float(t[0]),float(t[1]); g=lambda k,d:t[k] if len(t)>k else d
        o.extra={'text':t[2],'anchor':g(3,''),'font':g(4,'Arial'),'size':int(num(g(5,'10'),10)),'bold':g(6,'0')=='1','italic':g(7,'0')=='1'}
    def _r_backdrop(s,t,_):
        s.backdrop=s.backdrop or {'file':'','dims':None}
        k=t[0].upper()
        if k=='FILE': s.backdrop['file']=s._path(t[1])
        elif k=='DIMENSIONS': s.backdrop['dims']=[float(x) for x in t[1:5]]
    def _r_tags(s,t,_):
        k=t[0].upper(); o=(s.node if k.startswith('NODE') else s.link if k.startswith('LINK') else (lambda i:s.find((RAINGAGE,),i)) if k.startswith('GAGE') else s.subcatch)(t[1])
        if o:o.data[4]=t[2]
    def _r_profiles(s,t,_): s.profiles.setdefault(t[0],[]).extend(t[1:])
    # ================= WRITE ==================
    def save(s,path,tabs=False):
        s.base=os.path.dirname(os.path.abspath(path)); txt=s.dumps(rel=True)
        if tabs:                                    # 'Tab Delimited Project File' preference
            o=[]; k=''
            for l in txt.split('\n'):
                if l.startswith('['): k=l.strip().upper()
                o.append(l if k in('[TITLE]','[CONTROLS]') or l.startswith((';','[')) or not l.strip() else '\t'.join(q.strip() for q in re.split(r' {2,}(?=(?:[^"]*"[^"]*")*[^"]*$)',l.strip())))
            txt='\n'.join(o)
        tmp=str(path)+'.tmp'
        with open(tmp,'w',encoding='utf-8',newline='\r\n') as f: f.write(txt)
        os.replace(tmp,path)
    def dumps(s,rel=False):
        L=[]; w=L.append
        def fp(p):
            if rel and p and os.path.isabs(p) and s.base and p.startswith(s.base.rstrip('/')+'/'): p=os.path.relpath(p,s.base)
            return '"'+p+'"'
        def sec(name,heads,widths=None):
            if L:w('')
            w(f'[{name}]')
            if heads:
                w(';;'+' '.join(h.ljust(n-(2 if i==0 else 0)) for i,(h,n) in enumerate(zip(heads,widths))).rstrip()+' ')
                w(';;'+' '.join('-'*(n-(2 if i==0 else 0)) for i,n in enumerate(widths)))
        def row(vals,widths): w(' '.join(str(v if v is not None else '').ljust(n) for v,n in zip(vals,list(widths)+[10]*50)))
        def cm(o):
            c=o.data[3] if o.cat in PROPS else o.comment
            if c:
                for x in c.split('\n'): w(';'+x)
        w('[TITLE]'); w(';;Project Title/Notes'); L.extend(s.title)
        sec('OPTIONS',('Option','Value'),(20,10)); L.pop()
        op=dict(s.options); op['VARIABLE_STEP']=f"{num(op['VARIABLE_STEP'],75)/100:.2f}"
        r=num(op['ROUTING_STEP'],20)
        if r==int(r): op['ROUTING_STEP']=tstr(r)
        for k in OPT[3:]:
            if k.startswith('IGNORE') and op[k]!='YES': continue
            if k=='SURCHARGE_METHOD' and op[k]=='EXTRAN': continue
            if op[k]=='' : continue
            if k in('IGNORE_RAINFALL','START_DATE','INERTIAL_DAMPING') and L[-1]!='': w('')
            row((k,op[k]),(20,1))
        for k,v in s.opt_extra: row((k,v),(20,1))
        if s.files:
            sec('FILES',('Interfacing Files',),(20,)); L.pop()
            for a,b,p in s.files: w(f'{a} {b:<10} {fp(p)}')
        if s.events:
            sec('EVENTS',('Start Date','','End Date',''),(10,8,10,8)); L.pop()
            for e in s.events: w(' '.join(e))
        c=s.climate; sec('EVAPORATION',('Data Source','Parameters'),(16,16)); E={'CONSTANT':[c.evap[0]],'TIMESERIES':[c.evap_ts],'FILE':c.pan,'MONTHLY':c.evap,'TEMPERATURE':[]}[c.evap_type]
        row([c.evap_type,*E],(16,*[6]*12))
        if c.recovery: row(('RECOVERY',c.recovery),(16,6))
        row(('DRY_ONLY',c.dry_only),(16,2))
        if c.temp_src:
            sec('TEMPERATURE',('Data Element','Values'),(18,10)); L.pop()
            if c.temp_src==1: w(f'TIMESERIES         {c.temp_ts}')
            else: w(f"FILE               {fp(c.temp_file)} {c.temp_start or '*':<10} {c.temp_units}")
            w('WINDSPEED FILE' if c.wind_type=='FILE' else 'WINDSPEED MONTHLY  '+' '.join(c.wind))
            w('SNOWMELT           '+' '.join(c.snow)); w('ADC IMPERVIOUS     '+' '.join(c.adc[0])); w('ADC PERVIOUS       '+' '.join(c.adc[1]))
        def table(cat,name,heads,wd,fn):
            if not s.lists[cat]: return
            sec(name,heads,wd)
            for o in s.lists[cat].values():
                cm(o); row(fn(o),wd)
        table(RAINGAGE,'RAINGAGES',('Name','Format','Interval','SCF','Source'),(16,9,8,8,10),
              lambda o:[o.id,*o.data[5:9]]+([o.data[10] or '*'] if o.data[8]!='FILE' else [fp(o.data[12]),o.data[13] or '*',o.data[14]]))
        table(SUBCATCH,'SUBCATCHMENTS',('Name','Rain Gage','Outlet','Area','%Imperv','Width','%Slope','CurbLen','SnowPack'),(16,16,16,8,8,8,8,8,16),
              lambda o:[o.id,o.data[5] or '*',o.data[6] or '*',o.data[7],o.data[10],o.data[8],o.data[9],o.data[24] or '0',o.data[20]])
        S=s.lists[SUBCATCH].values()
        if S:
            wd=(16,10,10,10,10,10,10,10); sec('SUBAREAS',('Subcatchment','N-Imperv','N-Perv','S-Imperv','S-Perv','PctZero','RouteTo','PctRouted'),wd)
            for o in S: row([o.id,*o.data[11:17]]+([o.data[17]] if o.data[16]!='OUTLET' else []),wd)
            wd=(16,10,10,10,10,10); sec('INFILTRATION',('Subcatchment','Param1','Param2','Param3','Param4','Param5'),wd)
            for o in S:
                m=o.data[18]; row([o.id]+[x or '0' for x in (o.infil+['']*5)[:5]]+([m] if m!=s.options['INFILTRATION'] else []),wd)
        if s.lists[LID]:
            sec('LID_CONTROLS',('Name','Type/Layer','Parameters'),(16,10,10))
            for o in s.lists[LID].values():
                cm(o); ty=o.extra['type']; row((o.id,LID_SHORT[ty]),(16,10))
                for k in LID_LAYERS[ty]:
                    v=o.extra['layers'][k]
                    if ty==4 and k=='SOIL' and num(v[0])<=0: continue
                    if ty==6 and k=='DRAIN': pass
                    row([o.id,k,*v],(16,10))
                rem=[(a,b) for a,b in o.extra['removals'].items() if str(b).strip()]
                for i in range(0,len(rem),4): row([o.id,'REMOVALS',*[x for ab in rem[i:i+4] for x in ab]],(16,10))
                w('')
            L.pop()
        if any(o.lids for o in S):
            wd=(16,16,7,10,10,10,10,10,24,16,10); sec('LID_USAGE',('Subcatchment','LID Process','Number','Area','Width','InitSat','FromImp','ToPerv','RptFile','DrainTo','FromPerv'),wd)
            for o in S:
                for u in o.lids: row([o.id,*u[:7],fp(u[7]) if u[7] else '*',u[8] or '*',u[9] or '0'],wd)
        table(AQUIFER,'AQUIFERS',('Name','Por','WP','FC','Ksat','Kslope','Tslope','ETu','ETs','Seep','Ebot','Egw','Umc','ETupat'),(16,*[6]*13),lambda o:[o.id,*o.data])
        if any(o.gw and o.gw[0] for o in S):
            wd=(16,16,16,*[6]*11); sec('GROUNDWATER',('Subcatchment','Aquifer','Node','Esurf','A1','B1','A2','B2','A3','Dsw','Egwt','Ebot','Wgr','Umc'),wd)
            for o in S:
                if o.gw and o.gw[0]:
                    v=[x if x else '*' for x in o.gw]; row([o.id,*v[:10]]+(v[10:13] if any(o.gw[10:13]) else []),wd)
        if any(o.gwlat or o.gwdeep for o in S):
            sec('GWF',('Subcatchment','Flow','Equation'),(16,7,8))
            for o in S:
                if o.gwlat: row((o.id,'LATERAL',o.gwlat),(16,7,1))
                if o.gwdeep: row((o.id,'DEEP',o.gwdeep),(16,7,1))
        if s.lists[SNOWPACK]:
            sec('SNOWPACKS',('Name','Surface','Parameters'),(16,10,10))
            for o in s.lists[SNOWPACK].values():
                d=o.extra['data']; wd=(16,10); cm(o)
                row([o.id,'PLOWABLE',*d[0][:6],o.extra['plow']],wd); row([o.id,'IMPERVIOUS',*d[1]],wd); row([o.id,'PERVIOUS',*d[2]],wd); row([o.id,'REMOVAL',*o.extra['removal']],wd)
        table(JUNCTION,'JUNCTIONS',('Name','Elevation','MaxDepth','InitDepth','SurDepth','Aponded'),(16,*[10]*5),lambda o:[o.id,*o.data[7:12]])
        def of(o):
            d=o.data; st={'FIXED':d[12],'TIDAL':d[14],'TIMESERIES':d[16]}.get(d[10],''); return [o.id,d[7],d[10],st,d[8],d[9]]
        table(OUTFALL,'OUTFALLS',('Name','Elevation','Type','Stage Data','Gated','Route To'),(16,10,10,16,8,16),of)
        def dv(o):
            d=o.data; p={'CUTOFF':[d[15]],'TABULAR':[d[17]],'WEIR':d[19:22]}.get(d[13],[]); return [o.id,d[7],d[12] or '*',d[13],*p,*d[8:12]]
        table(DIVIDER,'DIVIDERS',('Name','Elevation','Diverted Link','Type','Parameters'),(16,10,16,10,10),dv)
        def st(o):
            d=o.data; r=[o.id,d[7],d[8],d[9],d[13]]
            r+= [d[17].ljust(28)] if d[13]=='TABULAR' else [f'{d[15]:<9} {d[16]:<9} {d[14]:<8}']
            r+=[d[10],d[11]]
            if num(o.infil[1])>0: r+=[o.infil[0] or '0',o.infil[1],o.infil[2] or '0']
            return r
        table(STORAGE,'STORAGE',('Name','Elev.','MaxDepth','InitDepth','Shape','Curve Type/Params','SurDepth','Fevap','Psi','Ksat','IMD'),(16,8,10,11,10,28,9,8,8,8,8),st)
        ends=lambda o:[o.id,o.n1.id,o.n2.id]
        table(CONDUIT,'CONDUITS',('Name','From Node','To Node','Length','Roughness','InOffset','OutOffset','InitFlow','MaxFlow'),(16,16,16,*[10]*6),lambda o:ends(o)+o.data[7:13])
        table(PUMP,'PUMPS',('Name','From Node','To Node','Pump Curve','Status','Startup','Shutoff'),(16,16,16,16,8,8,8),lambda o:ends(o)+[o.data[5] or '*',*o.data[6:9]])
        table(ORIFICE,'ORIFICES',('Name','From Node','To Node','Type','Offset','Qcoeff','Gated','CloseTime'),(16,16,16,12,10,10,8,10),lambda o:ends(o)+[o.data[5],*o.data[9:13]])
        def we(o):
            d=o.data; r=ends(o)+[d[5],*d[9:15]]
            if d[5]=='ROADWAY': r+=[d[17],d[18]]
            elif d[15] and d[15]!='*': r+=['*','*',d[15]]
            return r
        table(WEIR,'WEIRS',('Name','From Node','To Node','Type','CrestHt','Qcoeff','Gated','EndCon','EndCoeff','Surcharge','RoadWidth','RoadSurf','Coeff. Curve'),(16,16,16,12,10,10,8,8,10,10,10,10,16),we)
        table(OUTLET,'OUTLETS',('Name','From Node','To Node','Offset','Type','QTable/Qcoeff','Qexpon','Gated'),(16,16,16,10,15,16,10,8),
              lambda o:ends(o)+[o.data[5],o.data[7],*( (o.data[9],o.data[10]) if o.data[7].startswith('FUNC') else (o.data[12],'')),o.data[6]])
        if any(s.lists[x] for x in(CONDUIT,ORIFICE,WEIR)):
            wd=(16,12,16,10,10,10,10,10); sec('XSECTIONS',('Link','Shape','Geom1','Geom2','Geom3','Geom4','Barrels','Culvert'),wd)
            for o in s.lists[CONDUIT].values():
                d=o.data
                if d[5] in('IRREGULAR','STREET'): row([o.id,d[5],d[24]]+([ '0','0','0','1',d[18]] if d[18] else []),wd)
                else: row([o.id,d[5],d[6],d[24] if d[5]=='CUSTOM' else d[20],d[21],d[22],d[23],d[18]],wd)
            for o in s.lists[ORIFICE].values(): row([o.id,o.data[6],o.data[7],o.data[8],'0','0'],wd)
            for o in s.lists[WEIR].values(): row([o.id,T['WeirShapes'][T['WeirTypes'].index(o.data[5])],o.data[6],o.data[7],o.data[8],o.data[8]],wd)
        if s.lists[STREET]:
            table(STREET,'STREETS',('Name','Tcrown','Hcurb','Sx','nRoad','a','W','Sides','Tback','Sback','nBack'),(16,*[8]*10),lambda o:[o.id,*o.data])
        if s.lists[INLET]:
            wd=(16,16,9,9,16,9,9); sec('INLETS',('Name','Type','Parameters:'),(16,16,12))
            for o in s.lists[INLET].values():
                d=o.data;ty=o.extra['type']; cm(o)
                if ty in(0,2,4): row([o.id,'DROP_GRATE' if ty==4 else 'GRATE',d[1],d[2],d[0]]+(d[3:5] if d[0]=='GENERIC' else []),wd)
                if ty in(1,2): row([o.id,'CURB',*d[5:8]],wd)
                if ty==5: row([o.id,'DROP_CURB',*d[5:7]],wd)
                if ty==3: row([o.id,'SLOTTED',*d[8:10]],wd)
                if ty==6: row([o.id,'CUSTOM',d[10] or d[11]],wd)
            if any(l.inlet for l in s.lists[CONDUIT].values()):
                wd=(16,16,16,*[9]*6); sec('INLET_USAGE',('Conduit','Inlet','Node','Number','%Clogged','Qmax','aLocal','wLocal','Placement'),wd)
                for l in s.lists[CONDUIT].values():
                    if l.inlet: row([l.id,*l.inlet],wd)
        lo=[o for o in s.lists[CONDUIT].values() if any(num(x) for x in o.data[13:17]) or o.data[17]=='YES']
        if lo:
            wd=(16,*[10]*5); sec('LOSSES',('Link','Kentry','Kexit','Kavg','Flap Gate','Seepage'),wd)
            for o in lo: row([o.id,*o.data[13:16],o.data[17],o.data[16]],wd)
        if s.lists[TRANSECT]:
            sec('TRANSECTS',('Transect Data in HEC-2 format',),(30,)); L.pop()
            for o in s.lists[TRANSECT].values():
                d=o.data; w(''); cm(o); w(f'NC {d[0]:<10} {d[1]:<10} {d[2]:<10}')
                w(f'X1 {o.id:<16} {len(o.points):<8} {d[3]:<8} {d[4]:<8} 0.0      0.0      {d[7]:<8} {d[5]:<8} {d[6]:<8}')
                for i in range(0,len(o.points),5): w('GR '+' '.join(f'{e:<8} {x:<8}' for x,e in o.points[i:i+5]))
        if s.controls: sec('CONTROLS',('Control Rules',),(16,)); L.pop(); L.extend(s.controls)
        table(POLLUTANT,'POLLUTANTS',('Name','Units','Crain','Cgw','Crdii','Kdecay','SnowOnly','Co-Pollutant','Co-Frac','Cdwf','Cinit'),(16,6,10,10,10,10,10,16,10,10,10),
              lambda o:[o.id,*o.data[:4],*o.data[6:8],o.data[8] or '*',o.data[9] or '0.0',*o.data[4:6]])
        if s.lists[LANDUSE]:
            table(LANDUSE,'LANDUSES',('Name','Sweeping Interval','Fraction Available','Last Swept'),(16,17,18,10),lambda o:[o.id,*o.data])
            cv=[(o.id,k,v) for o in S for k,v in o.landuses.items() if num(v)>0]
            if cv:
                sec('COVERAGES',('Subcatchment','Land Use','Percent'),(16,16,10))
                for r in cv:row(r,(16,16,10))
            if s.lists[POLLUTANT]:
                for name,key,df,h in(('BUILDUP','buildup',DEF_BUILDUP,('Land Use','Pollutant','Function','Coeff1','Coeff2','Coeff3','Per Unit')),
                                     ('WASHOFF','washoff',DEF_WASHOFF,('Land Use','Pollutant','Function','Coeff1','Coeff2','SweepRmvl','BmpRmvl'))):
                    wd=(16,16,10,10,10,10,10); sec(name,h,wd)
                    for o in s.lists[LANDUSE].values():
                        for p in s.lists[POLLUTANT]: row([o.id,p,*o.extra[key].get(p,df)],wd)
        if s.lists[POLLUTANT]:
            ld=[(o.id,k,v) for o in S for k,v in o.loadings.items() if num(v)>0]
            if ld:
                sec('LOADINGS',('Subcatchment','Pollutant','Buildup'),(16,16,10))
                for r in ld:row(r,(16,16,10))
        N=list(s.nodes())
        if any(n.treat for n in N):
            sec('TREATMENT',('Node','Pollutant','Function'),(16,16,10))
            for n in N:
                for k,v in n.treat.items():row((n.id,k,v),(16,16,1))
        if any(n.dxf for n in N):
            wd=(16,16,16,8,8,8,8,8); sec('INFLOWS',('Node','Constituent','Time Series','Type','Mfactor','Sfactor','Baseline','Pattern'),wd)
            for n in N:
                for k,v in n.dxf.items():row([n.id,k,v[0] or '""','FLOW' if k=='FLOW' else v[1],*v[2:]],wd)
        if any(n.dwf for n in N):
            wd=(16,16,10,10); sec('DWF',('Node','Constituent','Baseline','Patterns'),wd)
            for n in N:
                for k,v in n.dwf.items():row([n.id,k,v[0]]+[f'"{x}"' for x in v[1:]],wd)
        if s.lists[HYDROGRAPH]:
            wd=(16,16,8,*[8]*6); sec('HYDROGRAPHS',('Hydrograph','Rain Gage/Month','Response','R','T','K','Dmax','Drecov','Dinit'),wd)
            for o in s.lists[HYDROGRAPH].values():
                row((o.id,o.extra['gage']),wd)
                for (m,r),v in sorted(o.extra['uh'].items()): row([o.id,MONTHS[m],T['ResponseTypes'][r],*v],wd)
        if any(n.rdii for n in N):
            sec('RDII',('Node','Unit Hydrograph','Sewer Area'),(16,16,10))
            for n in N:
                if n.rdii:row([n.id,*n.rdii],(16,16,10))
        if any(s.lists[x] for x in CURVE_CATS):
            wd=(16,10,10,10); sec('CURVES',('Name','Type','X-Value','Y-Value'),wd)
            for x in CURVE_CATS:
                for o in s.lists[x].values():
                    cm(o); ty=o.extra['type'] if x==PUMPCURVE else CURVE_KEYS[x]
                    for i,(a,b) in enumerate(o.points): row((o.id,ty.capitalize() if i==0 else '',a,b),wd)
                    w('')
            L.pop()
        if s.lists[TIMESERIES]:
            wd=(16,10,10,10); sec('TIMESERIES',('Name','Date','Time','Value'),wd)
            for o in s.lists[TIMESERIES].values():
                cm(o)
                if o.extra['file']: w(f"{o.id:<16} FILE {fp(o.extra['file'])}")
                else:
                    for p in o.points:row((o.id,*p),wd)
                w('')
            L.pop()
        if s.lists[PATTERN]:
            sec('PATTERNS',('Name','Type','Multipliers'),(16,10,10))
            for o in s.lists[PATTERN].values():
                cm(o); n={'MONTHLY':6,'DAILY':7}.get(o.extra['type'],6)
                for i in range(0,len(o.points),n):row([o.id,o.extra['type'] if i==0 else '',*o.points[i:i+n]],(16,10,*[5]*8))
                w('')
            L.pop()
        ad=[(k,v,'1.0' if k in('RAINFALL','CONDUCTIVITY') else '0.0') for k,v in c.adj.items() if any(v)]
        sa=[(k,o.id,o.data[i]) for o in S for k,i in(('N-PERV',25),('DSTORE',26),('INFIL',27)) if o.data[i]]
        if ad or sa:
            sec('ADJUSTMENTS',('Parameter','Subcatchment','Monthly Adjustments'),(14,16,10)); L.pop()
            for k,v,d in ad:row([k,*[x or d for x in v]],(14,*[6]*12))
            for r in sa:row(r,(14,16,1))
        sec('REPORT',('Reporting Options',),(18,)); L.pop()
        for k in('INPUT','CONTROLS'):
            if s.options['REPORT_'+k]=='YES':w(f'{k:<10} YES')
        if s.averages=='YES':w('AVERAGES   YES')
        for k,v in s.report.items():
            if isinstance(v,list):
                if not v:w(f'{k} NONE')
                for i in range(0,len(v),5):w(f'{k} '+' '.join(q(x) for x in v[i:i+5]))
            else:w(f'{k} {v}')
        L.extend(s.report_extra)
        tg=[(n,o) for n,cs in(('Gage',(RAINGAGE,)),('Subcatch',(SUBCATCH,)),('Node',NODE_CATS),('Link',LINK_CATS)) for x in cs for o in s.lists[x].values() if o.data[4]]
        if tg:
            sec('TAGS',(),())
            for n,o in tg:row((n,o.id,o.data[4]),(10,16,16))
        sec('MAP',(),()); w('DIMENSIONS '+' '.join(fmt(x) for x in s.dims)); w(f'Units      {s.map_units}')
        dg=6 if s.map_units=='Degrees' else 3
        cw=(16,18,18); xy=lambda x,y:(coord(x,dg),coord(y,dg))
        def pts(name,head,items):
            items=list(items)
            if name in('POLYGONS','SYMBOLS') and not items:return
            sec(name,(head,'X-Coord','Y-Coord'),cw)
            for i,(x,y) in items:row((i,*xy(x,y)),cw)
        pts('COORDINATES','Node',((n.id,(n.x,n.y)) for n in N if n.x is not None))
        pts('VERTICES','Link',((l.id,v) for l in s.links() for v in l.verts))
        pts('POLYGONS','Subcatchment',((o.id,v) for x in(SUBCATCH,STORAGE) for o in s.lists[x].values() for v in o.verts))
        pts('SYMBOLS','Gage',((g.id,(g.x,g.y)) for g in s.lists[RAINGAGE].values() if g.x is not None))
        if s.lists[MAPLABEL]:
            sec('LABELS',('X-Coord','Y-Coord','Label'),(18,18,16)); L.pop()
            for o in s.lists[MAPLABEL].values():
                e=o.extra; row((*xy(o.x,o.y),f'"{e["text"]}" "{e["anchor"]}" "{e["font"]}" {e["size"]} {int(e["bold"])} {int(e["italic"])}'),(18,18,1))
        if s.backdrop and s.backdrop['file']:
            sec('BACKDROP',(),()); w(f"FILE       {fp(s.backdrop['file'])}")
            if s.backdrop['dims']:w('DIMENSIONS '+' '.join(fmt(x) for x in s.backdrop['dims']))
        if s.profiles:
            sec('PROFILES',('Name','Links'),(16,10))
            for k,v in s.profiles.items():
                for i in range(0,len(v),5):w(f'"{k}" '+' '.join(q(x) for x in v[i:i+5]))
        for k,v in s.unknown.items(): w('');w(f'[{k}]');L.extend(v)
        return '\n'.join(x.rstrip() if x.startswith(';;') else x for x in L)+'\n'

ORDER=['TITLE','OPTIONS','REPORT','FILES','EVENTS','RAINGAGES','SUBCATCHMENTS','SUBAREAS','INFILTRATION','POLLUTANTS','LANDUSES','LID_CONTROLS','LID_USAGE','AQUIFERS',
 'GROUNDWATER','GWF','SNOWPACKS','JUNCTIONS','OUTFALLS','DIVIDERS','STORAGE','CONDUITS','PUMPS','ORIFICES','WEIRS','OUTLETS','TRANSECTS','STREETS','XSECTIONS','LOSSES','INLETS',
 'INLET_USAGE','CONTROLS','COVERAGES','BUILDUP','WASHOFF','LOADINGS','TREATMENT','INFLOWS','DWF','HYDROGRAPHS','RDII','CURVES','TIMESERIES','PATTERNS','EVAPORATION','TEMPERATURE',
 'ADJUSTMENTS','TAGS','MAP','COORDINATES','VERTICES','POLYGONS','SYMBOLS','LABELS','BACKDROP','PROFILES']
_PFX={'TITL':'TITLE','OPTION':'OPTIONS','RAINGAGE':'RAINGAGES','TEMPERATURE':'TEMPERATURE','EVAP':'EVAPORATION','SUBCATCHMENT':'SUBCATCHMENTS','SUBAREA':'SUBAREAS',
 'INFIL':'INFILTRATION','LID_CONTROL':'LID_CONTROLS','LID_USAGE':'LID_USAGE','AQUIFER':'AQUIFERS','GROUNDWATER':'GROUNDWATER','GWF':'GWF','SNOWPACK':'SNOWPACKS','JUNC':'JUNCTIONS',
 'OUTFALL':'OUTFALLS','STORAGE':'STORAGE','DIVIDER':'DIVIDERS','CONDUIT':'CONDUITS','PUMP':'PUMPS','ORIF':'ORIFICES','WEIR':'WEIRS','OUTLET':'OUTLETS','XSECT':'XSECTIONS','TRANSECT':'TRANSECTS',
 'LOSS':'LOSSES','CONTROL':'CONTROLS','POLLUT':'POLLUTANTS','LANDUSE':'LANDUSES','BUILDUP':'BUILDUP','WASHOFF':'WASHOFF','COVERAGE':'COVERAGES','INFLOW':'INFLOWS','DWF':'DWF','PATTERN':'PATTERNS',
 'RDII':'RDII','HYDROGRAPH':'HYDROGRAPHS','LOADING':'LOADINGS','TREATMENT':'TREATMENT','CURVE':'CURVES','TIMESERIES':'TIMESERIES','REPORT':'REPORT','FILE':'FILES','EVENT':'EVENTS','STREET':'STREETS',
 'INLET_USAGE':'INLET_USAGE','INLET':'INLETS','ADJUST':'ADJUSTMENTS','COORDINATE':'COORDINATES','VERTI':'VERTICES','POLYGON':'POLYGONS','LABEL':'LABELS','SYMBOL':'SYMBOLS','BACKDROP':'BACKDROP',
 'TAG':'TAGS','PROFILE':'PROFILES','MAP':'MAP'}
def match_section(n):
    if n in ORDER:return n
    for k in sorted(_PFX,key=len,reverse=True):
        if n.startswith(k):return _PFX[k]
    return n
_TK=re.compile(r'"([^"]*)"|([^\s";]+)|(;)')
def tokens(line):
    r=[]
    for m in _TK.finditer(line):
        if m[3]:break
        r.append(m[1] if m[1] is not None else m[2])
    return r
def q(x): return f'"{x}"' if ' ' in x or not x else x
def hms(v):
    p=[num(x) for x in v.split(':')]+[0,0]; return p[0]*3600+p[1]*60+p[2]
def tstr(sec): sec=int(round(sec)); return f'{sec//3600:02d}:{sec//60%60:02d}:{sec%60:02d}'
def fmtnum(v): return str(int(v)) if v==int(v) else f'{v:g}'
def coord(v,d):
    r=f'{v:.{d}f}'; return r if abs(float(r)-v)<1e-9 else repr(round(v,9))

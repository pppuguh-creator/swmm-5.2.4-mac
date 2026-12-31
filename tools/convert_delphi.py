"""Convert the public-domain EPA SWMM 5.2.4 Delphi GUI source into data files:
   res/forms.json (all form layouts), res/img/* (icons), res/props.json (property tables)."""
import re, sys, json, struct, pathlib
SRC=pathlib.Path(sys.argv[1]); OUT=pathlib.Path(sys.argv[2]); IMG=OUT/'img'; IMG.mkdir(parents=True,exist_ok=True)

# ---------- DFM text parser ----------
TOK=re.compile(r"""\s*(?:(?P<str>(?:'(?:[^']|'')*'|\#\d+)(?:(?:'(?:[^']|'')*'|\#\d+))*)|(?P<hex>\{[^}]*\})|(?P<id>[A-Za-z_][\w.]*)|(?P<num>-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)|(?P<p>[=:<>\[\]()+,]))""")
def dstr(s):
    out='';i=0
    while i<len(s):
        if s[i]=="'":
            j=i+1
            while True:
                k=s.index("'",j)
                if s[k:k+2]=="''": out+=s[j:k]+"'"; j=k+2; continue
                out+=s[j:k]; i=k+1; break
        else:
            m=re.match(r'#(\d+)',s[i:]); out+=chr(int(m.group(1))); i+=m.end()
    return out
class P:
    def __init__(s,t):
        s.t=[];pos=0
        t=t.rstrip()
        while pos<len(t):
            m=TOK.match(t,pos)
            if not m: raise SyntaxError(repr(t[pos:pos+60]))
            k=m.lastgroup; s.t.append((k,m.group(k),'\n' in t[pos:m.start(k)])); pos=m.end()
        s.i=0
    def pk(s): return s.t[s.i] if s.i<len(s.t) else (None,None,None)
    def nx(s): s.i+=1; return s.t[s.i-1]
    def value(s):
        k,v,_=s.nx()
        if k=='str':
            r=dstr(v)
            while s.pk()[1]=='+': s.nx(); r+=dstr(s.nx()[1])
            return r
        if k=='num': return float(v) if re.search('[.eE]',v) else int(v)
        if k=='hex': return bytes.fromhex(re.sub(r'[{}\s]','',v))
        if k=='id': return {'True':True,'False':False}.get(v,v)
        if v=='[':
            r=[]
            while s.pk()[1]!=']':
                if s.pk()[1]==',': s.nx(); continue
                r.append(s.value())
            s.nx(); return r
        if v=='(':
            r=[]
            while s.pk()[1]!=')': r.append(s.value())
            s.nx(); return r
        if v=='<':
            r=[]
            while s.pk()[1]!='>':
                assert s.nx()[1]=='item'; d={}
                while s.pk()[1]!='end': s.prop(d)
                s.nx(); r.append(d)
            s.nx(); return r
        raise SyntaxError(v)
    def prop(s,d):
        n=s.nx()[1]; e=s.nx()[1]; assert e=='=',(n,e); d[n]=s.value()
    def obj(s):
        kw=s.nx()[1]; name=s.nx()[1]; cls='TForm'
        if s.pk()[1]==':': s.nx(); cls=s.nx()[1]
        if s.pk()[1]=='[':  s.value()
        d={'n':name,'c':cls,'p':{},'k':[]}
        while s.pk()[1]!='end':
            if s.pk()[1] in('object','inherited','inline') and s.t[s.i+1][0]=='id': d['k'].append(s.obj())
            else: s.prop(d['p'])
        s.nx(); return d

# ---------- images ----------
def sniff(b):
    for sig,ext in((b'\x89PNG','png'),(b'BM','bmp'),(b'\xff\xd8\xff','jpg'),(b'GIF8','gif'),(b'\x00\x00\x01\x00','ico')):
        i=b.find(sig)
        if 0<=i<64: return b[i:],ext
    return None,None
saved={}
def save(b,name):
    d,e=sniff(b)
    if not d: return None
    f=f'{name}.{e}'; (IMG/f).write_bytes(d); return f
VIRT={'TVirtualImageList'}
def images(form,o):
    for k,v in list(o['p'].items()):
        if isinstance(v,bytes):
            f=save(v,f"{form}_{o['n']}_{k.replace('.','_')}")
            if f: o['p'][k]={'img':f}
            elif k=='Bitmap' and o['c']=='TImageList':
                (IMG/f"{form}_{o['n']}.il").write_bytes(v); o['p'][k]={'il':f"{form}_{o['n']}.il"}
            elif k=='Items.NodeData': o['p'][k]={'hex':v.hex()}
            else: o['p'][k]={'raw':len(v)}
        elif isinstance(v,list):
            for i,it in enumerate(v):
                if isinstance(it,dict):
                    def walk(it,tag):
                        for kk,vv in list(it.items()):
                            if isinstance(vv,bytes):
                                f=save(vv,f"{form}_{o['n']}_{tag}"); it[kk]={'img':f} if f else {'raw':len(vv)}
                            elif isinstance(vv,list):
                                for j,x in enumerate(vv):
                                    if isinstance(x,dict): walk(x,f'{tag}_{j}')
                    walk(it,str(i))
    for c in o['k']: images(form,c)
DROP=re.compile(r'^(On[A-Z]|Explicit|DesignSize$|PixelsPerInch$|OldCreate|TextHeight$|HelpT|HelpK|Touch)')
def clean(o):
    if o['n'] and not o['c']=='TMenuItem': o['p']={k:v for k,v in o['p'].items() if not DROP.match(k)}
    else: o['p']={k:v for k,v in o['p'].items() if not DROP.match(k)}
    for c in o['k']: clean(c)
forms={}
for f in sorted(SRC.glob('Epaswmm5/*.dfm')):
    o=P(f.read_text('latin1').lstrip('\ufeff')).obj(); images(f.stem,o); clean(o); forms[f.stem]=o
(OUT/'forms.json').write_text(json.dumps(forms,ensure_ascii=False,separators=(',',':')))

# ---------- Pascal constant tables ----------
raw=(SRC/'Epaswmm5/objprops.txt').read_text('latin1')
allsrc=(SRC/'Epaswmm5/Uproject.pas').read_text('latin1')
vv=(SRC/'Epaswmm5/viewvars.txt').read_text('latin1')
def nocom(t):
    out='';i=0
    while i<len(t):
        if t[i]=="'": j=t.index("'",i+1); out+=t[i:j+1]; i=j+1
        elif t[i:i+2]=='//': i=t.find('\n',i) if t.find('\n',i)>0 else len(t)
        elif t[i]=='{': i=t.index('}',i)+1
        else: out+=t[i]; i+=1
    return out
raw,vv,upro=nocom(raw),nocom(vv),nocom(allsrc)
consts={m[1]:int(m[2]) for m in re.finditer(r'\b([A-Z][A-Z0-9_]+)\s*=\s*(-?\d+)\s*;',upro+vv+raw)}
PT=re.compile(r"\s*(?:(?P<s>(?:'(?:[^']|'')*'|\#\d+)+)|(?P<n>-?\d+(?:\.\d+)?)|(?P<i>\w+)|(?P<p>[():;,+]))")
def pval(t,pos):
    """parse Delphi constant expression: tuple/record/array"""
    def tok():
        nonlocal pos
        m=PT.match(t,pos)
        if not m: raise SyntaxError(t[pos:pos+50])
        pos=m.end(); return m.lastgroup,m.group(m.lastgroup)
    def peek():
        m=PT.match(t,pos); return m.lastgroup,m.group(m.lastgroup)
    def atom():
        k,v=tok()
        if k=='s':
            r=dstr(v)
            while peek()[1]=='+': tok(); r+=dstr(tok()[1])
            return r
        if k=='n': return float(v) if '.' in v else int(v)
        if k=='i': return consts.get(v,v)
        if v=='(':
            save_=pos; k1,v1=tok()
            if k1=='i' and peek()[1]==':':
                d={v1:(tok(),atom())[1]}
                while True:
                    k,v=tok()
                    if v==')': return d
                    if peek()[1]==')': tok(); return d
                    n=tok()[1]; tok(); d[n]=atom()
            pos_=save_
            nonlocal_pos(save_)
            r=[]
            while True:
                if peek()[1]==')': tok(); return r
                r.append(atom())
                if peek()[1]==',': tok()
        raise SyntaxError(v)
    def nonlocal_pos(p):
        nonlocal pos; pos=p
    return atom()
tables={}
for src in(raw,vv):
    for m in re.finditer(r'(\w+)\s*:\s*array\s*\[[^\]]*\]\s*of\s+\w+\s*=\s*',src):
        try: tables[m[1]]=pval(src,m.end())
        except Exception as e: print('SKIP',m[1],repr(e)[:90])
json.dump({'consts':consts,'tables':tables},open(OUT/'props.json','w'),ensure_ascii=False,indent=0)
print(len(forms),'forms',len(tables),'tables',len(list(IMG.iterdir())),'images'); print(sorted(tables))
print({k:len(v) for k,v in tables.items() if k.endswith('Props')})

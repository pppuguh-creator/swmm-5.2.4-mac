"""Round trip: engine(original.inp) must equal engine(load->dumps) byte for byte in the .out results."""
import sys,pathlib,subprocess,tempfile,concurrent.futures as cf
R=pathlib.Path(__file__).parents[1]; sys.path.insert(0,str(R))
from swmmgui.project import Project
def one(f):
    f=pathlib.Path(f).resolve()
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d); p=Project().load(f); a=p.dumps(); (d/'b.inp').write_text(a)
        p2=Project().load(d/'b.inp'); same=p2.dumps()==a
        r=[]
        for k,i in(('a',f),('b',d/'b.inp')):
            o=subprocess.run([sys.executable,'-m','swmmgui.engine',str(i),str(d/(k+'.rpt')),str(d/(k+'.out'))],cwd=R,capture_output=True,text=True); r.append(o.stdout.strip().split('\n')[-1])
        x,y=[(d/(k+'.out')).read_bytes() if (d/(k+'.out')).exists() else b'' for k in 'ab']
        ok=x==y and len(x)>100
        msg='' if ok else '\n'.join(l for l in (d/'b.rpt').read_text(errors='replace').split('\n') if 'ERROR' in l)[:600]
        return f'{"OK  " if ok and same else "FAIL"} {f.name}: out identical={x==y} size={len(x)} stable={same} {r} warn={p.warnings} {msg}',ok and same
if __name__=='__main__':
    with cf.ThreadPoolExecutor(4) as ex: res=list(ex.map(one,sys.argv[1:]))
    for m,_ in res:print(m)
    sys.exit(not all(o for _,o in res))

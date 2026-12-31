"""ctypes wrapper of the EPA SWMM 5.2.4 engine. Runs in a child process (see app.main --engine) so an engine crash never takes the GUI down."""
import ctypes as ct, os, pathlib, sys
LIB=pathlib.Path(__file__).parent/'bin'/'libswmm5.dylib'
def run(inp,rpt,out,progress=None):
    L=ct.CDLL(str(LIB)); b=os.fsencode; L.swmm_step.argtypes=[ct.POINTER(ct.c_double)]
    e=[ct.c_float() for _ in range(3)]; w=0
    err=L.swmm_open(b(inp),b(rpt),b(out))
    if not err: err=L.swmm_start(1)
    if not err:
        progress and progress(-1)
        t=ct.c_double()
        while True:
            err=L.swmm_step(ct.byref(t))
            if err or t.value==0: break
            if progress and progress(t.value) is False: break
        L.swmm_end(); L.swmm_getMassBalErr(*[ct.byref(x) for x in e]); w=L.swmm_getWarnings()
    L.swmm_close(); return err,[x.value for x in e],w
def child(inp,rpt,out):
    import time, signal
    stop=[]; signal.signal(signal.SIGTERM,lambda *a:stop.append(1))
    last=[time.monotonic()]
    def p(t):
        if t<0: print('S',flush=True); return
        if stop: return False
        n=time.monotonic()
        if n-last[0]>.1: last[0]=n; print('T',t,flush=True)
    err,e,w=run(inp,rpt,out,p); print('END',err,*e,w,flush=True); return 0
if __name__=='__main__': sys.exit(child(*sys.argv[1:4]))

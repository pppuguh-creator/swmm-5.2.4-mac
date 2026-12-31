"""Run Status window: runs the engine in a child process and shows progress and continuity errors."""
import os, sys, time, pathlib
from PySide6.QtCore import QProcess, QTimer, Qt, QProcessEnvironment
from .dialogs import AForm
from .project import tstr
MSG=dict(none='Unable to run simulator.',failed='Run was unsuccessful due to system error.',error='Run was unsuccessful.\nSee Status Report for reasons.',warning='Run was successful with warnings.\nSee Status Report for details.',
 success='Run was successful.',shutdown='Simulator performed an illegal operation and was shut down.',stopped='Run was successful but was stopped before completion.')
def command(inp,rpt,out):
    if getattr(sys,'frozen',False): return sys.executable,['--engine',inp,rpt,out]
    return sys.executable,['-m','swmmgui.engine',inp,rpt,out]
class RunForm(AForm):
    form='Fsimul'
    def init(s):
        s.showstatus=False; s.over_=False; s.stopping=False; s.buf=b''; s.end=None; s.p=None
        for l in(s.Label1,s.Label2,s.Label3,s.ErrLabel1,s.ErrLabel2,s.ErrLabel3): l.setText(''); l.setFixedWidth(110)
        s.StatusLabel.setFixedWidth(215); s.StatusLabel.setWordWrap(True); s.Image2.move(s.Image1.pos()); s.Image1.hide(); s.Image2.hide(); s.ErrorBox.hide(); s.Notebook1.setCurrentIndex(0); s.PcntValueLabel.move(s.PcntCompleteLabel.x()+s.PcntCompleteLabel.width()+4,s.PcntCompleteLabel.y()); s.PcntValueLabel.setFixedWidth(60); s.PcntValueLabel.setText('0%')
        s.ProgressLabel.setText('Saving project data ...'); s.ProgressLabel.setFixedWidth(190); s.ProgressBar1.setRange(0,100); s.ProgressBar1.setValue(0)
        s.StopBtn.clicked.connect(s.stop); s.MinimizeBtn.clicked.connect(s.app.showMinimized); s.OKBtn.clicked.connect(s.accept)
        d,h=s.P.duration(); s.dur=max(d,1e-9); s.long=d>=20; s.cap(s.DaysPanel,'0'); s.cap(s.HoursPanel,'' if s.long else '00:00'); s.long and s.Panel2.cap.setEnabled(False); QTimer.singleShot(0,s.go)
    def cap(s,p,t):
        if getattr(p,'cap',None): p.cap.setText(t)
    def go(s):
        a=s.app; a.stop_anim(); a.drop_results(keep=True); n=int(time.time()*1000)%10**9; b=os.path.join(a.tmp,f'swmm{n}'); s.inp,s.rpt,s.out=b+'.inp',b+'.rpt',b+'.out'
        try: open(s.inp,'w',encoding='utf-8').write(s.P.dumps()+f'\n[OPTIONS]\nTEMPDIR "{a.tmp}"\n')
        except OSError as e: s.finish('none'); return
        s.ProgressLabel.setText('Reading project data ...'); s.p=QProcess(s); env=QProcessEnvironment.systemEnvironment()
        if not getattr(sys,'frozen',False): env.insert('PYTHONPATH',str(pathlib.Path(__file__).resolve().parent.parent))
        s.p.setProcessEnvironment(env); s.p.setWorkingDirectory(a.tmp); s.p.readyReadStandardOutput.connect(s.read); s.p.finished.connect(s.over); s.p.errorOccurred.connect(lambda e:s.finish('none') if e==QProcess.FailedToStart else None); c,g=command(s.inp,s.rpt,s.out); s.p.start(c,g)
    def read(s):
        s.buf+=bytes(s.p.readAllStandardOutput().data()); *L,s.buf=s.buf.split(b'\n')
        for l in L:
            t=l.decode('ascii','replace').split()
            if not t: continue
            if t[0]=='S': s.ProgressLabel.setText('Checking project data ...')
            elif t[0]=='T': s.progress(float(t[1]))
            elif t[0]=='END': s.end=[float(x) for x in t[1:]]
    def progress(s,t):
        s.ProgressLabel.setText('Computing ...'); k=min(100,int(t/s.dur*100))
        if k>s.ProgressBar1.value(): s.ProgressBar1.setValue(k); s.PcntValueLabel.setText(f'{k}%'); s.app.setWindowTitle(f'SWMM 5 - {k}% complete')
        s.cap(s.DaysPanel,str(int(t)))
        if not s.long: m=int(t%1*1440+1e-6); s.cap(s.HoursPanel,f'{m//60:02d}:{m%60:02d}')
    def stop(s):
        if s.p and s.p.state()!=QProcess.NotRunning and not s.stopping: s.stopping=True; s.ProgressLabel.setText('Stopping ...'); s.p.terminate(); QTimer.singleShot(8000,lambda:s.p.kill() if not s.over_ else None)
    def reject(s):                                    # closing the window while running stops the run
        if s.over_: super().reject()
        else: s.stop()
    def over(s,code,st):
        s.read()
        if s.end is None: s.finish('shutdown')
        else:
            err,*ce,w=s.end; empty=not os.path.exists(s.rpt) or os.path.getsize(s.rpt)==0
            s.finish('failed' if empty else 'error' if err else 'stopped' if s.stopping else 'warning' if w else 'success',ce)
    def finish(s,k,ce=()):
        if s.over_: return
        s.over_=True; a=s.app; good=k in('success','warning','stopped')
        if good and not a.attach(s.rpt,s.out): k='error'; good=False
        if not good: a.res=None; a.rpt=s.rpt if k=='error' else None; a.status=3 if k=='error' else 0
        s.StatusLabel.setText(MSG[k]); s.Notebook1.setCurrentIndex(1); (s.Image1 if good else s.Image2).show()
        if good:
            i=0; s.ErrorBox.show()
            for n,e in zip(('Surface Runoff:','Flow Routing:','Quality Routing:'),ce):
                if e: i+=1; s.reg[f'Label{i}'].setText(n); s.reg[f'ErrLabel{i}'].setText(f'{e:7.2f} %')
        s.kind=k; s.showstatus=k=='error'; a.title(); s.OKBtn.setDefault(True); s.OKBtn.setFocus()

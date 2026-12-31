"""a table stays open while the simulation runs again; repainting it meanwhile must not touch closed results"""
import sys, os; sys.path.insert(0,__file__.rsplit('/',1)[0]); import faulthandler; faulthandler.dump_traceback_later(25,exit=True)
from gui import *; from swmmgui import views, reportsel as R
if len(sys.argv)>1: old=mainwin.MainWindow.drop_results; mainwin.MainWindow.drop_results=lambda s,keep=False:old(s)     # the earlier behaviour
errs=[]; n=[0]; d0=views.Model.data
def data(s,*q):
    try: return d0(s,*q)
    except Exception as e: errs.append(repr(e))
views.Model.data=data; a,w=app('m_full.inp')
def run():
    t=QTimer(); 
    def tick():
        for g in w.findChildren(views.Grid): g.viewport().repaint(); n[0]+=1
        m=a.activeModalWidget()
        if m is not None and getattr(m,'over_',True): m.accept()
    t.timeout.connect(tick); t.start(10); w.on_MnuProjectRunSimulation(); t.stop(); pump(30)
run(); c=next(iter(w.res.ix[2])); R.add(w,views.TableView(w,[(2,c,0)],False,0,1,False),(400,400),13); pump(30); r0=w.res; errs.clear(); n[0]=0; run()
bad=bool(errs) or w.res is None or w.res is r0 or not n[0] or len(w.views)!=1; print('repaints',n[0],'errors',len(errs),errs[:1],'open',len(w.views)); print('bad',int(bad),flush=True); os._exit(int(bad))

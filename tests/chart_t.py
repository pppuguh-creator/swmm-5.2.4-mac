"""graph options: 3-D view, patterns, labels, legend options"""
import sys, traceback; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
from swmmgui import simulate, views as V, plot
a,w=app('m_full.inp'); f=simulate.RunForm(w); f.show()
while not f.over_: pump(10)
f.accept(); w.after_run()
import math
def ch(n): c=plot.Chart(); c.resize(480,300); c.title=n; return c
C=[]; X=[i*900 for i in range(60)]
for v3 in(False,True):
    c=ch('Lines '+('3-D' if v3 else '')); c.xdate=True; c.o.v3d=v3; c.o.legcheck=True; c.o.titles=['Date','Flow (CFS)','Rain']; c.series=[plot.Series(X,[4+4*math.sin(i/6) for i in range(60)],'Link C1'),plot.Series(X,[3+2*math.cos(i/9) for i in range(60)],'Link C2'),plot.Series(X,[abs(math.sin(i/15)) for i in range(60)],'Rain',right=True,kind='area')]; C.append(c)
    c=ch('Bars '+('3-D' if v3 else '')); c.o.v3d=v3; c.bars=1; q=plot.Series([1,2,3,4,5],[5,3,8,2,6],'n','#0000ff',kind='bar'); q.labels=True; q.fill=4; c.series=[q]; C.append(c)
    c=ch('Points '+('3-D' if v3 else '')); c.o.v3d=v3; c.o.legendpos=1; c.o.legwidth=40; q=plot.Series(range(12),[i*i%11 for i in range(12)],'Observed','#008000',kind='point'); q.pstyle=0; q.labels=True; q.lstyle=8; c.series=[q]; C.append(c)
im=QPixmap(1460,1240); im.fill('gray'); p=QPainter(im)
for i,c in enumerate(C): c.show(); pump(5); q=c.grab(); q.setDevicePixelRatio(1); p.drawPixmap((i%3)*486,(i//3)*306,q)
d=V.ChartOptions(w,C[1]); d.show(); pump(20); y=0
d.View3DBox.setChecked(True); d.LegendCheckBox.setChecked(True); d.AreaFillStyleBox.setCurrentIndex(7); d.LabelsVisibleBox.setChecked(True)
for i in range(4): d.PageControl1.setCurrentIndex(i); q=d.grab(); q.setDevicePixelRatio(1); p.drawPixmap(i*365,620,q)
for i in range(d.PageControl2.count()): d.PageControl2.setCurrentIndex(i); q=d.grab(); q.setDevicePixelRatio(1); p.drawPixmap(i*365,930,q) if i<4 else None
p.end(); im.save(str(OUT/'charts.png')); d.ok(); assert C[1].o.v3d and C[1].series[0].fill==7 and C[1].series[0].labels
c=C[0]; b,s=c.boxes[0]; QTest.mouseClick(c,Qt.LeftButton,Qt.NoModifier,b.center().toPoint()); assert not s.on; pump(10); print('chart ok',flush=True); os._exit(0)

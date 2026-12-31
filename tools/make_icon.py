"""draws the application icon (own design, not the EPA logo): python make_icon.py out.png size"""
import sys, os; os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtGui import *; from PySide6.QtCore import *
a=QGuiApplication([]); out,n=sys.argv[1],int(sys.argv[2]); im=QImage(n,n,QImage.Format_ARGB32); im.fill(0); p=QPainter(im); p.setRenderHint(QPainter.Antialiasing); p.scale(n/1024,n/1024); p.setPen(Qt.NoPen)
g=QLinearGradient(0,100,0,924); g.setColorAt(0,QColor('#4aa3df')); g.setColorAt(1,QColor('#1b4f8a')); p.setBrush(g); p.drawRoundedRect(100,100,824,824,185,185); p.setBrush(QColor('#ffffff'))
def drop(x,y,r): q=QPainterPath(QPointF(x,y-1.9*r)); q.cubicTo(x+.35*r,y-1.1*r,x+r,y-.65*r,x+r,y); q.arcTo(x-r,y-r,2*r,2*r,0,-180); q.cubicTo(x-r,y-.65*r,x-.35*r,y-1.1*r,x,y-1.9*r); p.drawPath(q)
drop(330,370,62); drop(512,330,74); drop(694,370,62)
c=QRectF(262,470,500,500); clip=QPainterPath(); clip.addRoundedRect(100,100,824,824,185,185); p.setClipPath(clip); p.setPen(QPen(QColor('#fff'),46)); p.setBrush(QColor('#173f6e')); p.drawEllipse(QPointF(512,690),180,180)
w=QPainterPath(); w.addEllipse(QPointF(512,690),157,157); p.setClipPath(w); p.setPen(Qt.NoPen); p.setBrush(QColor('#6fc3ef')); q=QPainterPath(QPointF(340,710)); q.cubicTo(420,660,470,760,540,710); q.cubicTo(600,670,640,720,690,700); q.lineTo(690,880); q.lineTo(340,880); q.closeSubpath(); p.drawPath(q); p.end(); im.save(out)

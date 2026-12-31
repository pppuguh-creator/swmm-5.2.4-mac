"""Render every converted dialog as an empty shell into contact sheets (layout check)."""
import sys,os,pathlib; R=pathlib.Path(__file__).parents[1]; sys.path.insert(0,str(R)); os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import *; from PySide6.QtGui import *
from swmmgui import dfm
a=QApplication([]); a.setStyle('Fusion'); a.setStyleSheet(dfm.QSS); names=[n for n in sys.argv[2:] or dfm.FORMS if dfm.FORMS[n]['p'].get('ClientWidth')]
out=pathlib.Path(sys.argv[1]); x=y=h=k=0; im=QPixmap(1500,1400); im.fill('gray'); p=QPainter(im)
for n in names:
    f=dfm.Form(None,n); f.ensurePolished(); g=f.grab(); g.setDevicePixelRatio(1)
    if x+g.width()>1500: x=0; y+=h+18; h=0
    if y+g.height()>1400: p.end(); im.save(str(out/f'forms{k}.png')); k+=1; im=QPixmap(1500,1400); im.fill('gray'); p=QPainter(im); x=y=h=0
    p.drawPixmap(x,y+14,g); p.setPen(QColor('yellow')); p.drawText(x+2,y+11,n); x+=g.width()+8; h=max(h,g.height())
p.end(); im.save(str(out/f'forms{k}.png')); print(k+1)

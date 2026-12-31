"""open and save windows"""
import sys, tempfile, os; sys.path.insert(0,__file__.rsplit('/',1)[0]); from gui import *
QApplication.setAttribute(Qt.AA_DontUseNativeDialogs)
a,w=app('m_full.inp'); D=tempfile.mkdtemp(); [open(f'{D}/{n}','w').write('x') for n in('drainage.inp','kota.inp','note.txt')]; F=dfm.FileDialog; got=[]
def act(name,png):
    def f():
        d=a.activeModalWidget(); d.grab().save(str(OUT/png)); e=d.findChild(QLineEdit,'fileNameEdit'); e.setText(name) if name else None; d.accept()
    QTimer.singleShot(700,f)
act('kota.inp','fd0.png'); r=F.getOpenFileName(w,'Open a Project',D,'Input files (*.inp);;All files (*)')[0]; assert os.path.realpath(r)==os.path.realpath(D+'/kota.inp'),r
act('baru','fd1.png'); r=F.getSaveFileName(w,'Save Project As',D+'/lama.inp','Input files (*.inp);;All files (*)')[0]; assert r.endswith('/baru.inp'),r
def msg(): b=a.activeModalWidget(); b.grab().save(str(OUT/'fd2.png')); b.button(QMessageBox.Cancel).click()
QTimer.singleShot(300,msg); w.changed=True; assert not w.can_close(); w.changed=False
print('files ok'); sys.stdout.flush(); os._exit(0)

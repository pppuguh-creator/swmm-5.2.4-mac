import sys, os
def no_tabs():
    """macOS may otherwise merge the property window into the main window as a tab"""
    if sys.platform!='darwin': return
    try:
        import ctypes as c; o=c.CDLL('/usr/lib/libobjc.A.dylib'); o.objc_getClass.restype=o.sel_registerName.restype=c.c_void_p; o.objc_getClass.argtypes=o.sel_registerName.argtypes=[c.c_char_p]
        c.CFUNCTYPE(None,c.c_void_p,c.c_void_p,c.c_bool)(('objc_msgSend',o))(o.objc_getClass(b'NSWindow'),o.sel_registerName(b'setAllowsAutomaticWindowTabbing:'),False)
    except (OSError,AttributeError): pass
def main():
    if len(sys.argv)>1 and sys.argv[1]=='--engine':
        from swmmgui import engine; sys.exit(engine.child(*sys.argv[2:5]))
    from PySide6.QtWidgets import QApplication; from PySide6.QtCore import QTimer, QEvent, Qt
    from swmmgui import dfm, mainwin
    class App(QApplication):
        win=None; pending=None; started=False
        def take(s):
            p,s.pending=s.pending,None
            if p and s.win.can_close(): s.win.open_file(os.path.abspath(p))
        def event(s,e):
            if e.type()==QEvent.FileOpen:
                s.pending=e.file()
                if s.started:
                    m=s.activeModalWidget()
                    if m and m.windowTitle()=='Welcome': m.reject(); m=None
                    if not m: QTimer.singleShot(0,s.take)
                return True
            return super().event(e)
    QApplication.setAttribute(Qt.AA_DontUseNativeMenuBar); QApplication.setAttribute(Qt.AA_DontUseNativeDialogs); a=App(sys.argv); a.setApplicationName(mainwin.APP); a.setStyle(dfm.WinStyle()); a.setPalette(mainwin.palette()); a.setStyleSheet(dfm.QSS); w=mainwin.MainWindow(); a.win=w; w.show()
    f=next((x for x in sys.argv[1:] if x.lower().endswith('.inp')),None)
    def start():
        a.started=True; a.pending=a.pending or f
        if a.pending: a.take()
        elif w.prefs.get('welcome',True): w.on_MnuWelcomeScreen()
    no_tabs(); QTimer.singleShot(400,start); sys.exit(a.exec())
if __name__=='__main__': main()

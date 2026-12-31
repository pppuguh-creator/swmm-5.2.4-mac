# PyInstaller recipe: pyinstaller --noconfirm --distpath <dist> --workpath <work> build_app/SWMM5Mac.spec
import os
R=os.path.abspath(os.path.join(SPECPATH,'..'))
a=Analysis([os.path.join(R,'main.py')],pathex=[R],binaries=[(os.path.join(R,'swmmgui/bin/libswmm5.dylib'),'swmmgui/bin')],datas=[(os.path.join(R,'swmmgui/res'),'swmmgui/res')],hiddenimports=['swmmgui.engine'],
 excludes=['tkinter','unittest','pydoc','numpy','PIL','PySide6.QtNetwork','PySide6.QtQml','PySide6.QtQuick','PySide6.QtOpenGL','PySide6.QtOpenGLWidgets','PySide6.QtDBus','PySide6.QtSql','PySide6.QtTest'])
DROP=('QtQml','QtQuick','QtVirtualKeyboard','QtNetwork','QtOpenGL','Qt3D','translations','platforms/libqminimal','platforms/libqoffscreen','networkinformation','tls/')
keep=lambda t:not any(d in t[0] for d in DROP)
a.binaries=[t for t in a.binaries if keep(t)]; a.datas=[t for t in a.datas if keep(t)]
e=EXE(PYZ(a.pure),a.scripts,[],exclude_binaries=True,name='SWMM5 Mac',console=False,argv_emulation=False)
c=COLLECT(e,a.binaries,a.datas,strip=False,upx=False,name='SWMM5 Mac')
app=BUNDLE(c,name='SWMM5 Mac.app',icon=os.path.join(SPECPATH,'appicon.icns'),bundle_identifier='local.swmm5mac',version='1.0.0',info_plist={'CFBundleShortVersionString':'1.0.0','NSHighResolutionCapable':True,'LSMinimumSystemVersion':'13.0','NSRequiresAquaSystemAppearance':True,'NSHumanReadableCopyright':'Independent interface for the public domain EPA SWMM 5.2.4 engine',
 'CFBundleDocumentTypes':[{'CFBundleTypeName':'SWMM project','CFBundleTypeExtensions':['inp'],'CFBundleTypeRole':'Editor','LSHandlerRank':'Alternate'}]})

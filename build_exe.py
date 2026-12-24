"""Build the one-folder Windows application from the project root."""
import sys,struct
from pathlib import Path
from features12 import VERSION
from PySide6.QtCore import QLibraryInfo
import PyInstaller.__main__
BASE=Path(__file__).resolve().parent
if sys.platform!='win32' or struct.calcsize('P')!=8:
    raise SystemExit('Run the EXE build on Windows 10/11 x64.')
translations=Path(QLibraryInfo.path(QLibraryInfo.TranslationsPath))
args=['--noconfirm','--clean','--onedir','--noupx','--contents-directory','_internal','--windowed','--name','Shadows way '+VERSION,
      '--icon',str(BASE/'assets/logo.ico'),'--add-data',str(BASE/'assets')+';assets',
      '--add-data',str(BASE/'languages')+';languages']
for lang in ('ru','uk','fr','de','zh_CN','hi','es','ja'):
    path=translations/f'qtbase_{lang}.qm'
    if path.is_file(): args.extend(['--add-data',str(path)+';qt_translations'])
    else: print(f'Warning: missing Qt native catalog for {lang}; some standard dialog labels may use English.')
PyInstaller.__main__.run(args+[str(BASE/'main.py')])

"""Compile Setup.exe on Windows using an installed Inno Setup 6.3+ compiler."""
import os,sys,shutil,subprocess,hashlib
from pathlib import Path
from features12 import VERSION
BASE=Path(__file__).resolve().parent
def main():
    if sys.platform!='win32':raise SystemExit('Build the installer on Windows.')
    binary=BASE/'dist'/f'Shadows way {VERSION}.exe'
    if not binary.is_file():raise SystemExit('Build the portable EXE first (build.bat).')
    candidates=[os.environ.get('ISCC_PATH'),shutil.which('ISCC.exe')]
    for root in (os.environ.get('ProgramFiles(x86)'),os.environ.get('ProgramFiles'),os.environ.get('LOCALAPPDATA')):
        if root:
            for folder in ('Inno Setup 6','Inno Setup 7','Programs/Inno Setup 6','Programs/Inno Setup 7'):
                candidates.append(str(Path(root)/folder/'ISCC.exe'))
    compiler=next((Path(p) for p in candidates if p and Path(p).is_file()),None)
    if compiler is None:raise SystemExit('Install Inno Setup 6.3+ from https://jrsoftware.org/isdl.php or set ISCC_PATH to ISCC.exe.')
    subprocess.run([str(compiler),f'/DAppVersion={VERSION}',str(BASE/'installer.iss')],cwd=BASE,check=True)
    output=BASE/'release'/f'Shadows_way_{VERSION}_Setup.exe'
    if not output.is_file():raise SystemExit('Installer output not found.')
    checks=[]
    for p in [binary,output]:
        with p.open('rb') as f:check=hashlib.file_digest(f,'sha256').hexdigest()
        checks.append(f'{check}  {p.name}')
    (output.parent/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n',encoding='utf-8')
    print('Installer:',output)
if __name__=='__main__':main()

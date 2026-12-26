"""Compile Setup.exe on Windows using an installed Inno Setup 6.3+ compiler."""
import os,sys,shutil,subprocess,json,re
from pathlib import Path
from features12 import VERSION
BASE=Path(__file__).resolve().parent
def main():
    if sys.platform!='win32':raise SystemExit('Build the installer on Windows.')
    from prepare_distribution import verify_bundle
    verify_bundle(BASE/'dist'/f'Shadows way {VERSION}')
    candidates=[os.environ.get('ISCC_PATH')]
    for root in (os.environ.get('ProgramFiles(x86)'),os.environ.get('ProgramFiles'),os.environ.get('LOCALAPPDATA')):
        if root:
            for folder in ('Inno Setup 6','Inno Setup 7','Programs/Inno Setup 6','Programs/Inno Setup 7'):
                candidates.append(str(Path(root)/folder/'ISCC.exe'))
    candidates.append(shutil.which('ISCC.exe'))
    compiler=next((Path(p) for p in candidates if p and Path(p).is_file()),None)
    if compiler is None:raise SystemExit('Install Inno Setup 6.3+ from https://jrsoftware.org/isdl.php or set ISCC_PATH to ISCC.exe.')
    from prepare_distribution import digest
    bundle=BASE/'dist'/f'Shadows way {VERSION}'
    info=bundle/'BUILD_INFO.json'
    record=json.loads(info.read_text(encoding='utf-8'))
    license_file=next((p for p in compiler.parent.iterdir() if p.is_file() and p.name.casefold() in ('license.txt','licence.txt','license')),None)
    if license_file:
        shutil.copyfile(license_file,bundle/'Licenses'/'InnoSetup-LICENSE.txt')
    version='See ISCC compiler log'
    try:
        env=dict(os.environ,SW_RELEASE_ISCC=str(compiler))
        result=subprocess.run(['powershell.exe','-NoProfile','-Command','(Get-Item -LiteralPath $env:SW_RELEASE_ISCC).VersionInfo.ProductVersion'],env=env,capture_output=True,text=True,check=True,timeout=20)
        reported=result.stdout.strip()
        if reported and reported!='0.0.0.0':version=reported
    except (OSError,subprocess.SubprocessError):pass
    if version=='See ISCC compiler log':
        # Some official ISCC binaries have a zeroed PE version resource.
        probe='[Setup]\nAppName=Version probe\nAppVersion=1\nDefaultDirName={tmp}\\VersionProbe\nUninstallable=no\nOutputDir=.\n'
        try:
            result=subprocess.run([str(compiler),'/O-','-'],input=probe,cwd=BASE,capture_output=True,text=True,timeout=20)
            match=re.search(r'Compiler engine version: Inno Setup ([\d.]+)',result.stdout)
            if match:version=match.group(1)
        except (OSError,subprocess.SubprocessError):pass
    record['installer_compiler']={'version':version,'sha256':digest(compiler),'license_file_copied':bool(license_file)}
    info.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    from external_runtime import validate_version
    minimum=validate_version(record['microsoft_runtime']['min_version'])
    defines=[f'/DRequiredVC{k}={v}' for k,v in zip(('Major','Minor','Build','Revision'),minimum)]
    subprocess.run([str(compiler),f'/DAppVersion={VERSION}',*defines,str(BASE/'installer.iss')],cwd=BASE,check=True)
    output=BASE/'release'/f'Shadows_way_{VERSION}_Setup.exe'
    if not output.is_file():raise SystemExit('Installer output not found.')
    print('Installer:',output)
if __name__=='__main__':main()

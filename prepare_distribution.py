"""Build release provenance, license materials and verified upstream Qt sources.

Run only after the one-folder build. No embedded one-file binary is accepted.
No upstream archive is executed or extracted wholesale. Source downloads are
pinned by independently published SHA-256 digests.
"""
from __future__ import annotations
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from features12 import VERSION
from external_runtime import remove_microsoft_runtime, runtime_files, validate_version
from native_notices import collect_native_notices

BASE = Path(__file__).resolve().parent
QT_VERSION = '6.12.1'
SOURCE_SPECS = (
    ('qt-everywhere-src-6.12.1.tar.xz',
     'https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz',
     'cedb7a6dd4aec5d1c9d03df46028a523c9a274869528a6f3041667f47d14966f', 444372928),
    ('pyside-setup-everywhere-src-6.12.1.tar.xz',
     'https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz',
     '0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300', 18260624),
)
RUNTIME_DISTS = ('PySide6-Essentials','shiboken6','openpyxl','et-xmlfile')
QT_MODULES = {n.casefold() for n in ('Qt6Core','Qt6Gui','Qt6Widgets','Qt6Network','Qt6Svg',
    'Qt6OpenGL','Qt6OpenGLWidgets','Qt6PrintSupport','Qt6DBus','Qt6Xml','Qt6Concurrent')}
REQUIRED_QT = {'qt6core','qt6gui','qt6widgets'}
QT_SOURCE_DIRS = {'qtbase','qtsvg','qtimageformats','qttranslations','qtshadertools'}

def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def download_source(spec, source_dir):
    name,url,expected,size=spec
    source_dir=Path(source_dir);source_dir.mkdir(parents=True,exist_ok=True)
    dest=source_dir/name
    if dest.is_file() and dest.stat().st_size==size and digest(dest)==expected:
        return dest
    temp=dest.with_suffix(dest.suffix+'.part')
    # Direct HTTPS mirrors are listed by Qt; every candidate is validated by the pinned hash.
    suffix=url.split('download.qt.io/',1)[-1]
    mirror_path=suffix.replace('official_releases/qt/','archive/qt/',1) if suffix.startswith('official_releases/qt/') else suffix
    candidates=(url,'https://qt.mirror.constant.com/'+mirror_path,'https://ftp.fau.de/qtproject/'+mirror_path)
    for attempt,candidate in enumerate(candidates):
        try:
            with urllib.request.urlopen(urllib.request.Request(candidate,headers={'User-Agent':'Shadows-way-build/1.2'}),timeout=90) as response, temp.open('wb') as output:
                if not response.geturl().startswith('https://'):
                    raise ValueError('Insecure download redirect')
                count=0;h=hashlib.sha256()
                while chunk:=response.read(1024*1024):
                    count+=len(chunk)
                    if count>size:raise ValueError('Source exceeds expected size: '+name)
                    h.update(chunk);output.write(chunk)
            if count!=size or h.hexdigest()!=expected:raise ValueError('Source digest/size mismatch: '+name)
            temp.replace(dest)
            return dest
        except (OSError,ValueError) as e:
            temp.unlink(missing_ok=True)
            if attempt==len(candidates)-1:raise
            print('Retrying source download:',name,str(e),flush=True);time.sleep(3)
    raise RuntimeError('Unreachable')

def notice_name(path):
    name=PurePosixPath(str(path).replace('\\','/')).name.lower()
    return name.startswith(('license','licence','copying','copyright','notice','thirdparty','third-party')) or name in ('qt_attribution.json','authors','authors.txt')

def safe_flat_name(name):
    short=re.sub(r'[^a-zA-Z0-9_.-]','_',PurePosixPath(name).name)[:120]
    return hashlib.sha256(name.encode('utf-8')).hexdigest()[:16]+'_'+short

def collect_source_notices(archive, output, qt_archive=False):
    """Extract only small regular license/attribution files; preserve original paths in index."""
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    index=[]
    with tarfile.open(archive,'r|xz') as tf:
        for entry in tf:
            path=PurePosixPath(entry.name)
            if not entry.isfile() or path.is_absolute() or '..' in path.parts or entry.size>2_000_000:continue
            pieces=path.parts
            if qt_archive and len(pieces)>2 and pieces[1] not in QT_SOURCE_DIRS and pieces[1]!='LICENSES':continue
            if not notice_name(str(path)) and 'LICENSES' not in pieces:continue
            data=tf.extractfile(entry)
            if data is None:continue
            target=output/safe_flat_name(entry.name)
            target.write_bytes(data.read())
            index.append({'upstream_path':entry.name,'file':target.name})
    if not index:raise RuntimeError('No notices extracted from '+str(archive))
    (output/'INDEX.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
    return index

def collect_dist_notices(dist, out):
    """Retain license and copyright files supplied by a wheel."""
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    index=[]
    for entry in dist.files or ():
        key=str(entry).replace('\\','/')
        parts=PurePosixPath(key).parts
        if '..' in parts or not parts:continue
        if not (notice_name(key) or 'licenses' in (p.lower() for p in parts)):continue
        file=Path(dist.locate_file(entry))
        if not file.is_file() or file.stat().st_size>2_000_000:continue
        target=out/safe_flat_name(key);shutil.copyfile(file,target)
        index.append({'upstream_path':key,'file':target.name})
    (out/'INDEX.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
    return index

def qt_modules(bundle):
    internal=Path(bundle)/'_internal'
    modules={p.stem.casefold() for p in internal.rglob('*.dll') if p.name.casefold().startswith('qt6')}
    if not REQUIRED_QT<=modules:raise ValueError('Qt DLLs missing: '+str(sorted(REQUIRED_QT-modules)))
    unexpected=modules-QT_MODULES
    if unexpected:raise ValueError('Additional Qt modules require license review: '+str(sorted(unexpected)))
    return sorted(modules)

def verify_bundle(bundle):
    bundle=Path(bundle)
    needed=(bundle/f'Shadows way {VERSION}.exe',bundle/'Licenses'/'LICENSE.md',
        bundle/'Licenses'/'THIRD_PARTY_NOTICES.md',bundle/'Licenses'/'REPLACING_QT.md',
        bundle/'Licenses'/'requirements-resolved.txt',bundle/'Licenses'/'Python-LICENSE.txt',
        bundle/'Licenses'/'LGPL-3.0.txt',bundle/'Licenses'/'GPL-3.0.txt',bundle/'BUILD_INFO.json',
        bundle/'START_HERE.txt',bundle/'Licenses'/'Native'/'INDEX.json')
    if not all(p.is_file() and p.stat().st_size>0 for p in needed):
        raise FileNotFoundError('Incomplete onedir bundle (binary, notices or manifest missing).')
    qt_modules(bundle)
    if runtime_files(bundle):raise ValueError('Microsoft Runtime DLLs must not be included in the release.')
    record=json.loads((bundle/'BUILD_INFO.json').read_text(encoding='utf-8'))
    validate_version(record.get('microsoft_runtime',{}).get('min_version'))
    native=json.loads((bundle/'Licenses'/'Native'/'INDEX.json').read_text(encoding='utf-8'))
    if not native.get('notices'):raise ValueError('Native notice index is empty.')
    for entry in native['notices']:
        file=bundle/'Licenses'/'Native'/entry['file']
        if not file.is_file() or digest(file)!=entry['sha256']:raise ValueError('Native notice missing or modified: '+entry['file'])

def prepare(root=BASE):
    from PySide6.QtCore import qVersion
    root=Path(root)
    if qVersion()!=QT_VERSION or any(md.version(p)!=QT_VERSION for p in ('PySide6-Essentials','shiboken6')):
        raise RuntimeError('Installed Qt/PySide differs from the verified source archive version.')
    bundle=root/'dist'/f'Shadows way {VERSION}'
    modules=qt_modules(bundle)
    sources=root/'release-sources'
    archives=[download_source(spec,sources) for spec in SOURCE_SPECS]
    notices=bundle/'Licenses';notices.mkdir(exist_ok=True)
    for name in ('LICENSE.md','THIRD_PARTY_NOTICES.md','REPLACING_QT.md'):
        shutil.copyfile(root/name,notices/name)
    python_license=next((p for p in (Path(sys.base_prefix)/'LICENSE.txt',Path(sys.base_prefix)/'LICENSE',Path(sys.prefix)/'LICENSE.txt') if p.is_file()),None)
    if python_license is None:raise FileNotFoundError('Python license file unavailable in the interpreter installation.')
    shutil.copyfile(python_license,notices/'Python-LICENSE.txt')
    qt_index=collect_source_notices(archives[0],notices/'Qt-source-notices',qt_archive=True)
    pyside_index=collect_source_notices(archives[1],notices/'PySide-source-notices')
    # The LGPLv3 requires the accompanying GPLv3 text as well.
    for needle,name in (('lgpl-3.0','LGPL-3.0.txt'),('gpl-3.0','GPL-3.0.txt')):
        hits=[(notices/'Qt-source-notices'/i['file']) for i in qt_index if PurePosixPath(i['upstream_path']).name.lower().startswith(needle)]
        if not hits:raise RuntimeError('Full license text not found: '+needle)
        shutil.copyfile(hits[0],notices/name)
    packages={}
    for pkg in (*RUNTIME_DISTS,'pyinstaller'):
        dist=md.distribution(pkg)
        files=collect_dist_notices(dist,notices/'Packages'/pkg)
        if pkg in ('openpyxl','et-xmlfile') and not files:
            raise RuntimeError('MIT notice missing for '+pkg)
        packages[pkg]={'version':dist.version,'license':dist.metadata.get('License-Expression') or dist.metadata.get('License',''),'notice_count':len(files)}
    freeze=subprocess.check_output([sys.executable,'-m','pip','freeze','--all'],encoding='utf-8')
    (notices/'requirements-resolved.txt').write_text(freeze,encoding='utf-8')
    native=collect_native_notices(bundle)
    runtime=remove_microsoft_runtime(bundle)
    # Inventory hashes of all compiled DLLs and PYDs (including non-Qt), for review.
    binary_files=[{'path':p.relative_to(bundle).as_posix(),'sha256':digest(p)} for p in sorted(bundle.rglob('*')) if p.is_file() and p.suffix.lower() in ('.dll','.pyd','.exe')]
    manifest={'version':VERSION,'python':sys.version,'qt':QT_VERSION,'packages':packages,
        'qt_modules':modules,'binary_files':binary_files,'microsoft_runtime':runtime,'native_notices':native,'source_archives':[{'name':s[0],'url':s[1],'sha256':s[2]} for s in SOURCE_SPECS],
        'commit':os.getenv('GITHUB_SHA','local'),'notice':'Inventory for review; not a legal compliance certification.'}
    (bundle/'BUILD_INFO.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (sources/'SOURCE_SHA256SUMS.txt').write_text(''.join(f'{s[2]}  {s[0]}\n' for s in SOURCE_SPECS),encoding='ascii',newline='\n')
    verify_bundle(bundle)
    print('Verified distribution layout and pinned source downloads:',bundle)
if __name__=='__main__':prepare()

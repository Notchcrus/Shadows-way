"""Build portable ZIP and stage setup, documentation and checksums."""
import hashlib
import shutil
import zipfile
from pathlib import Path
from features12 import VERSION, version_tuple
from prepare_distribution import verify_bundle, SOURCE_SPECS, digest

def verify_tag(tag):
    if tag != 'v' + VERSION:
        raise ValueError(f'Expected tag v{VERSION}; got {tag!r}')
    version_tuple(tag)

def stage(root, specs=SOURCE_SPECS):
    root=Path(root)
    out=root/'release-assets'
    bundle=root/'dist'/f'Shadows way {VERSION}'
    verify_bundle(bundle)
    setup=root/'release'/f'Shadows_way_{VERSION}_Setup.exe'
    if not setup.is_file() or setup.stat().st_size<=0:
        raise FileNotFoundError('Installer missing')
    # Never stage a binary intended for publication without the pinned corresponding source files.
    for name,_,expected,size in specs:
        path=root/'release-sources'/name
        if not path.is_file() or path.stat().st_size!=size or digest(path)!=expected:
            raise ValueError('Missing or invalid source archive: '+name)
    out.mkdir(exist_ok=True)
    portable=out/f'Shadows_way_{VERSION}_Portable.zip'
    with zipfile.ZipFile(portable,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(bundle.rglob('*')):
            if path.is_file():
                z.write(path,Path(bundle.name)/path.relative_to(bundle))
    with zipfile.ZipFile(portable) as z:
        if z.testzip() is not None:raise RuntimeError('Portable ZIP verification failed')
    shutil.copyfile(setup,out/setup.name)
    shutil.copyfile(bundle/'BUILD_INFO.json',out/'BUILD_INFO.json')
    shutil.copyfile(bundle/'Licenses'/'requirements-resolved.txt',out/'requirements-resolved.txt')
    names=[portable.name,setup.name,'BUILD_INFO.json','requirements-resolved.txt']
    (out/'SHA256SUMS.txt').write_text(''.join(f'{digest(out/n)}  {n}\n' for n in names),encoding='ascii',newline='\n')
    return out

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--tag',help='Validate a publishing tag before building')
    args=parser.parse_args()
    if args.tag is not None:verify_tag(args.tag)
    else:print(stage(Path(__file__).resolve().parent))

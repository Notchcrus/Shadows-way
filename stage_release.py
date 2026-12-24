"""Stage release files with GitHub-friendly filenames and matching SHA-256 sums."""
import hashlib
import shutil
from pathlib import Path
from features12 import VERSION, version_tuple

def verify_tag(tag):
    if tag != 'v' + VERSION:
        raise ValueError(f'Expected tag v{VERSION}; got {tag!r}')
    version_tuple(tag)

def stage(root):
    root = Path(root)
    out = root / 'release-assets'
    pairs = [
        (root / 'dist' / f'Shadows way {VERSION}.exe', f'Shadows_way_{VERSION}_Portable.exe'),
        (root / 'release' / f'Shadows_way_{VERSION}_Setup.exe', f'Shadows_way_{VERSION}_Setup.exe'),
    ]
    if not all(p.is_file() and p.stat().st_size > 0 for p, _ in pairs):
        raise FileNotFoundError('Both compiled executables are required')
    out.mkdir(exist_ok=True)
    lines = []
    for src, name in pairs:
        dst = out / name
        shutil.copyfile(src, dst)
        with dst.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        lines.append(f'{digest}  {name}')
    (out / 'SHA256SUMS.txt').write_text('\n'.join(lines) + '\n', encoding='ascii', newline='\n')
    return out

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--tag', help='Validate a publishing tag before building')
    args = parser.parse_args()
    if args.tag is not None:
        verify_tag(args.tag)
    else:
        print(stage(Path(__file__).resolve().parent))

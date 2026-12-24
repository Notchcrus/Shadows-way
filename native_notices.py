"""Collect additional upstream notices for native libraries observed in the bundle."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser

class NoticeHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = None
    def handle_starttag(self, tag, attrs):
        if self.skip:
            return
        if tag in ('script', 'style', 'head'):
            self.skip = tag
        elif tag in ('br','p','div','pre','li','h1','h2','h3','h4','section','tr'):
            self.parts.append('\n')
    def handle_endtag(self, tag):
        if self.skip == tag:
            self.skip = None
        elif not self.skip and tag in ('p','div','pre','li','h1','h2','h3','h4','section','tr'):
            self.parts.append('\n')
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)
    def result(self):
        return re.sub(r'\n{3,}', '\n\n', ''.join(self.parts)).strip() + '\n'

def fetch_notice(urls, target, markers, html=False, optional=False):
    """Download text only; bound size, reject insecure redirects, record actual provenance."""
    if isinstance(urls, str):
        urls = [urls]
    error = None
    for url in urls:
        for attempt in range(2):
            try:
                request = urllib.request.Request(url, headers={'User-Agent':'Shadows-way-build/1.2'})
                with urllib.request.urlopen(request, timeout=45) as response:
                    actual = response.geturl()
                    if not actual.startswith('https://'):
                        raise ValueError('Insecure notice redirect')
                    raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise ValueError('Notice exceeds size limit')
                content = raw.decode('utf-8-sig')
                if html:
                    parser = NoticeHTML()
                    parser.feed(content)
                    content = parser.result()
                elif content.lstrip().lower().startswith(('<html', '<!doctype html')):
                    raise ValueError('Expected plain text notice')
                if not all(marker.casefold() in content.casefold() for marker in markers):
                    raise ValueError('Expected notice text not found: ' + url)
                target.write_bytes(content.encode('utf-8') if html else raw)
                return {'file': target.name, 'url': actual, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    error = exc
                    break
                error = exc
            except (OSError, ValueError, UnicodeError) as exc:
                error = exc
            if attempt == 0:
                time.sleep(2)
    if optional and isinstance(error, urllib.error.HTTPError) and error.code == 404:
        return None
    raise RuntimeError('Cannot obtain required upstream notice: ' + ', '.join(urls)) from error

def parse_openssl_version(value):
    match = re.search(r'\bOpenSSL (3\.\d+\.\d+)\b', value)
    if not match:
        raise ValueError('Unexpected OpenSSL version: ' + value)
    return match.group(1)

def openssl_version(path):
    # Separate process for each trusted build-time library, avoiding name collisions.
    probe = ('import ctypes,os,sys; '
             'directory=os.add_dll_directory(os.path.dirname(sys.argv[1])); '
             'lib=ctypes.CDLL(sys.argv[1]); '
             'func=lib.OpenSSL_version; func.argtypes=[ctypes.c_int]; '
             'func.restype=ctypes.c_char_p; print(func(0).decode("ascii"))')
    value = subprocess.check_output([sys.executable, '-I', '-c', probe, str(path.resolve())],
                                    encoding='utf-8', timeout=30)
    return parse_openssl_version(value)

def collect_native_notices(bundle):
    bundle = Path(bundle)
    out = bundle/'Licenses'/'Native'
    out.mkdir(parents=True, exist_ok=True)
    records = []
    binaries = {}
    crypto = sorted(p for p in (bundle/'_internal').rglob('*')
                    if p.is_file() and re.fullmatch(r'libcrypto-3(?:-x64)?\.dll', p.name, re.I))
    for path in crypto:
        version = openssl_version(path)
        binaries[path.relative_to(bundle).as_posix()] = version
    for version in sorted(set(binaries.values())):
        base = f'https://raw.githubusercontent.com/openssl/openssl/openssl-{version}/'
        records.append(fetch_notice(base+'LICENSE.txt', out/f'OpenSSL-{version}-LICENSE.txt',
                                    ('Apache License','Version 2.0')))
        for name in ('NOTICE', 'NOTICE.txt'):
            result = fetch_notice(base+name, out/f'OpenSSL-{version}-{name}', ('OpenSSL',), optional=True)
            if result:
                records.append(result)
    if not crypto and any(p.name.lower().startswith('libssl-3') for p in bundle.rglob('*.dll')):
        raise RuntimeError('OpenSSL SSL library found without matching crypto library.')
    if any(p.name.casefold() == 'opengl32sw.dll' for p in bundle.rglob('*.dll')):
        records.append(fetch_notice('https://doc.qt.io/qt-6/qt-attribution-llvmpipe.html',
                        out/'Mesa-Qt-attribution.txt',
                        ('Mesa llvmpipe','Brian Paul','Permission is hereby granted','Boost Software License'), html=True))
    ver = '.'.join(map(str, sys.version_info[:3]))
    # Preserve the version-specific documentation source when available; use the
    # branch's current official documentation only as a clearly recorded fallback.
    try:
        entry = fetch_notice(f'https://raw.githubusercontent.com/python/cpython/v{ver}/Doc/license.rst',
                            out/'CPython-incorporated-notices.txt', ('Licenses and Acknowledgements','zlib','expat'))
    except RuntimeError:
        entry = fetch_notice([f'https://docs.python.org/release/{ver}/license.html',
                              f'https://docs.python.org/{sys.version_info.major}.{sys.version_info.minor}/license.html'],
                             out/'CPython-incorporated-notices.txt',
                             ('Licenses and Acknowledgements','zlib','expat'), html=True)
    records.append(entry)
    index = {'notices':records, 'openssl_crypto_versions':binaries,
             'notes':'Mesa attribution from Qt official documentation; exact Mesa binary version not established. CPython documentation is supplemental, not an exhaustive native inventory.'}
    (out/'INDEX.json').write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding='utf-8')
    return index

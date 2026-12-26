"""Use the official system-installed x64 Visual C++ v14 runtime, not app-local DLLs."""
import hashlib
from features12 import VERSION
import re
from pathlib import Path

MSVC = re.compile(r'(?:msvcp140(?:_[0-9]+|_atomic_wait|_codecvt_ids)?|vcruntime140(?:_[0-9]+|_threads)?|concrt140|vcomp140|vccorlib140)\.dll', re.I)
DOWNLOAD_PAGE = 'https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist'
DOWNLOAD_X64 = 'https://aka.ms/vc14/vc_redist.x64.exe'

def is_microsoft_runtime(name):
    name = name.casefold()
    return (bool(MSVC.fullmatch(name)) or name in ('ucrtbase.dll', 'msvcp_win.dll') or
            (name.endswith('.dll') and name.startswith(('api-ms-win-core-', 'api-ms-win-crt-'))))

def runtime_files(bundle):
    return sorted(p for p in Path(bundle).rglob('*') if p.is_file() and is_microsoft_runtime(p.name))

def read_pe_version(path):
    import pefile  # installed with PyInstaller on Windows
    pe = pefile.PE(str(path), fast_load=True)
    try:
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_RESOURCE']])
        v = pe.VS_FIXEDFILEINFO[0]
        return (v.FileVersionMS >> 16, v.FileVersionMS & 65535,
                v.FileVersionLS >> 16, v.FileVersionLS & 65535)
    finally:
        pe.close()

def validate_version(version):
    if (not isinstance(version, (list, tuple)) or len(version) != 4 or
        any(type(n) is not int or not 0 <= n <= 65535 for n in version) or version[0] != 14):
        raise ValueError('Invalid Visual C++ v14 minimum version: ' + repr(version))
    return tuple(version)

def remove_microsoft_runtime(bundle, version_reader=read_pe_version):
    bundle = Path(bundle)
    removed = []
    versions = []
    paths = runtime_files(bundle)
    for path in paths:
        item = {'path': path.relative_to(bundle).as_posix(), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        if MSVC.fullmatch(path.name):
            version = validate_version(version_reader(path))
            versions.append(version)
            item['version'] = list(version)
        removed.append(item)
    if not versions:
        raise ValueError('No app-local VC v14 libraries to establish minimum version; run a fresh onedir build.')
    # Read and validate all versions before removing any DLL.
    for path in paths:
        path.unlink()
    minimum = max(versions)
    version_text = '.'.join(map(str, minimum))
    (bundle/'START_HERE.txt').write_text(
        f'Shadows way {VERSION} — Windows 10/11 x64\n\n'
        f'Extract the entire Portable ZIP into a NEW folder. Keep the EXE, _internal and Licenses together.\n'
        f'Python is not required. Microsoft Visual C++ Redistributable x64 v{version_text} or newer is required.\n'
        f'If the app cannot start, install the official x64 runtime and retry:\n{DOWNLOAD_PAGE}\n{DOWNLOAD_X64}\n\n'
        f'Распакуйте ZIP полностью в НОВУЮ папку. Не разделяйте EXE, _internal и Licenses.\n'
        f'Python не требуется. Требуется Microsoft Visual C++ Redistributable x64 версии {version_text} или новее.\n'
        f'Если программа не запускается, установите официальный компонент Microsoft по ссылке выше.\n',
        encoding='utf-8-sig')
    return {'min_version': list(minimum), 'download_url': DOWNLOAD_PAGE, 'download_x64': DOWNLOAD_X64,
            'windows_inbox_ucrt': True, 'removed': removed}

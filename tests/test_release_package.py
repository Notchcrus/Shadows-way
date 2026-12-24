import hashlib
import json
import struct
import tempfile
import tarfile
import io
import zipfile
import unittest
from pathlib import Path
from unittest.mock import patch
import settings
from features12 import OFFICIAL_REPOSITORY, VERSION, check_release
from stage_release import stage, verify_tag
from prepare_distribution import collect_source_notices, download_source, qt_modules

class ReleasePackageTests(unittest.TestCase):
    def test_official_repository_migrates(self):
        self.assertEqual(OFFICIAL_REPOSITORY, 'Notchcrus/Shadows-way')
        self.assertEqual(settings.fresh()['update_repo'], OFFICIAL_REPOSITORY)
        self.assertFalse(settings.fresh()['update_auto'])
        with tempfile.TemporaryDirectory() as d, patch.object(settings, 'PATH', Path(d)/'settings.json'):
            for old in ('', None, 'https://invalid.example/Repo'):
                settings.PATH.write_text(json.dumps({'update_repo': old, 'update_auto': True}))
                cfg = settings.load()
                self.assertEqual(cfg['update_repo'], OFFICIAL_REPOSITORY)
                self.assertTrue(cfg['update_auto'])
            settings.PATH.write_text(json.dumps({'update_repo': 'Other/Explicit'}))
            self.assertEqual(settings.load()['update_repo'], 'Other/Explicit')

    def test_release_tag(self):
        verify_tag('v'+VERSION)
        for tag in (VERSION, 'v999.0', 'v'+VERSION+'-beta'):
            with self.assertRaises(ValueError):
                verify_tag(tag)

    def make_bundle(self, root):
        bundle=root/'dist'/f'Shadows way {VERSION}'
        (bundle/'_internal'/'PySide6').mkdir(parents=True)
        for dll in ('Qt6Core.dll','Qt6Gui.dll','Qt6Widgets.dll'):
            (bundle/'_internal'/'PySide6'/dll).write_bytes(b'fake-test-dll')
        (bundle/f'Shadows way {VERSION}.exe').write_bytes(b'fake-test-portable')
        (bundle/'Licenses').mkdir()
        for name in ('LICENSE.md','THIRD_PARTY_NOTICES.md','REPLACING_QT.md','requirements-resolved.txt','Python-LICENSE.txt','LGPL-3.0.txt','GPL-3.0.txt'):
            (bundle/'Licenses'/name).write_text('test notice',encoding='utf-8')
        (bundle/'BUILD_INFO.json').write_text('{}',encoding='utf-8')
        return bundle

    def test_stage_and_checksums(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(FileNotFoundError):stage(root)
            self.make_bundle(root)
            (root/'release').mkdir()
            (root/'release'/f'Shadows_way_{VERSION}_Setup.exe').write_bytes(b'fake-test-setup')
            (root/'release-sources').mkdir()
            source=b'fake test source'
            spec=('source.tar.xz','https://example.invalid/source',hashlib.sha256(source).hexdigest(),len(source))
            with self.assertRaises(ValueError):stage(root,(spec,))
            (root/'release-sources'/spec[0]).write_bytes(source)
            target=stage(root,(spec,))
            files={p.name for p in target.iterdir()}
            self.assertEqual(files,{f'Shadows_way_{VERSION}_Portable.zip',f'Shadows_way_{VERSION}_Setup.exe','SHA256SUMS.txt','BUILD_INFO.json','requirements-resolved.txt'})
            for line in (target/'SHA256SUMS.txt').read_text(encoding='ascii').splitlines():
                checksum,name=line.split('  ',1)
                self.assertEqual(hashlib.sha256((target/name).read_bytes()).hexdigest(),checksum)
            with zipfile.ZipFile(target/f'Shadows_way_{VERSION}_Portable.zip') as z:
                self.assertIsNone(z.testzip())
                self.assertIn(f'Shadows way {VERSION}/_internal/PySide6/Qt6Core.dll',z.namelist())
                self.assertIn(f'Shadows way {VERSION}/Licenses/LGPL-3.0.txt',z.namelist())

    def test_reject_extra_qt_modules(self):
        with tempfile.TemporaryDirectory() as d:
            bundle=self.make_bundle(Path(d))
            self.assertIn('qt6core',qt_modules(bundle))
            (bundle/'_internal'/'PySide6'/'Qt6WebEngineCore.dll').write_bytes(b'test')
            with self.assertRaises(ValueError):qt_modules(bundle)

    def test_upstream_license_extraction(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);archive=root/'src.tar.xz'
            with tarfile.open(archive,'w:xz') as tf:
                for name in ('qt-root/qtbase/LICENSES/LGPL-3.0-only.txt','qt-root/qtbase/LICENSES/GPL-3.0-only.txt','qt-root/unneeded/LICENSE.txt','../LICENSE.txt'):
                    content=b'license text'
                    info=tarfile.TarInfo(name);info.size=len(content)
                    tf.addfile(info,io.BytesIO(content))
            index=collect_source_notices(archive,root/'out',qt_archive=True)
            self.assertEqual(len(index),2)
            self.assertTrue(all((root/'out'/i['file']).read_bytes()==b'license text' for i in index))

    def test_cached_source_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);contents=b'cache-test'
            (root/'source.tar.xz').write_bytes(contents)
            spec=('source.tar.xz','https://example.invalid/source',hashlib.sha256(contents).hexdigest(),len(contents))
            self.assertEqual(download_source(spec,root),root/'source.tar.xz')

    def test_icon_sizes(self):
        path = Path(__file__).resolve().parents[1]/'assets/logo.ico'
        raw = path.read_bytes()
        self.assertEqual(struct.unpack_from('<HHH', raw), (0,1,7))
        dims = set()
        for offset in range(6,6+16*7,16):
            w,h,_,_,_,_,size,start = struct.unpack_from('<BBBBHHII',raw,offset)
            dims.add((w or 256,h or 256))
            self.assertLessEqual(start+size,len(raw))
        self.assertEqual(dims,{(n,n) for n in (16,24,32,48,64,128,256)})

if __name__ == '__main__': unittest.main()

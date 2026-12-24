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
from prepare_distribution import collect_source_notices, download_source, qt_modules, verify_bundle
from external_runtime import remove_microsoft_runtime, runtime_files
from native_notices import NoticeHTML, parse_openssl_version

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
        (bundle/'START_HERE.txt').write_text('test',encoding='utf-8')
        native=bundle/'Licenses'/'Native'; native.mkdir()
        (native/'test.txt').write_bytes(b'notice')
        (native/'INDEX.json').write_text(json.dumps({'notices':[{'file':'test.txt','sha256':hashlib.sha256(b'notice').hexdigest()}]}),encoding='utf-8')
        (bundle/'BUILD_INFO.json').write_text(json.dumps({'microsoft_runtime':{'min_version':[14,40,0,0]}}),encoding='utf-8')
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

    def test_external_runtime(self):
        with tempfile.TemporaryDirectory() as d:
            bundle=self.make_bundle(Path(d)); internal=bundle/'_internal'
            (internal/'VCRUNTIME140.dll').write_bytes(b'older')
            (internal/'PySide6'/'msvcp140_2.DLL').write_bytes(b'newer')
            (internal/'api-ms-win-crt-heap-l1-1-0.dll').write_bytes(b'ucrt')
            (internal/'ucrtbase.dll').write_bytes(b'ucrt')
            (internal/'libcrypto-3.dll').write_bytes(b'openssl')
            with self.assertRaises(ValueError):verify_bundle(bundle)
            result=remove_microsoft_runtime(bundle,lambda p:(14,42,1,0) if p.name.lower().startswith('msvcp') else (14,40,9,0))
            self.assertEqual(result['min_version'],[14,42,1,0])
            self.assertEqual(len(result['removed']),4)
            self.assertFalse(runtime_files(bundle))
            self.assertTrue((internal/'libcrypto-3.dll').is_file())
            self.assertTrue((internal/'PySide6'/'Qt6Core.dll').is_file())
            self.assertIn('14.42.1.0',(bundle/'START_HERE.txt').read_text(encoding='utf-8-sig'))
            verify_bundle(bundle)
            with self.assertRaises(ValueError):remove_microsoft_runtime(bundle)

    def test_runtime_failure_does_not_remove_files(self):
        with tempfile.TemporaryDirectory() as d:
            bundle=self.make_bundle(Path(d))
            p=bundle/'_internal'/'vcruntime140.dll';p.write_bytes(b'test')
            with self.assertRaises(ValueError):remove_microsoft_runtime(bundle,lambda _: (0,0,0,0))
            self.assertTrue(p.is_file())

    def test_native_notice_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            bundle=self.make_bundle(Path(d))
            verify_bundle(bundle)
            (bundle/'Licenses'/'Native'/'test.txt').write_bytes(b'changed')
            with self.assertRaises(ValueError):verify_bundle(bundle)

    def test_notice_parser(self):
        parser=NoticeHTML()
        parser.feed('<head>ignore</head><p>Copyright A &amp; B</p><pre>License\ntext</pre><script>ignore</script>')
        self.assertIn('Copyright A & B',parser.result())
        self.assertIn('License\ntext',parser.result())
        self.assertNotIn('ignore',parser.result())
        self.assertEqual(parse_openssl_version('OpenSSL 3.4.1 11 Feb 2025'),'3.4.1')
        with self.assertRaises(ValueError):parse_openssl_version('unknown')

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

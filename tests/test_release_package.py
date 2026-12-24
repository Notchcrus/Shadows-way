import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import settings
from features12 import OFFICIAL_REPOSITORY, VERSION, check_release
from stage_release import stage, verify_tag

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

    def test_stage_and_checksums(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(FileNotFoundError):
                stage(root)
            (root/'dist').mkdir(); (root/'release').mkdir()
            (root/'dist'/f'Shadows way {VERSION}.exe').write_bytes(b'fake-test-portable')
            (root/'release'/f'Shadows_way_{VERSION}_Setup.exe').write_bytes(b'fake-test-setup')
            target = stage(root)
            files = {p.name for p in target.iterdir()}
            self.assertEqual(files, {f'Shadows_way_{VERSION}_Portable.exe', f'Shadows_way_{VERSION}_Setup.exe', 'SHA256SUMS.txt'})
            for line in (target/'SHA256SUMS.txt').read_text().splitlines():
                checksum, name = line.split('  ', 1)
                self.assertEqual(hashlib.sha256((target/name).read_bytes()).hexdigest(), checksum)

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

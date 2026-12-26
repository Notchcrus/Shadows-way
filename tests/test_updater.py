import hashlib
import io
import tempfile
import threading
import unittest
from pathlib import Path

from features12 import OFFICIAL_REPOSITORY, parse_release
from updater import download_release


class UpdateDownloadTests(unittest.TestCase):
    def setUp(self):
        self.name = 'Shadows_way_1.3_Setup.exe'
        self.portable = 'Shadows_way_1.3_Portable.zip'
        self.payload = b'example installer'
        self.zip_data = b'example portable'
        self.base = f'https://github.com/{OFFICIAL_REPOSITORY}/releases/download/v1.3/'
        checksum = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name, data in
                           ((self.name, self.payload), (self.portable, self.zip_data))).encode('ascii')
        self.files = {self.name: self.payload, self.portable: self.zip_data, 'SHA256SUMS.txt': checksum}
        self.release = parse_release({'tag_name': 'v1.3', 'draft': False, 'prerelease': False,
            'assets': [{'name': name, 'size': len(data), 'browser_download_url': self.base+name}
                       for name, data in self.files.items()]}, OFFICIAL_REPOSITORY)
        self.cancel = threading.Event()

    def opener(self, request, timeout):
        url = request.full_url
        self.assertTrue(url.startswith(self.base))
        response = io.BytesIO(self.files[url.removeprefix(self.base)])
        response.geturl = lambda: url
        return response

    def test_download_both_packages(self):
        for portable, expected in ((False, self.payload), (True, self.zip_data)):
            with tempfile.TemporaryDirectory() as root:
                progress = []
                path = download_release(self.release, portable, root, lambda n,total: progress.append((n,total)), self.cancel, self.opener)
                self.assertEqual(path.read_bytes(), expected)
                self.assertEqual(path.name, self.portable if portable else self.name)
                self.assertEqual(progress[-1], (len(expected),len(expected)))
                self.assertFalse(list(Path(root).rglob('*.part')))

    def test_bad_checksum_and_cancel_remove_partial(self):
        self.files[self.name] = b'X' * len(self.payload)
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                download_release(self.release, False, root, lambda *_: None, self.cancel, self.opener)
            self.assertEqual(list(Path(root).iterdir()), [])
            with self.assertRaises(InterruptedError):
                download_release(self.release, False, root, lambda *_: self.cancel.set(), self.cancel, self.opener)
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_missing_asset_or_mismatched_repo(self):
        with tempfile.TemporaryDirectory() as root:
            for release in (dict(self.release, assets={}), dict(self.release, repo='Other/Repo')):
                with self.assertRaises(ValueError):
                    download_release(release, False, root, lambda *_: None, self.cancel, self.opener)
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_asset_url_is_derived_from_repository_and_tag(self):
        repo=OFFICIAL_REPOSITORY.lower()
        data={'tag_name':'v1.3','draft':False,'prerelease':False,'assets':[
            {'name':self.name,'size':len(self.payload),'browser_download_url':'https://example.org/installer.exe'}]}
        release=parse_release(data,repo)
        self.assertEqual(release['assets'][self.name]['url'],
                         f'https://github.com/{repo}/releases/download/v1.3/{self.name}')


if __name__ == '__main__':
    unittest.main()

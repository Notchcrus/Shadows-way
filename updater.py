"""Download and verify the published Windows release package."""
import hashlib
import re
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

from features12 import VERSION, normalize_repo, version_tuple


def validate_download_url(url):
    parts = urlsplit(url)
    if (parts.scheme != 'https' or parts.netloc not in
            ('github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com')):
        raise ValueError('Unexpected release download host')


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_download_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_release(result, portable, destination, progress, cancel, opener=None):
    repo = normalize_repo(result['repo'])
    if not repo:
        raise ValueError('Update repository is missing')
    if version_tuple(result['tag']) <= version_tuple(VERSION):
        raise ValueError('The release is not newer than the installed version')
    version = result['tag'].lstrip('vV')
    suffix = 'Portable.zip' if portable else 'Setup.exe'
    name = f'Shadows_way_{version}_{suffix}'
    assets = result['assets']
    if name not in assets or 'SHA256SUMS.txt' not in assets:
        raise ValueError('Release package or checksums are missing')
    package, checksums = assets[name], assets['SHA256SUMS.txt']
    base = f'https://github.com/{repo}/releases/download/{quote(result["tag"],safe="")}/'
    if package['url'] != base+name or checksums['url'] != base+'SHA256SUMS.txt':
        raise ValueError('Unexpected package download URL')
    if checksums['size'] > 65536:
        raise ValueError('Unexpected checksum file size')
    opener = opener or urllib.request.build_opener(ReleaseRedirect()).open

    def open_asset(asset):
        validate_download_url(asset['url'])
        request = urllib.request.Request(asset['url'], headers={'User-Agent': f'Shadows-way/{VERSION}'})
        response = opener(request, timeout=20)
        try:
            validate_download_url(response.geturl())
        except Exception:
            response.close()
            raise
        return response

    def check_cancel():
        if cancel.is_set():
            raise InterruptedError('Download canceled')

    check_cancel()
    with open_asset(checksums) as response:
        checksum_data = response.read(65537)
    if len(checksum_data) != checksums['size']:
        raise ValueError('Checksum file size mismatch')
    expected = []
    for line in checksum_data.decode('ascii').splitlines():
        match = re.fullmatch(r'([0-9a-fA-F]{64}) [ *](.+)', line)
        if match and match.group(2) == name:
            expected.append(match.group(1).lower())
    if len(expected) != 1:
        raise ValueError('Package checksum missing or ambiguous')

    check_cancel()
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='Shadows-way-', dir=destination))
    partial = folder / (name + '.part')
    final = folder / name
    try:
        digest = hashlib.sha256()
        received = 0
        total = package['size']
        progress(0, total)
        with open_asset(package) as response, partial.open('wb') as output:
            while True:
                check_cancel()
                chunk = response.read(256 * 1024)
                if not chunk:
                    break
                received += len(chunk)
                if received > total:
                    raise ValueError('Package exceeds its published size')
                digest.update(chunk)
                output.write(chunk)
                progress(received, total)
        check_cancel()
        if received != total or digest.hexdigest() != expected[0]:
            raise ValueError('Package SHA-256 or size verification failed')
        partial.rename(final)
        return final
    except BaseException:
        partial.unlink(missing_ok=True)
        folder.rmdir()
        raise

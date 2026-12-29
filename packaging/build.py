"""Build the per-user Windows x64 installer with NSIS 3."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip'
# Published at https://www.python.org/downloads/release/python-31411/
SHA256 = '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
OUTPUT = 'OpenDev-Studio-0.4.0-preview.1-x64.exe'


def build():
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        archive = stage / 'python.zip'
        if len(sys.argv) > 1:
            archive = Path(sys.argv[1])
        else:
            with urlopen(URL, timeout=120) as response:
                archive.write_bytes(response.read())
        if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
            raise SystemExit('Unexpected Python runtime checksum')
        files = stage / 'app'
        with zipfile.ZipFile(archive) as runtime:
            runtime.extractall(files)
        for name in ('studio.py','workspace.py','index.html','LICENSE','README.md'):
            (files/name).write_bytes((ROOT/name).read_bytes())
        # Only remove files this installer shipped.
        (stage/'remove.nsh').write_text(''.join(
            f'Delete "$INSTDIR\\app\\{p.name}"\n' for p in sorted(files.iterdir())))
        (stage/'setup.nsi').write_bytes((ROOT/'packaging/setup.nsi').read_bytes())
        subprocess.run([os.environ.get('MAKENSIS','makensis'),'setup.nsi'],cwd=stage,check=True)
        exe = (stage/'studio.exe').read_bytes()
        if not exe.startswith(b'MZ'):
            raise SystemExit('Invalid Windows binary')
        (dist/OUTPUT).write_bytes(exe)
        (dist/'SHA256SUMS.txt').write_text(hashlib.sha256(exe).hexdigest()+'  '+OUTPUT+'\n')


if __name__ == '__main__':
    build()

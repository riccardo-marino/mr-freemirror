"""Fresh Windows x64 installation. No administrator privileges or system changes."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

BASE = 'https://github.com/freenet/freenet-core/releases/download/v1.0.2/'
SRC = Path(__file__).resolve().parent
CORE = SRC.parent / 'linux'
DEST = Path.home() / 'MR-FreeMirror'


def extract(package, dest, digest):
    if hashlib.sha256(package.read_bytes()).hexdigest() != digest:
        raise ValueError('SHA-256 mismatch: ' + package.name)
    with zipfile.ZipFile(package) as archive:
        item = archive.getinfo(dest.name)
        if not 64 <= item.file_size <= 250_000_000:
            raise ValueError('Invalid executable size')
        with archive.open(item) as src, dest.open('xb') as out:
            shutil.copyfileobj(src, out)
    with dest.open('rb') as exe:
        header = exe.read(64)
        exe.seek(int.from_bytes(header[60:64], 'little'))
        if header[:2] != b'MZ' or exe.read(6) != b'PE\x00\x00\x64\x86':
            raise ValueError('Expected an AMD64 PE file')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--offline', type=Path)
    args = parser.parse_args()
    if (sys.platform != 'win32' or platform.machine().lower() not in ('amd64','x86_64')
            or struct.calcsize('P') != 8 or sys.version_info < (3, 10)):
        sys.exit('Requires Windows x64 and 64-bit Python 3.10+')
    if DEST.exists() or DEST.is_symlink():
        sys.exit('Existing MR-FreeMirror folder. Nothing overwritten.')
    print('MR FreeMirror 0.9.0-alpha1 | Windows x64 | Python', platform.python_version())
    if args.check:
        return
    hashes = json.loads((SRC / 'assets.json').read_bytes())
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        stage = Path(tmp) / 'stage'
        for part in ('bin','private','config','data','profiles','public/automatic'):
            (stage / part).mkdir(parents=True, exist_ok=True)
        for name in ('fdev','freenet'):
            file = name + '-x86_64-pc-windows-msvc.zip'
            package = (args.offline or Path(tmp)) / file
            if args.offline is None:
                print('Downloading', file, flush=True)
                with urllib.request.urlopen(BASE + file, timeout=100) as response, package.open('xb') as out:
                    shutil.copyfileobj(response, out)
            target = stage / 'bin' / (name + '.exe')
            extract(package, target, hashes[file])
            subprocess.run([str(target),'--version'], check=True, timeout=30)
        for file in ('agent.py','profiles.py','manage.py','smoke.py','LICENSE'):
            shutil.copyfile(CORE / file, stage / file)
        shutil.copyfile(CORE / 'public_agent.py', stage / 'public/automatic/public_agent.py')
        for file in ('win_test.py','README.md','LEGGIMI.txt','Menu.cmd'):
            shutil.copyfile(SRC / file, stage / file)
        for file, value in [('settings.json',{'port':17510}),
                            ('publishers.json',{'schema':1,'sites':{},'primary':None}),
                            ('public/automatic/active.json',{'sites':[]})]:
            (stage / file).write_text(json.dumps(value), encoding='utf-8')
        stage.rename(DEST)
    print('Installed in', DEST, '| services stopped | public delivery disabled')


if __name__ == '__main__':
    main()

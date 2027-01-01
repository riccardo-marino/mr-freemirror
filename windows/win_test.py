"""Use fresh names because fdev stores website keys in the Windows roaming profile."""
import ctypes

import secrets
import tempfile
from pathlib import Path

created = []


def keys_dir():
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x401a, None, 0, buf) or not buf.value:
        raise RuntimeError("Cannot locate the roaming profile")
    return Path(buf.value) / 'freenet' / 'website-keys'


def test_key(create):
    def generate(binary, _name):
        name = 'mrfm-test-' + secrets.token_hex(12)
        path = keys_dir() / (name + '.toml')
        if path.exists() or path.is_symlink():
            raise FileExistsError(name)
        result = create(binary, name)
        if not path.is_file() or path.is_symlink():
            raise RuntimeError('Unexpected fdev key directory for ' + name)
        created.append((path, path.stat()))
        return result
    return generate


def isolated_test(exercise):
    try:
        with tempfile.TemporaryDirectory() as d:
            from unittest.mock import patch
            with patch.object(Path, 'home', return_value=Path(d)):
                exercise(Path(d))
    finally:
        for path, original in created:
            if not path.is_symlink() and path.is_file() and os.path.samestat(original, path.stat()):
                path.unlink()

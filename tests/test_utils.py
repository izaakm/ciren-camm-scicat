import hashlib
import os

from pathlib import Path
from cammcat import utils
from unittest.mock import patch

import pytest


def test_get_key():
    with patch('os.urandom', return_value=b'\x00' * 20):
        result = utils.get_key()
        assert result == '00' * 20
        assert len(result) == 40


def test_get_dest_path():
    dst = utils.get_dest_path()
    assert str(dst) == '.'

    dst = utils.get_dest_path(parent='data/camm')
    assert str(dst) == 'data/camm'


def test_get_dest_path_with_key():
    with patch('os.urandom', return_value=b'\x00' * 20):
        key = utils.get_key()

        dst = utils.get_dest_path(key=key)
        assert str(dst) == '00/00000000000000000000000000000000000000'

        dst = utils.get_dest_path(parent='data/camm', key=key)
        assert str(dst) == 'data/camm/00/00000000000000000000000000000000000000'


def test_get_dest_path_expanduser(monkeypatch):
    monkeypatch.setattr(
        'pathlib.Path.expanduser',
        lambda self: str(self).replace('~', '/home/test')
    )
    monkeypatch.setattr(
        'os.urandom',
        lambda self: b'\x00' * 20
    )

    dst = utils.get_dest_path(parent='~/data/camm')
    assert str(dst) == '/home/test/data/camm', f'"{str(dst)}" should be "/home/test/data/camm"'

    key = utils.get_key()
    dst = utils.get_dest_path(parent='~/data/camm', key=key)
    assert str(dst) == '/home/test/data/camm/00/00000000000000000000000000000000000000'


# ========================================================================
# sha256sum()
# ========================================================================


def test_sha256sum_matches_hashlib(tmp_path):
    '''sha256sum() returns the same digest as hashlib.'''
    filepath = tmp_path / 'data.bin'
    payload = b'hello world'
    filepath.write_bytes(payload)

    assert utils.sha256sum(filepath) == hashlib.sha256(payload).hexdigest()


# ========================================================================
# Checksums
# ========================================================================


def test_checksums_hash_files_are_relative_to_root(tmp_path):
    '''hash_files() stores paths relative to the Checksums root.'''
    root = tmp_path
    payload = b'hello'
    (root / 'a.txt').write_bytes(payload)
    sub = root / 'sub'
    sub.mkdir()
    (sub / 'b.txt').write_bytes(b'world')

    checksums = utils.Checksums(root=root)
    checksums.hash_files(root.rglob('*'))

    a_key = str(Path('a.txt'))
    b_key = str(Path('sub') / 'b.txt')
    assert set(checksums.data) == {a_key, b_key}
    assert checksums.data[a_key]['sha256sum'] == hashlib.sha256(payload).hexdigest()
    assert checksums.data[a_key]['filepath'] == Path(a_key)


def test_checksums_write_uses_sha256sum_format(tmp_path):
    '''write() emits `<hash>  <path>` lines.'''
    root = tmp_path
    payload = b'abc'
    filepath = root / 'a.txt'
    filepath.write_bytes(payload)
    checksums = utils.Checksums(root=root)
    checksums.hash_files([filepath])
    outpath = tmp_path / 'checksums.sha256'

    checksums.write(outpath=outpath)

    expected = f'{hashlib.sha256(payload).hexdigest()}  a.txt'
    assert outpath.read_text().strip() == expected


def test_checksums_write_to_stdout(tmp_path, capsys):
    '''write() with no outpath prints the checksums.'''
    root = tmp_path
    payload = b'abc'
    filepath = root / 'a.txt'
    filepath.write_bytes(payload)
    checksums = utils.Checksums(root=root)
    checksums.hash_files([filepath])

    checksums.write()

    expected = f'{hashlib.sha256(payload).hexdigest()}  a.txt'
    assert capsys.readouterr().out.strip() == expected


def test_checksums_write_read_round_trip(tmp_path):
    '''write() then read() restores the hashes and root directory.'''
    root = tmp_path / 'data'
    root.mkdir()
    payload = b'abc'
    filepath = root / 'a.txt'
    filepath.write_bytes(payload)
    checksums = utils.Checksums(root=root)
    checksums.hash_files([filepath])
    outpath = tmp_path / 'checksums.sha256'
    checksums.write(outpath=outpath)

    loaded = utils.Checksums.read(outpath)

    assert loaded.algorithm == 'sha256'
    assert loaded.root == tmp_path
    assert loaded.data['a.txt']['sha256sum'] == hashlib.sha256(payload).hexdigest()
    assert loaded.data['a.txt']['filepath'] == 'a.txt'


def test_checksums_verify_success(tmp_path):
    '''verify() returns 0 when every checksum matches.'''
    filepath = tmp_path / 'a.txt'
    filepath.write_bytes(b'hello')
    checksums = utils.Checksums(root=tmp_path)
    checksums.hash_files([filepath])

    assert checksums.verify() == 0


def test_checksums_verify_detects_mismatch(tmp_path):
    '''verify() returns 1 when a file changed after hashing.'''
    filepath = tmp_path / 'a.txt'
    filepath.write_bytes(b'hello')
    checksums = utils.Checksums(root=tmp_path)
    checksums.hash_files([filepath])
    filepath.write_bytes(b'changed')

    assert checksums.verify() == 1


def test_checksums_verify_detects_missing_file(tmp_path):
    '''verify() returns 1 when a hashed file is missing.'''
    filepath = tmp_path / 'a.txt'
    filepath.write_bytes(b'hello')
    checksums = utils.Checksums(root=tmp_path)
    checksums.hash_files([filepath])
    filepath.unlink()

    assert checksums.verify() == 1


def test_checksums_verify_uses_root_argument(tmp_path):
    '''verify(root=...) checks the copied files, not the original root.'''
    src = tmp_path / 'src'
    dst = tmp_path / 'dst'
    src.mkdir()
    dst.mkdir()
    payload = b'hello'
    (src / 'a.txt').write_bytes(payload)

    checksums = utils.Checksums(root=src)
    checksums.hash_files([src / 'a.txt'])
    # Remove the original so a verify against self.root would fail.
    (src / 'a.txt').unlink()
    (dst / 'a.txt').write_bytes(payload)

    assert checksums.verify(root=dst) == 0
    assert checksums.root == src


def test_checksums_unsupported_algorithm_raises():
    '''Constructing Checksums with an unknown algorithm raises.'''
    with pytest.raises(NotImplementedError, match='md5'):
        utils.Checksums(algorithm='md5')


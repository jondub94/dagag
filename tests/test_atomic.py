import os

import pytest

from dagag.core import atomic


@pytest.fixture
def work(tmp_path):
    d = tmp_path / "work"
    d.mkdir()
    return d


def test_write_creates_file(work):
    target = work / "a" / "b.txt"
    atomic.write_text(target, "hej")
    assert target.read_text() == "hej"
    assert os.listdir(target.parent) == ["b.txt"]


def test_write_replaces_existing_without_tmp_left(work):
    target = work / "f.json"
    target.write_text("gammal")
    atomic.write_text(target, "ny")
    assert target.read_text() == "ny"
    assert os.listdir(work) == ["f.json"]


def test_write_bytes_and_mode(tmp_path):
    target = tmp_path / "f.bin"
    atomic.write_bytes(target, b"\x00\x01", mode=0o640)
    assert target.read_bytes() == b"\x00\x01"
    assert (target.stat().st_mode & 0o777) == 0o640


def test_default_mode_is_private(tmp_path):
    target = tmp_path / "f"
    atomic.write_text(target, "x")
    assert (target.stat().st_mode & 0o777) == 0o600


def test_failure_before_replace_leaves_original_untouched(work, monkeypatch):
    target = work / "f.txt"
    target.write_text("original")

    def boom(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        atomic.write_text(target, "ny text som aldrig ska synas")
    assert target.read_text() == "original"
    assert os.listdir(work) == ["f.txt"]  # ingen kvarglömd tmp-fil


def test_failure_when_no_original_leaves_nothing(work, monkeypatch):
    monkeypatch.setattr(os, "replace", lambda s, d: (_ for _ in ()).throw(OSError("x")))
    with pytest.raises(OSError):
        atomic.write_text(work / "ny.txt", "x")
    assert os.listdir(work) == []


def test_fsync_dir_tolerates_missing_directory(tmp_path):
    atomic.fsync_dir(tmp_path / "finns-inte")  # ska inte kasta

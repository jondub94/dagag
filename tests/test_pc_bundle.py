import io
import stat
import zipfile
from pathlib import Path

import pytest

from dagag.pc import bundle

FIX = Path(__file__).resolve().parent / "fixtures" / "dubar"


def open_zip(os_name):
    return zipfile.ZipFile(io.BytesIO(bundle.build(os_name, FIX)))


def test_windows_zip_contents_and_bytes():
    zf = open_zip("windows")
    assert sorted(zf.namelist()) == ["LICENSE", "fixar/FIXAR.ps1", "fixar/fixar-library.json", "windows/Dubar.ps1"]
    original = (FIX / "windows" / "Dubar.ps1").read_bytes()
    assert original.startswith(b"\xef\xbb\xbf")
    assert zf.read("windows/Dubar.ps1") == original  # byte för byte, BOM kvar
    assert zf.read("LICENSE") == (FIX / "LICENSE").read_bytes()
    assert zf.testzip() is None


def test_windows_zip_has_fixar_files_byte_for_byte():
    zf = open_zip("windows")
    for name in ("fixar/FIXAR.ps1", "fixar/fixar-library.json"):
        assert zf.read(name) == (FIX / name).read_bytes()
    assert (FIX / "fixar" / "FIXAR.ps1").read_bytes().startswith(b"\xef\xbb\xbf")  # UTF-8 med BOM, kvar
    assert bundle.fixar_available("windows", FIX)


@pytest.mark.parametrize("missing", [["fixar/FIXAR.ps1"], ["fixar/fixar-library.json"],
                                     ["fixar/FIXAR.ps1", "fixar/fixar-library.json"]])
def test_missing_fixar_files_do_not_break_dubar_zip(tmp_path, missing):
    import shutil
    shutil.copytree(FIX, tmp_path / "d")
    for name in missing:
        (tmp_path / "d" / name).unlink()
    zf = zipfile.ZipFile(io.BytesIO(bundle.build("windows", tmp_path / "d")))
    assert sorted(zf.namelist()) == ["LICENSE", "windows/Dubar.ps1"]  # varken en halv F.I.X.A.R. eller något fel
    assert not bundle.fixar_available("windows", tmp_path / "d")


@pytest.mark.parametrize("os_name", ["mac", "linux"])
def test_unix_zip_contents_and_exec_bit(os_name):
    zf = open_zip(os_name)
    assert sorted(zf.namelist()) == ["LICENSE", "mac-linux/dubar.sh"]
    mode = zf.getinfo("mac-linux/dubar.sh").external_attr >> 16
    assert stat.S_ISREG(mode) and mode & 0o111 == 0o111
    assert not zf.getinfo("LICENSE").external_attr >> 16 & 0o111
    assert zf.read("mac-linux/dubar.sh") == (FIX / "mac-linux" / "dubar.sh").read_bytes()


def test_windows_files_are_not_executable():
    for info in open_zip("windows").infolist():
        assert not info.external_attr >> 16 & 0o111


def test_zip_is_deterministic():
    assert bundle.build("windows", FIX) == bundle.build("windows", FIX)


def test_unknown_os_and_missing_files(tmp_path):
    with pytest.raises(bundle.BundleError):
        bundle.build("amiga", FIX)
    with pytest.raises(bundle.BundleError):
        bundle.build("windows", tmp_path)  # tom katalog


def test_default_dir_comes_from_paths(pc_dubar):
    zf = zipfile.ZipFile(io.BytesIO(bundle.build("windows")))
    assert "windows/Dubar.ps1" in zf.namelist()


def test_dubar_version(tmp_path):
    assert bundle.dubar_version(FIX) == "1.8.0"
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n## 1.7 - 2027-01-01\n", encoding="utf-8")
    assert bundle.dubar_version(tmp_path) == "1.7"
    (tmp_path / "DAGAG_DUBAR_TAG").write_text("v1.6\n", encoding="utf-8")
    assert bundle.dubar_version(tmp_path) == "1.6"
    (tmp_path / "DAGAG_DUBAR_TAG").write_text("$(evil)\n", encoding="utf-8")
    assert bundle.dubar_version(tmp_path) == "1.7"
    assert bundle.dubar_version(tmp_path / "nope") is None

"""Zip-paketet med DUBAR (CONTRACT.md 12b.4, docs/PC-MODE-API.md `GET /pc/bundle/<token>.zip`).

Byggs i minnet med stdlib `zipfile`. DUBAR-filerna kopieras byte för byte (Dubar.ps1 är UTF-8 med BOM och
måste förbli det). Startprogrammet ligger inte i zipen: det laddas ner separat och hämtar zipen själv.
"""

from __future__ import annotations

import io
import re
import stat
import zipfile
from pathlib import Path

from dagag import paths

# OS -> (fil i DUBAR-katalogen, ska ha körrättighet)
FILES = {
    "windows": (("windows/Dubar.ps1", False),),
    "mac": (("mac-linux/dubar.sh", True),),
    "linux": (("mac-linux/dubar.sh", True),),
}
LICENSE = "LICENSE"
_FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # samma zip varje gång, oberoende av lådans klocka


class BundleError(Exception):
    """D.U.B.A.R. saknas eller går inte att läsa på lådan."""


def dubar_dir() -> Path:
    return paths.get("DUBAR_DIR")


def dubar_version(directory: Path | None = None) -> str | None:
    """Version enligt DAGAG_DUBAR_TAG (INSTALL.md A13), annars översta raden i CHANGELOG.md."""
    base = directory or dubar_dir()
    try:
        tag = (base / "DAGAG_DUBAR_TAG").read_text(encoding="utf-8").strip()
        if re.fullmatch(r"v?[0-9][0-9A-Za-z.+-]{0,31}", tag):
            return tag.lstrip("v")
    except OSError:
        pass
    try:
        for line in (base / "CHANGELOG.md").read_text(encoding="utf-8").splitlines():
            m = re.match(r"^##\s+v?([0-9][0-9A-Za-z.+-]{0,31})\b", line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return None


def build(os_name: str, directory: Path | None = None) -> bytes:
    """Zipen för `os_name` (windows | mac | linux). Kastar BundleError om en fil saknas."""
    if os_name not in FILES:
        raise BundleError(f"okänt OS: {os_name!r}")
    base = directory or dubar_dir()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, executable in (*FILES[os_name], (LICENSE, False)):
            try:
                data = (base / name).read_bytes()
            except OSError as exc:
                raise BundleError(f"D.U.B.A.R.-filen {name} saknas eller går inte att läsa") from exc
            info = zipfile.ZipInfo(name, _FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if executable else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.create_system = 3  # Unix: rätt körbit vid uppackning med unzip
            zf.writestr(info, data)
    return buf.getvalue()

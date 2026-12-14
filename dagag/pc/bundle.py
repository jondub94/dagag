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
# F.I.X.A.R. ligger i D.U.B.A.R.-mappen och följer med Windows-zipen. Båda filerna eller ingen: saknas en av dem
# (äldre D.U.B.A.R. på lådan) fungerar D.U.B.A.R. som vanligt, bara utan fixerbjudandet.
FIXAR_FILES = {"windows": ("fixar/FIXAR.ps1", "fixar/fixar-library.json")}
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


def _fixar_data(os_name: str, base: Path) -> list[tuple[str, bytes]]:
    names = FIXAR_FILES.get(os_name, ())
    try:
        return [(name, (base / name).read_bytes()) for name in names]
    except OSError:
        return []


def fixar_available(os_name: str = "windows", directory: Path | None = None) -> bool:
    """Finns F.I.X.A.R.-filerna för `os_name` (båda) i D.U.B.A.R.-mappen?"""
    return bool(_fixar_data(os_name, directory or dubar_dir()))


def build(os_name: str, directory: Path | None = None) -> bytes:
    """Zipen för `os_name` (windows | mac | linux). Kastar BundleError om en D.U.B.A.R.-fil saknas.

    F.I.X.A.R.-filerna (bara Windows) läggs till om båda finns; annars utelämnas de utan fel."""
    if os_name not in FILES:
        raise BundleError(f"okänt OS: {os_name!r}")
    base = directory or dubar_dir()
    entries: list[tuple[str, bytes, bool]] = []
    for name, executable in FILES[os_name]:
        try:
            entries.append((name, (base / name).read_bytes(), executable))
        except OSError as exc:
            raise BundleError(f"D.U.B.A.R.-filen {name} saknas eller går inte att läsa") from exc
    entries += [(name, data, False) for name, data in _fixar_data(os_name, base)]
    try:
        entries.append((LICENSE, (base / LICENSE).read_bytes(), False))
    except OSError as exc:
        raise BundleError(f"D.U.B.A.R.-filen {LICENSE} saknas eller går inte att läsa") from exc
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data, executable in entries:
            info = zipfile.ZipInfo(name, _FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if executable else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.create_system = 3  # Unix: rätt körbit vid uppackning med unzip
            zf.writestr(info, data)
    return buf.getvalue()

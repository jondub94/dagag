"""Läser /sys/class/net och skriver ACT-lampan (CONTRACT.md 7.3 test 1, sektion 10).

Allt som kan saknas eller vara okänt blir None, aldrig ett undantag.
"""

from __future__ import annotations

import re
from pathlib import Path

from dagag import paths

_MAC_RE = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$")
_IFACE_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,15}$")

LED_NAMES = ("ACT", "led0")


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="ascii", errors="replace").strip()
    except OSError:  # EINVAL när länken är nere, ENOENT, EACCES ...
        return None


def _net(interface: str, attr: str) -> str | None:
    if not _IFACE_RE.match(interface) or interface in (".", ".."):
        return None
    return _read(paths.SYSFS_NET_ROOT / interface / attr)


def interface_exists(interface: str) -> bool:
    return bool(_IFACE_RE.match(interface)) and interface not in (".", "..") and (paths.SYSFS_NET_ROOT / interface).is_dir()


def link_info(interface: str) -> dict:
    """{'exists', 'carrier', 'speed_mbps', 'duplex', 'mac', 'operstate'} – okänt = None."""
    exists = interface_exists(interface)
    carrier_raw = _net(interface, "carrier") if exists else None
    carrier = None if carrier_raw not in ("0", "1") else carrier_raw == "1"

    speed = None
    speed_raw = _net(interface, "speed") if exists else None
    if speed_raw and re.fullmatch(r"\d{1,6}", speed_raw):
        speed = int(speed_raw) or None  # 0 = okänd

    duplex = _net(interface, "duplex") if exists else None
    if duplex not in ("full", "half"):
        duplex = None

    mac = _net(interface, "address") if exists else None
    if mac is None or not _MAC_RE.match(mac.lower()):
        mac = None

    operstate = _net(interface, "operstate") if exists else None
    if operstate is not None and not re.fullmatch(r"[a-z]{1,16}", operstate):
        operstate = None

    return {
        "exists": exists,
        "carrier": carrier,
        "speed_mbps": speed,
        "duplex": duplex,
        "mac": mac.lower() if mac else None,
        "operstate": operstate,
    }


# --- LED ---------------------------------------------------------------------


def find_led() -> Path | None:
    for name in LED_NAMES:
        p = paths.LEDS_ROOT / name
        if p.is_dir():
            return p
    return None


def read_trigger(led: Path) -> str | None:
    """Aktiv trigger = värdet inom [ ] i trigger-filen."""
    raw = _read(led / "trigger")
    if not raw:
        return None
    m = re.search(r"\[([A-Za-z0-9_.:-]+)\]", raw)
    return m.group(1) if m else None


def write_led(led: Path, attr: str, value: str) -> bool:
    """Skriver trigger eller brightness. Returnerar False om det inte gick (ingen skrivrätt)."""
    if attr not in ("trigger", "brightness"):
        return False
    try:
        (led / attr).write_text(value, encoding="ascii")
        return True
    except OSError:
        return False

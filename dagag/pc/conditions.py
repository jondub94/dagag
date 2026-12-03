"""När datorläget gäller (CONTRACT.md 12b.2).

Alla tre villkor måste vara uppfyllda, annars svarar alla /pc-routes 404:
1. `pc_mode_enabled` = 1
2. eth0 har bara en link-local-adress (169.254.0.0/16), ingen DHCP-adress
3. klientens adress ligger i 169.254.0.0/16

Villkor 1 och 2 cachas högst 5 s (de kräver databas och `ip`). Villkor 3 kontrolleras vid varje förfrågan.
Allt går att byta ut i tester: `Conditions(enabled=..., addresses=..., link=..., clock=...)`, eller en egen
funktion `check(remote_addr) -> BoxState` direkt i app-fabriken.
"""

from __future__ import annotations

import ipaddress
import threading
import time
from dataclasses import dataclass
from typing import Callable

from dagag.core import db, safe_exec, sysfs
from dagag.parsers import ip as ip_parser

LINK_LOCAL = ipaddress.ip_network("169.254.0.0/16")
CACHE_S = 5.0


@dataclass(frozen=True)
class BoxState:
    """Svaret på villkorskontrollen. `ok` = datorläget får svara just den här klienten."""

    ok: bool
    box_ip: str | None = None
    speed_mbps: int | None = None
    duplex: str | None = None
    reason: str = ""


NOT_OK = BoxState(False, reason="villkor ej uppfyllda")


def is_link_local_client(remote_addr: str | None) -> bool:
    try:
        return ipaddress.ip_address(str(remote_addr)) in LINK_LOCAL
    except ValueError:
        return False


def _default_enabled() -> tuple[bool, str]:
    """(pc_mode_enabled, interface) ur databasen. Går den inte att öppna är datorläget av."""
    conn = None
    try:
        conn = db.connect()
        db.init(conn)
        return db.get_setting(conn, "pc_mode_enabled") == "1", db.get_setting(conn, "interface")
    except Exception:  # databasen trasig eller felaktig inställning: hellre av än på
        return False, "eth0"
    finally:
        if conn is not None:
            conn.close()


def _default_addresses(interface: str) -> dict:
    res = safe_exec.ip_addr(interface)
    if not res.ok:
        return {"ipv4": [], "has_lease": False, "link_local_only": False}
    return ip_parser.parse_addr(res.stdout)


class Conditions:
    """Kontrollerar 12b.2. `check(remote_addr)` returnerar ett BoxState och kastar aldrig."""

    def __init__(self, *,
                 enabled: Callable[[], tuple[bool, str]] = _default_enabled,
                 addresses: Callable[[str], dict] = _default_addresses,
                 link: Callable[[str], dict] = sysfs.link_info,
                 clock: Callable[[], float] = time.monotonic,
                 cache_s: float = CACHE_S):
        self._enabled, self._addresses, self._link, self._clock = enabled, addresses, link, clock
        self._cache_s = cache_s
        self._lock = threading.Lock()
        self._cached: BoxState | None = None
        self._cached_at = 0.0

    def _box(self) -> BoxState:
        with self._lock:
            now = self._clock()
            if self._cached is not None and 0 <= now - self._cached_at < self._cache_s:
                return self._cached
            self._cached = self._compute()
            self._cached_at = now
            return self._cached

    def _compute(self) -> BoxState:
        try:
            enabled, interface = self._enabled()
            if not enabled:
                return BoxState(False, reason="pc_mode_enabled=0")
            addr = self._addresses(interface)
            if not addr.get("link_local_only"):
                return BoxState(False, reason="eth0 har inte bara en 169.254-adress")
            link = self._link(interface)
            return BoxState(True, box_ip=addr["ipv4"][0]["address"], speed_mbps=link.get("speed_mbps"),
                            duplex=link.get("duplex"))
        except Exception:  # ett fel här får aldrig öppna datorläget
            return BoxState(False, reason="kontrollen misslyckades")

    def check(self, remote_addr: str | None) -> BoxState:
        if not is_link_local_client(remote_addr):
            return BoxState(False, reason="klienten är inte i 169.254.0.0/16")
        return self._box()


__all__ = ["BoxState", "Conditions", "NOT_OK", "is_link_local_client"]

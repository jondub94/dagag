"""När datorläget gäller (CONTRACT.md 12b.2).

Alla tre villkor måste vara uppfyllda, annars svarar alla /pc-routes 404:
1. `pc_mode_enabled` = 1
2. eth0 har bara en link-local-adress (169.254.0.0/16), ingen DHCP-adress
3. klientens adress ligger i 169.254.0.0/16

Nätverksläget (`check_lan`, används bara med inloggning, se dagag/web/auth.py): villkor 1, eth0 har en
routbar IPv4-adress (från DHCP eller fast), och klienten är varken link-local eller loopback.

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


def is_loopback_client(remote_addr: str | None) -> bool:
    """127.0.0.0/8 eller ::1. Så ser en SSH-tunnel ut (`ssh -L 18080:localhost:8080 ...`):
    bara den som redan är inloggad på Pin med nyckel kommer den vägen."""
    try:
        return ipaddress.ip_address(str(remote_addr)).is_loopback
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
        self._cached: tuple[BoxState, BoxState] | None = None
        self._cached_at = 0.0

    def _states(self) -> tuple[BoxState, BoxState]:
        """(direktkabel, nätverk), cachade högst cache_s sekunder."""
        with self._lock:
            now = self._clock()
            if self._cached is not None and 0 <= now - self._cached_at < self._cache_s:
                return self._cached
            self._cached = self._compute()
            self._cached_at = now
            return self._cached

    def _box(self) -> BoxState:
        return self._states()[0]

    def _compute(self) -> tuple[BoxState, BoxState]:
        try:
            enabled, interface = self._enabled()
            if not enabled:
                off = BoxState(False, reason="pc_mode_enabled=0")
                return off, off
            addr = self._addresses(interface)
            link = self._link(interface)
            speed, duplex = link.get("speed_mbps"), link.get("duplex")
            ipv4 = addr.get("ipv4") or []
            if addr.get("link_local_only"):
                cable = BoxState(True, box_ip=ipv4[0]["address"], speed_mbps=speed, duplex=duplex)
            else:
                cable = BoxState(False, reason="eth0 har inte bara en 169.254-adress")
            routable = [a["address"] for a in ipv4 if not a.get("link_local")]
            if routable:
                lan = BoxState(True, box_ip=routable[0], speed_mbps=speed, duplex=duplex)
            else:
                lan = BoxState(False, reason="eth0 har ingen routbar adress")
            return cable, lan
        except Exception:  # ett fel här får aldrig öppna datorläget
            failed = BoxState(False, reason="kontrollen misslyckades")
            return failed, failed

    def check(self, remote_addr: str | None) -> BoxState:
        if not is_link_local_client(remote_addr):
            return BoxState(False, reason="klienten är inte i 169.254.0.0/16")
        return self._box()

    def check_lan(self, remote_addr: str | None) -> BoxState:
        """Nätverksläget. Säger bara om Pin och klienten sitter i ett vanligt nät, inte om klienten är inloggad."""
        try:
            ip = ipaddress.ip_address(str(remote_addr))
        except ValueError:
            return BoxState(False, reason="ogiltig klientadress")
        if ip.version != 4 or ip in LINK_LOCAL or ip.is_loopback or ip.is_unspecified:
            return BoxState(False, reason="klienten är inte en vanlig IPv4-adress i nätverket")
        return self._states()[1]


__all__ = ["BoxState", "Conditions", "NOT_OK", "is_link_local_client", "is_loopback_client"]

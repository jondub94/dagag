"""Kör diagnossekvensen och bygger resultatet (CONTRACT.md 7.3).

`run()` sparar ingenting: den returnerar ett resultat som `reports.retention.save_run`
skriver till databasen och till rapportfiler. Inget här kastar: ett test som kraschar
blir en SKIP, så att resten av körningen ändå kan visas.
"""

from __future__ import annotations

import os
import time
from datetime import datetime
from typing import Callable

from dagag import __version__, paths
from dagag.diagnostics import summary, tests
from dagag.diagnostics.tests import FAIL, SKIP, Ctx
from dagag.sanitize import clean

# (namn, funktion, förutsättning). Ordningen är sekvensen i 7.3; switch_port körs sist.
SEQUENCE: tuple[tuple[str, Callable[[Ctx], dict], str | None], ...] = (
    ("link", tests.link, None),
    ("dhcp", tests.dhcp, "link"),
    ("gateway", tests.gateway, "dhcp"),
    ("dns_config", tests.dns_config, "dhcp"),
    ("dns_lookup", tests.dns_lookup, "dns_config"),
    ("external_tcp", tests.external_tcp, "gateway"),
    ("external_icmp", tests.external_icmp, "gateway"),
    ("gateway_ping", tests.gateway_ping, "gateway"),
    ("switch_port", tests.switch_port, "link"),
)


def _blocked(ctx: Ctx, prerequisite: str | None) -> bool:
    """Förutsättningen har FAIL, eller har själv hoppats över för att dess förutsättning har FAIL."""
    if prerequisite is None:
        return False
    res = ctx.results.get(prerequisite) or {}
    return res.get("status") == FAIL or (res.get("status") == SKIP and res.get("skip_reason") == "dependency")


def _read_boot_id() -> str:
    try:
        return clean(paths.BOOT_ID.read_text(encoding="ascii", errors="replace").strip(), 64) or "unknown"
    except OSError:
        return "unknown"


def _now() -> datetime:
    return datetime.now().astimezone()


def run(link_up_monotonic: float | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        *, settings: dict, wall: Callable[[], datetime] = _now, trigger: str = "cli",
        on_progress: Callable[[str, list[dict]], None] | None = None) -> dict:
    """Kör `diagnose network`.

    link_up_monotonic: tidpunkt (clock-värde) då länken kom upp. Fältläget skickar den; CLI skickar
    None, då väntar inget test och LLDP läses en gång.
    on_progress: anropas efter varje test med (testnamn, resultaten hittills). Fältläget sätter LED efter test 8
    (CONTRACT.md 9 punkt 4). Ett fel i callbacken stoppar inte körningen.
    """
    started_at = wall()
    t_start = clock()
    ctx = Ctx(settings=settings, clock=clock, sleep=sleep, link_up=link_up_monotonic)

    ordered: list[dict] = []
    for name, fn, prerequisite in SEQUENCE:
        if _blocked(ctx, prerequisite):
            need = tests.label_for(prerequisite, settings)
            result = tests.make(name, ctx, SKIP, f"kräver {need}", skip_reason="dependency")
        else:
            try:
                result = fn(ctx)
            except Exception as exc:  # ett trasigt test får inte stoppa körningen
                result = tests.make(name, ctx, SKIP, f"internt fel i testet: {type(exc).__name__}",
                                    skip_reason="unavailable")
        ctx.results[name] = result
        ordered.append(result)
        if on_progress is not None:
            try:
                on_progress(name, list(ordered))
            except Exception:  # LED/micro:bit får aldrig stoppa diagnosen
                pass

    finished_at = wall()
    dhcp, gw = ctx.metrics("dhcp"), ctx.metrics("gateway")
    switch = ctx.metrics("switch_port")
    summ = summary.summarize(ordered, interface=settings["interface"])
    mac = ctx.metrics("link").get("mac") or dhcp.get("mac")
    ip = dhcp.get("ip")
    return {
        "run_id": None,
        "type": "network",
        "target": None,
        "trigger": trigger,
        "started_at": started_at.isoformat(timespec="seconds"),
        "finished_at": finished_at.isoformat(timespec="seconds"),
        "duration_ms": max(0, int((clock() - t_start) * 1000)),
        "boot_id": _read_boot_id(),
        "clock_synced": paths.TIMESYNC_FLAG.exists(),
        "tool_version": __version__,
        "interface": settings["interface"],
        "host": {"name": clean(os.uname().nodename, 63) or "dagag", "ip": ip, "mac": mac},
        "tests": ordered,
        "summary": summ,
        "network": {
            "ip": ip,
            "gateway": gw.get("gateway"),
            "dhcp_server": dhcp.get("dhcp_server"),
            "dns": ctx.metrics("dns_config").get("servers") or [],
        },
        "switch": {"name": switch.get("switch_name"), "port": switch.get("port"), "vlan": switch.get("vlan")},
    }

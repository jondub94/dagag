"""Sparar en uppladdning från datorn som en körning (CONTRACT.md 12b.7, 14).

`type='pc'`, `trigger='pc'`, `target` = datornamnet. DUBAR:s `overall` översätts: OK -> OK, Warning -> DEGRADED,
Error -> FAILED. Klientens IP och uppstartens `boot_id` sparas med körningen: bara samma klient under samma
uppstart får läsa den igen (12b.8). TXT-rapporten är Dagag-huvudet (11.1 utan TESTER-blocket) plus DUBAR:s
egen sammanfattning. Själva sparandet (databas, audit, rapportfiler, gallring) görs av `retention.save_run`.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

from dagag import __version__, paths
from dagag.core import db
from dagag.diagnostics.runner import _read_boot_id
from dagag.reports import render, retention
from dagag.sanitize import clean, clean_long

OVERALL_MAP = {"OK": "OK", "Warning": "DEGRADED", "Error": "FAILED"}


def map_overall(dubar_overall: str) -> str:
    return OVERALL_MAP.get(dubar_overall, "DEGRADED")


def render_pc_txt(result: dict) -> str:
    """Dagag-huvud + DUBAR-sammanfattningen. Ren funktion av körningens result_json."""
    pc = result.get("pc") or {}
    summary = clean_long(pc.get("dubar_summary")).strip() or "(ingen sammanfattning mottogs från datorn)"
    lines = render._header(result)
    lines += render._section("DATORN (D.U.B.A.R.)", [
        f"Datornamn:    {render._s(result.get('target'))}",
        f"Klient-IP:    {render._s(pc.get('client_ip'))}",
        f"D.U.B.A.R.:     {render._s((pc.get('results') or {}).get('version'))}",
    ])
    link = pc.get("link") or {}
    lines += render._section("KABELN", [
        f"Hastighet:    {link.get('speed_mbps') or render.UNKNOWN} Mbit/s, duplex {link.get('duplex') or render.UNKNOWN}",
        f"D.A.G.A.G.-IP:  {render._s(pc.get('box_ip'))}",
    ])
    lines += render._section("SAMMANFATTNING FRÅN D.U.B.A.R.", summary.split("\n"))
    return "\n".join(lines) + "\n"


def _wall() -> datetime:
    return datetime.now().astimezone()


def save_upload(conn: db.CountingConnection, results: dict, summary: str, *, client_ip: str, box_ip: str | None,
                link: dict, interface: str = "eth0",
                wall: Callable[[], datetime] = _wall) -> int:
    """`results` ska vara validerad och sanerad. Returnerar run_id. Kastar OSError/sqlite3.Error vid fel."""
    finished = wall()
    seconds = results.get("run_seconds")
    started = finished - timedelta(seconds=seconds) if isinstance(seconds, (int, float)) and seconds >= 0 else finished
    overall = map_overall(results.get("overall", ""))
    causes = results.get("most_likely_cause") or []
    computer = clean(results.get("computer"), 63) or "okänd dator"
    result = {
        "run_id": None,
        "type": "pc",
        "target": computer,
        "trigger": "pc",
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": finished.isoformat(timespec="seconds"),
        "duration_ms": int((finished - started).total_seconds() * 1000),
        "boot_id": _read_boot_id(),
        "clock_synced": paths.TIMESYNC_FLAG.exists(),
        "tool_version": __version__,
        "interface": interface,
        "host": {"name": "dagag", "ip": box_ip, "mac": None},
        "tests": [],
        "summary": {
            "overall": overall,
            "root_cause": None,
            "conclusion": clean(causes[0], 256) if causes else "",
            "recommended_actions": [],
        },
        "network": {"ip": box_ip, "gateway": None, "dhcp_server": None, "dns": []},
        "switch": {"name": None, "port": None, "vlan": None},
        "pc": {
            "client_ip": client_ip,
            "box_ip": box_ip,
            "link": {"speed_mbps": link.get("speed_mbps"), "duplex": link.get("duplex")},
            "results": results,
            "dubar_summary": clean_long(summary),
        },
    }
    return retention.save_run(conn, result, source="web", txt_renderer=render_pc_txt)


def can_read(run: dict | None, client_ip: str) -> bool:
    """Åtkomstregeln (12b.8): en pc-körning, samma uppstart och samma klientadress som laddade upp den."""
    if not run or run.get("type") != "pc":
        return False
    return run.get("boot_id") == _read_boot_id() and (run.get("pc") or {}).get("client_ip") == client_ip


def run_view(run: dict) -> dict:
    """Svaret för GET /pc/runs/<id>.json."""
    pc = run["pc"]
    link = pc.get("link") or {}
    return {
        "run_id": run["run_id"],
        "overall": run["summary"]["overall"],
        "created": run["finished_at"],
        "results": pc["results"],
        "cable": {"speed_mbps": link.get("speed_mbps"), "duplex": link.get("duplex"),
                  "client_ip": pc.get("client_ip"), "box_ip": pc.get("box_ip")},
    }

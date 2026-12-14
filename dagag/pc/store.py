"""Sparar en uppladdning från datorn som en körning (CONTRACT.md 12b.7, 14).

`type='pc'`, `trigger='pc'`, `target` = datornamnet. DUBAR:s `overall` översätts: OK -> OK, Warning -> DEGRADED,
Error -> FAILED. Klientens IP och uppstartens `boot_id` sparas med körningen: bara samma klient under samma
uppstart får läsa den igen (12b.8). TXT-rapporten är Dagag-huvudet (11.1 utan TESTER-blocket) plus DUBAR:s
egen sammanfattning. Själva sparandet (databas, audit, rapportfiler, gallring) görs av `retention.save_run`.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Callable

from dagag import __version__, paths
from dagag.core import atomic, db
from dagag.diagnostics.runner import _read_boot_id
from dagag.pc import fixar as fixar_mod
from dagag.reports import render, retention
from dagag.sanitize import clean, clean_long

OVERALL_MAP = {"OK": "OK", "Warning": "DEGRADED", "Error": "FAILED"}


def map_overall(dubar_overall: str) -> str:
    return OVERALL_MAP.get(dubar_overall, "DEGRADED")


def render_pc_txt(result: dict) -> str:
    """Dagag-huvud + DUBAR-sammanfattningen. Ren funktion av körningens result_json."""
    pc = result.get("pc") or {}
    summary = clean_long(pc.get("dubar_summary")).strip() or "(ingen sammanfattning mottogs från datorn)"
    is_phone = result.get("type") == "phone"
    lines = render._header(result)
    lines += render._section("TELEFONEN (D.U.B.A.R.)" if is_phone else "DATORN (D.U.B.A.R.)", [
        f"{'Telefon:' if is_phone else 'Datornamn:':<14}{render._s(result.get('target'))}",
        f"Klient-IP:    {render._s(pc.get('client_ip'))}",
        f"D.U.B.A.R.:     {render._s((pc.get('results') or {}).get('version'))}",
    ])
    link = pc.get("link") or {}
    if not is_phone:  # kabelhastigheten säger inget om en telefon på USB
        lines += render._section("KABELN", [
            f"Hastighet:    {link.get('speed_mbps') or render.UNKNOWN} Mbit/s, duplex {link.get('duplex') or render.UNKNOWN}",
            f"D.A.G.A.G.-IP:  {render._s(pc.get('box_ip'))}",
        ])
    lines += render._section("SAMMANFATTNING FRÅN D.U.B.A.R.", summary.split("\n"))
    lines += _fixar_section(result.get("fixar"))
    return "\n".join(lines) + "\n"


def phone_summary(results: dict) -> str:
    """Kort text av telefonkollens fynd (skriptet skriver ingen sammanfattning med --json-only). Bara Fel och Varning."""
    sv = results.get("language") != "en"
    lines = []
    for f in results.get("findings") or []:
        if f.get("status") not in ("Error", "Warning"):
            continue
        label = {"Error": "Fel", "Warning": "Varning"}[f["status"]] if sv else f["status"]
        lines.append(f"* {label}: {f.get('title', '')} - {f.get('text', '')}")
        if f.get("fix"):
            lines.append(f"  {'Gör så här' if sv else 'What to do'}: {f['fix']}")
    return "\n".join(lines) or ("Inga problem hittades." if sv else "No problems found.")


def _fixar_section(fixar: dict | None) -> list[str]:
    """Kort avsnitt "F.I.X.A.R." i TXT-rapporten. Inget avsnitt alls om F.I.X.A.R. inte valdes. Inga kommandon här."""
    sm = fixar_mod.summarize(fixar)
    if not sm["offered"]:
        return []
    body: list[str] = []
    final = (fixar or {}).get("final") or {}
    if sm["state"] != "done":
        body.append("Ingen slutlogg mottogs från F.I.X.A.R. (avbröts eller var inte klar).")
    if not sm["lines"]:
        body.append("Inga fixar föreslogs." if sm["state"] == "done" else "Inga fixar hann föreslås.")
    for title, fix_id, result, error in sm["lines"]:
        text = fixar_mod.RESULT_TEXT["sv"].get(result, result)
        body.append(f"* {render._s(title)} ({fix_id}): {text}" + (f" - {render._s(error)}" if error else ""))
    if final:
        lib = final.get("library") or {}
        body.append(f"F.I.X.A.R. {render._s(final.get('version'))}, bibliotek {render._s(lib.get('version'))}, "
                    f"admin: {'ja' if final.get('admin') else 'nej'}")
        for bad in final.get("invalid_entries") or []:
            body.append(f"Ogiltig post (används inte): {render._s(bad.get('id'))} {render._s(bad.get('reason'))}".rstrip())
    return render._section("F.I.X.A.R.", body)


def _wall() -> datetime:
    return datetime.now().astimezone()


def save_upload(conn: db.CountingConnection, results: dict, summary: str, *, client_ip: str, box_ip: str | None,
                link: dict, interface: str = "eth0", fixar_offered: bool = False,
                wall: Callable[[], datetime] = _wall, run_type: str = "pc") -> int:
    """`results` ska vara validerad och sanerad. Returnerar run_id. Kastar OSError/sqlite3.Error vid fel.

    `run_type` är 'pc' (uppladdning från en dator) eller 'phone' (telefonläget, CONTRACT 12c): samma form, samma
    rapportvy; typen styr bara `type` och `trigger` och vilka som får läsa körningen (`can_read`)."""
    finished = wall()
    seconds = results.get("run_seconds")
    started = finished - timedelta(seconds=seconds) if isinstance(seconds, (int, float)) and seconds >= 0 else finished
    overall = map_overall(results.get("overall", ""))
    causes = results.get("most_likely_cause") or []
    computer = clean(results.get("computer"), 63) or "okänd dator"
    result = {
        "run_id": None,
        "type": run_type,
        "target": computer,
        "trigger": run_type,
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
    if fixar_offered:
        # F.I.X.A.R. kommer att fylla i förslag och resultat (update_fixar); tills dess är den "pågår".
        result["fixar"] = {"offered": True, "state": "fixing", "items": [], "final": None}
    return retention.save_run(conn, result, source="web", txt_renderer=render_pc_txt)


def can_read(run: dict | None, client_ip: str) -> bool:
    """Åtkomstregeln (12b.8): en pc-körning, samma uppstart och samma klientadress som laddade upp den."""
    if not run or run.get("type") not in ("pc", "phone"):
        return False
    return run.get("boot_id") == _read_boot_id() and (run.get("pc") or {}).get("client_ip") == client_ip


def update_fixar(conn: db.CountingConnection, run_id: int, fixar: dict) -> bool:
    """Sparar F.I.X.A.R.:s förslag, resultat och slutlogg i körningen och skriver om rapportfilerna.

    Returnerar False om körningen inte finns kvar (gallrad/rensad). Rapportfiler som gallrats skrivs inte på nytt."""
    run = retention.get_run(conn, run_id)
    if run is None or run.get("type") != "pc":  # F.I.X.A.R. finns bara för datorer
        return False
    run["fixar"] = fixar
    with db.transaction(conn):
        conn.execute("UPDATE runs SET result_json = ? WHERE id = ?", (json.dumps(run, ensure_ascii=False), run_id))
    base = paths.reports_dir() / render.report_basename(run_id, run["started_at"])
    for suffix, text in ((".json", render.render_json(run)), (".txt", render_pc_txt(run))):
        target = base.with_suffix(suffix)
        if target.exists():
            atomic.write_text(target, text)
    return True


def list_computers(conn: db.CountingConnection, client_ip: str, limit: int = 200) -> list[dict]:
    """Körningar per datornamn (`target`), bara sådana som den här klienten får läsa (`can_read`, 12b.8).

    Samma regel som för en enskild körning: samma uppstart och samma klientadress. Historiken är alltså aldrig
    längre än den här kabelanslutningen. Nyaste datorn först, nyaste körningen först inom datorn."""
    rows = conn.execute("SELECT id FROM runs WHERE type = 'pc' ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    computers: dict[str, dict] = {}
    for (run_id,) in rows:
        run = retention.get_run(conn, int(run_id))
        if not can_read(run, client_ip):
            continue
        name = run.get("target") or "okänd dator"
        sm = fixar_mod.summarize(run.get("fixar"))
        entry = computers.setdefault(name, {"name": name, "runs": []})
        entry["runs"].append({
            "run_id": run["run_id"], "overall": run["summary"]["overall"], "created": run["finished_at"],
            "fixar": {"offered": sm["offered"], "state": sm["state"], "fixed": sm["fixed"], "counts": sm["counts"]},
        })
    return list(computers.values())


def run_view(run: dict) -> dict:
    """Svaret för GET /pc/runs/<id>.json."""
    pc = run["pc"]
    link = pc.get("link") or {}
    return {
        "fixar": run.get("fixar"),
        "run_id": run["run_id"],
        "overall": run["summary"]["overall"],
        "created": run["finished_at"],
        "results": pc["results"],
        "cable": {"speed_mbps": link.get("speed_mbps"), "duplex": link.get("duplex"),
                  "client_ip": pc.get("client_ip"), "box_ip": pc.get("box_ip")},
    }

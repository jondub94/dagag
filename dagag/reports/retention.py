"""Spara körningar, gallring och `purge` (CONTRACT.md sektion 11 och 14).

Sparandet är atomiskt i den mening kontraktet kräver: körningen, audit-raderna och
rapportfilerna hör ihop. Misslyckas en filskrivning rullas databasen tillbaka och filerna
som hunnit skrivas tas bort. Sortering och gallring sker på `runs.id`, aldrig på tid.
Högst en transaktion för att spara och en för gallring (kravet är max 3).
"""

from __future__ import annotations

import json
import os
import re
import sqlite3

from dagag import paths
from dagag.core import atomic, db
from dagag.reports import render

_REPORT_FILE = re.compile(r"^run-(\d{6,})-\d{8}-\d{6}\.(?:txt|json)$")

RUN_COLUMNS = ("id", "started_at", "finished_at", "boot_id", "clock_synced", "type", "target",
               "trigger", "overall", "root_cause", "ip", "gateway", "dhcp_server",
               "switch_name", "switch_port", "vlan")


# --- filer --------------------------------------------------------------------


def _ensure_reports_dir() -> None:
    d = paths.reports_dir()
    d.mkdir(parents=True, exist_ok=True, mode=0o700)


def _report_files() -> list[tuple[int, "os.PathLike"]]:
    d = paths.reports_dir()
    if not d.is_dir():
        return []
    out = []
    for p in d.iterdir():
        m = _REPORT_FILE.match(p.name)
        if m:
            out.append((int(m.group(1)), p))
    return out


def _delete_report_files(predicate) -> int:
    n = 0
    for run_id, p in _report_files():
        if predicate(run_id):
            try:
                os.unlink(p)
                n += 1
            except FileNotFoundError:
                pass
    return n


def _write_last_run(result: dict) -> None:
    summ = result["summary"]
    data = {"run_id": result["run_id"], "type": result["type"], "overall": summ["overall"],
            "started_at": result["started_at"], "root_cause": summ["root_cause"]}
    try:
        atomic.write_text(paths.last_run_file(), json.dumps(data, ensure_ascii=False) + "\n")
    except OSError:
        pass  # last_run.json är bara en genväg för `status`; körningen är redan sparad


def _remove_last_run_if_gone(conn: sqlite3.Connection) -> None:
    f = paths.last_run_file()
    try:
        run_id = json.loads(f.read_text(encoding="utf-8")).get("run_id")
    except (OSError, ValueError, AttributeError):
        return
    if not conn.execute("SELECT 1 FROM runs WHERE id = ?", (run_id,)).fetchone():
        try:
            f.unlink()
        except FileNotFoundError:
            pass


# --- spara --------------------------------------------------------------------


def save_run(conn: db.CountingConnection, result: dict, calls: list[dict] | tuple = (),
             source: str = "cli", txt_renderer=None) -> int:
    """Sparar körning + audit-rader + rapportfiler och gallrar. Returnerar run_id.

    `calls` är listan från `safe_exec.collect()`: varje externt anrop blir en audit-rad.
    `txt_renderer` byter ut TXT-rapporten (datorläget har en egen, utan TESTER-block); standard är render_txt.
    Kastar OSError/sqlite3.Error om något inte kan sparas; då är ingenting sparat.
    """
    render_txt = txt_renderer or render.render_txt
    summ = result["summary"]
    net = result.get("network") or {}
    sw = result.get("switch") or {}
    written: list = []
    result["run_id"] = None
    try:
        with db.transaction(conn):
            cur = conn.execute(
                "INSERT INTO runs(started_at, finished_at, boot_id, clock_synced, type, target, trigger,"
                " overall, root_cause, ip, gateway, dhcp_server, switch_name, switch_port, vlan, result_json)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (result["started_at"], result["finished_at"], result["boot_id"], int(bool(result["clock_synced"])),
                 result["type"], result.get("target"), result["trigger"], summ["overall"], summ["root_cause"],
                 net.get("ip"), net.get("gateway"), net.get("dhcp_server"),
                 sw.get("name"), sw.get("port"), sw.get("vlan"), "{}"),
            )
            run_id = int(cur.lastrowid)
            result["run_id"] = run_id
            conn.execute("UPDATE runs SET result_json = ? WHERE id = ?",
                         (json.dumps(result, ensure_ascii=False), run_id))
            db._audit(conn, source, "diagnose", {"type": result["type"], "overall": summ["overall"],
                                                 "root_cause": summ["root_cause"]}, run_id)
            for call in calls:
                db._audit(conn, source, "exec", call, run_id)
            _ensure_reports_dir()
            base = paths.reports_dir() / render.report_basename(run_id, result["started_at"])
            for suffix, text in ((".json", render.render_json(result)), (".txt", render_txt(result))):
                target = base.with_suffix(suffix)
                written.append(target)
                atomic.write_text(target, text)
    except BaseException:
        result["run_id"] = None
        for p in written:
            try:
                os.unlink(p)
            except OSError:
                pass
        raise
    _write_last_run(result)
    prune(conn)
    return run_id


# --- gallring och purge ----------------------------------------------------------


def _delete_before(conn: db.CountingConnection, keep_from: int) -> tuple[int, int]:
    """Raderar körningar med id < keep_from och audit-rader som är äldre än den äldsta behållna körningen.

    Returnerar (antal körningar, antal audit-rader). Ingen commit här.
    """
    runs = conn.execute("DELETE FROM runs WHERE id < ?", (keep_from,)).rowcount
    first_kept = conn.execute("SELECT MIN(id) FROM audit_log WHERE run_id >= ?", (keep_from,)).fetchone()[0]
    if first_kept is None:
        audit = conn.execute("DELETE FROM audit_log WHERE run_id < ?", (keep_from,)).rowcount
    else:
        audit = conn.execute("DELETE FROM audit_log WHERE run_id < ? OR id < ?", (keep_from, first_kept)).rowcount
    return runs, audit


def prune(conn: db.CountingConnection) -> dict:
    """Gallring: behåll de `retention_runs` senaste körningarna efter id."""
    keep = int(db.get_setting(conn, "retention_runs"))
    row = conn.execute("SELECT id FROM runs ORDER BY id DESC LIMIT 1 OFFSET ?", (keep - 1,)).fetchone()
    if row is None:
        return {"runs": 0, "audit": 0, "files": 0}
    keep_from = int(row[0])
    with db.transaction(conn):
        runs, audit = _delete_before(conn, keep_from)
    files = _delete_report_files(lambda rid: rid < keep_from)
    return {"runs": runs, "audit": audit, "files": files}


def purge(conn: db.CountingConnection, *, all_runs: bool = False, before: int | None = None,
          source: str = "cli") -> dict:
    """Manuell rensning. all_runs: allt. before: körningar med lägre id.

    Avslutas med wal_checkpoint(TRUNCATE) och VACUUM (secure_delete är alltid på).
    """
    if all_runs == (before is not None):
        raise ValueError("ange antingen all_runs eller before")
    with db.transaction(conn):
        if all_runs:
            runs = conn.execute("DELETE FROM runs").rowcount
            audit = conn.execute("DELETE FROM audit_log").rowcount
            conn.execute(
                "INSERT INTO settings(key, value) VALUES ('last_exported_id', '0')"
                " ON CONFLICT(key) DO UPDATE SET value = '0'")
        else:
            runs, audit = _delete_before(conn, int(before))
        # En rad om själva rensningen, utan kunddata: tekniker ska kunna se att den gjordes.
        db._audit(conn, source, "purge", {"all": all_runs, "before": before, "runs": runs})
    files = _delete_report_files((lambda rid: True) if all_runs else (lambda rid: rid < before))
    if all_runs:
        try:
            paths.last_run_file().unlink()
        except FileNotFoundError:
            pass
    else:
        _remove_last_run_if_gone(conn)
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.execute("VACUUM")
    return {"runs": runs, "audit": audit, "files": files}


# --- läsa ---------------------------------------------------------------------------


def list_runs(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    rows = conn.execute(f"SELECT {', '.join(RUN_COLUMNS)} FROM runs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_run(conn: sqlite3.Connection, run_id: int) -> dict | None:
    """Hela resultatet (result_json) för en körning, eller None."""
    row = conn.execute("SELECT result_json FROM runs WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        return None
    try:
        data = json.loads(row[0])
    except ValueError:
        return None
    return data if isinstance(data, dict) else None

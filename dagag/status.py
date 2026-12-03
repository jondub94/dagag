"""Underlag för `dagag status` (CONTRACT.md sektion 19).

Allt läses live eller ur små filer; inget här ändrar systemet. Saknade uppgifter blir None.
"""

from __future__ import annotations

import json
import os
import shutil
from datetime import date

from dagag import __version__, paths
from dagag.core import sysfs


def _read(path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _mounts() -> list[tuple[str, str]]:
    """[(mountpunkt, fstyp), ...] ur /proc/mounts."""
    text = _read(paths.PROC_MOUNTS) or ""
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 3:
            out.append((parts[1].replace("\\040", " "), parts[2]))
    return out


def _fs_type_for(path: str, mounts: list[tuple[str, str]]) -> str | None:
    best, fstype = "", None
    target = os.path.abspath(path)
    for mp, ft in mounts:
        if (target == mp or target.startswith(mp.rstrip("/") + "/") or mp == "/") and len(mp) >= len(best):
            best, fstype = mp, ft
    return fstype


def _dubar_version() -> str | None:
    tag = _read(paths.DUBAR_DIR / "DAGAG_DUBAR_TAG")
    return tag.splitlines()[0][:64] if tag else None


def _days_since_update() -> int | None:
    raw = _read(paths.ETC_DIR / "last-update")
    if not raw:
        return None
    try:
        days = (date.today() - date.fromisoformat(raw.splitlines()[0][:10])).days
    except ValueError:
        return None
    return days if days >= 0 else None  # negativt = klockan är fel, åldern är okänd


def _update_clock_skewed() -> bool:
    """True om last-update ligger i framtiden (klockan går fel)."""
    raw = _read(paths.ETC_DIR / "last-update")
    if not raw:
        return False
    try:
        return date.fromisoformat(raw.splitlines()[0][:10]) > date.today()
    except ValueError:
        return False


def _settings() -> tuple[dict, str | None]:
    if not paths.db_file().exists():
        return {}, "databasen saknas – kör `make init`"
    try:
        from dagag.core import db

        conn = db.connect()
        try:
            return db.all_settings(conn), None
        finally:
            conn.close()
    except Exception as exc:  # trasig databas eller ogiltigt värde ska inte stoppa status
        return {}, f"kan inte läsa inställningar: {exc}"


def collect() -> dict:
    from dagag.core import safe_exec
    from dagag.parsers import ip as ip_parser

    settings, settings_error = _settings()
    iface = settings.get("interface", "eth0")
    link = sysfs.link_info(iface)

    addr = {"ipv4": [], "has_lease": False, "link_local_only": False}
    addr_error = None
    if link["exists"]:
        res = safe_exec.ip_addr(iface)
        if res.ok:
            addr = ip_parser.parse_addr(res.stdout)
        else:
            addr_error = res.error or f"ip avslutades med kod {res.returncode}"

    if not link["exists"] or not link["carrier"]:
        mode = "ingen länk"
    elif addr_error:
        mode = "okänt (kunde inte läsa adresser)"
    elif addr["link_local_only"]:
        mode = "dator (ingen DHCP, 169.254-adress)"
    elif addr["has_lease"]:
        mode = "uttag"
    else:
        mode = "väntar på adress"

    last_run = None
    raw = _read(paths.last_run_file())
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                last_run = {k: data.get(k) for k in ("run_id", "type", "overall", "started_at", "root_cause")}
        except json.JSONDecodeError:
            last_run = None  # ogiltig fil = ingen körning än

    mounts = _mounts()
    root_fs = _fs_type_for("/", mounts)
    data_dir = paths.DATA_DIR
    data_fs = _fs_type_for(str(data_dir), mounts)
    try:
        usage = shutil.disk_usage(data_dir if data_dir.exists() else data_dir.parent)
        free_mb = usage.free // (1024 * 1024)
    except OSError:
        free_mb = None

    warnings = []
    if settings_error:
        warnings.append(settings_error)
    if addr_error:
        warnings.append(f"kunde inte läsa adresser: {addr_error}")
    if data_fs in ("overlay", "tmpfs"):
        warnings.append(f"{data_dir} ligger på {data_fs}: data försvinner vid omstart")
    days = _days_since_update()
    if days is not None and days > 60:
        warnings.append(f"{days} dagar sedan senaste systemuppdatering")
    if link["exists"] is False:
        warnings.append(f"interfacet {iface} finns inte")
    if not paths.TIMESYNC_FLAG.exists():
        warnings.append("klockan är inte synkad (ingen NTP)")
    if link["exists"] and link["carrier"] and not addr_error and not addr["ipv4"]:
        warnings.append("ingen IPv4-adress – väntar på DHCP (ingen router eller DHCP-server på kabeln?)")

    return {
        "version": __version__,
        "dubar_version": _dubar_version(),
        "mode": mode,
        "interface": iface,
        "link": {k: link[k] for k in ("carrier", "speed_mbps", "duplex", "mac")},
        "ipv4": [f"{a['address']}/{a['prefixlen']}" for a in addr["ipv4"]],
        "link_local": next((a["address"] for a in addr["ipv4"] if a["link_local"]), None),
        "last_run": last_run,
        "clock_synced": paths.TIMESYNC_FLAG.exists(),
        "overlay_active": root_fs == "overlay",
        "data_dir": str(data_dir),
        "data_dir_fs": data_fs,
        "data_free_mb": free_mb,
        "web_enabled": settings.get("web_enabled") == "1" if settings else None,
        "days_since_update": days,
        "update_age_unknown": _update_clock_skewed(),
        "warnings": warnings,
    }


def _yn(v) -> str:
    return "okänt" if v is None else ("ja" if v else "nej")


def render(d: dict) -> str:
    link = d["link"]
    speed = f"{link['speed_mbps']} Mbps" if link["speed_mbps"] else "okänd hastighet"
    duplex = f"{link['duplex']} duplex" if link["duplex"] else ""
    carrier = {True: "uppe", False: "nere", None: "okänd"}[link["carrier"]]
    lr = d["last_run"]
    last = f"#{lr.get('run_id')} {lr.get('type')} {lr.get('overall')} ({lr.get('started_at')})" if lr else "ingen körning än"
    lines = [
        f"D.A.G.A.G. {d['version']}   D.U.B.A.R. {d['dubar_version'] or 'saknas'}",
        f"Läge:          {d['mode']}",
        f"Interface:     {d['interface']} {carrier}, {speed} {duplex}".rstrip(),
        f"MAC:           {link['mac'] or 'okänd'}",
        f"IPv4:          {', '.join(d['ipv4']) or 'ingen'}",
        f"Senaste:       {last}",
        f"Klocka synkad: {_yn(d['clock_synced'])}",
        f"Overlay:       {_yn(d['overlay_active'])}",
        f"Data:          {d['data_dir']} ({d['data_dir_fs'] or 'okänt fs'}, {d['data_free_mb'] if d['data_free_mb'] is not None else '?'} MB fritt)",
        f"Admin-webb:    {_yn(d['web_enabled'])}",
    ]
    if d["days_since_update"] is not None:
        lines.append(f"Uppdaterad:    för {d['days_since_update']} dagar sedan")
    elif d.get("update_age_unknown"):
        lines.append("Uppdaterad:    okänd (klockan är inte synkad)")
    for w in d["warnings"]:
        lines.append(f"VARNING: {w}")
    return "\n".join(lines)


def audit(d: dict) -> None:
    """Loggar att status kördes, om databasen finns. Får aldrig få status att misslyckas."""
    if not paths.db_file().exists():
        return
    try:
        from dagag.core import db

        conn = db.connect()
        try:
            db.audit(conn, "cli", "status", {"mode": d["mode"]})
        finally:
            conn.close()
    except Exception:
        pass

"""Välkomstskärmen vid SSH-inloggning (`dagag welcome`).

Ska gå snabbt på en Pi 2 och får aldrig kasta ett undantag eller kräva något som saknas: inga nätverksanrop,
ingen diagnos, ingen Flask och inga mascot-bilder. Varje uppgift hämtas för sig och blir None om den inte går
att läsa, och då hoppar skärmen över raden. Skärmen visas som root via /etc/update-motd.d, så ingenting här
får skriva till databasen eller skapa filer i DATA_DIR (SQLite öppnas skrivskyddat och `immutable`).
"""

from __future__ import annotations

import ipaddress
import json
import re
from datetime import datetime

SERVICES = (("webb", "dagag-web"), ("fältläge", "dagag-field"))
PORT = 8080
PAGES = (("Startsidan", ""), ("Datorläget", "pc"), ("Manualen", "manual"), ("Poseditorn", "poser"), ("Spelet Mycel", "spel"), ("G.Y.M.", "gym"),
         ("M.E.E.P.", "meep"), ("U.P.L.I.N.K.", "uplink"))
COMMANDS = (("dagag status", "läge, länk och adresser"),
            ("dagag diagnose network", "kör nätverkstestet"),
            ("dagag runs list", "senaste körningarna"),
            ("dagag help", "alla kommandon"))
_IFACE_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,15}$")


# --- insamling (allt fail-soft) -----------------------------------------------------------------



def _is_link_local(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_link_local
    except ValueError:
        return False

def _soft(fn, *a):
    try:
        return fn(*a)
    except Exception:
        return None


def _interface() -> str:
    """`interface` ur inställningarna, annars eth0. Skrivskyddad och immutable så att root inte skapar -wal/-shm."""
    try:
        import sqlite3

        from dagag import paths

        db = paths.db_file()
        if db.exists():
            conn = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True, timeout=1)
            try:
                row = conn.execute("SELECT value FROM settings WHERE key = 'interface'").fetchone()
            finally:
                conn.close()
            if row and _IFACE_RE.match(str(row[0])):
                return str(row[0])
    except Exception:
        pass
    return "eth0"


def _ipv4(iface: str) -> str | None:
    from dagag.core import safe_exec
    from dagag.parsers import ip as ip_parser

    res = safe_exec.ip_addr(iface)
    if not res.ok:
        return None
    addrs = ip_parser.parse_addr(res.stdout)["ipv4"]
    return addrs[0]["address"] if addrs else None


def _link(iface: str) -> str:
    from dagag.core import sysfs

    info = sysfs.link_info(iface)
    if not info["exists"]:
        return f"{iface} saknas"
    if not info["carrier"]:
        return f"{iface} ingen länk"
    parts = [iface]
    if info["speed_mbps"]:
        parts.append(f"{info['speed_mbps']} Mbit")
    if info["duplex"]:
        parts.append(info["duplex"])
    return " ".join(parts)


def _service_states() -> dict[str, bool] | None:
    """{'dagag-web': True, ...} via `systemctl is-active` (ett anrop). None om systemctl inte gick att köra."""
    from dagag.core import safe_exec

    units = [u for _, u in SERVICES]
    res = safe_exec.systemctl_is_active(units)
    if res.error:  # saknas, timeout osv. (returkod 3 = någon enhet inte aktiv, det är normalt)
        return None
    lines = res.stdout.split()
    return {u: (i < len(lines) and lines[i] == "active") for i, u in enumerate(units)}


def _microbit() -> bool:
    from dagag.field import microbit

    return microbit.find_device() is not None


def _last_run() -> dict | None:
    """Senaste körningen ur state/last_run.json (samma genväg som `status`; databasen behöver inte öppnas)."""
    from dagag import paths

    data = json.loads(paths.last_run_file().read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("run_id") is None:
        return None
    return {k: data.get(k) for k in ("run_id", "type", "overall", "started_at", "root_cause")}


def format_when(started_at, now: datetime | None = None) -> str | None:
    """'i dag 11:15', 'i går 09:02', annars '2026-11-20'."""
    try:
        when = datetime.fromisoformat(str(started_at))
        now = now or datetime.now()
        if when.tzinfo is not None:
            when = when.astimezone().replace(tzinfo=None)
        days = (now.date() - when.date()).days
    except (TypeError, ValueError):
        return None
    if days == 0:
        return f"i dag {when:%H:%M}"
    if days == 1:
        return f"i går {when:%H:%M}"
    return f"{when:%Y-%m-%d}"


def collect() -> dict:
    iface = _soft(_interface) or "eth0"
    return {
        "interface": iface,
        "ipv4": _soft(_ipv4, iface),
        "link": _soft(_link, iface),
        "services": _soft(_service_states),
        "microbit": _soft(_microbit),
        "last_run": _soft(_last_run),
    }


# --- utskrift -----------------------------------------------------------------------------------


# Hälsningar från hela världen. Välkomstskärmen tar en ny varje gång, så man lär sig något på vägen.
# Skrivna med latinska bokstäver så att de syns i alla terminaler (PowerShell, Mac, Linux).
GREETINGS: tuple[tuple[str, str], ...] = (
    ("Halloj", "svenska"), ("Hej", "danska"), ("Hei", "norska"), ("Moi", "finska"), ("Halló", "isländska"),
    ("Tere", "estniska"), ("Labas", "litauiska"), ("Sveiki", "lettiska"), ("Hallo", "tyska"), ("Hoi", "nederländska"),
    ("Bonjour", "franska"), ("Hola", "spanska"), ("Olá", "portugisiska"), ("Ciao", "italienska"), ("Bon dia", "katalanska"),
    ("Kaixo", "baskiska"), ("Dia dhuit", "iriska"), ("Shwmae", "walesiska"), ("Hello", "engelska"), ("Moien", "luxemburgska"),
    ("Grüezi", "schweizertyska"), ("Servus", "österrikisk tyska"), ("Cześć", "polska"), ("Ahoj", "tjeckiska"), ("Szia", "ungerska"),
    ("Bună", "rumänska"), ("Zdravo", "serbiska"), ("Bok", "kroatiska"), ("Zdravo", "slovenska"), ("Zdraveite", "bulgariska"),
    ("Privet", "ryska"), ("Pryvit", "ukrainska"), ("Yassou", "grekiska"), ("Përshëndetje", "albanska"), ("Merhaba", "turkiska"),
    ("Barev", "armeniska"), ("Gamarjoba", "georgiska"), ("Salam", "azerbajdzjanska"), ("Salam", "persiska"), ("Marhaba", "arabiska"),
    ("Shalom", "hebreiska"), ("Namaste", "hindi"), ("Vanakkam", "tamil"), ("Nomoshkar", "bengali"), ("Sat sri akal", "punjabi"),
    ("Ayubowan", "singalesiska"), ("Namaste", "nepalesiska"), ("Konnichiwa", "japanska"), ("Ni hao", "kinesiska"), ("Annyeong", "koreanska"),
    ("Sawasdee", "thailändska"), ("Xin chào", "vietnamesiska"), ("Halo", "indonesiska"), ("Kumusta", "filippinska"), ("Sain baina uu", "mongoliska"),
    ("Jambo", "swahili"), ("Sawubona", "zulu"), ("Molo", "xhosa"), ("Iska warran", "somaliska"), ("Selam", "amhariska"),
    ("Sannu", "hausa"), ("Bawo ni", "yoruba"), ("Ndewo", "igbo"), ("Mbote", "lingala"), ("Dumela", "sesotho"),
    ("Kia ora", "maori"), ("Aloha", "hawaiiska"), ("Talofa", "samoanska"), ("Bula", "fijianska"), ("Kwe kwe", "mohawk"),
    ("Aluu", "grönländska"), ("Buorre beaivi", "nordsamiska"), ("Saluton", "esperanto"), ("Salve", "latin"), ("Nuqneh", "klingonska"),
)


def greeting(rng=None) -> str:
    """En slumpad hälsning med språket inom parentes, t.ex. "Bonjour (hej på franska)! Härligt att du är här!"."""
    import random
    word, lang = (rng or random).choice(GREETINGS)
    return f"{word} (hej på {lang})! Härligt att du är här!"


def render(data: dict, color: bool = False, now: datetime | None = None) -> str:
    def paint(code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if color else text

    bright = lambda t: paint("1;92", t)  # noqa: E731
    dim = lambda t: paint("2", t)  # noqa: E731
    ip = data.get("ipv4")

    lines = [f"  {bright('D.A.G.A.G.')} · Diagnostic And General Administration Grid",
             "  " + data.get("greeting", greeting()), ""]

    status = [ip or "ingen IP"]
    if data.get("link"):
        status.append(data["link"])
    services = data.get("services")
    if services is not None:
        marks = []
        for label, unit in SERVICES:
            marks.append(f"{label} {paint('32', '●') if services.get(unit) else paint('31', '○')}")
        status.append(" ".join(marks))
    if data.get("microbit"):
        status.append("micro:bit ansluten")
    plain = "  Pin  " + " · ".join(re.sub(r"\033\[[0-9;]*m", "", p) for p in status)
    if len(plain) > 80 and len(status) > 1:  # får plats på 80 kolumner: sista delen på egen rad
        lines.append(f"  {dim('Pin')}  " + " · ".join(status[:-1]))
        lines.append("       " + status[-1])
    else:
        lines.append(f"  {dim('Pin')}  " + " · ".join(status))

    lr = data.get("last_run")
    if lr:
        overall = str(lr.get("overall") or "?")
        cause = f" ({lr['root_cause']})" if lr.get("root_cause") and overall.upper() != "OK" else ""
        when = format_when(lr.get("started_at"), now)
        lines.append(f"  {dim('Senaste test')}  #{lr.get('run_id')}  {overall}{cause}" + (f"  {when}" if when else ""))
    lines.append("")

    lines.append("  I webbläsaren (direktkabel)")
    for label, page in PAGES:
        lines.append(f"    {dim(label.ljust(14))}http://dagag.local:{PORT}/{page}")
    if ip and _is_link_local(ip):
        lines.append(dim(f"    eller http://{ip}:{PORT}/…"))
    elif ip:
        # Pin sitter i ett vanligt nät: manualen, Mycel och G.Y.M. öppna, resten efter inloggning
        lines.append("")
        lines.append(f"  I nätverket ({ip})")
        lines.append(f"    {dim('Startsidan'.ljust(14))}http://{ip}:{PORT}/")
        lines.append(f"    {dim('Öppet'.ljust(14))}/manual /spel /gym /meep /uplink")
        lines.append(f"    {dim('Logga in'.ljust(14))}http://{ip}:{PORT}/login  (poser, pc)")
        lines.append(dim("    Lösenord: sudo dagag web password"))
    lines.append("")

    lines.append("  Här i terminalen")
    for cmd, text in COMMANDS:
        lines.append(f"    {cmd.ljust(25)}{dim(text)}")
    return "\n".join(lines)

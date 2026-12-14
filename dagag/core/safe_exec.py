"""Den ENDA vägen till subprocess i Dagag (CONTRACT.md sektion 6).

Anroparen skickar aldrig egna argument. Varje tillåten operation är en egen funktion
som bygger argv själv av validerade parametrar. Inget kastar exception till anroparen:
fel kommer tillbaka som ExecResult med ok=False och error satt.
"""

from __future__ import annotations

import contextlib
import contextvars
import ipaddress
import os
import re
import shutil
import signal
import subprocess
import time
from dataclasses import dataclass
from typing import Iterator

from dagag import paths
from dagag.config import valid_hostname

SAFE_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
SAFE_ENV = {"PATH": SAFE_PATH, "LC_ALL": "C"}
MAX_TIMEOUT_S = 60

TOOLS = ("ip", "ping", "dig", "lldpcli", "nmcli", "systemctl")

_IFACE_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,15}$")
_UNIT_RE = re.compile(r"^[a-z0-9][a-z0-9_.@-]{0,63}$")

_PERMISSION_MARKERS = (
    "operation not permitted",
    "permission denied",
    "unable to connect to socket",  # lldpcli utan åtkomst till /run/lldpd.socket
)


@dataclass(frozen=True)
class ExecResult:
    ok: bool
    returncode: int
    stdout: str
    stderr: str
    error: str | None
    duration_ms: int
    argv: tuple[str, ...]


class ValidationError(ValueError):
    pass


# --- insamling av anrop per diagnoskörning (skrivs till audit_log av anroparen) ---

_calls: contextvars.ContextVar[list | None] = contextvars.ContextVar("dagag_calls", default=None)


@contextlib.contextmanager
def collect() -> Iterator[list[dict]]:
    """Samlar alla anrop i blocket: [{argv, ok, error, duration_ms}, ...]."""
    bucket: list[dict] = []
    token = _calls.set(bucket)
    try:
        yield bucket
    finally:
        _calls.reset(token)


def _record(res: ExecResult) -> ExecResult:
    bucket = _calls.get()
    if bucket is not None:
        bucket.append(
            {"argv": list(res.argv), "ok": res.ok, "error": res.error, "duration_ms": res.duration_ms}
        )
    return res


# --- binärer ----------------------------------------------------------------

_bin_cache: dict[str, str | None] = {}


def _which(name: str) -> str | None:
    if name not in _bin_cache:
        _bin_cache[name] = shutil.which(name, path=SAFE_PATH)
    return _bin_cache[name]


def reset_cache() -> None:
    """För tester."""
    _bin_cache.clear()


# --- validering -------------------------------------------------------------


def _no_dash(value: str) -> str:
    if value.startswith("-"):
        raise ValidationError(f"värdet får inte börja med '-': {value!r}")
    return value


def v_ipv4(value: str) -> str:
    _no_dash(value)
    try:
        ip = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValidationError(f"ogiltig IP-adress: {value!r}") from exc
    if ip.version != 4:
        raise ValidationError(f"bara IPv4 i v1: {value!r}")
    return str(ip)


def v_hostname(value: str) -> str:
    _no_dash(value)
    if not valid_hostname(value):
        raise ValidationError(f"ogiltigt värdnamn: {value!r}")
    return value


def v_target(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValidationError("tomt mål")
    try:
        return v_ipv4(value)
    except ValidationError:
        pass
    if "%" in value or ":" in value:
        raise ValidationError(f"ogiltigt mål: {value!r}")
    return v_hostname(value)


def v_interface(value: str) -> str:
    _no_dash(value)
    if not _IFACE_RE.match(value) or value in (".", ".."):
        raise ValidationError(f"ogiltigt interfacenamn: {value!r}")
    if not (paths.SYSFS_NET_ROOT / value).exists():
        raise ValidationError(f"interfacet finns inte: {value!r}")
    return value


def v_int(value: int, lo: int, hi: int, name: str) -> str:
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValidationError(f"{name} måste vara ett heltal {lo}–{hi}, fick {value!r}")
    return str(value)


def v_interval(value: float) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.2 <= value <= 5.0:
        raise ValidationError(f"interval_s måste vara 0.2–5.0, fick {value!r}")
    return f"{float(value):g}"


# --- körning ----------------------------------------------------------------


def _fail(argv: tuple[str, ...], error: str, duration_ms: int = 0) -> ExecResult:
    return _record(ExecResult(False, -1, "", "", error, duration_ms, argv))


def _run(tool: str, args: list[str], timeout: int) -> ExecResult:
    """Kör ett vitlistat verktyg. Kastar aldrig."""
    argv_display = (tool, *args)
    if tool not in TOOLS:
        return _fail(argv_display, f"validation: tool not allowed: {tool}")
    binary = _which(tool)
    if not binary:
        return _fail(argv_display, f"unavailable: tool not installed: {tool}")
    timeout = max(1, min(int(timeout), MAX_TIMEOUT_S))
    argv = (binary, *args)
    start = time.monotonic()
    try:
        proc = subprocess.run(
            list(argv),
            shell=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=dict(SAFE_ENV),
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return _fail(argv, "timeout", int((time.monotonic() - start) * 1000))
    except OSError as exc:
        return _fail(argv, f"unavailable: {exc.strerror or exc}", int((time.monotonic() - start) * 1000))
    duration = int((time.monotonic() - start) * 1000)
    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    error = None
    low = (stderr + "\n" + stdout).lower()
    if proc.returncode != 0 and any(m in low for m in _PERMISSION_MARKERS):
        error = "unavailable: " + next(m for m in _PERMISSION_MARKERS if m in low)
    elif tool == "ping" and "network is unreachable" in low:
        error = "unreachable: network is unreachable"
    return _record(ExecResult(proc.returncode == 0 and error is None, proc.returncode, stdout, stderr, error, duration, argv))


def _guard(tool: str, build) -> ExecResult:
    try:
        args, timeout = build()
    except ValidationError as exc:
        return _fail((tool,), f"validation: {exc}")
    return _run(tool, args, timeout)


# --- tillåtna operationer -----------------------------------------------------


def ip_addr(interface: str) -> ExecResult:
    """ip -j addr show dev <iface>"""
    return _guard("ip", lambda: (["-j", "addr", "show", "dev", v_interface(interface)], 5))


def ip_route() -> ExecResult:
    """ip -j route show"""
    return _guard("ip", lambda: (["-j", "route", "show"], 5))


def ping(target: str, count: int = 4, interval_s: float = 0.2, wait_s: int = 2) -> ExecResult:
    """ping -n -c <count> -i <interval> -W <wait> <target>"""

    def build():
        t = v_target(target)
        c = v_int(count, 1, 50, "count")
        i = v_interval(interval_s)
        w = v_int(wait_s, 1, 10, "wait_s")
        timeout = min(MAX_TIMEOUT_S, int(count * interval_s + wait_s + 5))
        return ["-n", "-c", c, "-i", i, "-W", w, t], timeout

    return _guard("ping", build)


def dig(name: str, server: str | None = None, timeout_s: int = 3, tries: int = 1) -> ExecResult:
    """dig -r +time=<t> +tries=<n> [@server] <name> A"""

    def build():
        n = v_hostname(name)
        t = v_int(timeout_s, 1, 60, "timeout_s")
        tr = v_int(tries, 1, 5, "tries")
        args = ["-r", f"+time={t}", f"+tries={tr}"]
        if server is not None:
            args.append("@" + v_ipv4(server))
        args += [n, "A"]
        return args, min(MAX_TIMEOUT_S, timeout_s * tries + 5)

    return _guard("dig", build)


def lldp_neighbors(interface: str) -> ExecResult:
    """lldpcli -f json0 show neighbors ports <iface> details"""
    return _guard(
        "lldpcli",
        lambda: (["-f", "json0", "show", "neighbors", "ports", v_interface(interface), "details"], 10),
    )


def nm_dhcp4(interface: str) -> ExecResult:
    """nmcli -t -f DHCP4 device show <iface>"""
    return _guard("nmcli", lambda: (["-t", "-f", "DHCP4", "device", "show", v_interface(interface)], 10))


def systemctl_is_active(units: list[str]) -> ExecResult:
    """systemctl is-active <enhet>... (en rad per enhet på stdout; returkod 3 när någon inte är aktiv är normalt)."""

    def build():
        if not units or len(units) > 8:
            raise ValidationError("1–8 enheter")
        for u in units:
            _no_dash(u)
            if not _UNIT_RE.match(u):
                raise ValidationError(f"ogiltigt enhetsnamn: {u!r}")
        return ["is-active", *units], 3

    return _guard("systemctl", build)


# --- telefonläget (CONTRACT.md 12c) ---------------------------------------------------------------------
# Egen sektion eftersom kollen tar upp till två minuter (MAX_TIMEOUT_S gäller inte) och körs i en egen processgrupp
# (en hängd adb ska dödas helt). Anropen loggas aldrig i `collect()`: argv kan innehålla en iPhones udid, och
# serienummer, udid och namn får inte hamna i audit_log eller i någon fil.

PHONE_TOOLS = ("adb", "idevice_id", "idevicepair", "bash")
PHONE_MAX_OUTPUT = 64 * 1024
UDID_RE = re.compile(r"^[0-9A-Fa-f-]{24,40}$")
PHONE_CHECK_TIMEOUT_S = 120


def phone_tool_path() -> str:
    """Verktygen får ligga i /usr/local/bin också. Tester pekar om med DAGAG_PHONE_TOOL_PATH."""
    return os.environ.get("DAGAG_PHONE_TOOL_PATH") or ("/usr/local/bin:" + SAFE_PATH)


def phone_which(name: str) -> str | None:
    return shutil.which(name, path=phone_tool_path())


def _phone_env() -> dict[str, str]:
    home = paths.DATA_DIR / "adb"  # adb-nycklarna: "Tillåt alltid" på telefonen överlever omstart
    try:
        home.mkdir(mode=0o700, parents=True, exist_ok=True)
    except OSError:
        pass  # saknas den går adb ändå (nyckeln blir tillfällig); INSTALL.md skapar katalogen
    return {"PATH": phone_tool_path(), "HOME": str(home), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "NO_OPEN": "1"}


def _phone_run(tool: str, args: list[str], timeout: int) -> ExecResult:
    """Kör ett vitlistat telefonverktyg utan skal, med tidsgräns, i egen processgrupp. Kastar aldrig. Ingen `_record`."""
    shown = (tool,)
    if tool not in PHONE_TOOLS:
        return ExecResult(False, -1, "", "", f"validation: tool not allowed: {tool}", 0, shown)
    binary = phone_which(tool)
    if not binary:
        return ExecResult(False, -1, "", "", f"unavailable: tool not installed: {tool}", 0, shown)
    start = time.monotonic()
    try:
        proc = subprocess.Popen([binary, *args], shell=False, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, env=_phone_env(), start_new_session=True, text=True,
                                encoding="utf-8", errors="replace")
    except OSError as exc:
        return ExecResult(False, -1, "", "", f"unavailable: {exc.strerror or exc}", 0, shown)
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        proc.communicate()
        return ExecResult(False, -1, "", "", "timeout", int((time.monotonic() - start) * 1000), shown)
    return ExecResult(proc.returncode == 0, proc.returncode, (out or "")[:PHONE_MAX_OUTPUT], "", None,
                      int((time.monotonic() - start) * 1000), shown)


def valid_udid(value: object) -> bool:
    """^[0-9A-Fa-f-]{24,40}$, och aldrig ett argument som börjar med '-'."""
    return isinstance(value, str) and bool(UDID_RE.fullmatch(value)) and not value.startswith("-")


def _v_udid(value: str) -> str:
    if not valid_udid(value):
        raise ValidationError("ogiltigt udid")
    return value


def adb_devices() -> ExecResult:
    """adb devices -l (läser bara vilka telefoner som sitter i)"""
    return _phone_run("adb", ["devices", "-l"], 8)


def idevice_id_list() -> ExecResult:
    """idevice_id -l"""
    return _phone_run("idevice_id", ["-l"], 8)


def idevicepair_validate(udid: str) -> ExecResult:
    """idevicepair -u <udid> validate (bara läsning)"""
    try:
        return _phone_run("idevicepair", ["-u", _v_udid(udid), "validate"], 8)
    except ValidationError as exc:
        return _fail(("idevicepair",), f"validation: {exc}")


def idevicepair_pair(udid: str) -> ExecResult:
    """idevicepair -u <udid> pair. Anropas BARA efter ett uttryckligt klick på "Para ihop" i sidan."""
    try:
        return _phone_run("idevicepair", ["-u", _v_udid(udid), "pair"], 30)
    except ValidationError as exc:
        return _fail(("idevicepair",), f"validation: {exc}")


def phone_check(script: str, out_dir: str, lang: str, anonymize: bool, host_time_unknown: bool) -> ExecResult:
    """bash <script> --lang <sv|en> --no-open --json-only --out <dir> [--adb <sökväg>] [--anonymize] [--host-time-unknown]

    `script` är D.U.B.A.R.:s telefonkoll (fast sökväg från appen), `out_dir` en tillfällig katalog."""
    args = [script, "--lang", "en" if lang == "en" else "sv", "--no-open", "--json-only", "--out", out_dir]
    adb = phone_which("adb")
    if adb:
        args += ["--adb", adb]
    if anonymize:
        args.append("--anonymize")
    if host_time_unknown:
        args.append("--host-time-unknown")
    return _phone_run("bash", args, PHONE_CHECK_TIMEOUT_S)

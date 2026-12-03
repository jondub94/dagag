"""Konfiguration (CONTRACT.md sektion 5).

- Hemligheter och uppstartsvärden kommer från miljön (systemd läser /etc/dagag/dagag.env
  med EnvironmentFile=). Filen läses aldrig med en shell.
- Allt som kan skilja mellan arbetsplatser ligger i settings-tabellen och ändras med
  `dagag settings set`. Standardvärdena är neutrala och pekar inte på någon särskild
  organisation, så att lådan fungerar på vilken arbetsplats som helst.
"""

from __future__ import annotations

import ipaddress
import os
import re
from dataclasses import dataclass
from typing import Callable


class ConfigError(ValueError):
    """Ogiltigt konfigurationsvärde. CLI svarar med exitkod 3."""


_IFACE_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,15}$")
_LABEL_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")


def _ipv4(value: str) -> str:
    try:
        ip = ipaddress.ip_address(value.strip())
    except ValueError as exc:
        raise ConfigError(f"inte en IPv4-adress: {value!r}") from exc
    if ip.version != 4:
        raise ConfigError(f"bara IPv4 stöds i v1: {value!r}")
    return str(ip)


def valid_hostname(value: str) -> bool:
    if not value or len(value) > 253 or value.startswith("-"):
        return False
    labels = value.rstrip(".").split(".")
    if not all(_LABEL_RE.match(lbl) for lbl in labels):
        return False
    last = labels[-1]
    if last.isdigit() or last.lower().startswith("0x"):
        return False
    return True


def _hostname(value: str) -> str:
    v = value.strip()
    if not valid_hostname(v):
        raise ConfigError(f"ogiltigt värdnamn: {value!r}")
    return v


def _interface(value: str) -> str:
    v = value.strip()
    if not _IFACE_RE.match(v) or v.startswith("-") or v in (".", ".."):
        raise ConfigError(f"ogiltigt interfacenamn: {value!r}")
    return v


def _host_port(value: str) -> str:
    host, sep, port = value.strip().rpartition(":")
    if not sep:
        raise ConfigError(f"förväntade värd:port, fick {value!r}")
    try:
        host = _ipv4(host)
    except ConfigError:
        host = _hostname(host)
    _int_range(1, 65535)(port)
    return f"{host}:{int(port)}"


def _ipv4_list(value: str) -> str:
    items = [x for x in (p.strip() for p in value.split(",")) if x]
    if not items or len(items) > 5:
        raise ConfigError("ange 1–5 IPv4-adresser separerade med komma")
    return ",".join(_ipv4(x) for x in items)


def _int_range(lo: int, hi: int) -> Callable[[str], str]:
    def check(value: str) -> str:
        v = str(value).strip()
        if not re.fullmatch(r"\d{1,9}", v):
            raise ConfigError(f"förväntade ett heltal {lo}–{hi}, fick {value!r}")
        n = int(v)
        if not lo <= n <= hi:
            raise ConfigError(f"värdet måste vara {lo}–{hi}, fick {n}")
        return str(n)

    return check


def _bool01(value: str) -> str:
    v = str(value).strip()
    if v not in ("0", "1"):
        raise ConfigError(f"förväntade 0 eller 1, fick {value!r}")
    return v


@dataclass(frozen=True)
class Setting:
    key: str
    default: str
    check: Callable[[str], str]
    help: str
    user_settable: bool = True


SETTINGS: dict[str, Setting] = {
    s.key: s
    for s in [
        Setting("interface", "eth0", _interface, "Interface som diagnosticeras"),
        Setting("dns_test_name", "example.com", _hostname, "Namn som slås upp i DNS-testet"),
        Setting("external_ping_ip", "1.1.1.1", _ipv4, "Extern IP för ping"),
        Setting("external_tcp_target", "1.1.1.1:443", _host_port, "Extern TCP-test (värd:port)"),
        Setting("extra_dns_servers", "1.1.1.1,8.8.8.8", _ipv4_list, "Extra DNS-servrar för `diagnose dns`"),
        Setting("dhcp_wait_s", "45", _int_range(5, 300), "Max väntan på IPv4 från länk-upp (s)"),
        Setting("lldp_wait_s", "65", _int_range(0, 300), "Max väntan på LLDP/CDP från länk-upp (s)"),
        Setting("gateway_ping_count", "10", _int_range(1, 50), "Antal ping mot gateway"),
        Setting("latency_warn_ms", "20", _int_range(1, 10000), "WARN-gräns för gateway-latens (ms)"),
        Setting("loss_warn_pct", "1", _int_range(0, 100), "WARN-gräns för paketförlust (%)"),
        Setting("loss_fail_pct", "20", _int_range(1, 100), "FAIL-gräns för paketförlust (%)"),
        Setting("retention_runs", "500", _int_range(10, 5000), "Max antal sparade körningar"),
        Setting("web_enabled", "0", _bool01, "Admin-dashboarden på (1) eller av (0)"),
        Setting("pc_mode_enabled", "1", _bool01, "Datorläget på (1) eller av (0)"),
        Setting("pc_token_ttl_s", "1800", _int_range(60, 86400), "Giltighetstid för D.U.B.A.R.-startfil (s)"),
        Setting("pc_max_upload_kb", "2048", _int_range(64, 16384), "Största uppladdning i datorläget (KB)"),
        Setting("last_exported_id", "0", _int_range(0, 10**9), "Sätts av USB-exporten", user_settable=False),
    ]
}


def validate(key: str, value: str) -> str:
    """Kontrollerar och normaliserar ett värde. Kastar ConfigError."""
    if key not in SETTINGS:
        raise ConfigError(f"okänd inställning: {key!r}")
    return SETTINGS[key].check(str(value))


def defaults() -> dict[str, str]:
    return {k: s.default for k, s in SETTINGS.items()}


# --- miljö (.env via systemd) -------------------------------------------------

_ENV_EXAMPLE_SECRET = "BYT-UT-MOT-64-HEX-TECKEN"


@dataclass(frozen=True)
class AdminConfig:
    user: str
    password_hash: str
    secret_key: str
    bind_host: str
    bind_port: int


def admin_config(environ: dict[str, str] | None = None) -> AdminConfig:
    """Värden för admin-dashboarden. Kastar ConfigError om de är svaga eller saknas.

    Datorläget behöver inte dessa och ska köras även när den här funktionen kastar.
    """
    env = os.environ if environ is None else environ
    secret = env.get("DAGAG_SECRET_KEY", "")
    if len(secret.encode()) < 32 or secret == _ENV_EXAMPLE_SECRET:
        raise ConfigError("DAGAG_SECRET_KEY saknas, är för kort eller är exempelvärdet")
    pw_hash = env.get("DAGAG_ADMIN_PASSWORD_HASH", "")
    if not pw_hash.startswith("scrypt:") or "BYT-UT" in pw_hash:
        raise ConfigError("DAGAG_ADMIN_PASSWORD_HASH saknas eller är inte en scrypt-hash")
    user = env.get("DAGAG_ADMIN_USER", "admin").strip() or "admin"
    host = env.get("DAGAG_BIND_HOST", "0.0.0.0").strip()
    _ipv4(host)
    port = int(_int_range(1, 65535)(env.get("DAGAG_BIND_PORT", "8080")))
    return AdminConfig(user, pw_hash, secret, host, port)


def bind_config(environ: dict[str, str] | None = None) -> tuple[str, int]:
    """(värd, port) för webbservern. Kräver ingen hemlighet, så att datorläget kan köras utan admin-konfig."""
    env = os.environ if environ is None else environ
    host = _ipv4(env.get("DAGAG_BIND_HOST", "0.0.0.0").strip())
    port = int(_int_range(1, 65535)(env.get("DAGAG_BIND_PORT", "8080")))
    return host, port

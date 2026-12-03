"""Ett test per funktion (CONTRACT.md 7.1 och 7.3).

Varje test anropar safe_exec / net / sysfs, skickar utdata genom en parser och bedömer.
Allt går via modulattribut (`safe_exec.ping(...)`) så att tester kan byta ut dem.
Ett test kastar aldrig: runner fångar ändå oväntade fel och gör dem till SKIP.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from dagag import paths
from dagag.core import net, safe_exec, sysfs
from dagag.parsers import dig as dig_parser
from dagag.parsers import ip as ip_parser
from dagag.parsers import lldp as lldp_parser
from dagag.parsers import nmcli as nmcli_parser
from dagag.parsers import ping as ping_parser
from dagag.parsers import resolv as resolv_parser
from dagag.sanitize import clean

PASS, WARN, FAIL, SKIP = "PASS", "WARN", "FAIL", "SKIP"

LLDP_POLL_S = 5
DHCP_POLL_S = 1


@dataclass
class Ctx:
    """Allt ett test behöver. `results` fylls på av runner i takt med att tester är klara."""

    settings: dict
    clock: Callable[[], float]
    sleep: Callable[[float], None]
    link_up: float | None = None  # monotonic-tid för länk-upp (fältläge); None = CLI, ingen väntan
    results: dict = field(default_factory=dict)

    @property
    def interface(self) -> str:
        return self.settings["interface"]

    def metrics(self, name: str) -> dict:
        return (self.results.get(name) or {}).get("metrics") or {}

    def status(self, name: str) -> str | None:
        return (self.results.get(name) or {}).get("status")


def split_target(target: str) -> tuple[str, int]:
    host, _, port = target.rpartition(":")
    return host, int(port)


def label_for(name: str, settings: dict) -> str:
    """Etiketten som visas i CLI och rapporter. Några innehåller målet."""
    host, port = split_target(settings["external_tcp_target"])
    return {
        "link": "Länk",
        "dhcp": "DHCP",
        "gateway": "Gateway",
        "dns_config": "DNS-servrar",
        "dns_lookup": f"DNS-uppslag {settings['dns_test_name']}",
        "external_tcp": f"TCP {host}:{port}",
        "external_icmp": f"Ping {settings['external_ping_ip']}",
        "gateway_ping": "Ping gateway",
        "switch_port": "Switchport",
    }[name]


def make(name: str, ctx: Ctx, status: str, detail: str, reason: str | None = None,
         skip_reason: str | None = None, metrics: dict | None = None, started: float | None = None) -> dict:
    """Bygger ett testresultat enligt 7.1. detail saneras (den kan innehålla text från nätet)."""
    duration = 0 if started is None else max(0, int((ctx.clock() - started) * 1000))
    return {
        "name": name,
        "label": label_for(name, ctx.settings),
        "status": status,
        "reason": reason,
        "skip_reason": skip_reason,
        "detail": clean(detail, 256),
        "metrics": metrics or {},
        "duration_ms": duration,
    }


def _cause(res) -> str:
    """Orsaken till att ett verktyg inte kunde köras, på svenska och utan upprepning av verktygsnamnet."""
    err = (res.error or "").removeprefix("unavailable: ").removeprefix("validation: ")
    if err.startswith("tool not installed"):
        return "verktyget är inte installerat"
    if err in ("operation not permitted", "permission denied"):
        return "saknar behörighet"
    if err == "unable to connect to socket":
        return "lldpd svarar inte (körs tjänsten, och har användaren åtkomst?)"
    if err:
        return err
    first = (res.stderr.strip().splitlines() or [""])[0]
    return first or f"avslutades med kod {res.returncode}"


def _unavailable(name: str, ctx: Ctx, res, started: float, what: str | None = None) -> dict:
    return make(name, ctx, SKIP, f"{what or res.argv[0]} kunde inte köras: {_cause(res)}",
                skip_reason="unavailable", started=started)


def _is_unavailable(res) -> bool:
    return bool(res.error) and (res.error.startswith("unavailable:") or res.error.startswith("validation:"))


def _ms(value: float | None) -> str:
    return "okänd tid" if value is None else f"{value:.1f} ms"


def _pct(value: float) -> str:
    return f"{value:g}"


# --- 1. länk ------------------------------------------------------------------


def link(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    info = sysfs.link_info(ctx.interface)
    metrics = {k: info[k] for k in ("carrier", "speed_mbps", "duplex", "mac")}
    if not info["exists"]:
        return make("link", ctx, FAIL, f"interfacet {ctx.interface} finns inte", "no_interface", metrics=metrics, started=t0)
    if not info["carrier"]:  # 0, eller okänd (läsfel när länken är nere)
        return make("link", ctx, FAIL, f"{ctx.interface} har ingen carrier (ingen kabel eller inget aktivt uttag)",
                    "no_carrier", metrics=metrics, started=t0)
    speed = f"{info['speed_mbps']} Mbps" if info["speed_mbps"] else "hastighet okänd"
    duplex = f" {info['duplex']} duplex" if info["duplex"] else ""
    detail = f"{ctx.interface} uppe, {speed}{duplex}"
    if info["speed_mbps"] == 10:
        return make("link", ctx, WARN, detail, "low_speed", metrics=metrics, started=t0)
    if info["duplex"] == "half":
        return make("link", ctx, WARN, detail, "half_duplex", metrics=metrics, started=t0)
    return make("link", ctx, PASS, detail, metrics=metrics, started=t0)


# --- 2. DHCP ------------------------------------------------------------------


def dhcp(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    wait_s = int(ctx.settings["dhcp_wait_s"])
    deadline = None if ctx.link_up is None else ctx.link_up + wait_s
    while True:
        res = safe_exec.ip_addr(ctx.interface)
        if not res.ok:
            return _unavailable("dhcp", ctx, res, t0, "ip")
        addr = ip_parser.parse_addr(res.stdout)
        if not addr["ok"]:
            return make("dhcp", ctx, SKIP, "ip gav adressinformation som inte kunde tolkas",
                        skip_reason="unavailable", started=t0)
        if addr["has_lease"] or deadline is None or ctx.clock() >= deadline:
            break
        ctx.sleep(min(DHCP_POLL_S, max(0.0, deadline - ctx.clock())))

    metrics: dict = {"mac": addr["mac"]}
    routable = [a for a in addr["ipv4"] if not a["link_local"]]
    if not addr["has_lease"]:
        if addr["link_local_only"]:
            ll = addr["ipv4"][0]
            metrics.update(ip=ll["address"], prefixlen=ll["prefixlen"], link_local=True)
            return make("dhcp", ctx, FAIL, f"bara link-local-adress {ll['address']} (ingen DHCP-server svarade)",
                        "apipa", metrics=metrics, started=t0)
        return make("dhcp", ctx, FAIL, "ingen IPv4-adress tilldelad", "no_lease", metrics=metrics, started=t0)

    a = routable[0]
    metrics.update(ip=a["address"], prefixlen=a["prefixlen"], link_local=False, dhcp_server=None, lease_time_s=None)
    nm = safe_exec.nm_dhcp4(ctx.interface)
    if nm.ok:
        info = nmcli_parser.parse_dhcp4(nm.stdout)
        if info["ok"]:
            metrics.update(dhcp_server=info["dhcp_server"], lease_time_s=info["lease_time_s"])
    detail = f"{a['address']}/{a['prefixlen']}"
    if metrics["dhcp_server"]:
        detail += f" från {metrics['dhcp_server']}"
    return make("dhcp", ctx, PASS, detail, metrics=metrics, started=t0)


# --- 3. gateway ---------------------------------------------------------------


def gateway(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    res = safe_exec.ip_route()
    if not res.ok:
        return _unavailable("gateway", ctx, res, t0, "ip")
    routes = ip_parser.parse_routes(res.stdout, ctx.interface)
    if not routes["ok"]:
        return make("gateway", ctx, SKIP, "ip gav en routingtabell som inte kunde tolkas", skip_reason="unavailable", started=t0)
    default = routes["default"]
    if not default:
        return make("gateway", ctx, FAIL, f"ingen default route på {ctx.interface}", "no_route", started=t0)
    metrics = {"gateway": default["gateway"], "dev": default["dev"], "metric": default["metric"],
               "others": [{"gateway": o["gateway"], "metric": o["metric"]} for o in routes["others"]]}
    return make("gateway", ctx, PASS, default["gateway"], metrics=metrics, started=t0)


# --- 4. DNS-servrar -----------------------------------------------------------


def dns_config(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    try:
        text = paths.RESOLV_CONF.read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    parsed = resolv_parser.parse(text)
    if not parsed["nameservers"]:
        return make("dns_config", ctx, FAIL, "inga DNS-servrar konfigurerade", "no_servers", started=t0)
    return make("dns_config", ctx, PASS, ", ".join(parsed["nameservers"]),
                metrics={"servers": parsed["nameservers"], "search": parsed["search"]}, started=t0)


# --- 5. DNS-uppslag -----------------------------------------------------------

_DIG_TIMEOUT_S = 3


def dns_lookup(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    name = ctx.settings["dns_test_name"]
    base = {"name": name}
    res = safe_exec.dig(name, timeout_s=_DIG_TIMEOUT_S, tries=1)
    if _is_unavailable(res):
        return _unavailable("dns_lookup", ctx, res, t0, "dig")
    timeout_ms = _DIG_TIMEOUT_S * 1000
    if res.error == "timeout":
        return make("dns_lookup", ctx, FAIL, f"timeout efter {timeout_ms} ms", "timeout", metrics=base, started=t0)
    parsed = dig_parser.parse(res.stdout)
    if parsed["timeout"]:
        return make("dns_lookup", ctx, FAIL, f"timeout efter {timeout_ms} ms", "timeout", metrics=base, started=t0)
    status = parsed["status"]
    if status == "NXDOMAIN":
        return make("dns_lookup", ctx, FAIL, f"{name} finns inte (NXDOMAIN)", "nxdomain", metrics=base, started=t0)
    if status == "SERVFAIL":
        return make("dns_lookup", ctx, FAIL, "DNS-servern svarade SERVFAIL", "servfail", metrics=base, started=t0)
    if status == "REFUSED":
        return make("dns_lookup", ctx, FAIL, "DNS-servern vägrade frågan (REFUSED)", "refused", metrics=base, started=t0)
    if status == "NOERROR" and parsed["answers"]:
        ms = parsed["query_time_ms"]
        detail = f"{', '.join(parsed['answers'][:3])}" + (f" ({ms} ms)" if ms is not None else "")
        return make("dns_lookup", ctx, PASS, detail,
                    metrics={"name": name, "answers": parsed["answers"], "query_time_ms": ms, "server": parsed["server"]},
                    started=t0)
    return make("dns_lookup", ctx, FAIL, "inget användbart svar från DNS", "no_answer", metrics=base, started=t0)


# --- 6. extern TCP ------------------------------------------------------------


def external_tcp(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    host, port = split_target(ctx.settings["external_tcp_target"])
    base = {"target": f"{host}:{port}"}
    res = net.tcp_connect(host, port, timeout_s=3.0)
    if res.ok:
        return make("external_tcp", ctx, PASS, f"ansluten på {res.duration_ms} ms",
                    metrics={"target": f"{host}:{port}", "time_ms": res.duration_ms}, started=t0)
    err = res.error or ""
    if err.startswith("unavailable:") or err.startswith("validation:"):
        return _unavailable("external_tcp", ctx, res, t0, "TCP-test")
    if err == "timeout":
        return make("external_tcp", ctx, FAIL, "timeout efter 3000 ms", "timeout", metrics=base, started=t0)
    if err == "refused":
        return make("external_tcp", ctx, FAIL, "anslutningen nekades", "refused", metrics=base, started=t0)
    if err.startswith("dns:"):
        return make("external_tcp", ctx, FAIL, "namnet kunde inte slås upp", "dns", metrics=base, started=t0)
    return make("external_tcp", ctx, FAIL, "anslutningen misslyckades", "error", metrics=base, started=t0)


# --- ping (6-8) ---------------------------------------------------------------


def _ping(target: str, count: int):
    """Returnerar (res, parsed). Ping som inte hann få svar (100 % förlust) har returkod 1 men giltig utdata."""
    res = safe_exec.ping(target, count=count, interval_s=0.2, wait_s=2)
    return res, ping_parser.parse(res.stdout, res.stderr)


def _ping_no_reply(res, parsed) -> bool:
    """Ingen enda echo-svar: 100 % förlust, eller nätet onåbart så att ping inte ens startade."""
    if parsed["ok"]:
        return bool(parsed["loss_pct"] is not None and (parsed["received"] == 0 or parsed["loss_pct"] >= 100))
    return bool(res.error and res.error.startswith("unreachable")) or parsed["unreachable"]


# --- 7. extern ICMP -----------------------------------------------------------


def external_icmp(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    target = ctx.settings["external_ping_ip"]
    res, parsed = _ping(target, 4)
    if _is_unavailable(res) or parsed["permission_denied"]:
        return _unavailable("external_icmp", ctx, res, t0, "ping")
    if _ping_no_reply(res, parsed) or not parsed["ok"]:
        return make("external_icmp", ctx, WARN, "inget svar (ICMP kan vara blockerat)", "no_reply",
                    metrics={"target": target}, started=t0)
    loss = parsed["loss_pct"]
    return make("external_icmp", ctx, PASS, f"{_ms(parsed['rtt_avg_ms'])}, {_pct(loss)} % förlust",
                metrics={"target": target, "loss_pct": loss, "rtt_avg_ms": parsed["rtt_avg_ms"]}, started=t0)


# --- 8. ping gateway ----------------------------------------------------------


def gateway_ping(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    gw = ctx.metrics("gateway").get("gateway")
    if not gw:  # gateway-testet kunde inte köras (verktyg saknas), så det finns inget att pinga
        return make("gateway_ping", ctx, SKIP, "gatewayens adress är okänd (Gateway-testet kunde inte köras)",
                    skip_reason="unavailable", started=t0)
    count = int(ctx.settings["gateway_ping_count"])
    res, parsed = _ping(gw, count)
    if _is_unavailable(res) or parsed["permission_denied"]:
        return _unavailable("gateway_ping", ctx, res, t0, "ping")
    metrics = {"gateway": gw, "transmitted": parsed["transmitted"], "received": parsed["received"],
               "loss_pct": parsed["loss_pct"], "rtt_avg_ms": parsed["rtt_avg_ms"]}
    if _ping_no_reply(res, parsed):
        if ctx.status("external_tcp") == PASS:
            return make("gateway_ping", ctx, WARN, "gateway svarar inte på ping, men internet nås", "no_icmp",
                        metrics=metrics, started=t0)
        return make("gateway_ping", ctx, FAIL, "gateway svarar inte på ping", "unreachable", metrics=metrics, started=t0)
    if not parsed["ok"]:
        return _unavailable("gateway_ping", ctx, res, t0, "ping")
    loss, avg = parsed["loss_pct"], parsed["rtt_avg_ms"]
    detail = f"{_ms(avg)}, {_pct(loss)} % förlust"
    if loss >= int(ctx.settings["loss_fail_pct"]):
        return make("gateway_ping", ctx, FAIL, detail, "loss", metrics=metrics, started=t0)
    if loss > 0 and loss >= int(ctx.settings["loss_warn_pct"]):
        return make("gateway_ping", ctx, WARN, detail, "loss", metrics=metrics, started=t0)
    if avg is not None and avg >= int(ctx.settings["latency_warn_ms"]):
        return make("gateway_ping", ctx, WARN, detail, "latency", metrics=metrics, started=t0)
    return make("gateway_ping", ctx, PASS, detail, metrics=metrics, started=t0)


# --- 9. switchport (LLDP/CDP) -------------------------------------------------


def switch_port(ctx: Ctx) -> dict:
    t0 = ctx.clock()
    deadline = None if ctx.link_up is None else ctx.link_up + int(ctx.settings["lldp_wait_s"])
    neighbors: list = []
    while True:
        res = safe_exec.lldp_neighbors(ctx.interface)
        if not res.ok:
            return _unavailable("switch_port", ctx, res, t0, "lldpcli")
        parsed = lldp_parser.parse(res.stdout)
        if not parsed["ok"]:
            return make("switch_port", ctx, SKIP, "lldpcli gav utdata som inte kunde tolkas",
                        skip_reason="unavailable", started=t0)
        neighbors = parsed["neighbors"]
        if neighbors or deadline is None or ctx.clock() >= deadline:
            break
        ctx.sleep(min(LLDP_POLL_S, max(0.0, deadline - ctx.clock())))

    waited = 0 if ctx.link_up is None else max(0, int(ctx.clock() - ctx.link_up))
    if not neighbors:
        detail = (f"ingen LLDP/CDP på {waited} s (vanligt på ostyrda switchar)" if ctx.link_up is not None
                  else "ingen LLDP/CDP mottagen (vanligt på ostyrda switchar)")
        return make("switch_port", ctx, SKIP, detail, skip_reason="no_data", metrics={"waited_s": waited}, started=t0)
    n = neighbors[0]
    port = n["port_id"] or n["port_descr"]
    detail = " ".join(x for x in (n["switch_name"] or "(okänd switch)", port) if x)
    if n["vlan"]:
        detail += f", VLAN {n['vlan']}"
    return make("switch_port", ctx, PASS, detail,
                metrics={"switch_name": n["switch_name"], "port": port, "vlan": n["vlan"],
                         "via": n["via"], "neighbor_count": len(neighbors), "waited_s": waited}, started=t0)

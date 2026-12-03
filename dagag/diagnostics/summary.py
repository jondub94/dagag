"""Sammanfattning av en diagnos (CONTRACT.md 7.4).

Slutsatser och åtgärder kommer ur tabellen RULES med nyckel (testnamn, reason).
Inga fritt genererade texter, och ingen text säger att något är "löst" eller "fixat":
Dagag diagnosticerar, det åtgärdar ingenting.
"""

from __future__ import annotations

from typing import Iterable

PASS, WARN, FAIL, SKIP = "PASS", "WARN", "FAIL", "SKIP"

_CHECK_CABLE = "Kontrollera att kabeln sitter i både D.A.G.A.G. och uttaget"
_DHCP_ACTIONS = (
    "Kontrollera att en DHCP-server finns i uttagets VLAN och når fram till switchporten",
    "Kontrollera att switchporten har STP portfast/edge: annars kan porten blockera trafik de första 30–50 sekunderna",
    "Kör diagnosen igen när länken varit uppe i minst en minut",
)

# (testnamn, reason) -> (slutsats, åtgärder). {platshållare} fylls från testernas mätvärden.
RULES: dict[tuple[str, str | None], tuple[str, tuple[str, ...]]] = {
    ("link", "no_carrier"): (
        "Ingen länk: ingen kabel eller inget aktivt uttag.",
        (_CHECK_CABLE, "Prova en annan kabel eller ett annat uttag",
         "Kontrollera att uttaget är patchat till en aktiv switchport"),
    ),
    ("link", "no_interface"): (
        "Nätverksinterfacet {interface} finns inte.",
        ("Kontrollera inställningen: dagag settings get interface", "Kontrollera att lådans nätverkskort syns i systemet"),
    ),
    ("link", "low_speed"): (
        "Länken går bara i 10 Mbps.",
        ("Byt kabel och kontrollera att alla fyra par är anslutna", "Kontrollera hastighetsinställningen på switchporten"),
    ),
    ("link", "half_duplex"): (
        "Länken går i half duplex, vilket ger kollisioner och låg prestanda.",
        ("Kontrollera att både switchport och lådan använder autoförhandling", "Byt kabel"),
    ),
    ("dhcp", "no_lease"): ("Ingen IP-adress tilldelades: DHCP svarade inte.", _DHCP_ACTIONS),
    ("dhcp", "apipa"): ("Bara en link-local-adress (169.254.x.x): ingen DHCP-server svarade.", _DHCP_ACTIONS),
    ("gateway", "no_route"): (
        "Adress finns men ingen default route: gateway saknas.",
        ("Kontrollera att DHCP-servern delar ut en gateway (option 3)", "Kontrollera uttagets VLAN och adressintervall"),
    ),
    ("dns_config", "no_servers"): (
        "Inga DNS-servrar är konfigurerade.",
        ("Kontrollera att DHCP-servern delar ut DNS-servrar (option 6)",),
    ),
    ("dns_lookup", "timeout"): (
        "DNS-servern svarar inte.",
        ("Kontrollera DNS-servern som DHCP delar ut ({dns})", "Kör: dagag diagnose dns"),
    ),
    ("dns_lookup", "nxdomain"): (
        "DNS svarar men säger att {dns_name} inte finns (NXDOMAIN).",
        ("Kontrollera att DNS-servern kan slå upp externa namn", "Kontrollera om en intern DNS-zon döljer namnet"),
    ),
    ("dns_lookup", "servfail"): (
        "DNS-servern kunde inte besvara uppslaget (SERVFAIL).",
        ("Kontrollera DNS-serverns uppströmsservrar", "Kör: dagag diagnose dns"),
    ),
    ("dns_lookup", "refused"): (
        "DNS-servern vägrar besvara frågan (REFUSED).",
        ("Kontrollera om DNS-servern bara svarar klienter i vissa nät", "Kör: dagag diagnose dns"),
    ),
    ("dns_lookup", "no_answer"): (
        "DNS-servern gav inget användbart svar.",
        ("Kontrollera DNS-servern som DHCP delar ut ({dns})", "Kör: dagag diagnose dns"),
    ),
    ("external_tcp", "timeout"): (
        "Ingen anslutning ut till {tcp_target}: timeout.",
        ("Kontrollera uppkopplingen mot internet i gatewayn eller routern",),
    ),
    ("external_tcp", "refused"): (
        "Anslutningen till {tcp_target} nekades.",
        ("Kontrollera uppkopplingen mot internet i gatewayn eller routern",),
    ),
    ("external_tcp", "dns"): (
        "Namnet i TCP-testet {tcp_target} kunde inte slås upp.",
        ("Kontrollera inställningen: dagag settings get external_tcp_target",),
    ),
    ("external_tcp", "error"): (
        "Anslutningen till {tcp_target} misslyckades.",
        ("Kontrollera uppkopplingen mot internet i gatewayn eller routern",),
    ),
    ("external_icmp", "no_reply"): (
        "Extern ping får inget svar, men ICMP blockeras ofta och internet kan ändå fungera.",
        ("Se TCP-testet: nås internet via TCP behövs ingen åtgärd",),
    ),
    ("gateway_ping", "no_icmp"): (
        "Gatewayn svarar inte på ping, men internet nås.",
        ("Ingen åtgärd behövs om gatewayn medvetet blockerar ping",),
    ),
    ("gateway_ping", "unreachable"): (
        "Gatewayn {gateway} svarar inte.",
        ("Kontrollera att gatewayn är igång", "Kontrollera uttagets VLAN och adressintervall"),
    ),
    ("gateway_ping", "loss"): (
        "Paketförlust mot gatewayn {gateway}.",
        ("Byt kabel och prova ett annat uttag", "Kontrollera switchportens fel- och duplexräknare"),
    ),
    ("gateway_ping", "latency"): (
        "Hög latens mot gatewayn {gateway}.",
        ("Kontrollera belastning och duplex på switchporten", "Prova ett annat uttag"),
    ),
}

FALLBACK = {
    FAIL: ("Ett test misslyckades: {label}.", ("Se detaljerna för testet ovan",)),
    WARN: ("Ett test gav en varning: {label}.", ("Se detaljerna för testet ovan",)),
}

UNAVAILABLE = (
    "Några tester kunde inte köras (verktyg eller behörighet saknas): {skipped_labels}.",
    ("Kontrollera att verktygen är installerade och att användaren dagag har behörighet (se deploy/INSTALL.md)",),
)
ALL_OK = ("Uttaget fungerar: länk, adress, gateway, DNS och internet svarar.", ())

# Kombinationsregler (7.4)
DNS_ONLY = (
    "DNS-uppslag misslyckas trots att internet nås via TCP.",
    ("Kör: dagag diagnose dns", "Kontrollera DNS-servern som DHCP delar ut ({dns})"),
)
TCP_BLOCKED_ACTION = "Kontrollera om en brandvägg eller ett proxykrav blockerar utgående trafik mot {tcp_target}"
DHCP_WITH_SWITCH_ACTION = (
    "Switchporten syns via LLDP/CDP ({switch}): kontrollera 802.1X, port security eller fel VLAN på porten"
)


class _Facts(dict):
    def __missing__(self, key):
        return "(okänt)"


def _by_name(tests: Iterable[dict]) -> dict[str, dict]:
    return {t["name"]: t for t in tests}


def _facts(tests: list[dict]) -> _Facts:
    by = _by_name(tests)

    def metric(test: str, key: str):
        return (by.get(test, {}).get("metrics") or {}).get(key)

    dns = metric("dns_config", "servers")
    switch = " ".join(x for x in (metric("switch_port", "switch_name"), metric("switch_port", "port")) if x)
    facts = _Facts(
        interface=(metric("link", "interface") or "eth0"),
        gateway=metric("gateway", "gateway") or metric("gateway_ping", "gateway") or "(okänt)",
        dns=", ".join(dns) if dns else (metric("dhcp", "dhcp_server") or "(okänt)"),
        dns_name=metric("dns_lookup", "name") or "",
        tcp_target=metric("external_tcp", "target") or "",
        switch=switch or "(okänd)",
    )
    return facts


def _fill(text: str, facts: _Facts) -> str:
    return text.format_map(facts)


def _rule(test: dict) -> tuple[str, tuple[str, ...]]:
    rule = RULES.get((test["name"], test["reason"]))
    if rule:
        return rule
    text, actions = FALLBACK[test["status"]]
    return text.replace("{label}", test["label"]), actions


def summarize(tests: list[dict], interface: str | None = None) -> dict:
    """Bygger sammanfattningen enligt 7.4 av testlistan i sekvensordning."""
    by = _by_name(tests)
    fails = [t for t in tests if t["status"] == FAIL]
    warns = [t for t in tests if t["status"] == WARN]
    skips = [t for t in tests if t["status"] == SKIP]
    unavailable = [t for t in skips if t["skip_reason"] == "unavailable"]

    if fails:
        overall = "FAILED"
    elif warns or unavailable:
        overall = "DEGRADED"
    else:
        overall = "OK"

    facts = _facts(tests)
    if interface:
        facts["interface"] = interface
    facts["skipped_labels"] = ", ".join(t["label"] for t in unavailable)

    def status(name: str) -> str | None:
        return by.get(name, {}).get("status")

    actions: list[str] = []
    if fails:
        root = fails[0]
        conclusion, root_actions = _rule(root)
        actions.extend(root_actions)
        for t in fails[1:]:
            actions.extend(_rule(t)[1])
        # Kombinationsregler
        if root["name"] == "dns_lookup" and status("external_tcp") == PASS:
            conclusion, actions = DNS_ONLY[0], list(DNS_ONLY[1]) + actions
        if any(t["name"] == "external_tcp" for t in fails) and status("dns_lookup") == PASS:
            actions.insert(0, TCP_BLOCKED_ACTION)
        if root["name"] == "dhcp" and status("switch_port") == PASS:
            actions.append(DHCP_WITH_SWITCH_ACTION)
    elif warns:
        conclusion = _rule(warns[0])[0]
        for t in warns:
            actions.extend(_rule(t)[1])
        if unavailable:
            actions.extend(UNAVAILABLE[1])
    elif unavailable:
        conclusion, actions = UNAVAILABLE[0], list(UNAVAILABLE[1])
    else:
        conclusion, actions = ALL_OK[0], list(ALL_OK[1])

    seen: set[str] = set()
    recommended = []
    for a in (_fill(x, facts) for x in actions):
        if a not in seen:
            seen.add(a)
            recommended.append(a)

    return {
        "overall": overall,
        "failures": [t["name"] for t in fails],
        "warnings": [t["name"] for t in warns],
        "skipped": [t["name"] for t in skips],
        "root_cause": fails[0]["name"] if fails else None,
        "conclusion": _fill(conclusion, facts),
        "recommended_actions": recommended,
    }

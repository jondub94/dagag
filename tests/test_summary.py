"""Sammanfattningen (CONTRACT.md 7.4): overall, rotorsak, tabellen och kombinationsreglerna."""

from __future__ import annotations

import pytest

from dagag import config
from dagag.diagnostics import summary, tests as dtests

SEQ = ["link", "dhcp", "gateway", "dns_config", "dns_lookup", "external_tcp", "external_icmp", "gateway_ping", "switch_port"]
S = config.defaults()


def T(name, status="PASS", reason=None, skip_reason=None, metrics=None):
    return {"name": name, "label": dtests.label_for(name, S), "status": status, "reason": reason,
            "skip_reason": skip_reason, "detail": "", "metrics": metrics or {}, "duration_ms": 0}


def build(**changes):
    """Alla tester PASS (switch_port SKIP no_data), med ändringar: namn=(status, reason[, skip_reason])."""
    base = {n: ("PASS", None, None) for n in SEQ}
    base["switch_port"] = ("SKIP", None, "no_data")
    base.update(changes)
    metrics = {"gateway": {"gateway": "172.29.41.16"}, "dns_config": {"servers": ["172.29.41.16"]},
               "dns_lookup": {"name": "example.com"}, "external_tcp": {"target": "1.1.1.1:443"}}
    out = []
    for n in SEQ:
        v = base[n]
        out.append(T(n, v[0], v[1], v[2] if len(v) > 2 else None, metrics.get(n)))
    return out


def test_all_pass_is_ok_without_actions():
    s = summary.summarize(build())
    assert s["overall"] == "OK" and s["root_cause"] is None
    assert s["failures"] == [] and s["warnings"] == [] and s["skipped"] == ["switch_port"]
    assert s["recommended_actions"] == []
    assert s["conclusion"]


def test_no_data_skip_does_not_change_overall():
    assert summary.summarize(build(switch_port=("SKIP", None, "no_data")))["overall"] == "OK"


def test_warn_gives_degraded():
    s = summary.summarize(build(external_icmp=("WARN", "no_reply")))
    assert s["overall"] == "DEGRADED" and s["warnings"] == ["external_icmp"] and s["root_cause"] is None


def test_unavailable_skip_gives_degraded():
    s = summary.summarize(build(dns_lookup=("SKIP", None, "unavailable")))
    assert s["overall"] == "DEGRADED" and s["skipped"] == ["dns_lookup", "switch_port"]
    assert "DNS-uppslag example.com" in s["conclusion"]
    assert s["recommended_actions"]


def test_fail_gives_failed():
    assert summary.summarize(build(dns_lookup=("FAIL", "timeout")))["overall"] == "FAILED"


def test_failed_wins_over_degraded():
    s = summary.summarize(build(external_icmp=("WARN", "no_reply"), dns_lookup=("FAIL", "timeout")))
    assert s["overall"] == "FAILED"


def test_root_cause_is_first_fail_in_sequence():
    s = summary.summarize(build(external_tcp=("FAIL", "timeout"), gateway_ping=("FAIL", "unreachable"),
                                dns_lookup=("FAIL", "nxdomain")))
    assert s["root_cause"] == "dns_lookup"
    assert s["failures"] == ["dns_lookup", "external_tcp", "gateway_ping"]


# En rad per (test, reason) i tabellen: rotorsak, slutsats och åtgärder finns, och inget säger "löst".
FAIL_CASES = [
    ("link", "no_carrier"), ("link", "no_interface"), ("dhcp", "no_lease"), ("dhcp", "apipa"),
    ("gateway", "no_route"), ("dns_config", "no_servers"), ("dns_lookup", "timeout"),
    ("dns_lookup", "nxdomain"), ("dns_lookup", "servfail"), ("dns_lookup", "refused"),
    ("dns_lookup", "no_answer"), ("external_tcp", "timeout"), ("external_tcp", "refused"),
    ("external_tcp", "dns"), ("external_tcp", "error"), ("gateway_ping", "unreachable"), ("gateway_ping", "loss"),
]
WARN_CASES = [("link", "low_speed"), ("link", "half_duplex"), ("external_icmp", "no_reply"),
              ("gateway_ping", "no_icmp"), ("gateway_ping", "loss"), ("gateway_ping", "latency")]


@pytest.mark.parametrize("name,reason", FAIL_CASES)
def test_every_fail_reason_has_conclusion_and_actions(name, reason):
    s = summary.summarize(build(**{name: ("FAIL", reason)}))
    assert s["root_cause"] == name and s["overall"] == "FAILED"
    assert s["conclusion"] and "{" not in s["conclusion"]
    assert s["recommended_actions"] and all("{" not in a for a in s["recommended_actions"])
    assert (name, reason) in summary.RULES


@pytest.mark.parametrize("name,reason", WARN_CASES)
def test_every_warn_reason_has_conclusion(name, reason):
    s = summary.summarize(build(**{name: ("WARN", reason)}))
    assert s["overall"] == "DEGRADED" and s["conclusion"] and "{" not in s["conclusion"]
    assert (name, reason) in summary.RULES


def test_no_text_claims_something_is_fixed():
    texts = []
    for key, (conclusion, actions) in summary.RULES.items():
        texts += [conclusion, *actions]
    texts += [summary.ALL_OK[0], *summary.DNS_ONLY[1], *summary.UNAVAILABLE[1], summary.UNAVAILABLE[0]]
    for text in texts:
        assert not any(w in text.lower() for w in ("löst", "fixat", "åtgärdat", "lagat")), text


def test_unknown_reason_uses_fallback_text():
    s = summary.summarize(build(gateway=("FAIL", "nånting_nytt")))
    assert s["conclusion"] == "Ett test misslyckades: Gateway."
    assert s["recommended_actions"]


# --- kombinationsregler --------------------------------------------------------------------------


def test_combo_dhcp_fail_and_neighbor_mentions_802_1x_port_security_vlan():
    tests = build(dhcp=("FAIL", "no_lease"))
    for t in tests:
        if t["name"] == "switch_port":
            t.update(status="PASS", skip_reason=None, metrics={"switch_name": "sw1", "port": "Gi0/1"})
    text = " ".join(summary.summarize(tests)["recommended_actions"])
    assert "802.1X" in text and "port security" in text and "VLAN" in text and "sw1 Gi0/1" in text


def test_dhcp_fail_without_neighbor_does_not_mention_802_1x():
    text = " ".join(summary.summarize(build(dhcp=("FAIL", "no_lease")))["recommended_actions"])
    assert "802.1X" not in text


def test_combo_dhcp_no_lease_mentions_portfast():
    text = " ".join(summary.summarize(build(dhcp=("FAIL", "no_lease")))["recommended_actions"])
    assert "portfast" in text and "edge" in text


def test_combo_dns_fail_and_tcp_pass_points_to_dns():
    s = summary.summarize(build(dns_lookup=("FAIL", "timeout")))
    assert s["conclusion"] == "DNS-uppslag misslyckas trots att internet nås via TCP."
    assert s["recommended_actions"][0] == "Kör: dagag diagnose dns"
    assert "Kontrollera DNS-servern som DHCP delar ut (172.29.41.16)" in s["recommended_actions"]


def test_dns_fail_with_tcp_fail_does_not_claim_internet_works():
    s = summary.summarize(build(dns_lookup=("FAIL", "timeout"), external_tcp=("FAIL", "timeout")))
    assert "trots att internet nås" not in s["conclusion"]


def test_combo_tcp_fail_and_dns_pass_mentions_firewall_or_proxy():
    s = summary.summarize(build(external_tcp=("FAIL", "timeout")))
    text = " ".join(s["recommended_actions"]).lower()
    assert "brandvägg" in text and "proxy" in text and "1.1.1.1:443" in text


def test_tcp_fail_with_dns_fail_has_no_firewall_hint():
    s = summary.summarize(build(dns_lookup=("FAIL", "timeout"), external_tcp=("FAIL", "timeout")))
    assert "brandvägg" not in " ".join(s["recommended_actions"]).lower()


def test_gateway_ping_no_icmp_detail_is_set_by_the_test_itself(world, clock):
    from tests.fakes import ping_result
    from dagag.diagnostics import runner

    world.pings["172.29.41.16"] = lambda: ping_result("real/lease/ping_noreply.out")
    r = runner.run(None, clock, clock.sleep, settings=S)
    gp = next(t for t in r["tests"] if t["name"] == "gateway_ping")
    assert gp["detail"] == "gateway svarar inte på ping, men internet nås"
    assert r["summary"]["conclusion"].startswith("Gatewayn svarar inte på ping, men internet nås")


def test_actions_are_deduplicated_and_ordered():
    s = summary.summarize(build(dns_lookup=("FAIL", "timeout")))
    assert len(s["recommended_actions"]) == len(set(s["recommended_actions"]))


def test_summary_has_exactly_the_contract_keys():
    s = summary.summarize(build())
    assert set(s) == {"overall", "failures", "warnings", "skipped", "root_cause", "conclusion", "recommended_actions"}

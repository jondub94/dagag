"""Runner och de nio testerna (CONTRACT.md 7.3), med fejkad safe_exec/net/sysfs, clock och sleep."""

from __future__ import annotations

import pytest

from dagag import config
from dagag.diagnostics import runner
from tests.fakes import failed, fx, missing, ok, ping_result

SETTINGS = config.defaults()


def go(clock, link_up=None, **overrides):
    settings = {**SETTINGS, **overrides}
    return runner.run(link_up, clock, clock.sleep, settings=settings)


def by_name(result):
    return {t["name"]: t for t in result["tests"]}


def statuses(result):
    return {t["name"]: t["status"] for t in result["tests"]}


def test_sequence_order_matches_contract(world, clock):
    names = [t["name"] for t in go(clock)["tests"]]
    assert names == ["link", "dhcp", "gateway", "dns_config", "dns_lookup", "external_tcp",
                     "external_icmp", "gateway_ping", "switch_port"]


def test_result_has_contract_fields(world, clock):
    for t in go(clock)["tests"]:
        assert set(t) == {"name", "label", "status", "reason", "skip_reason", "detail", "metrics", "duration_ms"}
        assert t["status"] in ("PASS", "WARN", "FAIL", "SKIP")


# --- scenario 1: fungerande uttag -------------------------------------------------


def test_working_socket_is_ok(world, clock):
    r = go(clock)
    s = r["summary"]
    assert s["overall"] == "OK" and s["root_cause"] is None
    assert s["failures"] == [] and s["warnings"] == []
    assert s["skipped"] == ["switch_port"]  # ingen LLDP på en ostyrd switch påverkar inte overall
    assert statuses(r)["switch_port"] == "SKIP" and by_name(r)["switch_port"]["skip_reason"] == "no_data"
    assert r["network"] == {"ip": "172.29.41.18", "gateway": "172.29.41.16", "dhcp_server": "172.29.41.16",
                            "dns": ["172.29.41.16"]}
    assert r["host"]["mac"] == "00:00:5e:00:53:01" and r["host"]["ip"] == "172.29.41.18"
    assert by_name(r)["link"]["detail"] == "eth0 uppe, 100 Mbps full duplex"
    assert by_name(r)["dhcp"]["detail"] == "172.29.41.18/24 från 172.29.41.16"


# --- scenario 2: urdragen kabel ------------------------------------------------------


def test_cable_unplugged_fails_on_link(world, clock):
    world.unplug()
    r = go(clock)
    assert r["summary"]["overall"] == "FAILED"
    assert r["summary"]["root_cause"] == "link"
    st = statuses(r)
    assert st["link"] == "FAIL" and by_name(r)["link"]["reason"] == "no_carrier"
    assert all(v == "SKIP" for k, v in st.items() if k != "link")
    assert all(t["skip_reason"] == "dependency" for t in r["tests"] if t["name"] != "link")
    assert by_name(r)["dhcp"]["detail"] == "kräver Länk"
    assert by_name(r)["gateway"]["detail"] == "kräver DHCP"
    assert "kabeln" in " ".join(r["summary"]["recommended_actions"]).lower()
    assert r["summary"]["conclusion"].startswith("Ingen länk")
    # inget externt har körts när länken är nere
    assert world.names() == []


# --- scenario 3: uttag utan DHCP --------------------------------------------------------


@pytest.mark.parametrize("reason,mutate", [
    ("apipa", lambda w: w.no_dhcp_apipa()),
    ("no_lease", lambda w: (setattr(w, "ip_addr", lambda: ok(fx("synthetic_ip_addr_none.json"))),
                            setattr(w, "ip_route", lambda: ok("[]")))),
])
def test_socket_without_dhcp(world, clock, reason, mutate):
    mutate(world)
    r = go(clock)
    assert r["summary"]["overall"] == "FAILED"
    assert r["summary"]["root_cause"] == "dhcp"
    assert by_name(r)["dhcp"]["reason"] == reason
    st = statuses(r)
    assert st["link"] == "PASS"
    for name in ("gateway", "dns_config", "dns_lookup", "external_tcp", "external_icmp", "gateway_ping"):
        assert st[name] == "SKIP" and by_name(r)[name]["skip_reason"] == "dependency"
    assert "portfast" in " ".join(r["summary"]["recommended_actions"]).lower()


def test_dhcp_apipa_is_reported_with_the_link_local_address(world, clock):
    world.no_dhcp_apipa()
    r = go(clock)
    assert r["host"]["ip"] == "169.254.12.34"
    assert "169.254.12.34" in by_name(r)["dhcp"]["detail"]


def test_dhcp_fail_with_lldp_neighbor_mentions_802_1x(world, clock):
    world.no_dhcp_apipa()
    world.lldp = lambda: ok(fx("synthetic_lldp_1.json"))
    r = go(clock)
    assert statuses(r)["switch_port"] == "PASS"  # test 9 körs trots att DHCP föll: bara länk-FAIL hoppar över den
    text = " ".join(r["summary"]["recommended_actions"])
    assert "802.1X" in text and "port security" in text and "VLAN" in text


# --- SKIP-regler: ett fall per rad i 7.3 -------------------------------------------------------


def test_skip_dependency_gateway_when_dhcp_fails(world, clock):
    world.no_dhcp_apipa()
    r = by_name(go(clock))
    assert r["gateway"]["status"] == "SKIP" and r["gateway"]["skip_reason"] == "dependency"


def test_skip_dependency_dns_config_when_dhcp_fails(world, clock):
    world.no_dhcp_apipa()
    assert by_name(go(clock))["dns_config"]["skip_reason"] == "dependency"


def test_skip_dependency_dns_lookup_when_dns_config_fails(world, clock):
    world.env.resolv.write_text("# inga servrar\n")
    r = go(clock)
    assert by_name(r)["dns_config"]["reason"] == "no_servers"
    assert by_name(r)["dns_lookup"]["status"] == "SKIP"
    assert by_name(r)["dns_lookup"]["detail"] == "kräver DNS-servrar"
    assert "dig" not in world.names()


@pytest.mark.parametrize("name", ["external_tcp", "external_icmp", "gateway_ping"])
def test_skip_dependency_when_gateway_fails(world, clock, name):
    world.ip_route = lambda: ok(fx("synthetic_ip_route_none.json"))
    r = go(clock)
    assert by_name(r)["gateway"]["reason"] == "no_route"
    assert by_name(r)[name]["status"] == "SKIP" and by_name(r)[name]["skip_reason"] == "dependency"
    assert by_name(r)[name]["detail"] == "kräver Gateway"
    assert r["summary"]["root_cause"] == "gateway"
    assert statuses(r)["dns_config"] == "PASS"  # DNS-konfigurationen beror på DHCP, inte gateway


def test_skip_dependency_switch_port_when_link_fails(world, clock):
    world.unplug()
    t = by_name(go(clock))["switch_port"]
    assert t["status"] == "SKIP" and t["skip_reason"] == "dependency" and t["detail"] == "kräver Länk"


# --- övriga fall i 16 ----------------------------------------------------------------------


def test_gateway_without_icmp_but_tcp_out_is_warn_no_icmp(world, clock):
    world.pings["172.29.41.16"] = lambda: ping_result("real/lease/ping_noreply.out")
    r = go(clock)
    t = by_name(r)["gateway_ping"]
    assert t["status"] == "WARN" and t["reason"] == "no_icmp"
    assert t["detail"] == "gateway svarar inte på ping, men internet nås"
    assert r["summary"]["overall"] == "DEGRADED"


def test_gateway_without_icmp_and_no_tcp_is_fail_unreachable(world, clock):
    world.pings["172.29.41.16"] = lambda: ping_result("real/lease/ping_noreply.out")
    world.tcp = lambda: failed(1, error="timeout", argv=("tcp_connect",))
    r = go(clock)
    t = by_name(r)["gateway_ping"]
    assert t["status"] == "FAIL" and t["reason"] == "unreachable"
    assert r["summary"]["failures"] == ["external_tcp", "gateway_ping"]
    assert r["summary"]["root_cause"] == "external_tcp"  # första FAIL i sekvensen


def test_gateway_ping_unreachable_stderr_counts_as_no_reply(world, clock):
    world.pings["172.29.41.16"] = lambda: failed(2, stderr=fx("synthetic_ping_unreachable.stderr"),
                                                  error="unreachable: network is unreachable", argv=("ping",))
    world.tcp = lambda: failed(1, error="timeout", argv=("tcp_connect",))
    assert by_name(go(clock))["gateway_ping"]["reason"] == "unreachable"


def test_gateway_ping_partial_loss_is_warn_and_heavy_loss_is_fail(world, clock):
    world.pings["172.29.41.16"] = lambda: ping_result("synthetic_ping_partial_loss.txt")
    t = by_name(go(clock))["gateway_ping"]
    assert t["status"] == "FAIL" and t["reason"] == "loss"  # 30 % >= loss_fail_pct 20
    t = by_name(go(clock, loss_fail_pct="50"))["gateway_ping"]
    assert t["status"] == "WARN" and t["reason"] == "loss"


def test_gateway_ping_high_latency_is_warn(world, clock):
    world.pings["172.29.41.16"] = lambda: ping_result("synthetic_ping_slow.txt")
    t = by_name(go(clock))["gateway_ping"]
    assert t["status"] == "WARN" and t["reason"] == "latency"
    assert by_name(go(clock, latency_warn_ms="50"))["gateway_ping"]["status"] == "PASS"


def test_external_icmp_no_reply_is_warn_never_fail(world, clock):
    world.pings["1.1.1.1"] = lambda: ping_result("real/lease/ping_noreply.out")
    r = go(clock)
    t = by_name(r)["external_icmp"]
    assert t["status"] == "WARN" and t["reason"] == "no_reply"
    assert t["detail"] == "inget svar (ICMP kan vara blockerat)"
    assert r["summary"]["overall"] == "DEGRADED"


def test_missing_dig_gives_degraded(world, clock):
    world.dig = lambda: missing("dig")
    r = go(clock)
    t = by_name(r)["dns_lookup"]
    assert t["status"] == "SKIP" and t["skip_reason"] == "unavailable"
    assert "dig" in t["detail"] and "inte installerat" in t["detail"]
    assert r["summary"]["overall"] == "DEGRADED" and r["summary"]["failures"] == []


def test_ping_without_permission_is_unavailable_and_degraded(world, clock):
    world.pings["default"] = lambda: failed(2, stderr=fx("synthetic_ping_eperm.stderr"),
                                              error="unavailable: operation not permitted", argv=("ping",))
    r = go(clock)
    assert statuses(r)["external_icmp"] == "SKIP" and statuses(r)["gateway_ping"] == "SKIP"
    assert by_name(r)["gateway_ping"]["skip_reason"] == "unavailable"
    assert "behörighet" in by_name(r)["gateway_ping"]["detail"]
    assert r["summary"]["overall"] == "DEGRADED"


def test_missing_lldpcli_is_degraded_but_no_lldp_is_ok(world, clock):
    world.lldp = lambda: failed(1, stderr="unable to connect to socket", error="unavailable: unable to connect to socket",
                                argv=("lldpcli",))
    r = go(clock)
    assert by_name(r)["switch_port"]["skip_reason"] == "unavailable"
    assert r["summary"]["overall"] == "DEGRADED"


def test_no_lldp_is_ok(world, clock):
    r = go(clock)
    t = by_name(r)["switch_port"]
    assert (t["status"], t["skip_reason"]) == ("SKIP", "no_data")
    assert r["summary"]["overall"] == "OK"
    assert "vanligt på ostyrda switchar" in t["detail"]


def test_lldp_neighbor_is_pass_with_switch_details(world, clock):
    world.lldp = lambda: ok(fx("synthetic_lldp_1.json"))
    r = go(clock)
    t = by_name(r)["switch_port"]
    assert t["status"] == "PASS" and t["detail"] == "sw-kontor-02 Gi0/14, VLAN 20"
    assert r["switch"] == {"name": "sw-kontor-02", "port": "Gi0/14", "vlan": "20"}


def test_cdp_neighbor_without_vlan(world, clock):
    world.lldp = lambda: ok(fx("synthetic_lldp_cdp_novlan.json"))
    t = by_name(go(clock))["switch_port"]
    assert t["detail"] == "sw-lager-01 Fa0/3"


def test_multiple_default_routes_pick_lowest_metric_and_list_the_rest(world, clock):
    world.ip_route = lambda: ok(fx("synthetic_ip_route_two.json"))
    t = by_name(go(clock))["gateway"]
    assert t["status"] == "PASS"
    assert t["metrics"]["others"], "övriga default routes ska ligga i metrics"
    metrics = [t["metrics"]["metric"]] + [o["metric"] for o in t["metrics"]["others"]]
    assert metrics[0] == min(metrics)


@pytest.mark.parametrize("fixture,reason", [
    ("real/lease/dig_timeout.out", "timeout"),
    ("real/lease/dig_nxdomain.out", "nxdomain"),
    ("synthetic_dig_servfail.txt", "servfail"),
    ("synthetic_dig_refused.txt", "refused"),
    ("synthetic_dig_noanswer.txt", "no_answer"),
])
def test_dns_lookup_failure_reasons(world, clock, fixture, reason):
    text = fx(fixture)
    # dig avslutar med kod 9 vid timeout, annars 0 även för NXDOMAIN/SERVFAIL
    world.dig = (lambda: failed(9, stdout=text, argv=("dig",))) if reason == "timeout" else (lambda: ok(text))
    t = by_name(go(clock))["dns_lookup"]
    assert (t["status"], t["reason"]) == ("FAIL", reason)


def test_dns_timeout_detail_matches_spec(world, clock):
    world.dig = lambda: failed(9, stdout=fx("real/lease/dig_timeout.out"), argv=("dig",))
    assert by_name(go(clock))["dns_lookup"]["detail"] == "timeout efter 3000 ms"


def test_external_tcp_failures(world, clock):
    world.tcp = lambda: failed(1, error="refused", argv=("tcp_connect",))
    assert by_name(go(clock))["external_tcp"]["reason"] == "refused"
    world.tcp = lambda: failed(1, error="timeout", argv=("tcp_connect",))
    assert by_name(go(clock))["external_tcp"]["reason"] == "timeout"


def test_link_warn_on_10_mbps_and_half_duplex(world, clock):
    world.env.make_iface("eth0", speed=10)
    t = by_name(go(clock))["link"]
    assert (t["status"], t["reason"]) == ("WARN", "low_speed")
    world.env.make_iface("eth0", speed=100, duplex="half")
    t = by_name(go(clock))["link"]
    assert (t["status"], t["reason"]) == ("WARN", "half_duplex")


def test_link_unknown_speed_with_carrier_is_pass(world, clock):
    (world.env.net / "eth0" / "speed").unlink()
    (world.env.net / "eth0" / "duplex").unlink()
    t = by_name(go(clock))["link"]
    assert t["status"] == "PASS" and "hastighet okänd" in t["detail"]


def test_missing_interface_fails_link(world, clock):
    r = go(clock, interface="eth9")
    assert by_name(r)["link"]["reason"] == "no_interface"
    assert r["summary"]["overall"] == "FAILED"


def test_crashing_test_becomes_skip_and_run_continues(world, clock):
    def boom():
        raise RuntimeError("synthetic")

    world.ip_route = boom
    r = go(clock)
    t = by_name(r)["gateway"]
    assert t["status"] == "SKIP" and t["skip_reason"] == "unavailable" and "RuntimeError" in t["detail"]
    assert len(r["tests"]) == 9


def test_hostile_text_from_switch_is_sanitized_in_result(world, clock):
    world.lldp = lambda: ok(fx("synthetic_hostile_lldp.json"))
    r = go(clock)
    blob = repr(r)
    assert "\x1b" not in blob
    assert all(len(str(v)) <= 128 for v in r["switch"].values() if v)


# --- CLI-läge väntar inte, fältläge väntar -------------------------------------------------------


def test_cli_mode_never_sleeps(world, clock):
    world.no_dhcp_apipa()
    go(clock)
    assert clock.sleeps == []
    assert world.names().count("lldp") == 1


def test_cli_mode_reads_lldp_once_when_no_neighbor(world, clock):
    go(clock)
    assert world.names().count("lldp") == 1 and clock.sleeps == []


def test_field_mode_waits_for_dhcp_until_lease_appears(world, clock):
    link_up = clock.now
    lease = fx("real/lease/ip_addr.out")
    apipa = fx("synthetic_ip_addr_apipa.json")
    world.ip_addr = lambda: ok(lease if clock.now - link_up >= 7 else apipa)
    world.lldp = lambda: ok(fx("synthetic_lldp_1.json"))  # så att LLDP-väntan inte lägger till tid
    r = go(clock, link_up=link_up)
    assert by_name(r)["dhcp"]["status"] == "PASS"
    assert sum(clock.sleeps) == 7


def test_field_mode_gives_up_on_dhcp_after_dhcp_wait_s(world, clock):
    link_up = clock.now
    world.ip_addr = lambda: ok(fx("synthetic_ip_addr_apipa.json"))
    world.lldp = lambda: ok(fx("synthetic_lldp_1.json"))  # så att LLDP-väntan inte lägger till tid
    r = go(clock, link_up=link_up, dhcp_wait_s="20")
    assert by_name(r)["dhcp"]["reason"] == "apipa"
    assert clock.now - link_up == pytest.approx(20)


def test_field_mode_polls_lldp_every_5s_until_neighbor(world, clock):
    link_up = clock.now
    neighbor = fx("synthetic_lldp_1.json")
    world.lldp = lambda: ok(neighbor if clock.now - link_up >= 12 else fx("synthetic_lldp_0.json"))
    r = go(clock, link_up=link_up)
    assert by_name(r)["switch_port"]["status"] == "PASS"
    assert clock.sleeps == [5, 5, 5]


def test_field_mode_lldp_wait_ends_at_lldp_wait_s_and_reports_seconds(world, clock):
    link_up = clock.now
    r = go(clock, link_up=link_up, lldp_wait_s="20")
    t = by_name(r)["switch_port"]
    assert t["skip_reason"] == "no_data"
    assert t["detail"] == "ingen LLDP/CDP på 20 s (vanligt på ostyrda switchar)"


def test_field_mode_lldp_wait_counts_from_link_up_not_from_test_start(world, clock):
    link_up = clock.now - 100  # länken kom upp för länge sedan: ingen väntan kvar
    go(clock, link_up=link_up)
    assert clock.sleeps == []


def test_lldp_test_runs_last(world, clock):
    go(clock)
    names = world.names()
    assert names.index("lldp") == len(names) - 1

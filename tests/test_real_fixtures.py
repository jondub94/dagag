"""Riktig output från Pin (tests/fixtures/real/lease/, CONTRACT §16 och §21 steg 2a).

Parsers testas mot filerna som de är, och hela runnern matas med riktig output genom fejklagret.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dagag import config
from dagag.diagnostics import runner
from dagag.parsers import dig, ip, lldp, nmcli, ping, resolv
from tests.fakes import failed, ok

REAL = Path(__file__).resolve().parent / "fixtures" / "real" / "lease"
GATEWAY = "172.29.41.16"


def real(name: str) -> str:
    return (REAL / name).read_text(encoding="utf-8")


def by_name(result):
    return {t["name"]: t for t in result["tests"]}


# --- parsers mot riktiga filer -------------------------------------------------------


def test_real_ip_addr():
    r = ip.parse_addr(real("ip_addr.out"))
    assert r["ok"] and r["ifname"] == "eth0" and r["operstate"] == "UP"
    assert r["mac"] == "00:00:5e:00:53:01"
    assert r["ipv4"] == [{"address": "172.29.41.18", "prefixlen": 24, "link_local": False, "dynamic": True}]
    assert r["has_lease"] is True and r["link_local_only"] is False


def test_real_ip_route():
    r = ip.parse_routes(real("ip_route.out"))
    assert r["ok"]
    assert r["default"] == {"gateway": GATEWAY, "dev": "eth0", "metric": 100, "protocol": "dhcp"}
    assert r["others"] == []  # 172.29.41.0/24 är ingen default route
    assert ip.parse_routes(real("ip_route.out"), interface="wlan0")["default"] is None


def test_real_ping_gateway():
    r = ping.parse(real("ping_gw.out"))
    assert r["ok"] and (r["transmitted"], r["received"], r["errors"]) == (4, 4, 0)
    assert r["loss_pct"] == 0.0
    assert (r["rtt_min_ms"], r["rtt_avg_ms"], r["rtt_max_ms"]) == (0.402, 0.444, 0.545)
    assert r["permission_denied"] is False and r["unreachable"] is False


def test_real_ping_external():
    r = ping.parse(real("ping_ext.out"))
    assert r["ok"] and (r["transmitted"], r["received"]) == (4, 4) and r["loss_pct"] == 0.0
    assert (r["rtt_min_ms"], r["rtt_avg_ms"], r["rtt_max_ms"]) == (8.85, 9.08, 9.589)


def test_real_ping_noreply():
    r = ping.parse(real("ping_noreply.out"))
    assert r["ok"] and (r["transmitted"], r["received"], r["errors"]) == (4, 0, 0)
    assert r["loss_pct"] == 100.0
    assert r["rtt_avg_ms"] is None and r["permission_denied"] is False


def test_real_dig_ok():
    r = dig.parse(real("dig_ok.out"))
    assert r["ok"] and r["status"] == "NOERROR" and r["timeout"] is False
    assert r["answers"] == ["104.20.23.154", "172.66.147.243"]
    assert r["query_time_ms"] == 0 and r["server"] == GATEWAY


def test_real_dig_server_form():
    # med @server har dig en extra rad "; (1 server found)"
    r = dig.parse(real("dig_server.out"))
    assert r["ok"] and r["status"] == "NOERROR"
    assert r["answers"] == ["104.20.23.154", "172.66.147.243"] and r["server"] == GATEWAY


def test_real_dig_nxdomain():
    r = dig.parse(real("dig_nxdomain.out"))
    assert r["ok"] and r["status"] == "NXDOMAIN" and r["timeout"] is False
    assert r["answers"] == [] and r["server"] == GATEWAY


def test_real_dig_timeout():
    r = dig.parse(real("dig_timeout.out"))
    assert r["timeout"] is True and r["ok"] is False
    assert r["status"] is None and r["answers"] == [] and r["server"] is None
    assert real("dig_timeout.rc").strip() == "9"


def test_real_nmcli_dhcp4():
    r = nmcli.parse_dhcp4(real("nmcli_dhcp4.out"))
    assert r["ok"] and r["dhcp_server"] == GATEWAY and r["lease_time_s"] == 80320
    assert r["options"] == {
        "dhcp_lease_time": "80320", "dhcp_server_identifier": GATEWAY, "domain_name_servers": GATEWAY,
        "ip_address": "172.29.41.18", "routers": GATEWAY, "subnet_mask": "255.255.255.0",
    }


def test_real_resolv_conf():
    assert resolv.parse(real("resolv.conf")) == {"nameservers": [GATEWAY], "search": []}


def test_real_lldp_neighbour_is_a_pc():
    r = lldp.parse(real("lldp.out"))
    assert r["ok"] and len(r["neighbors"]) == 1
    n = r["neighbors"][0]
    assert n["interface"] == "eth0" and n["via"] == "LLDP"
    assert n["port_id"] == "00:00:5e:00:53:02"
    assert n["port_descr"] is None and n["switch_descr"] is None and n["vlan"] is None
    # PC:n har inget sysName, bara chassis-id av typen local. Det ska synas som namn.
    assert n["switch_name"] == "TEST-PC"


def test_lldp_chassis_id_other_than_local_is_not_a_name():
    text = ('{"lldp":[{"interface":[{"name":"eth0","via":"LLDP","chassis":[{"id":[{"type":"mac",'
            '"value":"00:00:5e:00:53:09"}]}],"port":[{"id":[{"type":"ifname","value":"Gi0/1"}]}]}]}]}')
    assert lldp.parse(text)["neighbors"][0]["switch_name"] is None


def test_real_sysfs_values():
    assert real("sys_carrier").strip() == "1"
    assert real("sys_speed").strip() == "100"
    assert real("sys_duplex").strip() == "full"
    for name in ("ip_addr", "ip_route", "nmcli_dhcp4", "lldp", "ping_ext", "ping_gw", "dig_ok", "dig_server",
                 "dig_nxdomain"):
        assert real(f"{name}.rc").strip() == "0", name
    assert real("ping_noreply.rc").strip() == "1"


def test_real_fixtures_are_anonymized():
    for f in REAL.iterdir():
        text = f.read_text(encoding="utf-8").lower()
        assert "jonathan" not in text, f.name
        assert "b8:27:eb" not in text and "a0:ce:c8" not in text, f.name


# --- hela runnern med riktig output ----------------------------------------------------


def feed_real_lease(world):
    """Matar världen med allt som fångades på det fungerande uttaget."""
    world.env.make_iface(
        "eth0", carrier=real("sys_carrier").strip(), speed=real("sys_speed").strip(),
        duplex=real("sys_duplex").strip(), address="00:00:5e:00:53:01", operstate="up",
    )
    world.env.resolv.write_text(real("resolv.conf"))
    world.ip_addr = lambda: ok(real("ip_addr.out"))
    world.ip_route = lambda: ok(real("ip_route.out"))
    world.nm = lambda: ok(real("nmcli_dhcp4.out"))
    world.dig = lambda: ok(real("dig_ok.out"))
    world.lldp = lambda: ok(real("lldp.out"))
    world.pings = {"default": lambda: ok(real("ping_ext.out")), GATEWAY: lambda: ok(real("ping_gw.out"))}


def go(clock):
    return runner.run(None, clock, clock.sleep, settings=config.defaults())


def test_runner_with_all_real_lease_output_is_ok(world, clock):
    feed_real_lease(world)
    r = go(clock)
    assert r["summary"]["overall"] == "OK" and r["summary"]["root_cause"] is None
    assert [t["status"] for t in r["tests"]] == ["PASS"] * 9
    assert r["network"] == {"ip": "172.29.41.18", "gateway": GATEWAY, "dhcp_server": GATEWAY, "dns": [GATEWAY]}
    t = by_name(r)
    assert t["link"]["detail"] == "eth0 uppe, 100 Mbps full duplex"
    assert t["dhcp"]["detail"] == f"172.29.41.18/24 från {GATEWAY}"
    assert t["switch_port"]["metrics"]["switch_name"] == "TEST-PC"
    assert t["switch_port"]["detail"].startswith("TEST-PC 00:00:5e:00:53:02")


def test_runner_real_ping_noreply_external_is_warn(world, clock):
    feed_real_lease(world)
    world.pings["1.1.1.1"] = lambda: failed(1, stdout=real("ping_noreply.out"), argv=("ping",))
    r = go(clock)
    t = by_name(r)["external_icmp"]
    assert t["status"] == "WARN"
    assert r["summary"]["overall"] == "DEGRADED"
    assert by_name(r)["external_tcp"]["status"] == "PASS"


def test_runner_real_ping_noreply_gateway_is_fail(world, clock):
    feed_real_lease(world)
    world.pings[GATEWAY] = lambda: failed(1, stdout=real("ping_noreply.out"), argv=("ping",))
    r = go(clock)
    t = by_name(r)["gateway_ping"]
    assert t["status"] == "WARN"  # ICMP mot gatewayen kan vara blockerat, men DNS och TCP fungerar
    assert r["summary"]["overall"] == "DEGRADED"


def test_runner_real_dig_timeout_is_fail(world, clock):
    feed_real_lease(world)
    world.dig = lambda: failed(9, stdout=real("dig_timeout.out"), argv=("dig",))
    r = go(clock)
    t = by_name(r)["dns_lookup"]
    assert (t["status"], t["reason"]) == ("FAIL", "timeout")
    assert r["summary"]["overall"] == "FAILED" and r["summary"]["root_cause"] == "dns_lookup"


def test_runner_real_dig_nxdomain_is_fail(world, clock):
    feed_real_lease(world)
    world.dig = lambda: ok(real("dig_nxdomain.out"))
    t = by_name(go(clock))["dns_lookup"]
    assert (t["status"], t["reason"]) == ("FAIL", "nxdomain")

import pytest

from dagag.parsers import dig, ip, lldp, nmcli, ping, resolv


def walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_strings(k)
            yield from walk_strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from walk_strings(v)


def assert_clean(obj):
    strings = list(walk_strings(obj))
    assert strings
    for s in strings:
        assert len(s) <= 128, s
        assert all(ord(c) >= 0x20 and not 0x7F <= ord(c) <= 0x9F for c in s), repr(s)


# --- ip addr ----------------------------------------------------------------------


def test_addr_lease(load_fixture):
    r = ip.parse_addr(load_fixture("real/lease/ip_addr.out"))
    assert r["ok"] and r["ifname"] == "eth0" and r["operstate"] == "UP"
    assert r["mac"] == "00:00:5e:00:53:01"
    assert r["ipv4"] == [{"address": "172.29.41.18", "prefixlen": 24, "link_local": False, "dynamic": True}]
    assert r["has_lease"] is True
    assert r["link_local_only"] is False


def test_addr_none(load_fixture):
    r = ip.parse_addr(load_fixture("synthetic_ip_addr_none.json"))
    assert r["ok"] is True
    assert r["ipv4"] == []
    assert r["has_lease"] is False
    assert r["link_local_only"] is False
    assert r["operstate"] == "DOWN"


def test_addr_apipa(load_fixture):
    r = ip.parse_addr(load_fixture("synthetic_ip_addr_apipa.json"))
    assert r["ok"]
    assert r["ipv4"][0]["address"] == "169.254.12.34"
    assert r["ipv4"][0]["link_local"] is True
    assert r["has_lease"] is False
    assert r["link_local_only"] is True


@pytest.mark.parametrize("text", ["", "inte json", "{}", "[]", "[1]", "null"])
def test_addr_bad_input(text):
    r = ip.parse_addr(text)
    assert r["ok"] is False and r["ipv4"] == []


def test_addr_skips_invalid_entries():
    text = '[{"ifname":"eth0","addr_info":[{"family":"inet","local":"999.1.1.1","prefixlen":24},' \
           '{"family":"inet6","local":"fe80::1","prefixlen":64},{"family":"inet","local":"10.0.0.2","prefixlen":99},' \
           '{"family":"inet","local":"10.0.0.3","prefixlen":8}]}]'
    r = ip.parse_addr(text)
    assert [a["address"] for a in r["ipv4"]] == ["10.0.0.3"]


# --- ip route ---------------------------------------------------------------------


def test_routes_one(load_fixture):
    r = ip.parse_routes(load_fixture("real/lease/ip_route.out"))
    assert r["ok"]
    assert r["default"] == {"gateway": "172.29.41.16", "dev": "eth0", "metric": 100, "protocol": "dhcp"}
    assert r["others"] == []


def test_routes_two_picks_lowest_metric(load_fixture):
    r = ip.parse_routes(load_fixture("synthetic_ip_route_two.json"))
    assert r["default"]["gateway"] == "172.16.0.1" and r["default"]["metric"] == 50
    assert [o["metric"] for o in r["others"]] == [100, 200]


def test_routes_two_interface_filter(load_fixture):
    r = ip.parse_routes(load_fixture("synthetic_ip_route_two.json"), interface="eth0")
    assert r["default"]["gateway"] == "192.168.1.1" and r["default"]["metric"] == 100
    assert [o["gateway"] for o in r["others"]] == ["10.0.0.1"]
    assert all(d["dev"] == "eth0" for d in [r["default"], *r["others"]])


def test_routes_filter_without_match(load_fixture):
    r = ip.parse_routes(load_fixture("synthetic_ip_route_two.json"), interface="wlan0")
    assert r["ok"] is True and r["default"] is None and r["others"] == []


@pytest.mark.parametrize("text", ["x", "{}"])
def test_routes_bad_input(text):
    assert ip.parse_routes(text)["ok"] is False


def test_routes_empty_output_means_no_default():
    r = ip.parse_routes("")
    assert r == {"ok": True, "default": None, "others": []}


# --- ping -------------------------------------------------------------------------


def test_ping_ok(load_fixture):
    r = ping.parse(load_fixture("real/lease/ping_gw.out"))
    assert r["ok"] and (r["transmitted"], r["received"], r["errors"]) == (4, 4, 0)
    assert r["loss_pct"] == 0.0
    assert (r["rtt_min_ms"], r["rtt_avg_ms"], r["rtt_max_ms"]) == (0.402, 0.444, 0.545)
    assert r["permission_denied"] is False


def test_ping_loss100(load_fixture):
    r = ping.parse(load_fixture("real/lease/ping_noreply.out"))
    assert r["ok"]
    assert (r["transmitted"], r["received"], r["errors"]) == (4, 0, 0)
    assert r["loss_pct"] == 100.0
    assert r["rtt_avg_ms"] is None


def test_ping_eperm(load_fixture):
    r = ping.parse("", load_fixture("synthetic_ping_eperm.stderr"))
    assert r["ok"] is False
    assert r["permission_denied"] is True
    assert r["loss_pct"] is None


def test_ping_garbage():
    r = ping.parse("hej")
    assert r["ok"] is False and r["permission_denied"] is False


# --- dig --------------------------------------------------------------------------


def test_dig_ok(load_fixture):
    r = dig.parse(load_fixture("real/lease/dig_ok.out"))
    assert r["ok"] and r["status"] == "NOERROR" and r["timeout"] is False
    assert r["answers"] == ["104.20.23.154", "172.66.147.243"]
    assert r["query_time_ms"] == 0
    assert r["server"] == "172.29.41.16"


def test_dig_timeout(load_fixture):
    r = dig.parse(load_fixture("real/lease/dig_timeout.out"))
    assert r["timeout"] is True and r["ok"] is False
    assert r["status"] is None and r["answers"] == []


def test_dig_nxdomain(load_fixture):
    r = dig.parse(load_fixture("real/lease/dig_nxdomain.out"))
    assert r["ok"] is True and r["status"] == "NXDOMAIN" and r["timeout"] is False
    assert r["answers"] == []
    assert r["query_time_ms"] == 0


def test_dig_empty():
    r = dig.parse("")
    assert r["ok"] is False and r["status"] is None


# --- lldp -------------------------------------------------------------------------


def test_lldp_zero_neighbors(load_fixture):
    assert lldp.parse(load_fixture("synthetic_lldp_0.json")) == {"ok": True, "neighbors": []}


def test_lldp_one_neighbor_with_pvid_vlan(load_fixture):
    r = lldp.parse(load_fixture("synthetic_lldp_1.json"))
    assert r["ok"] and len(r["neighbors"]) == 1
    n = r["neighbors"][0]
    assert n == {
        "interface": "eth0", "via": "LLDP", "switch_name": "sw-kontor-02",
        "switch_descr": "Example switch OS 1.2", "port_id": "Gi0/14",
        "port_descr": "GigabitEthernet0/14", "vlan": "20",
    }


def test_lldp_two_neighbors_vlan_prefers_pvid(load_fixture):
    r = lldp.parse(load_fixture("synthetic_lldp_2.json"))
    assert r["ok"] and len(r["neighbors"]) == 2
    first, second = r["neighbors"]
    assert first["via"] == "CDPv2" and first["switch_name"] == "core-sw"
    assert first["vlan"] == "30"  # pvid:true vinner över första listade vlan
    assert first["port_id"] == "Te1/0/1"
    assert second["switch_name"] == "phone-123" and second["vlan"] is None
    assert second["port_id"] == "aa:bb:cc:dd:ee:ff"


@pytest.mark.parametrize("text", ["", "{", "inte json", "ej json {"])
def test_lldp_invalid_json_does_not_raise(text):
    assert lldp.parse(text) == {"ok": False, "neighbors": []}


@pytest.mark.parametrize("text", ["[]", "42", "null", '"x"'])
def test_lldp_wrong_json_type(text):
    assert lldp.parse(text)["ok"] is False


def test_lldp_hostile(load_fixture):
    raw = load_fixture("synthetic_hostile_lldp.json")
    r = lldp.parse(raw)
    assert r["ok"] and len(r["neighbors"]) == 1
    n = r["neighbors"][0]
    assert_clean({k: v for k, v in n.items() if v is not None})
    assert n["switch_name"].startswith("]0;pwned")  # ESC/BEL borta, resten är bara text
    assert len(n["switch_name"]) == 128
    assert n["vlan"] == "20"
    assert n["port_id"] == "Gi0/1[31mFAKE"


# --- nmcli ------------------------------------------------------------------------


def test_nmcli_dhcp4(load_fixture):
    r = nmcli.parse_dhcp4(load_fixture("real/lease/nmcli_dhcp4.out"))
    assert r["ok"] and r["dhcp_server"] == "172.29.41.16" and r["lease_time_s"] == 80320
    assert r["options"]["routers"] == "172.29.41.16"
    assert r["options"]["subnet_mask"] == "255.255.255.0"
    assert "expiry" not in r["options"]  # bara vitlistade alternativ


def test_nmcli_empty():
    r = nmcli.parse_dhcp4("")
    assert r["ok"] is False and r["dhcp_server"] is None and r["lease_time_s"] is None


def test_nmcli_hostile(load_fixture):
    r = nmcli.parse_dhcp4(load_fixture("synthetic_hostile_nmcli_dhcp4.txt"))
    assert r["ok"] is True
    assert r["dhcp_server"] is None  # '10.0.0.1; rm -rf /' är ingen IP-adress
    assert_clean(r["options"])
    assert r["lease_time_s"] is None


def test_nmcli_hostile_with_control_chars():
    text = "DHCP4.OPTION[1]:dhcp_server_identifier = 10.0.\x1b0.9\x07\n" \
           "DHCP4.OPTION[2]:routers = " + "9" * 300 + "\n"
    r = nmcli.parse_dhcp4(text)
    assert r["dhcp_server"] == "10.0.0.9"
    assert_clean(r["options"])


# --- resolv.conf ------------------------------------------------------------------


def test_resolv_rejects_invalid_address(load_fixture):
    r = resolv.parse(load_fixture("synthetic_resolv.conf"))
    assert "192.168.1.1" in r["nameservers"]
    assert "999.1.1.1" not in r["nameservers"]
    assert not any("999" in s for s in r["nameservers"])
    assert r["search"] == ["kontor.example"]


def test_resolv_caps_and_comments():
    text = "# kommentar\nnameserver 1.1.1.1 # tail\n" + "".join(f"nameserver 10.0.0.{i}\n" for i in range(1, 6))
    r = resolv.parse(text)
    assert r["nameservers"][0] == "1.1.1.1" and len(r["nameservers"]) == 3


def test_resolv_empty():
    assert resolv.parse("") == {"nameservers": [], "search": []}


def test_ping_network_unreachable_in_stderr():
    r = ping.parse("", "ping: connect: Network is unreachable\n")
    assert r["unreachable"] is True
    assert r["ok"] is False


def test_ping_network_unreachable_in_stdout():
    assert ping.parse("connect: NETWORK IS UNREACHABLE")["unreachable"] is True


def test_ping_unreachable_false_otherwise(load_fixture):
    assert ping.parse(load_fixture("real/lease/ping_gw.out"))["unreachable"] is False
    assert ping.parse("", load_fixture("synthetic_ping_eperm.stderr"))["unreachable"] is False

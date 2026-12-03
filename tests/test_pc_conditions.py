from dagag.core import db, safe_exec
from dagag.core.safe_exec import ExecResult
from dagag.pc.conditions import NOT_OK, BoxState, Conditions, is_link_local_client
from dagag.web.app import create_app

APIPA = {"ipv4": [{"address": "169.254.12.34", "prefixlen": 16, "link_local": True, "dynamic": False}],
         "has_lease": False, "link_local_only": True}
LEASE = {"ipv4": [{"address": "172.29.41.5", "prefixlen": 24, "link_local": False, "dynamic": True}],
         "has_lease": True, "link_local_only": False}
LINK = {"speed_mbps": 100, "duplex": "full"}


def make(enabled=True, addr=APIPA, clock=None, counter=None):
    def addresses(iface):
        if counter is not None:
            counter.append(iface)
        if isinstance(addr, Exception):
            raise addr
        return addr

    kw = {"enabled": lambda: (enabled, "eth0"), "addresses": addresses, "link": lambda iface: LINK}
    if clock is not None:
        kw["clock"] = clock
    return Conditions(**kw)


def test_all_conditions_met():
    state = make().check("169.254.200.4")
    assert state == BoxState(True, "169.254.12.34", 100, "full")


def test_disabled_setting_means_not_ok():
    assert not make(enabled=False).check("169.254.200.4").ok


def test_dhcp_lease_means_not_ok():
    assert not make(addr=LEASE).check("169.254.200.4").ok


def test_no_address_means_not_ok():
    assert not make(addr={"ipv4": [], "has_lease": False, "link_local_only": False}).check("169.254.200.4").ok


def test_client_outside_link_local_is_not_ok():
    c = make()
    for addr in ("127.0.0.1", "172.29.41.9", "", None, "not-an-ip", "169.255.0.1"):
        assert not c.check(addr).ok
    assert c.check("169.254.0.1").ok


def test_errors_never_open_the_mode():
    assert not make(addr=RuntimeError("boom")).check("169.254.200.4").ok


def test_box_state_cached_for_five_seconds(clock):
    calls = []
    c = make(clock=clock, counter=calls)
    c.check("169.254.1.1")
    clock.now += 4.9
    c.check("169.254.1.2")
    assert len(calls) == 1
    clock.now += 0.2
    c.check("169.254.1.1")
    assert len(calls) == 2


def test_client_check_is_not_cached(clock):
    c = make(clock=clock)
    assert c.check("169.254.1.1").ok
    assert not c.check("10.0.0.1").ok
    assert c.check("169.254.1.1").ok


def test_default_checker_uses_settings_and_ip_addr(dagag_env, monkeypatch, load_fixture):
    dagag_env.make_iface("eth0", carrier=1, speed=1000, duplex="full")
    apipa = load_fixture("synthetic_ip_addr_apipa.json")
    monkeypatch.setattr(safe_exec, "ip_addr", lambda iface: ExecResult(True, 0, apipa, "", None, 1, ("ip",)))
    state = Conditions().check("169.254.200.4")
    assert state.ok and state.box_ip == "169.254.12.34" and state.speed_mbps == 1000 and state.duplex == "full"

    conn = db.connect()
    db.init(conn)
    db.set_setting(conn, "pc_mode_enabled", "0")
    conn.close()
    assert not Conditions().check("169.254.200.4").ok


def test_default_checker_lease_is_not_ok(dagag_env, monkeypatch, load_fixture):
    dagag_env.make_iface("eth0", carrier=1)
    lease = load_fixture("real/lease/ip_addr.out")
    monkeypatch.setattr(safe_exec, "ip_addr", lambda iface: ExecResult(True, 0, lease, "", None, 1, ("ip",)))
    assert not Conditions().check("169.254.200.4").ok


def test_is_link_local_client():
    assert is_link_local_client("169.254.200.4")
    assert not is_link_local_client("192.168.1.2")


def test_all_routes_404_when_conditions_fail(pc_dubar, pc_demo):
    app = create_app(conditions=lambda addr: NOT_OK, port=8080)
    client = app.test_client()
    for method, url in [("get", "/pc"), ("get", "/pc/"), ("get", "/pc/info"), ("post", "/pc/start"),
                        ("get", "/pc/start/" + "a" * 43 + "/dagag-start.cmd"), ("get", "/pc/bundle/x.zip"),
                        ("get", "/pc/status?token=x"), ("post", "/pc/upload"), ("get", "/pc/runs/1.json"),
                        ("get", "/pc/static/pc.css"), ("get", "/"), ("get", "/nothing")]:
        resp = getattr(client, method)(url, headers={"X-Dagag": "1", "X-Dagag-Token": "x"}, json=pc_demo)
        assert resp.status_code == 404, url


def test_default_app_refuses_non_link_local_client(pc_dubar):
    client = create_app(port=8080).test_client()  # test-klienten är 127.0.0.1
    assert client.get("/pc/info").status_code == 404

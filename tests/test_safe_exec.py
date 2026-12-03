import subprocess

import pytest

from dagag.core import safe_exec
from dagag.core.safe_exec import SAFE_PATH

BAD_TARGETS = [
    "1.1.1.1; ls",
    "`id`",
    "$(id)",
    "-c",
    "-1.1.1.1",
    "999.999.999.999",
    "127.1",
    "0x7f000001",
    "fe80::1%eth0",
    "::1",
    "2001:db8::1",
    "a" * 254,
    ".".join(["a" * 60] * 5),
    "",
    "host name",
    "a|b",
]


@pytest.fixture
def eth0(dagag_env):
    dagag_env.make_iface("eth0", carrier="1")


def assert_never_shell(fake_run):
    assert fake_run.calls
    for _, kw in fake_run.calls:
        assert kw["shell"] is False


# --- exakt argv per operation --------------------------------------------------


def test_ip_addr_argv(fake_run, eth0):
    res = safe_exec.ip_addr("eth0")
    assert res.ok
    argv, kw = fake_run.calls[0]
    assert argv == ["/usr/bin/ip", "-j", "addr", "show", "dev", "eth0"]
    assert kw["shell"] is False
    assert res.argv == tuple(argv)


def test_ip_route_argv(fake_run):
    assert safe_exec.ip_route().ok
    assert fake_run.calls[0][0] == ["/usr/bin/ip", "-j", "route", "show"]
    assert_never_shell(fake_run)


def test_ping_argv(fake_run):
    assert safe_exec.ping("172.29.41.16", count=4, interval_s=0.2, wait_s=2).ok
    assert fake_run.calls[0][0] == ["/usr/bin/ping", "-n", "-c", "4", "-i", "0.2", "-W", "2", "172.29.41.16"]
    assert_never_shell(fake_run)


def test_ping_hostname_and_custom_values(fake_run):
    safe_exec.ping("example.com", count=10, interval_s=1, wait_s=3)
    assert fake_run.calls[0][0] == ["/usr/bin/ping", "-n", "-c", "10", "-i", "1", "-W", "3", "example.com"]


def test_dig_without_server_argv(fake_run):
    assert safe_exec.dig("example.com").ok
    assert fake_run.calls[0][0] == ["/usr/bin/dig", "-r", "+time=3", "+tries=1", "example.com", "A"]
    assert_never_shell(fake_run)


def test_dig_with_server_argv(fake_run):
    assert safe_exec.dig("example.com", server="1.1.1.1", timeout_s=2, tries=2).ok
    assert fake_run.calls[0][0] == ["/usr/bin/dig", "-r", "+time=2", "+tries=2", "@1.1.1.1", "example.com", "A"]


def test_lldp_neighbors_argv(fake_run, eth0):
    assert safe_exec.lldp_neighbors("eth0").ok
    assert fake_run.calls[0][0] == [
        "/usr/bin/lldpcli", "-f", "json0", "show", "neighbors", "ports", "eth0", "details",
    ]
    assert_never_shell(fake_run)


def test_nm_dhcp4_argv(fake_run, eth0):
    assert safe_exec.nm_dhcp4("eth0").ok
    assert fake_run.calls[0][0] == ["/usr/bin/nmcli", "-t", "-f", "DHCP4", "device", "show", "eth0"]
    assert_never_shell(fake_run)


# --- miljö och flaggor -----------------------------------------------------------


def test_env_is_exactly_path_and_lc_all(fake_run):
    safe_exec.ip_route()
    kw = fake_run.calls[0][1]
    assert kw["env"] == {"PATH": SAFE_PATH, "LC_ALL": "C"}
    assert kw["stdin"] == subprocess.DEVNULL
    assert kw["capture_output"] is True
    assert kw["text"] is True
    assert 1 <= kw["timeout"] <= safe_exec.MAX_TIMEOUT_S


def test_env_is_a_copy(fake_run):
    safe_exec.ip_route()
    fake_run.calls[0][1]["env"]["X"] = "1"
    assert safe_exec.SAFE_ENV == {"PATH": SAFE_PATH, "LC_ALL": "C"}


# --- validering ------------------------------------------------------------------


@pytest.mark.parametrize("target", BAD_TARGETS)
def test_ping_rejects_bad_target(fake_run, target):
    res = safe_exec.ping(target)
    assert not res.ok
    assert res.error.startswith("validation:")
    assert fake_run.calls == []


@pytest.mark.parametrize("name", BAD_TARGETS)
def test_dig_rejects_bad_name(fake_run, name):
    res = safe_exec.dig(name)
    assert not res.ok
    assert res.error.startswith("validation:")
    assert fake_run.calls == []


@pytest.mark.parametrize("server", ["1.1.1.1; ls", "-1.1.1.1", "999.999.999.999", "127.1", "0x7f000001",
                                    "fe80::1%eth0", "::1", "example.com", ""])
def test_dig_rejects_bad_server(fake_run, server):
    res = safe_exec.dig("example.com", server=server)
    assert not res.ok
    assert res.error.startswith("validation:")
    assert fake_run.calls == []


@pytest.mark.parametrize("iface", ["eth9", "-eth0", "eth0;ls", "..", ".", "a" * 16, "eth 0", "`id`", "$(id)", ""])
def test_unknown_or_bad_interface_rejected(fake_run, eth0, iface):
    for fn in (safe_exec.ip_addr, safe_exec.lldp_neighbors, safe_exec.nm_dhcp4):
        res = fn(iface)
        assert not res.ok
        assert res.error.startswith("validation:")
    assert fake_run.calls == []


@pytest.mark.parametrize("count", [0, 51, -1, 4.5, "4", True, None])
def test_ping_count_out_of_range(fake_run, count):
    res = safe_exec.ping("172.29.41.16", count=count)
    assert not res.ok and res.error.startswith("validation:")
    assert fake_run.calls == []


@pytest.mark.parametrize("count", [1, 50])
def test_ping_count_edges_ok(fake_run, count):
    assert safe_exec.ping("172.29.41.16", count=count).ok


@pytest.mark.parametrize("interval", [0.1, 0.19, 5.1, 10, -1, "1", True, None])
def test_ping_interval_out_of_range(fake_run, interval):
    res = safe_exec.ping("172.29.41.16", interval_s=interval)
    assert not res.ok and res.error.startswith("validation:")
    assert fake_run.calls == []


@pytest.mark.parametrize("interval", [0.2, 5, 5.0])
def test_ping_interval_edges_ok(fake_run, interval):
    assert safe_exec.ping("172.29.41.16", interval_s=interval).ok


def test_valid_ipv4_is_normalised():
    assert safe_exec.v_ipv4("10.0.0.1") == "10.0.0.1"


def test_validation_error_is_recorded_without_exception(fake_run):
    with safe_exec.collect() as calls:
        res = safe_exec.ping("1.1.1.1; ls")
    assert not res.ok
    assert len(calls) == 1 and calls[0]["ok"] is False and calls[0]["error"].startswith("validation:")


# --- fel i körningen -------------------------------------------------------------


def test_timeout_gives_error_not_exception(fake_run):
    fake_run.exc = subprocess.TimeoutExpired(cmd="ping", timeout=5)
    res = safe_exec.ping("172.29.41.16")
    assert res.ok is False
    assert res.error == "timeout"


def test_missing_binary_is_unavailable(monkeypatch):
    monkeypatch.setattr(safe_exec, "_which", lambda name: None)
    res = safe_exec.ip_route()
    assert res.ok is False
    assert res.error.startswith("unavailable:")


def test_oserror_on_exec_is_unavailable(fake_run):
    fake_run.exc = FileNotFoundError(2, "No such file or directory")
    res = safe_exec.ip_route()
    assert res.ok is False
    assert res.error.startswith("unavailable:")


def test_operation_not_permitted_is_unavailable(fake_run, load_fixture):
    fake_run.returncode = 2
    fake_run.stderr = load_fixture("synthetic_ping_eperm.stderr")
    res = safe_exec.ping("172.29.41.16")
    assert res.ok is False
    assert res.error.startswith("unavailable:")
    assert res.returncode == 2


def test_permission_text_with_returncode_zero_is_not_error(fake_run):
    fake_run.returncode = 0
    fake_run.stderr = "Operation not permitted"
    res = safe_exec.ping("172.29.41.16")
    assert res.ok is True and res.error is None


def test_nonzero_without_permission_marker_has_no_error_string(fake_run):
    fake_run.returncode = 1
    fake_run.stdout = "4 packets transmitted, 0 received, 100% packet loss"
    res = safe_exec.ping("172.29.41.16")
    assert res.ok is False
    assert res.error is None
    assert res.returncode == 1
    assert "100% packet loss" in res.stdout


def test_lldpcli_socket_error_is_unavailable(fake_run, eth0):
    fake_run.returncode = 1
    fake_run.stderr = "can't connect: Unable to connect to socket /run/lldpd.socket"
    res = safe_exec.lldp_neighbors("eth0")
    assert res.error.startswith("unavailable:")


def test_success_result_fields(fake_run):
    fake_run.stdout = "hej"
    res = safe_exec.ip_route()
    assert res.ok and res.returncode == 0 and res.stdout == "hej" and res.error is None


# --- collect ---------------------------------------------------------------------


def test_collect_gathers_calls(fake_run, eth0):
    with safe_exec.collect() as calls:
        safe_exec.ip_route()
        safe_exec.ping("172.29.41.16")
        safe_exec.dig("example.com")
    assert [c["argv"][0] for c in calls] == ["/usr/bin/ip", "/usr/bin/ping", "/usr/bin/dig"]
    assert all(set(c) == {"argv", "ok", "error", "duration_ms"} for c in calls)


def test_collect_records_failures_and_stops_after_block(fake_run):
    fake_run.exc = subprocess.TimeoutExpired(cmd="ip", timeout=5)
    with safe_exec.collect() as calls:
        safe_exec.ip_route()
    assert calls[0]["ok"] is False and calls[0]["error"] == "timeout"
    safe_exec.ip_route()
    assert len(calls) == 1


def test_collect_buckets_are_separate(fake_run):
    with safe_exec.collect() as outer:
        safe_exec.ip_route()
        with safe_exec.collect() as inner:
            safe_exec.ip_route()
        safe_exec.ip_route()
    assert len(inner) == 1
    assert len(outer) == 2


def test_which_cache_and_reset(monkeypatch):
    seen = []
    monkeypatch.setattr(safe_exec.shutil, "which", lambda name, path=None: seen.append(name) or f"/x/{name}")
    assert safe_exec._which("ip") == "/x/ip"
    assert safe_exec._which("ip") == "/x/ip"
    assert seen == ["ip"]
    safe_exec.reset_cache()
    safe_exec._which("ip")
    assert seen == ["ip", "ip"]


def test_ping_network_unreachable_sets_error(fake_run, eth0):
    fake_run.returncode = 2
    fake_run.stderr = "ping: connect: Network is unreachable\n"
    res = safe_exec.ping("172.29.41.16")
    assert res.ok is False
    assert res.error == "unreachable: network is unreachable"


def test_ping_other_failure_has_no_unreachable_error(fake_run):
    fake_run.returncode = 1
    fake_run.stderr = "no answer"
    assert safe_exec.ping("172.29.41.16").error is None


def test_non_ping_tool_unreachable_text_is_not_flagged(fake_run, eth0):
    fake_run.returncode = 1
    fake_run.stderr = "Network is unreachable"
    assert safe_exec.ip_route().error is None

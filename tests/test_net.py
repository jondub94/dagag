import socket

import pytest

from dagag.core import net, safe_exec

BAD_HOSTS = ["1.1.1.1; ls", "`id`", "$(id)", "-1.1.1.1", "999.999.999.999", "127.1", "0x7f000001",
             "fe80::1%eth0", "::1", "a" * 254, ""]


@pytest.fixture
def listener():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    yield srv
    srv.close()


@pytest.mark.parametrize("host", BAD_HOSTS)
def test_rejects_bad_host(host):
    res = net.tcp_connect(host, 443)
    assert not res.ok
    assert res.error.startswith("validation:")


@pytest.mark.parametrize("port", [0, -1, 65536, "80", 80.0, True, None])
def test_rejects_bad_port(port):
    res = net.tcp_connect("127.0.0.1", port)
    assert not res.ok
    assert res.error.startswith("validation:")


@pytest.mark.parametrize("timeout", [0, 0.05, 31, 100])
def test_rejects_bad_timeout(timeout):
    res = net.tcp_connect("127.0.0.1", 80, timeout_s=timeout)
    assert not res.ok
    assert res.error.startswith("validation:")


def test_validation_does_not_touch_socket(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("socket användes trots ogiltigt mål")

    monkeypatch.setattr(net.socket, "socket", boom)
    monkeypatch.setattr(net.socket, "getaddrinfo", boom)
    assert not net.tcp_connect("1.1.1.1; ls", 443).ok


def test_successful_connect(listener):
    port = listener.getsockname()[1]
    res = net.tcp_connect("127.0.0.1", port, timeout_s=2)
    assert res.ok is True
    assert res.error is None
    assert res.returncode == 0
    assert res.stdout == f"127.0.0.1:{port}"
    assert res.argv == ("tcp_connect", "127.0.0.1", str(port))


def test_connection_refused():
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()  # porten är nu stängd
    res = net.tcp_connect("127.0.0.1", port, timeout_s=2)
    assert res.ok is False
    assert res.error == "refused"


def test_timeout_via_fake_socket(monkeypatch):
    class FakeSocket:
        closed = False

        def __init__(self, *a, **k):
            pass

        def settimeout(self, t):
            self.t = t

        def connect(self, addr):
            raise socket.timeout("timed out")

        def close(self):
            FakeSocket.closed = True

    monkeypatch.setattr(net.socket, "socket", FakeSocket)
    res = net.tcp_connect("127.0.0.1", 9, timeout_s=0.5)
    assert res.ok is False
    assert res.error == "timeout"
    assert FakeSocket.closed


def test_oserror_gives_error_string(monkeypatch):
    class FakeSocket:
        def __init__(self, *a, **k):
            pass

        def settimeout(self, t):
            pass

        def connect(self, addr):
            raise OSError(101, "Network is unreachable")

        def close(self):
            pass

    monkeypatch.setattr(net.socket, "socket", FakeSocket)
    res = net.tcp_connect("127.0.0.1", 9)
    assert not res.ok
    assert res.error.startswith("error:")


def test_dns_failure(monkeypatch):
    def fail(*a, **k):
        raise socket.gaierror(-2, "Name or service not known")

    monkeypatch.setattr(net.socket, "getaddrinfo", fail)
    res = net.tcp_connect("example.com", 443)
    assert not res.ok
    assert res.error.startswith("dns:")


def test_collect_records_tcp_connect(listener):
    port = listener.getsockname()[1]
    with safe_exec.collect() as calls:
        net.tcp_connect("127.0.0.1", port)
        net.tcp_connect("`id`", port)
    assert [c["ok"] for c in calls] == [True, False]
    assert calls[0]["argv"][0] == "tcp_connect"

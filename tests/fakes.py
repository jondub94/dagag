"""Fejkad omvärld för diagnostiktester: safe_exec, net och sysfs byts ut mot förutsägbara svar.

`World` börjar som ett fungerande uttag (allt PASS, ingen LLDP) och testet ändrar det som ska vara trasigt.
"""

from __future__ import annotations

from pathlib import Path

from dagag.core import net, safe_exec
from dagag.core.safe_exec import ExecResult

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def fx(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def ok(stdout: str = "", argv=("fake",), ms: int = 1) -> ExecResult:
    return ExecResult(True, 0, stdout, "", None, ms, tuple(argv))


def failed(returncode: int = 1, stdout: str = "", stderr: str = "", error: str | None = None, argv=("fake",)) -> ExecResult:
    return ExecResult(False, returncode, stdout, stderr, error, 1, tuple(argv))


def missing(tool: str) -> ExecResult:
    return failed(-1, error=f"unavailable: tool not installed: {tool}", argv=(tool,))


def ping_result(stdout_fixture: str) -> ExecResult:
    text = fx(stdout_fixture)
    lost_all = "100% packet loss" in text
    return ExecResult(not lost_all, 1 if lost_all else 0, text, "", None, 1, ("ping",))


class FakeClock:
    """clock() och sleep() som flyttar fram en fejkad monotonic-tid. Inget väntar på riktigt."""

    def __init__(self, start: float = 1000.0):
        self.now = start
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class World:
    def __init__(self, monkeypatch, env, clock: FakeClock | None = None):
        self.env = env
        self.clock = clock or FakeClock()
        self.calls: list[tuple] = []
        env.make_iface("eth0", carrier=1, speed=100, duplex="full", address="00:00:5e:00:53:01", operstate="up")
        env.resolv.write_text("nameserver 172.29.41.16\n")

        self.ip_addr = lambda: ok(fx("real/lease/ip_addr.out"))
        self.ip_route = lambda: ok(fx("real/lease/ip_route.out"))
        self.nm = lambda: ok(fx("real/lease/nmcli_dhcp4.out"))
        self.dig = lambda: ok(fx("real/lease/dig_ok.out"))
        self.lldp = lambda: ok(fx("synthetic_lldp_0.json"))
        self.tcp = lambda: ExecResult(True, 0, "1.1.1.1:443", "", None, 14, ("tcp_connect",))
        self.pings = {"default": lambda: ping_result("real/lease/ping_gw.out")}

        monkeypatch.setattr(safe_exec, "ip_addr", lambda iface: self._call("ip_addr", self.ip_addr, iface))
        monkeypatch.setattr(safe_exec, "ip_route", lambda: self._call("ip_route", self.ip_route))
        monkeypatch.setattr(safe_exec, "nm_dhcp4", lambda iface: self._call("nm_dhcp4", self.nm, iface))
        monkeypatch.setattr(safe_exec, "dig", lambda *a, **k: self._call("dig", self.dig, *a))
        monkeypatch.setattr(safe_exec, "lldp_neighbors", lambda iface: self._call("lldp", self.lldp, iface))
        monkeypatch.setattr(net, "tcp_connect", lambda *a, **k: self._call("tcp", self.tcp, *a))
        monkeypatch.setattr(safe_exec, "ping", self._ping)

    def _call(self, name, fn, *args):
        self.calls.append((name, *args))
        return fn()

    def _ping(self, target, count=4, interval_s=0.2, wait_s=2):
        self.calls.append(("ping", target, count))
        return (self.pings.get(target) or self.pings["default"])()

    def names(self) -> list[str]:
        return [c[0] for c in self.calls]

    # --- vanliga trasiga lägen ---
    def unplug(self):
        self.env.make_iface("eth0", carrier=0)
        (self.env.net / "eth0" / "speed").unlink(missing_ok=True)
        (self.env.net / "eth0" / "duplex").unlink(missing_ok=True)
        self.ip_addr = lambda: ok(fx("synthetic_ip_addr_none.json"))
        self.ip_route = lambda: ok("[]")

    def no_dhcp_apipa(self):
        self.ip_addr = lambda: ok(fx("synthetic_ip_addr_apipa.json"))
        self.ip_route = lambda: ok("[]")
        self.nm = lambda: failed(1)

"""Watchern (CONTRACT.md 9): tillståndsmaskin mot fejkad carrier, klocka, adresser och diagnos."""

from __future__ import annotations

import functools
import json
import os
import threading
from types import SimpleNamespace

import pytest

from dagag.core import db
from dagag.core.lock import LockBusy, diagnose_lock
from dagag.field import override
from dagag.field import watch as watch_mod
from dagag.field.led import ActLed
from dagag.field.watch import FieldWatcher
from tests.fakes import FakeClock

LEASE = {"ipv4": [{"address": "172.29.41.18", "prefixlen": 24, "link_local": False}],
         "has_lease": True, "link_local_only": False}
APIPA = {"ipv4": [{"address": "169.254.100.27", "prefixlen": 16, "link_local": True}],
         "has_lease": False, "link_local_only": True}
NOTHING = {"ipv4": [], "has_lease": False, "link_local_only": False}


class FakeLed:
    def __init__(self):
        self.modes = []

    def open(self):
        return True

    def start(self):
        pass

    def close(self):
        self.modes.append("<closed>")

    def set_mode(self, mode):
        self.modes.append(mode)


class FakeMicrobit:
    def __init__(self):
        self.states = []
        self.ips = []
        self.connected = True
        self.handler = None
        self.closed = False

    def set_button_handler(self, h):
        self.handler = h

    def set_state(self, mode, reason=None):
        self.states.append((mode, reason))

    def set_ip(self, ip):
        self.ips.append(ip)

    def poll(self):
        pass

    def close(self):
        self.closed = True


def fake_result(overall="OK", root=None):
    return {"run_id": 1, "summary": {"overall": overall, "root_cause": root}}


class Rig:
    """Allt fejkat. `carrier`, `addrs` och `diag` styrs av testet; diagnosen körs i tråden `spawn` (här: manuellt)."""

    def __init__(self, clock, **over):
        self.clock = clock
        self.carrier = 1
        self.addrs = LEASE
        self.calls = []  # (link_up, trigger)
        self.next_result = fake_result()
        self.raise_busy = False
        self.pending = []  # arbetsfunktioner som inte körts än
        self.inline = True
        self.led = FakeLed()
        self.mb = FakeMicrobit()

        def run_diagnosis(link_up, trigger, on_progress):
            if self.raise_busy:
                raise LockBusy("diagnos pågår")
            self.calls.append((link_up, trigger))
            return self.next_result

        def spawn(fn):
            if self.inline:
                fn()
            else:
                self.pending.append(fn)

        kwargs = dict(interface="eth0", led=self.led, microbit=self.mb, clock=clock, sleep=clock.sleep,
                      carrier=lambda: self.carrier, addresses=lambda iface: self.addrs,
                      run_diagnosis=run_diagnosis, spawn=spawn)
        kwargs.update(over)
        self.w = FieldWatcher(**kwargs)

    def advance(self, seconds):
        end = self.clock.now + seconds
        while self.clock.now < end - 1e-9:
            self.w.step()
            self.clock.now += 0.1

    def settle(self, seconds=1):
        """Som advance, men tar alltid emot resultatet efteråt (en riktig körning flyttar fram den fejkade klockan)."""
        self.advance(seconds)
        self.w.step()

    def finish_worker(self):
        while self.pending:
            self.pending.pop(0)()


@pytest.fixture
def clock():
    return FakeClock(1000.0)


@pytest.fixture
def rig(clock, dagag_env):
    return Rig(clock)


# --- carrier och lägen -----------------------------------------------------------

def test_no_carrier_shows_no_link_and_runs_nothing(rig):
    rig.carrier = 0
    rig.advance(5)
    assert rig.led.modes == ["no_link"]
    assert rig.mb.states == [("no_link", None)]
    assert rig.calls == []


def test_unreadable_carrier_counts_as_no_carrier(rig):
    rig.carrier = None
    rig.advance(3)
    assert rig.w.display() == ("no_link", None)


def test_carrier_with_lease_runs_then_shows_result(rig):
    rig.advance(2)
    assert len(rig.calls) == 1
    link_up, trigger = rig.calls[0]
    assert trigger == "field" and link_up == 1000.0  # monotonic-tid då länken kom upp (carrier fanns vid start)
    assert rig.led.modes == ["running", "ok"]
    assert rig.mb.states == [("running", None), ("ok", None)]


def test_link_up_is_the_time_of_the_carrier_edge(rig):
    rig.carrier = 0
    rig.advance(5)
    rig.carrier = 1
    rig.advance(2)
    (link_up, _), = rig.calls
    assert 1005.0 <= link_up <= 1006.1


@pytest.mark.parametrize("overall,root,mode,reason", [
    ("OK", None, "ok", None),
    ("DEGRADED", None, "degraded", None),
    ("FAILED", "dhcp", "failed", "dhcp"),
])
def test_result_modes_and_root_cause(rig, overall, root, mode, reason):
    rig.next_result = fake_result(overall, root)
    rig.advance(2)
    assert rig.w.display() == (mode, reason)
    assert rig.mb.states[-1] == (mode, reason)


def test_cable_pulled_gives_no_link(rig):
    rig.advance(2)
    rig.carrier = 0
    rig.advance(2)
    assert rig.led.modes[-1] == "no_link" and rig.mb.states[-1] == ("no_link", None)


def test_result_is_kept_while_cable_stays(rig):
    rig.advance(30)
    assert len(rig.calls) == 1
    assert rig.w.display() == ("ok", None)


# --- debounce --------------------------------------------------------------------

def test_link_up_within_10s_of_previous_is_deferred_until_10s(rig):
    rig.advance(2)  # länk-upp vid 1000, körning 1
    assert len(rig.calls) == 1
    rig.carrier = 0
    rig.advance(2)  # 1002-1004
    rig.carrier = 1  # länk-upp ~1004, alltså inom 10 s efter 1000
    rig.advance(5)  # 1009
    assert len(rig.calls) == 1
    assert rig.w.display() == ("link", None)
    rig.advance(2)  # 1011: nu har 10 s gått sedan föregående länk-upp
    assert len(rig.calls) == 2


def test_deferred_start_is_cancelled_when_carrier_drops(rig):
    rig.advance(2)
    rig.carrier = 0
    rig.advance(1)
    rig.carrier = 1
    rig.advance(2)
    rig.carrier = 0
    rig.advance(15)
    assert len(rig.calls) == 1
    assert rig.w.display() == ("no_link", None)


def test_link_up_after_more_than_10s_starts_at_once(rig):
    rig.advance(2)
    rig.carrier = 0
    rig.advance(12)
    rig.carrier = 1
    rig.advance(1.5)
    assert len(rig.calls) == 2


# --- direktkabel (datorläge) ------------------------------------------------------

def test_link_local_only_does_not_run(rig):
    rig.addrs = APIPA
    rig.advance(20)
    assert rig.calls == []
    assert rig.w.display() == ("link", None)
    assert rig.led.modes == ["link"] and rig.mb.states == [("link", None)]


def test_link_local_then_lease_starts_the_run(rig):
    rig.addrs = APIPA
    rig.advance(7)
    assert rig.calls == []
    rig.addrs = LEASE
    rig.advance(6)
    assert len(rig.calls) == 1 and rig.w.display() == ("ok", None)


def test_no_addresses_yet_still_runs(rig):
    rig.addrs = NOTHING
    rig.advance(2)
    assert len(rig.calls) == 1


def test_pc_override_replaces_link_and_is_removed_with_cable(rig):
    rig.addrs = APIPA
    rig.advance(3)
    override.write("pc_waiting")
    rig.advance(1)
    assert rig.w.display() == ("pc_waiting", None)
    assert rig.led.modes[-1] == "pc_waiting" and rig.mb.states[-1] == ("pc_waiting", None)
    override.write("failed")
    rig.advance(1)
    assert rig.mb.states[-1] == ("failed", None)
    assert override.path().exists()
    rig.carrier = 0
    rig.advance(1.5)
    assert not override.path().exists()
    assert rig.w.display() == ("no_link", None)
    rig.advance(10)
    assert rig.w.display() == ("no_link", None)
    assert rig.calls == []


# --- override-filen --------------------------------------------------------------

def test_timed_override_is_shown_until_deadline_then_file_removed(rig):
    rig.advance(2)
    override.write("exporting", rig.clock.now + 3)
    rig.advance(1)
    assert rig.w.display() == ("exporting", None) and rig.mb.states[-1] == ("exporting", None)
    rig.advance(3)
    assert not override.path().exists()
    assert rig.w.display() == ("ok", None)
    assert rig.led.modes[-2:] == ["exporting", "ok"]


def test_timed_override_survives_cable_pull(rig):
    rig.advance(2)
    override.write("exporting", rig.clock.now + 30)
    rig.carrier = 0
    rig.advance(2)
    assert override.path().exists()  # bara datorlägets (until null) tas bort
    assert rig.w.display() == ("exporting", None)


def test_garbage_override_is_ignored(rig):
    rig.advance(2)
    override.path().write_text("{trasig")
    rig.advance(1)
    assert rig.w.display() == ("ok", None)


def test_stale_persistent_override_removed_at_start_without_carrier(rig):
    override.write("pc_waiting")
    rig.carrier = 0
    rig.advance(1)
    assert not override.path().exists()


# --- körningen i bakgrunden --------------------------------------------------------

def test_cable_pulled_during_run_keeps_no_link_but_run_finishes(rig):
    rig.inline = False
    rig.advance(2)
    assert rig.w.display() == ("running", None) and rig.calls == []
    rig.carrier = 0
    rig.advance(2)
    assert rig.w.display() == ("no_link", None)
    rig.finish_worker()  # körningen slutförs och sparas ...
    rig.advance(2)
    assert len(rig.calls) == 1
    assert rig.w.display() == ("no_link", None)  # ... men LED förblir no_link
    assert rig.led.modes[-1] == "no_link" and "ok" not in rig.led.modes


def test_late_cable_return_after_aborted_run_runs_again(rig):
    rig.inline = False
    rig.advance(2)
    rig.carrier = 0
    rig.advance(1)
    rig.finish_worker()
    rig.advance(12)
    rig.carrier = 1
    rig.advance(2)
    rig.finish_worker()
    rig.advance(1)
    assert len(rig.calls) == 2 and rig.w.display() == ("ok", None)


def test_busy_runs_are_not_started_twice(rig):
    rig.inline = False
    rig.advance(30)
    assert len(rig.pending) == 1


def test_lock_busy_means_no_run_then_retry_when_free(rig):
    rig.raise_busy = True
    rig.advance(3)
    assert rig.calls == []
    assert rig.w.display() == ("link", None)
    rig.raise_busy = False
    rig.advance(6)
    assert len(rig.calls) == 1 and rig.w.display() == ("ok", None)


def test_run_error_shows_failed(rig):
    def boom(link_up, trigger, on_progress):
        raise RuntimeError("diskfel")

    rig.w._run_diagnosis = boom
    rig.advance(2)
    assert rig.w.display() == ("failed", "ERROR")


# --- knapp A ---------------------------------------------------------------------

def test_button_a_reruns_when_idle(rig):
    rig.advance(2)
    rig.inline = False
    rig.mb.handler("A")
    rig.advance(1)
    assert rig.mb.states[-2:] == [("ok", None), ("running", None)]
    rig.finish_worker()
    rig.advance(1)
    assert [t for _, t in rig.calls] == ["field", "button"]
    assert rig.calls[1][0] is None  # länken har varit uppe en stund: inga väntetider
    assert rig.mb.states[-3:] == [("ok", None), ("running", None), ("ok", None)]


def test_button_a_ignored_without_carrier(rig):
    rig.carrier = 0
    rig.advance(2)
    rig.mb.handler("A")
    rig.advance(2)
    assert rig.calls == []


def test_button_a_ignored_while_running(rig):
    rig.inline = False
    rig.advance(2)
    rig.mb.handler("A")
    assert len(rig.pending) == 1
    rig.finish_worker()
    rig.advance(1)
    assert len(rig.calls) == 1


def test_button_a_respects_the_lock(rig):
    rig.advance(2)
    rig.raise_busy = True
    rig.mb.handler("A")
    rig.advance(10)
    assert len(rig.calls) == 1  # ingen ny körning
    assert rig.w.display() == ("ok", None)  # tidigare resultat visas igen
    rig.raise_busy = False
    rig.advance(10)
    assert len(rig.calls) == 1  # och ingen automatisk omstart efter en knapp


def test_other_buttons_do_nothing(rig):
    rig.advance(2)
    rig.mb.handler("B")
    rig.advance(2)
    assert len(rig.calls) == 1


# --- IP till micro:biten -----------------------------------------------------------

def test_microbit_gets_routable_ip(rig):
    rig.advance(1)
    assert rig.mb.ips[0] == "172.29.41.18"


def test_microbit_gets_link_local_ip_when_nothing_else(rig):
    rig.addrs = APIPA
    rig.advance(1)
    assert rig.mb.ips[0] == "169.254.100.27"


def test_routable_ip_preferred_over_link_local(rig):
    rig.addrs = {"ipv4": APIPA["ipv4"] + LEASE["ipv4"], "has_lease": True, "link_local_only": False}
    rig.advance(1)
    assert rig.mb.ips[0] == "172.29.41.18"


def test_no_ip_sent_without_carrier_or_connection(rig):
    rig.carrier = 0
    rig.advance(6)
    assert rig.mb.ips == []
    rig.carrier = 1
    rig.mb.connected = False
    rig.advance(6)
    assert rig.mb.ips == []


# --- start, stopp, LED -------------------------------------------------------------

def test_run_sets_running_first_and_cleans_up_on_stop(clock, dagag_env):
    r = Rig(clock)
    r.carrier = 0
    steps = []

    def stop():
        steps.append(1)
        return len(steps) > 3

    r.w.run(stop)
    assert r.led.modes[0] == "running" and r.led.modes[1] == "no_link" and r.led.modes[-1] == "<closed>"
    assert r.mb.closed


def test_stop_restores_the_led_trigger_for_real(clock, dagag_env):
    act = dagag_env.leds / "ACT"
    act.mkdir()
    (act / "trigger").write_text("none [mmc0] heartbeat\n")
    (act / "brightness").write_text("0")
    r = Rig(clock, led=ActLed(clock=clock))
    r.carrier = 0
    n = []
    r.w.run(lambda: (n.append(1), len(n) > 5)[1])
    assert (act / "trigger").read_text() == "mmc0"


# --- hela kedjan med riktig diagnos ------------------------------------------------

def real_rig(clock, world, **over):
    diag = functools.partial(watch_mod.default_run_diagnosis, clock=clock, sleep=clock.sleep)
    r = Rig(clock, run_diagnosis=diag, addresses=watch_mod.default_addresses, **over)
    return r


def test_real_runner_sets_led_after_test_8_before_test_9(world, clock, dagag_env):
    seen = {}
    r = real_rig(clock, world)

    real = watch_mod.default_run_diagnosis

    def spy(link_up, trigger, on_progress):
        def progress(name, done):
            on_progress(name, done)
            r.w.step()  # kör huvudloopen mitt i diagnosen (spawn är inline)
            seen[name] = r.w.display()

        return real(link_up, trigger, progress, clock=clock, sleep=clock.sleep)

    r.w._run_diagnosis = spy
    r.settle(1)
    assert seen["link"] == ("running", None)
    assert seen["gateway"] == ("running", None)
    assert seen["gateway_ping"] == ("ok", None)  # test 8 klart: LED sätts
    assert seen["switch_port"] == ("ok", None)
    assert r.led.modes == ["running", "ok"]
    # körningen sparades med trigger 'field'
    conn = db.connect()
    try:
        rows = [dict(x) for x in conn.execute("SELECT trigger, overall FROM runs")]
        audit = [dict(x) for x in conn.execute("SELECT source, action FROM audit_log WHERE action = 'diagnose'")]
    finally:
        conn.close()
    assert rows == [{"trigger": "field", "overall": "OK"}]
    assert audit == [{"source": "field", "action": "diagnose"}]


def test_real_runner_failed_dhcp_shows_failed_with_cause(world, clock, dagag_env):
    world.no_dhcp_apipa()
    r = real_rig(clock, world, carrier=lambda: 1)
    # NM-fallback gav 169.254 först efter att körningen startat: addresses ser inget vid starten
    r.w._addresses = lambda iface: NOTHING
    r.settle(1)
    assert r.w.display() == ("failed", "dhcp")
    assert r.mb.states[-1] == ("failed", "dhcp")


def test_real_link_local_world_does_not_run(world, clock, dagag_env):
    world.no_dhcp_apipa()
    r = real_rig(clock, world, carrier=lambda: 1)
    r.advance(30)
    assert r.w.display() == ("link", None)
    conn = db.connect()
    db.init(conn)
    try:
        assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0
    finally:
        conn.close()


def test_real_lock_held_elsewhere_means_no_second_run(world, clock, dagag_env):
    r = real_rig(clock, world)
    with diagnose_lock():  # t.ex. en `dagag diagnose network` i en annan process
        r.advance(8)
        assert r.w.display() == ("link", None)
        conn = db.connect()
        db.init(conn)
        assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0
        conn.close()
    r.settle(6)
    assert r.w.display()[0] == "ok"
    conn = db.connect()
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 1
    conn.close()


def test_real_button_run_is_audited(world, clock, dagag_env):
    r = real_rig(clock, world)
    r.settle(1)
    r.mb.handler("A")
    r.settle(1)
    conn = db.connect()
    try:
        runs = [dict(x) for x in conn.execute("SELECT id, trigger FROM runs ORDER BY id")]
        buttons = [dict(x) for x in conn.execute("SELECT source, run_id, details FROM audit_log WHERE action = 'button'")]
    finally:
        conn.close()
    assert [x["trigger"] for x in runs] == ["field", "field"]
    assert len(buttons) == 1 and buttons[0]["run_id"] == runs[1]["id"]
    assert json.loads(buttons[0]["details"]) == {"trigger": "button"}


def test_real_threads_end_to_end(world, dagag_env):
    """Med riktig tråd och riktig klocka (utan LLDP-väntan eftersom link_up=None efter knapp, men här fältstart:
    lldp_wait_s=0 gör att testet inte väntar)."""
    conn = db.connect()
    db.init(conn)
    db.set_setting(conn, "lldp_wait_s", "0")
    conn.close()
    import time

    w = FieldWatcher(interface="eth0", led=FakeLed(), microbit=FakeMicrobit(), carrier=lambda: 1,
                     addresses=lambda i: LEASE, tick_s=0.01, carrier_poll_s=0.01)
    stop = threading.Event()
    t = threading.Thread(target=lambda: w.run(stop.is_set))
    t.start()
    try:
        deadline = time.monotonic() + 20
        while w.display() != ("ok", None) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert w.display() == ("ok", None)
    finally:
        stop.set()
        t.join(5)
    assert not t.is_alive()


def test_watcher_with_real_microbit_link_over_pty(clock, dagag_env):
    from dagag.field.microbit import MicrobitLink
    from tests.test_field_microbit import FakePort

    port = FakePort(dagag_env)
    mb = MicrobitLink(clock=clock)
    r = Rig(clock, microbit=mb)
    r.next_result = fake_result("FAILED", "dhcp")
    try:
        r.advance(1)  # ansluter, skickar läge och IP
        r.advance(6)
        lines = port.lines()
        assert lines[0] == "PING"
        assert "S:failed:DHCP" in lines and "IP:172.29.41.18" in lines
        port.say("HELLO DAGAG-MB 1\n")
        r.advance(0.3)
        assert port.lines() == ["S:failed:DHCP", "IP:172.29.41.18"]
        port.say("BTN:A\n")
        r.advance(1)
        assert [t for _, t in r.calls] == ["field", "button"]
        r.next_result = fake_result("OK")
        port.say("BTN:AB\n")
        r.advance(0.3)
        assert "S:failed:DHCP" in port.lines()  # senaste resultatet skickas igen
    finally:
        mb.close()
        port.cleanup()


# --- CLI -----------------------------------------------------------------------------

def test_cli_help_lists_field_watch(capsys):
    from dagag.cli import main as cli

    assert cli.main(["help"]) == 0
    assert "dagag field watch" in capsys.readouterr().out


def test_cli_field_without_subcommand_is_usage_error():
    from dagag.cli import main as cli

    assert cli.main(["field"]) == 3


def test_cli_field_watch_exits_cleanly_on_sigterm(monkeypatch, dagag_env):
    import signal

    from dagag.cli import main as cli

    old = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
    seen = {}

    class Stub:
        interface = "eth0"

        def __init__(self, **kw):
            seen["kw"] = kw

        def run(self, stop):
            os.kill(os.getpid(), signal.SIGTERM)
            for _ in range(100):
                if stop():
                    seen["stopped"] = True
                    return
            raise AssertionError("SIGTERM stoppade inte loopen")

    monkeypatch.setattr(watch_mod, "FieldWatcher", Stub)
    try:
        assert cli.main(["field", "watch"]) == 0
    finally:
        for s, h in old.items():
            signal.signal(s, h)
    assert seen["stopped"] and seen["kw"]["interface"] == "eth0"

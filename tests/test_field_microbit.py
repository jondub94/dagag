"""micro:bit-länken (protokollet i tools/microbit/dagag_microbit.py) mot ett pty-par som låtsas-seriellport."""

from __future__ import annotations

import fcntl
import logging
import os

import pytest

from dagag.field import microbit as mb
from tests.fakes import FakeClock

BYID = "usb-ARM_BBC_micro:bit_CMSIS-DAP_9906360200052820-if01"


class FakePort:
    """En pty: `path` är slaven (det Pin öppnar), `master` är det micro:biten skulle ha varit."""

    def __init__(self, env, name=BYID):
        self.master, self.slave = os.openpty()
        fcntl.fcntl(self.master, fcntl.F_SETFL, fcntl.fcntl(self.master, fcntl.F_GETFL) | os.O_NONBLOCK)
        self.path = os.ttyname(self.slave)
        self.link = env.serial_by_id / name
        self.link.symlink_to(self.path)
        self.closed = False

    def lines(self):
        out = b""
        while True:
            try:
                data = os.read(self.master, 4096)
            except (BlockingIOError, OSError):
                break
            if not data:
                break
            out += data
        return out.decode("ascii").splitlines()

    def say(self, text):
        os.write(self.master, text.encode("ascii"))

    def unplug(self):
        self.link.unlink()
        if not self.closed:
            self.closed = True
            os.close(self.master)
            os.close(self.slave)

    def cleanup(self):
        if not self.closed:
            self.unplug()


@pytest.fixture
def port(dagag_env):
    p = FakePort(dagag_env)
    yield p
    p.cleanup()


@pytest.fixture
def clock():
    return FakeClock(100.0)


@pytest.fixture
def link(clock, port):
    buttons = []
    lk = mb.MicrobitLink(clock=clock, on_button=buttons.append)
    lk.buttons = buttons
    yield lk
    lk.close()


# --- hjälpfunktioner ------------------------------------------------------------

def test_state_lines_for_all_modes():
    assert mb.state_line("no_link") == "S:nolink"
    assert mb.state_line("link") == "S:link"
    assert mb.state_line("running") == "S:running"
    assert mb.state_line("ok") == "S:ok"
    assert mb.state_line("degraded") == "S:degraded"
    assert mb.state_line("failed", "dhcp") == "S:failed:DHCP"
    assert mb.state_line("exporting") == "S:export"
    assert mb.state_line("export_done") == "S:exportdone"
    assert mb.state_line("export_failed") == "S:exportfail"
    assert mb.state_line("pc_waiting") == "S:pcwait"
    assert mb.state_line("nonsens") is None


def test_root_cause_is_short_uppercase_ascii():
    assert mb.state_line("failed", "link") == "S:failed:LINK"
    assert mb.state_line("failed", "gateway") == "S:failed:GATEWAY"
    assert mb.state_line("failed", "dns_lookup") == "S:failed:DNS"
    assert mb.state_line("failed", "external_tcp") == "S:failed:INTERNET"
    assert mb.state_line("failed", "Fäl\nt: åäö!") == "S:failed:FALTAAO"
    assert mb.short_reason("åäö") == "AAO"
    assert mb.short_reason("日本語") == ""
    assert mb.state_line("failed", "日本語") == "S:failed"
    assert mb.state_line("ok", "dhcp") == "S:ok"  # orsak följer bara med S:failed


def test_ascii_text_has_no_newlines_or_non_ascii():
    t = mb.ascii_text("Hej\r\nvärlden \x00 ✓", 40)
    assert "\n" not in t and "\r" not in t and t.isascii()
    assert mb.ascii_text(None) == ""
    assert len(mb.ascii_text("x" * 100, 10)) == 10


def test_find_device_prefers_by_id_then_ttyacm(dagag_env):
    assert mb.find_device() is None
    (dagag_env.tty / "ttyACM1").write_text("")
    (dagag_env.tty / "ttyACM0").write_text("")
    (dagag_env.tty / "ttyUSB0").write_text("")
    assert mb.find_device() == str(dagag_env.tty / "ttyACM0")
    (dagag_env.serial_by_id / "usb-Something_Else-if00").write_text("")
    assert mb.find_device() == str(dagag_env.tty / "ttyACM0")
    (dagag_env.serial_by_id / BYID).write_text("")
    assert mb.find_device() == str(dagag_env.serial_by_id / BYID)


# --- protokoll ------------------------------------------------------------------

def test_connect_sends_ping_state_and_ip(link, port):
    link.set_state("running")
    link.set_ip("172.29.41.18")
    assert port.lines() == []  # inte ansluten än: inget skickas
    link.poll()
    assert link.connected
    assert port.lines() == ["PING", "S:running", "IP:172.29.41.18"]


def test_state_change_is_sent_at_once_but_only_when_changed(link, port):
    link.poll()
    port.lines()
    link.set_state("ok")
    link.set_state("ok")
    link.set_state("failed", "dhcp")
    assert port.lines() == ["S:ok", "S:failed:DHCP"]


def test_hello_resends_state_and_ip(link, port):
    link.set_state("degraded")
    link.set_ip("10.0.0.5")
    link.poll()
    port.lines()
    port.say("HELLO DAGAG-MB 1\n")
    link.poll()
    assert port.lines() == ["S:degraded", "IP:10.0.0.5"]


def test_button_a_calls_handler_and_b_does_nothing(link, port):
    link.poll()
    port.lines()
    port.say("BTN:B\nBTN:A\nPONG\nskrap\n")
    link.poll()
    assert link.buttons == ["A"]
    assert port.lines() == []


def test_partial_lines_are_buffered(link, port):
    link.poll()
    port.say("BTN")
    link.poll()
    assert link.buttons == []
    port.say(":A\n")
    link.poll()
    assert link.buttons == ["A"]


def test_button_ab_resends_last_result_state(link, port):
    link.poll()
    link.set_state("failed", "dhcp")
    link.set_state("running")
    port.lines()
    port.say("BTN:AB\n")
    link.poll()
    assert port.lines() == ["S:failed:DHCP"]


def test_button_ab_without_result_sends_nothing(link, port):
    link.poll()
    port.lines()
    port.say("BTN:AB\n")
    link.poll()
    assert port.lines() == []


def test_heartbeat_resends_state_and_ip_every_5s(link, port, clock):
    link.set_state("running")
    link.set_ip("169.254.10.2")
    link.poll()
    port.lines()
    clock.now += 4.9
    link.poll()
    assert port.lines() == []
    clock.now += 0.2
    link.poll()
    assert port.lines() == ["S:running", "IP:169.254.10.2"]
    clock.now += 5.1
    link.poll()
    assert port.lines() == ["S:running", "IP:169.254.10.2"]


def test_send_text_is_ascii_single_line(link, port):
    link.poll()
    port.lines()
    link.send_text("Hej\nvärlden ✓")
    (line,) = port.lines()
    assert line.startswith("T:") and line.isascii()


def test_port_is_raw_115200(link, port):
    import termios

    link.poll()
    attrs = termios.tcgetattr(link._fd)
    assert attrs[4] == termios.B115200 and attrs[5] == termios.B115200
    assert not attrs[3] & termios.ECHO and not attrs[3] & termios.ICANON


# --- anslutning -----------------------------------------------------------------

def test_no_device_is_not_an_error_and_logs_once(dagag_env, clock, caplog):
    lk = mb.MicrobitLink(clock=clock)
    with caplog.at_level(logging.INFO, logger="dagag.field"):
        for _ in range(20):
            lk.poll()
            clock.now += 1.0
    assert not lk.connected
    assert len(caplog.records) == 1
    lk.set_state("ok")  # tyst utan enhet
    lk.set_ip("1.2.3.4")


def test_reconnects_after_unplug_without_log_spam(dagag_env, clock, caplog):
    first = FakePort(dagag_env)
    lk = mb.MicrobitLink(clock=clock)
    lk.set_state("ok")
    try:
        with caplog.at_level(logging.INFO, logger="dagag.field"):
            lk.poll()
            assert lk.connected and first.lines()[:2] == ["PING", "S:ok"]
            first.unplug()
            lk.poll()
            assert not lk.connected
            for _ in range(10):  # borta en stund: inga krascher, inga fler loggrader
                clock.now += 1.0
                lk.poll()
            second = FakePort(dagag_env)
            try:
                clock.now += 3.1
                lk.poll()
                assert lk.connected
                assert second.lines() == ["PING", "S:ok"]
            finally:
                second.cleanup()
        assert len(caplog.records) == 3  # ansluten, borta, ansluten igen
    finally:
        lk.close()
        first.cleanup()


def test_retry_waits_retry_s(dagag_env, clock):
    lk = mb.MicrobitLink(clock=clock, retry_s=3.0)
    lk.poll()
    p = FakePort(dagag_env)
    try:
        clock.now += 1.0
        lk.poll()
        assert not lk.connected
        clock.now += 2.1
        lk.poll()
        assert lk.connected
    finally:
        lk.close()
        p.cleanup()


def test_open_error_is_survived(dagag_env, clock):
    def boom(path):
        raise PermissionError("nej")

    p = FakePort(dagag_env)
    try:
        lk = mb.MicrobitLink(clock=clock, opener=boom)
        lk.poll()
        assert not lk.connected
    finally:
        p.cleanup()


def test_master_closed_is_detected_as_loss(link, port):
    link.poll()
    assert link.connected
    os.close(port.master)
    port.closed = True
    link.poll()
    assert not link.connected
    port.link.unlink()


def test_stalled_output_queue_is_bounded(link, port):
    link.poll()
    for i in range(5000):
        link._queue(f"T:{'x' * 50}")
    assert len(link._out) <= mb.MAX_OUT

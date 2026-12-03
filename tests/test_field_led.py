"""ACT-lampan (CONTRACT.md 10): mönster, trigger sparas/återställs, saknad lampa eller skrivrätt varnar en gång."""

from __future__ import annotations

import logging

import pytest

from dagag.field import led as led_mod
from dagag.field.led import ActLed
from tests.fakes import FakeClock


@pytest.fixture
def act(dagag_env):
    d = dagag_env.leds / "ACT"
    d.mkdir()
    (d / "trigger").write_text("none rc-feedback kbd-scrolllock [mmc0] timer heartbeat\n")
    (d / "brightness").write_text("0\n")
    (d / "max_brightness").write_text("1\n")
    return d


def make(clock=None):
    clock = clock or FakeClock(0.0)
    led = ActLed(clock=clock)
    assert led.open()
    return led, clock


def levels(led, clock, act, mode, ms_total, step_ms=50):
    """Tickar i 50 ms-steg och returnerar listan med tänd/släckt (0/1) per tick."""
    led.set_mode(mode)
    out = []
    start = clock.now
    for i in range(ms_total // step_ms):
        clock.now = start + i * step_ms / 1000  # ingen flyttalsdrift
        led.tick()
        out.append(int((act / "brightness").read_text().strip()))
    clock.now = start + ms_total / 1000
    return out


def test_open_saves_trigger_and_close_restores_it(act):
    led, _ = make()
    led.set_mode("ok")
    assert (act / "trigger").read_text() == "none"
    led.close()
    assert (act / "trigger").read_text() == "mmc0"


def test_led0_is_used_when_act_is_missing(dagag_env):
    d = dagag_env.leds / "led0"
    d.mkdir()
    (d / "trigger").write_text("none [heartbeat]\n")
    (d / "brightness").write_text("0")
    led, _ = make()
    led.set_mode("ok")
    assert (d / "brightness").read_text() == "1"


def test_running_uses_kernel_heartbeat(act):
    led, _ = make()
    led.set_mode("running")
    assert (act / "trigger").read_text() == "heartbeat"
    led.set_mode("ok")
    assert (act / "trigger").read_text() == "none"
    assert (act / "brightness").read_text() == "1"


def test_ok_is_solid(act):
    led, clock = make()
    assert set(levels(led, clock, act, "ok", 2000)) == {1}


def test_failed_100_on_100_off(act):
    led, clock = make()
    assert levels(led, clock, act, "failed", 400) == [1, 1, 0, 0, 1, 1, 0, 0]


def test_degraded_1s_on_1s_off(act):
    led, clock = make()
    seq = levels(led, clock, act, "degraded", 4000)
    assert seq == ([1] * 20 + [0] * 20) * 2


def test_no_link_50ms_pulse_every_3s(act):
    led, clock = make()
    seq = levels(led, clock, act, "no_link", 6000)
    assert seq.count(1) == 2 and seq[0] == 1 and seq[60] == 1 and sum(seq[1:60]) == 0


def test_exporting_900_on_100_off(act):
    led, clock = make()
    seq = levels(led, clock, act, "exporting", 1000)
    assert seq == [1] * 18 + [0] * 2


def test_pc_waiting_two_short_blinks_then_700_off(act):
    led, clock = make()
    seq = levels(led, clock, act, "pc_waiting", 1000)
    assert seq == [1, 1, 0, 0, 1, 1] + [0] * 14


def test_link_mode_is_a_short_pulse_each_second(act):
    led, clock = make()
    seq = levels(led, clock, act, "link", 2000)
    assert seq.count(1) == 2 and seq[0] == 1 and seq[20] == 1


def test_export_done_is_solid_3s_then_previous_mode(act):
    led, clock = make()
    led.set_mode("degraded")
    clock.now += 0.1
    led.set_mode("exporting")
    led.set_mode("export_done")
    assert led.mode == "ok"
    clock.now += 2.9
    led.tick()
    assert (act / "brightness").read_text() == "1" and led.mode == "ok"
    clock.now += 0.2  # 3 s har gått: tillbaka till degraded, som började med 1 s tänd
    led.tick()
    assert led.mode == "degraded"


def test_export_failed_is_failed_5s_then_previous_mode(act):
    led, clock = make()
    led.set_mode("ok")
    led.set_mode("export_failed")
    clock.now += 4.9
    assert led.mode == "failed"
    clock.now += 0.2
    assert led.mode == "ok"
    led.tick()
    assert (act / "brightness").read_text() == "1"


def test_unknown_mode_is_rejected(act):
    led, _ = make()
    with pytest.raises(ValueError):
        led.set_mode("blinka-lite")


def test_missing_led_warns_once_and_continues(dagag_env, caplog):
    led = ActLed(clock=FakeClock())
    with caplog.at_level(logging.WARNING, logger="dagag.field"):
        assert led.open() is False
        led.set_mode("ok")
        led.set_mode("failed")
        led.tick()
        led.close()
    assert len([r for r in caplog.records if r.levelno == logging.WARNING]) == 1
    assert not led.available


def test_no_write_permission_warns_once_and_continues(act, caplog):
    # en katalog i stället för filen: skrivningen ger OSError oavsett vem som kör testet (root ignorerar chmod)
    for name in ("trigger", "brightness"):
        (act / name).unlink()
        (act / name).mkdir()
    led, clock = make()
    with caplog.at_level(logging.WARNING, logger="dagag.field"):
        for mode in ("ok", "failed", "running", "no_link"):
            led.set_mode(mode)
            clock.now += 1
            led.tick()
    assert len([r for r in caplog.records if r.levelno == logging.WARNING]) == 1
    assert not led.available


def test_tick_thread_starts_and_close_restores(act):
    led = ActLed(tick_s=0.01)
    assert led.open()
    led.set_mode("ok")
    led.start()
    led.close()
    assert (act / "trigger").read_text() == "mmc0"
    assert led._thread is None


def test_all_contract_modes_exist():
    assert {"no_link", "running", "ok", "degraded", "failed", "exporting", "export_done", "export_failed",
            "pc_waiting"} <= led_mod.MODES

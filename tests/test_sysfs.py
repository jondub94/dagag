import pytest

from dagag.core import sysfs


def test_link_up_100_full(dagag_env):
    dagag_env.make_iface("eth0", carrier="1", speed="100", duplex="full", address="B8:27:EB:12:34:56", operstate="up")
    info = sysfs.link_info("eth0")
    assert info == {
        "exists": True, "carrier": True, "speed_mbps": 100, "duplex": "full",
        "mac": "b8:27:eb:12:34:56", "operstate": "up",
    }


def test_link_down_without_speed_file(dagag_env):
    dagag_env.make_iface("eth0", carrier="0", operstate="down", address="b8:27:eb:12:34:56")
    info = sysfs.link_info("eth0")
    assert info["exists"] is True
    assert info["carrier"] is False
    assert info["speed_mbps"] is None
    assert info["duplex"] is None
    assert info["operstate"] == "down"


@pytest.mark.parametrize("speed", ["-1", "unknown", "0", "", "abc", "1000000000"])
def test_unknown_speed_values(dagag_env, speed):
    dagag_env.make_iface("eth0", carrier="0", speed=speed, duplex="unknown")
    info = sysfs.link_info("eth0")
    assert info["speed_mbps"] is None
    assert info["duplex"] is None


def test_unreadable_carrier_is_none(dagag_env):
    d = dagag_env.make_iface("eth0")
    (d / "carrier").mkdir()  # läsning ger OSError (som EINVAL när länken är nere)
    assert sysfs.link_info("eth0")["carrier"] is None


@pytest.mark.parametrize("raw", ["2", "yes", ""])
def test_odd_carrier_values_are_none(dagag_env, raw):
    dagag_env.make_iface("eth0", carrier=raw)
    assert sysfs.link_info("eth0")["carrier"] is None


def test_bad_mac_and_operstate_are_none(dagag_env):
    dagag_env.make_iface("eth0", carrier="1", address="inte-en-mac", operstate="UP\x1b[2J")
    info = sysfs.link_info("eth0")
    assert info["mac"] is None
    assert info["operstate"] is None


def test_gigabit_half(dagag_env):
    dagag_env.make_iface("eth0", carrier="1", speed="1000", duplex="half")
    info = sysfs.link_info("eth0")
    assert info["speed_mbps"] == 1000 and info["duplex"] == "half"


def test_unknown_interface(dagag_env):
    info = sysfs.link_info("eth9")
    assert info == {"exists": False, "carrier": None, "speed_mbps": None, "duplex": None, "mac": None, "operstate": None}
    assert sysfs.interface_exists("eth9") is False


@pytest.mark.parametrize("name", ["../etc", "a/b", "a" * 16, "", "eth0;ls"])
def test_bad_interface_names(dagag_env, name):
    dagag_env.make_iface("eth0", carrier="1")
    info = sysfs.link_info(name)
    assert info["exists"] is False and info["carrier"] is None
    assert sysfs.interface_exists(name) is False


# --- LED -------------------------------------------------------------------------


def led(dagag_env, name, trigger=None):
    d = dagag_env.leds / name
    d.mkdir()
    if trigger is not None:
        (d / "trigger").write_text(trigger + "\n")
    return d


def test_find_led_prefers_act(dagag_env):
    led(dagag_env, "led0")
    act = led(dagag_env, "ACT")
    assert sysfs.find_led() == act


def test_find_led_falls_back_to_led0(dagag_env):
    d = led(dagag_env, "led0")
    assert sysfs.find_led() == d


def test_find_led_none(dagag_env):
    led(dagag_env, "mmc0::")
    assert sysfs.find_led() is None


def test_read_trigger(dagag_env):
    d = led(dagag_env, "ACT", "none [mmc0] heartbeat")
    assert sysfs.read_trigger(d) == "mmc0"


def test_read_trigger_none_active(dagag_env):
    d = led(dagag_env, "ACT", "none heartbeat")
    assert sysfs.read_trigger(d) is None


def test_read_trigger_missing_file(dagag_env):
    assert sysfs.read_trigger(led(dagag_env, "ACT")) is None


def test_read_trigger_first_position(dagag_env):
    assert sysfs.read_trigger(led(dagag_env, "ACT", "[none] mmc0 heartbeat")) == "none"


def test_write_led(dagag_env):
    d = led(dagag_env, "ACT", "none")
    assert sysfs.write_led(d, "trigger", "heartbeat") is True
    assert (d / "trigger").read_text() == "heartbeat"
    assert sysfs.write_led(d, "brightness", "1") is True


def test_write_led_rejects_other_attrs_and_missing_dir(dagag_env):
    d = led(dagag_env, "ACT")
    assert sysfs.write_led(d, "max_brightness", "1") is False
    assert not (d / "max_brightness").exists()
    assert sysfs.write_led(dagag_env.leds / "nej", "trigger", "x") is False


@pytest.mark.parametrize("name", [".", ".."])
def test_dot_names_never_read_attributes(dagag_env, name):
    dagag_env.make_iface("eth0", carrier="1")
    (dagag_env.root / "carrier").write_text("1\n")  # ligger i ".." relativt net-roten
    info = sysfs.link_info(name)
    assert info["carrier"] is None and info["mac"] is None and info["speed_mbps"] is None

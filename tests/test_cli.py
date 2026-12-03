import json

import pytest

from dagag.cli import main as cli
from dagag.core import safe_exec
from dagag.core.safe_exec import ExecResult


def run(argv):
    return cli.main(argv)


def fake_ip_addr(monkeypatch, stdout: str, ok: bool = True, error: str | None = None):
    def ip_addr(interface):
        return ExecResult(ok, 0 if ok else 1, stdout, "", error, 1, ("ip", "-j", "addr", "show", "dev", interface))

    monkeypatch.setattr(safe_exec, "ip_addr", ip_addr)


def test_help(capsys):
    assert run(["help"]) == 0
    assert "dagag status" in capsys.readouterr().out


def test_no_command_shows_help(capsys):
    assert run([]) == 0
    assert "Kommandon" in capsys.readouterr().out


def test_help_settings_lists_keys(capsys):
    assert run(["help", "settings"]) == 0
    out = capsys.readouterr().out
    assert "dhcp_wait_s" in out and "interface" in out


def test_help_unknown_topic(capsys):
    assert run(["help", "finns-inte"]) == 3


def test_settings_get_all(capsys):
    assert run(["settings", "get"]) == 0
    out = capsys.readouterr().out
    assert "interface" in out and "eth0" in out


def test_settings_get_one(capsys):
    assert run(["settings", "get", "interface"]) == 0
    assert capsys.readouterr().out.strip() == "eth0"


def test_settings_get_json_after_command(capsys):
    assert run(["settings", "get", "interface", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"interface": "eth0"}


def test_settings_get_json_before_command(capsys):
    assert run(["--json", "settings", "get", "interface"]) == 0
    assert json.loads(capsys.readouterr().out) == {"interface": "eth0"}


def test_settings_get_all_json(capsys):
    assert run(["settings", "get", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["dhcp_wait_s"] == "45"


def test_settings_set_ok_and_persisted(capsys):
    assert run(["settings", "set", "dhcp_wait_s", "30"]) == 0
    capsys.readouterr()
    assert run(["settings", "get", "dhcp_wait_s"]) == 0
    assert capsys.readouterr().out.strip() == "30"


def test_settings_set_invalid_value(capsys):
    assert run(["settings", "set", "dhcp_wait_s", "abc"]) == 3
    captured = capsys.readouterr()
    assert "dagag:" in captured.err
    assert run(["settings", "get", "dhcp_wait_s"]) == 0
    assert capsys.readouterr().out.strip() == "45"


def test_settings_set_invalid_json_error(capsys):
    assert run(["settings", "set", "dhcp_wait_s", "abc", "--json"]) == 3
    assert "error" in json.loads(capsys.readouterr().out)


def test_settings_set_last_exported_id_refused(capsys):
    assert run(["settings", "set", "last_exported_id", "5"]) == 3


def test_settings_get_unknown_key(capsys):
    assert run(["settings", "get", "okänd"]) == 3


def test_settings_without_subcommand(capsys):
    assert run(["settings"]) == 3


def test_unknown_command_exits_3(capsys):
    with pytest.raises(SystemExit) as exc:
        run(["finns-inte"])
    assert exc.value.code == 3


def test_unknown_flag_exits_3(capsys):
    with pytest.raises(SystemExit) as exc:
        run(["status", "--finns-inte"])
    assert exc.value.code == 3


# --- status ---------------------------------------------------------------------


@pytest.fixture
def lease(dagag_env, monkeypatch, load_fixture):
    dagag_env.make_iface("eth0", carrier="1", speed="1000", duplex="full", address="00:00:5e:00:53:01", operstate="up")
    fake_ip_addr(monkeypatch, load_fixture("real/lease/ip_addr.out"))
    return dagag_env


def test_status_text(lease, capsys):
    assert run(["status"]) == 0
    out = capsys.readouterr().out
    assert "uttag" in out
    assert "172.29.41.18/24" in out
    assert "1000 Mbps" in out


def test_status_json_keys(lease, capsys):
    assert run(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert {"version", "mode", "link", "warnings"} <= set(data)
    assert data["mode"] == "uttag"
    assert data["ipv4"] == ["172.29.41.18/24"]
    assert data["link"]["carrier"] is True and data["link"]["speed_mbps"] == 1000
    assert isinstance(data["warnings"], list)


def test_status_global_json_before_command(lease, capsys):
    assert run(["--json", "status"]) == 0
    assert json.loads(capsys.readouterr().out)["mode"] == "uttag"


def test_status_with_database_has_no_warnings_and_is_audited(lease, capsys):
    from dagag.core import db

    conn = db.connect()
    db.init(conn)
    conn.close()
    lease.timesync.write_text("")
    assert run(["status", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["warnings"] == []
    conn = db.connect()
    try:
        row = conn.execute("SELECT details FROM audit_log WHERE action = 'status'").fetchone()
    finally:
        conn.close()
    assert json.loads(row[0]) == {"mode": "uttag"}


def test_status_without_database_warns(lease, capsys):
    assert run(["status", "--json"]) == 0
    warnings = json.loads(capsys.readouterr().out)["warnings"]
    assert any("make init" in w for w in warnings)


def test_status_apipa_is_pc_mode(dagag_env, monkeypatch, load_fixture, capsys):
    dagag_env.make_iface("eth0", carrier="1")
    fake_ip_addr(monkeypatch, load_fixture("synthetic_ip_addr_apipa.json"))
    assert run(["status"]) == 0
    out = capsys.readouterr().out
    assert "dator" in out
    assert "169.254.12.34" in out
    assert run(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["mode"].startswith("dator")
    assert data["link_local"] == "169.254.12.34"


def test_status_no_carrier(dagag_env, monkeypatch, load_fixture, capsys):
    dagag_env.make_iface("eth0", carrier="0")
    fake_ip_addr(monkeypatch, load_fixture("synthetic_ip_addr_none.json"))
    assert run(["status", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["mode"] == "ingen länk"


def test_status_missing_interface_does_not_run_ip(dagag_env, monkeypatch, capsys):
    def boom(interface):
        raise AssertionError("ip anropades trots att interfacet saknas")

    monkeypatch.setattr(safe_exec, "ip_addr", boom)
    assert run(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["mode"] == "ingen länk"
    assert any("eth0" in w for w in data["warnings"])


def test_status_ip_failure_is_reported(dagag_env, monkeypatch, capsys):
    dagag_env.make_iface("eth0", carrier="1")
    fake_ip_addr(monkeypatch, "", ok=False, error="timeout")
    assert run(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["mode"].startswith("okänt")
    assert any("timeout" in w for w in data["warnings"])


def test_status_uses_interface_setting(dagag_env, monkeypatch, load_fixture, capsys):
    dagag_env.make_iface("eno1", carrier="1")
    seen = []

    def ip_addr(interface):
        seen.append(interface)
        return ExecResult(True, 0, load_fixture("real/lease/ip_addr.out"), "", None, 1, ("ip",))

    monkeypatch.setattr(safe_exec, "ip_addr", ip_addr)
    assert run(["settings", "set", "interface", "eno1"]) == 0
    capsys.readouterr()
    assert run(["status", "--json"]) == 0
    assert seen == ["eno1"]
    assert json.loads(capsys.readouterr().out)["interface"] == "eno1"


# --- status: klocka och DHCP --------------------------------------------------------


def test_status_negative_update_age_is_unknown(lease, capsys):
    (lease.etc / "last-update").write_text("2999-01-01\n")
    assert run(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["days_since_update"] is None
    assert data["update_age_unknown"] is True
    assert run(["status"]) == 0
    out = capsys.readouterr().out
    assert "okänd (klockan är inte synkad)" in out
    assert "dagar sedan" not in out


def test_status_positive_update_age_unchanged(lease, capsys):
    from datetime import date, timedelta

    (lease.etc / "last-update").write_text((date.today() - timedelta(days=5)).isoformat() + "\n")
    assert run(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["days_since_update"] == 5
    assert data["update_age_unknown"] is False


def test_status_warns_when_clock_not_synced(lease, capsys):
    assert run(["status", "--json"]) == 0
    assert "klockan är inte synkad (ingen NTP)" in json.loads(capsys.readouterr().out)["warnings"]
    lease.timesync.write_text("")
    assert run(["status", "--json"]) == 0
    assert "klockan är inte synkad (ingen NTP)" not in json.loads(capsys.readouterr().out)["warnings"]


def test_status_warns_when_no_ipv4(dagag_env, monkeypatch, load_fixture, capsys):
    dagag_env.make_iface("eth0", carrier="1")
    fake_ip_addr(monkeypatch, load_fixture("synthetic_ip_addr_none.json"))
    assert run(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["mode"] == "väntar på adress"
    assert "ingen IPv4-adress – väntar på DHCP (ingen router eller DHCP-server på kabeln?)" in data["warnings"]


def test_status_no_dhcp_warning_with_lease_or_apipa(lease, capsys):
    assert run(["status", "--json"]) == 0
    assert not any("DHCP" in w for w in json.loads(capsys.readouterr().out)["warnings"])

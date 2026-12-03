"""CLI i steg 2: diagnose network, runs och purge (CONTRACT.md 19, 7.6)."""

from __future__ import annotations

import io
import json
import sys

import pytest

from dagag import paths
from dagag.cli import main as cli
from dagag.core import atomic, db
from dagag.core.lock import diagnose_lock
from dagag.mascot import ansi
from tests.fakes import failed, fx, ok, ping_result


def run(argv):
    try:
        return cli.main(argv)
    except SystemExit as exc:  # argparse-fel avslutar med exitkod 3 via _Parser.error
        return exc.code


def out_of(capsys):
    return capsys.readouterr().out


def query(sql):
    """Läser direkt ur databasen och stänger anslutningen (-W error tål inga läckor)."""
    conn = db.connect()
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


class Tty(io.StringIO):
    def isatty(self):
        return True


@pytest.fixture
def tty_out(monkeypatch):
    """Anropas i testet (pytest sätter om sys.stdout när själva testet startar): ger en stdout som är en TTY."""

    def install() -> Tty:
        buf = Tty()
        monkeypatch.setattr(sys, "stdout", buf)
        return buf

    return install


# --- diagnose network: tre acceptansscenarier + exitkoder ----------------------------------------


def test_working_socket_exit_0_and_saved(world, capsys):
    assert run(["diagnose", "network"]) == 0
    out = out_of(capsys)
    assert "[PASS] Länk: eth0 uppe, 100 Mbps full duplex" in out
    assert "[SKIP] Switchport: ingen LLDP/CDP mottagen" in out
    assert "SLUTSATS: Uttaget fungerar" in out
    assert "Sparad som körning #000001" in out
    assert len(list(paths.reports_dir().glob("run-000001-*"))) == 2
    assert json.loads(paths.last_run_file().read_text())["overall"] == "OK"


def test_cable_unplugged_exit_1_root_cause_link(world, capsys):
    world.unplug()
    assert run(["diagnose", "network", "--json"]) == 1
    data = json.loads(out_of(capsys))
    assert data["summary"]["overall"] == "FAILED" and data["summary"]["root_cause"] == "link"
    assert tuple(query("SELECT overall, root_cause, trigger FROM runs")[0]) == ("FAILED", "link", "cli")


def test_socket_without_dhcp_exit_1_root_cause_dhcp(world, capsys):
    world.no_dhcp_apipa()
    assert run(["diagnose", "network"]) == 1
    out = out_of(capsys)
    assert "[FAIL] DHCP: bara link-local-adress 169.254.12.34" in out
    assert "[SKIP] Gateway: kräver DHCP" in out
    assert "ÅTGÄRD:" in out and "portfast" in out
    assert query("SELECT root_cause FROM runs")[0][0] == "dhcp"


def test_degraded_exit_2(world, capsys):
    world.pings["1.1.1.1"] = lambda: ping_result("real/lease/ping_noreply.out")
    assert run(["diagnose", "network"]) == 2


def test_spec_example_output(world, capsys):
    from tests.test_render import GOLDEN, spec_example  # samma scenario som i kontraktet

    world.dig = lambda: failed(9, stdout=fx("real/lease/dig_timeout.out"), argv=("dig",))
    world.lldp = lambda: ok(fx("synthetic_lldp_1.json"))
    world.pings["1.1.1.1"] = lambda: ping_result("real/lease/ping_noreply.out")
    from dagag.core.safe_exec import ExecResult
    from tests.test_render import PING_GATEWAY_12

    world.pings["172.29.41.16"] = lambda: ExecResult(True, 0, PING_GATEWAY_12, "", None, 1, ("ping",))
    assert run(["diagnose", "network"]) == 1
    expected = (GOLDEN / "cli_dns_fail.txt").read_text(encoding="utf-8")
    assert out_of(capsys).startswith(expected)


def test_diagnose_needs_a_subcommand(capsys):
    assert run(["diagnose"]) == 3


def test_diagnose_server_is_not_available_yet(capsys):
    assert run(["diagnose", "dns"]) == 3  # kommer i steg 7


# --- format, report, json -------------------------------------------------------------------------


def test_report_prints_txt_report(world, capsys):
    assert run(["diagnose", "network", "--report"]) == 0
    out = out_of(capsys)
    assert out.startswith("D.A.G.A.G. DIAGNOSRAPPORT\n") and "Körning:        #000001" in out
    assert "Sparad som" not in out


def test_format_csv_prints_csv(world, capsys):
    assert run(["diagnose", "network", "--report", "--format", "csv"]) == 0
    lines = out_of(capsys).splitlines()
    assert lines[0].startswith("run_id,timestamp,type,target,test,status") and len(lines) == 10
    assert lines[1].startswith("1,")


def test_format_alone_implies_report(world, capsys):
    assert run(["diagnose", "network", "--format", "txt"]) == 0
    assert out_of(capsys).startswith("D.A.G.A.G. DIAGNOSRAPPORT")


def test_json_wins_over_format(world, capsys):
    assert run(["diagnose", "network", "--format", "csv", "--json"]) == 0
    data = json.loads(out_of(capsys))
    assert data["run_id"] == 1 and data["type"] == "network"


def test_json_before_command(world, capsys):
    assert run(["--json", "diagnose", "network", "--report"]) == 0
    assert json.loads(out_of(capsys))["summary"]["overall"] == "OK"


def test_invalid_format_is_usage_error(world, capsys):
    assert run(["diagnose", "network", "--format", "pdf"]) == 3


# --- fel och lås ------------------------------------------------------------------------------------


def test_lock_busy_exits_3(world, capsys):
    with diagnose_lock():
        assert run(["diagnose", "network"]) == 3
    assert "diagnos pågår" in capsys.readouterr().err
    assert not paths.reports_dir().exists() or list(paths.reports_dir().iterdir()) == []


def test_lock_busy_json_error(world, capsys):
    with diagnose_lock():
        assert run(["diagnose", "network", "--json"]) == 3
    assert json.loads(out_of(capsys)) == {"error": "diagnos pågår"}


def test_invalid_setting_in_db_exits_3(world, capsys):
    conn = db.connect()
    try:
        db.init(conn)
        conn.execute("UPDATE settings SET value = 'abc' WHERE key = 'dhcp_wait_s'")
        conn.commit()
    finally:
        conn.close()
    assert run(["diagnose", "network"]) == 3
    assert "dhcp_wait_s" in capsys.readouterr().err


def test_save_failure_warns_but_still_reports_result(world, capsys, monkeypatch):
    def boom(path, text, mode=0o600):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(atomic, "write_text", boom)
    assert run(["diagnose", "network"]) == 0
    cap = capsys.readouterr()
    assert "SLUTSATS" in cap.out and "Sparad som" not in cap.out
    assert "kunde inte spara körningen" in cap.err


def test_diagnose_uses_state_dir_lock_when_run_dir_is_unwritable(world, capsys, monkeypatch, tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    monkeypatch.setenv("DAGAG_RUN_DIR", str(blocker / "run"))
    assert run(["diagnose", "network"]) == 0
    assert (paths.state_dir() / "diagnose.lock").exists()


# --- runs ----------------------------------------------------------------------------------------------


def test_runs_list_empty(capsys):
    assert run(["runs", "list"]) == 0
    assert "Inga körningar" in out_of(capsys)


def test_runs_list_and_limit(world, capsys):
    world.no_dhcp_apipa()
    run(["diagnose", "network"])
    capsys.readouterr()
    assert run(["runs", "list"]) == 0
    out = out_of(capsys)
    assert "#000001" in out and "network" in out and "FAILED" in out and "dhcp" in out
    assert "klocka ej synkad" in out


def test_runs_list_order_and_limit(world, capsys):
    for _ in range(3):
        run(["diagnose", "network"])
    capsys.readouterr()
    run(["runs", "list", "--limit", "2"])
    lines = out_of(capsys).splitlines()
    assert [l.split()[0] for l in lines] == ["#000003", "#000002"]


def test_runs_list_json(world, capsys):
    run(["diagnose", "network"])
    capsys.readouterr()
    assert run(["runs", "list", "--json"]) == 0
    data = json.loads(out_of(capsys))
    assert data[0]["id"] == 1 and data[0]["overall"] == "OK" and "result_json" not in data[0]


def test_runs_list_limit_validation(capsys):
    assert run(["runs", "list", "--limit", "0"]) == 3
    assert run(["runs", "list", "--limit", "abc"]) == 3


def test_runs_show_prints_txt_report(world, capsys):
    run(["diagnose", "network"])
    capsys.readouterr()
    assert run(["runs", "show", "1"]) == 0
    out = out_of(capsys)
    assert out.startswith("D.A.G.A.G. DIAGNOSRAPPORT") and "Körning:        #000001" in out


def test_runs_show_json(world, capsys):
    run(["diagnose", "network"])
    capsys.readouterr()
    assert run(["runs", "show", "1", "--json"]) == 0
    assert json.loads(out_of(capsys))["run_id"] == 1


def test_runs_show_unknown_id_exits_3(capsys):
    assert run(["runs", "show", "42"]) == 3
    assert "finns inte" in capsys.readouterr().err


def test_runs_needs_subcommand(capsys):
    assert run(["runs"]) == 3


def test_runs_show_works_without_report_files(world, capsys):
    run(["diagnose", "network"])
    for p in paths.reports_dir().iterdir():
        p.unlink()
    capsys.readouterr()
    assert run(["runs", "show", "1"]) == 0


# --- purge -------------------------------------------------------------------------------------------------


def test_purge_requires_a_mode(capsys):
    assert run(["purge", "--yes"]) == 3


def test_purge_all_and_before_are_exclusive(capsys):
    assert run(["purge", "--all", "--before", "3", "--yes"]) == 3


def test_purge_without_yes_and_no_tty_exits_3(world, capsys, monkeypatch):
    run(["diagnose", "network"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    assert run(["purge", "--all"]) == 3
    assert "--yes" in capsys.readouterr().err
    assert query("SELECT COUNT(*) FROM runs")[0][0] == 1


def test_purge_all_yes(world, capsys):
    run(["diagnose", "network"])
    run(["diagnose", "network"])
    capsys.readouterr()
    assert run(["purge", "--all", "--yes"]) == 0
    assert "Rensat: 2 körningar, 4 rapportfiler" in out_of(capsys)
    assert list(paths.reports_dir().iterdir()) == []
    assert run(["runs", "list"]) == 0


def test_purge_before_yes(world, capsys):
    for _ in range(3):
        run(["diagnose", "network"])
    capsys.readouterr()
    assert run(["purge", "--before", "3", "--yes", "--json"]) == 0
    assert json.loads(out_of(capsys))["runs"] == 2
    capsys.readouterr()
    run(["runs", "list"])
    assert out_of(capsys).split()[0] == "#000003"


def test_purge_before_zero_is_usage_error(capsys):
    assert run(["purge", "--before", "0", "--yes"]) == 3


def test_purge_confirms_on_tty_yes(world, capsys, monkeypatch):
    run(["diagnose", "network"])
    class TtyIn(io.StringIO):
        def isatty(self):
            return True
    monkeypatch.setattr(sys, "stdin", TtyIn(""))
    monkeypatch.setattr("builtins.input", lambda prompt="": "j")
    assert run(["purge", "--all"]) == 0


def test_purge_declined_on_tty_deletes_nothing(world, capsys, monkeypatch):
    run(["diagnose", "network"])
    class TtyIn(io.StringIO):
        def isatty(self):
            return True
    monkeypatch.setattr(sys, "stdin", TtyIn(""))
    monkeypatch.setattr("builtins.input", lambda prompt="": "n")
    assert run(["purge", "--all"]) == 3
    assert query("SELECT COUNT(*) FROM runs")[0][0] == 1


# --- maskot i CLI ------------------------------------------------------------------------------------------------


def test_mascot_shown_on_tty_for_diagnose(world, tty_out):
    tty_out = tty_out()
    assert run(["diagnose", "network"]) == 0
    text = tty_out.getvalue()
    assert text.startswith(ansi.render("happy"))  # OK -> happy
    assert "[PASS] Länk" in text


def test_mascot_pose_follows_overall(world, tty_out):
    tty_out = tty_out()
    world.no_dhcp_apipa()
    run(["diagnose", "network"])
    assert tty_out.getvalue().startswith(ansi.render("distressed"))


def test_mascot_confused_when_cable_is_out(world, tty_out):
    tty_out = tty_out()
    world.unplug()
    run(["diagnose", "network"])
    assert tty_out.getvalue().startswith(ansi.render("confused"))


@pytest.mark.parametrize("argv,env", [
    (["diagnose", "network", "--no-mascot"], {}),
    (["--no-mascot", "diagnose", "network"], {}),
    (["diagnose", "network"], {"DAGAG_NO_MASCOT": "1"}),
])
def test_mascot_can_be_turned_off(world, tty_out, monkeypatch, argv, env):
    tty_out = tty_out()
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    run(argv)
    assert "\x1b[32m" not in tty_out.getvalue() and "[PASS] Länk" in tty_out.getvalue()


def test_mascot_never_with_json(world, tty_out):
    tty_out = tty_out()
    run(["diagnose", "network", "--json"])
    assert "\x1b" not in tty_out.getvalue()
    json.loads(tty_out.getvalue())


def test_no_mascot_when_not_a_tty(world, capsys):
    run(["diagnose", "network"])
    assert "\x1b" not in out_of(capsys)


def test_mascot_on_status_help_and_purge(world, tty_out):
    tty_out = tty_out()
    run(["status"])
    assert tty_out.getvalue().startswith(ansi.render("content"))
    tty_out.truncate(0), tty_out.seek(0)
    run(["help"])
    assert tty_out.getvalue().startswith(ansi.render("confident"))
    tty_out.truncate(0), tty_out.seek(0)
    run(["purge", "--all", "--yes"])
    assert tty_out.getvalue().startswith(ansi.render("relieved"))


def test_help_lists_new_commands(capsys):
    run(["help"])
    out = out_of(capsys)
    for word in ("diagnose network", "runs list", "runs show", "purge"):
        assert word in out

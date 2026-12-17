import json
import os
import re
import shutil
import sys
import subprocess
import time
from datetime import datetime
from pathlib import Path

import pytest

from dagag import paths, welcome
from dagag.cli import main as cli
from dagag.core import safe_exec
from dagag.core.safe_exec import ExecResult

REAL_SERVICE_STATES = welcome._service_states
ROOT = Path(__file__).resolve().parents[1]
DEPLOY = Path(__file__).resolve().parents[1] / "deploy"
IP_JSON = json.dumps([{"ifname": "eth0", "operstate": "UP", "address": "aa:bb:cc:dd:ee:ff",
                       "addr_info": [{"family": "inet", "local": "169.254.100.27", "prefixlen": 16}]}])


@pytest.fixture(autouse=True)
def no_systemctl(monkeypatch):
    monkeypatch.setattr(welcome, "_service_states", lambda: {"dagag-web": True, "dagag-field": False})


def fake_ip(monkeypatch, stdout=IP_JSON, ok=True):
    monkeypatch.setattr(safe_exec, "ip_addr", lambda iface: ExecResult(ok, 0 if ok else 1, stdout, "", None if ok else "x", 1, ("ip",)))


def welcome_out(capsys, *flags):
    assert cli.main(["welcome", *flags]) == 0
    return capsys.readouterr().out


def test_contains_urls_commands_and_name(capsys):
    out = welcome_out(capsys)
    for page in ("pc", "manual", "poser", "spel"):
        assert f"http://dagag.local:8080/{page}" in out
    for cmd in ("dagag status", "dagag diagnose network", "dagag runs list", "dagag help"):
        assert cmd in out
    assert "D.A.G.A.G." in out
    assert not re.search(r"\bDAGAG\b|\bDUBAR\b", out)
    assert all(len(line) <= 80 for line in out.splitlines())


def test_full_data_line_and_ip_hint(capsys, monkeypatch, dagag_env):
    dagag_env.make_iface("eth0", carrier="1", speed="100", duplex="full", operstate="up")
    fake_ip(monkeypatch)
    monkeypatch.setattr(welcome, "_microbit", lambda: True)
    out = welcome_out(capsys)
    assert "169.254.100.27 · eth0 100 Mbit full · webb ● fältläge ○\n       micro:bit ansluten\n" in out
    assert "eller http://169.254.100.27:8080/…" in out
    assert all(len(line) <= 80 for line in out.splitlines())


def test_lan_ip_shows_open_pages_and_login(capsys, monkeypatch, dagag_env):
    dagag_env.make_iface("eth0", carrier="1", speed="100", duplex="full", operstate="up")
    fake_ip(monkeypatch, stdout=IP_JSON.replace("169.254.100.27", "192.168.1.42"))
    out = welcome_out(capsys)
    assert "eller http://192.168.1.42" not in out
    assert "http://192.168.1.42:8080/\n" in out and "/manual /spel /gym /meep /uplink" in out
    assert "http://192.168.1.42:8080/login" in out
    assert "sudo dagag web password" in out
    assert all(len(line) <= 80 for line in out.splitlines())


def test_no_eth0_no_db_no_ip(capsys, monkeypatch):
    fake_ip(monkeypatch, ok=False)
    out = welcome_out(capsys)
    assert "ingen IP" in out and "eller http://" not in out
    assert "Senaste test" not in out


def test_everything_raising_degrades_to_static(capsys, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("boom")

    for name in ("_interface", "_ipv4", "_link", "_service_states", "_microbit", "_last_run"):
        monkeypatch.setattr(welcome, name, boom)
    out = welcome_out(capsys)
    assert "http://dagag.local:8080/pc" in out and "Traceback" not in out


def test_collect_itself_raising_gives_exit_0(capsys, monkeypatch):
    monkeypatch.setattr(welcome, "collect", lambda: 1 / 0)
    assert cli.main(["welcome"]) == 0
    assert "Traceback" not in capsys.readouterr().err


def test_colors_only_with_flag(capsys):
    assert "\033[" not in welcome_out(capsys)
    colored = welcome_out(capsys, "--color")
    assert "\033[1;92mD.A.G.A.G." in colored and "\033[2m" in colored and "\033[31m○" in colored and "\033[32m●" in colored
    assert "\033[" not in welcome_out(capsys, "--no-color")


def test_tty_gets_color_and_no_color_wins(monkeypatch):
    import io
    import sys

    class Tty(io.StringIO):
        def isatty(self):
            return True

    buf = Tty()
    monkeypatch.setattr(sys, "stdout", buf)
    assert cli.main(["welcome"]) == 0
    assert "\033[" in buf.getvalue()
    buf2 = Tty()
    monkeypatch.setattr(sys, "stdout", buf2)
    assert cli.main(["welcome", "--no-color"]) == 0
    assert "\033[" not in buf2.getvalue()


def test_last_run_line_from_file(capsys):
    paths.state_dir().mkdir(parents=True, exist_ok=True)
    paths.last_run_file().write_text(json.dumps({"run_id": 7, "type": "network", "overall": "FAILED",
                                                 "root_cause": "dhcp", "started_at": datetime.now().isoformat()}))
    out = welcome_out(capsys)
    assert re.search(r"Senaste test  #7  FAILED \(dhcp\)  i dag \d\d:\d\d", out)


def test_last_run_ok_hides_cause(capsys):
    paths.state_dir().mkdir(parents=True, exist_ok=True)
    paths.last_run_file().write_text(json.dumps({"run_id": 8, "overall": "OK", "root_cause": "none",
                                                 "started_at": "2026-01-02T03:04:05"}))
    assert "#8  OK  2026-01-02" in welcome_out(capsys)


def test_format_when():
    now = datetime(2026, 12, 2, 12, 0)
    assert welcome.format_when("2026-12-02T11:15:00", now) == "i dag 11:15"
    assert welcome.format_when("2026-12-01T23:59:00", now) == "i går 23:59"
    assert welcome.format_when("2026-11-20T08:00:00", now) == "2026-11-20"
    assert welcome.format_when("skräp", now) is None
    assert welcome.format_when(None, now) is None


def test_does_not_create_db_or_import_heavy_modules(tmp_path):
    code = ("import sys; from dagag.cli import main; main.main(['welcome']); "
            "bad = [m for m in sys.modules if m.startswith(('flask', 'dagag.mascot', 'waitress'))]; "
            "print('BAD', bad)")
    env = {**os.environ, "DAGAG_DATA_DIR": str(tmp_path / "d"), "PYTHONPATH": str(ROOT)}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=tmp_path)
    assert "BAD []" in out.stdout, out.stdout + out.stderr
    assert not (tmp_path / "d" / "dagag.db").exists()


def test_fast(capsys):
    cli.main(["welcome"])
    capsys.readouterr()
    start = time.monotonic()
    cli.main(["welcome", "--color"])
    assert time.monotonic() - start < 0.5


def test_service_states_parsing_and_failure(monkeypatch):
    monkeypatch.setattr(welcome, "_service_states", REAL_SERVICE_STATES)

    def res(ok, rc, out, err=None):
        return ExecResult(ok, rc, out, "", err, 1, ("systemctl",))

    monkeypatch.setattr(safe_exec, "systemctl_is_active", lambda units: res(False, 3, "active\ninactive\n"))
    assert welcome._service_states() == {"dagag-web": True, "dagag-field": False}
    monkeypatch.setattr(safe_exec, "systemctl_is_active", lambda units: res(False, -1, "", "unavailable: x"))
    assert welcome._service_states() is None
    assert "webb ●" not in welcome.render({"services": None}) and "webb ○" not in welcome.render({"services": None})


def test_systemctl_wrapper_validates():
    assert safe_exec.systemctl_is_active(["--now"]).error.startswith("validation")
    assert safe_exec.systemctl_is_active(["a b"]).error.startswith("validation")
    assert safe_exec.systemctl_is_active([]).error.startswith("validation")


def test_json_flag(capsys):
    assert json.loads(welcome_out(capsys, "--json"))["services"] == {"dagag-web": True, "dagag-field": False}


def test_help_lists_welcome(capsys):
    cli.main(["help"])
    assert "dagag welcome" in capsys.readouterr().out


# --- deploy-filer -------------------------------------------------------------------------------


def test_motd_script():
    script = DEPLOY / "update-motd-dagag"
    assert script.read_text().startswith("#!/bin/sh\n")
    assert "welcome --color" in script.read_text() and "timeout 3" in script.read_text()
    assert subprocess.run(["sh", "-n", str(script)]).returncode == 0


def test_profile_script():
    script = DEPLOY / "profile-dagag.sh"
    assert subprocess.run(["sh", "-n", str(script)]).returncode == 0
    assert "sudo -u dagag /opt/dagag/venv/bin/dagag" in script.read_text()
    if shutil.which("shellcheck"):
        assert subprocess.run(["shellcheck", "-s", "sh", str(script), str(DEPLOY / "update-motd-dagag")]).returncode == 0


# --- hälsningar från hela världen ---------------------------------------------------------

def test_greeting_format_and_list():
    import random
    import re
    from dagag import welcome
    assert len(welcome.GREETINGS) >= 60
    assert ("Halloj", "svenska") in welcome.GREETINGS and ("Bonjour", "franska") in welcome.GREETINGS
    for _ in range(50):
        g = welcome.greeting(random.Random(_))
        assert re.fullmatch(r".+ \(hej på [a-zåäö ]+\)! Härligt att du är här!", g), g
    assert welcome.greeting(random.Random(1)) == welcome.greeting(random.Random(1))


def test_render_uses_given_greeting():
    from dagag import welcome
    out = welcome.render({"greeting": "Bonjour (hej på franska)! Härligt att du är här!"})
    assert "  Bonjour (hej på franska)! Härligt att du är här!" in out

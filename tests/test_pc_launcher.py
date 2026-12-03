import re
import shutil
import subprocess

import pytest

from dagag.pc import launcher
from dagag.pc.launcher import Params, parse_request

TOKEN = "TESTTOKEN_abcdefghijklmnopqrstuvwxyz0123456789ABC"
IP = "169.254.100.27"


def ok_request(**over):
    data = {"os": "windows", "symptoms": ["audio", "network"], "start": "week", "lang": "sv"}
    data.update(over)
    return data


# --- förfrågan -----------------------------------------------------------------------------------

def test_parse_request_ok():
    assert parse_request(ok_request()) == Params("windows", ("audio", "network"), "week", "sv")
    assert parse_request({"os": "mac", "symptoms": ["all"]}) == Params("mac", ("all",), "", "sv")
    assert parse_request(ok_request(start="2026-11-20")).start == "2026-11-20"
    assert parse_request(ok_request(symptoms=["audio", "audio", "slow"])).symptoms == ("audio", "slow")
    assert parse_request(ok_request(symptoms=["audio", "all"])).symptoms == ("all",)


@pytest.mark.parametrize("over", [
    {"os": "amiga"}, {"os": None}, {"os": ["windows"]}, {"os": "Windows"},
    {"symptoms": []}, {"symptoms": "all"}, {"symptoms": ["bad"]}, {"symptoms": [1]}, {"symptoms": ["audio\n"]},
    {"symptoms": ["audio"] * 12}, {"symptoms": None},
    {"start": "tomorrow"}, {"start": "2026-13-01"}, {"start": "2026-02-30"}, {"start": "26-11-20"},
    {"start": "2026-11-20\n"}, {"start": "2026-11-20'; calc"}, {"start": 5}, {"start": "1999-01-01"},
    {"lang": "de"}, {"lang": None},
])
def test_parse_request_rejects(over):
    with pytest.raises(ValueError):
        parse_request(ok_request(**over))


def test_parse_request_rejects_non_object():
    for bad in (None, [], "x", 5):
        with pytest.raises(ValueError):
            parse_request(bad)


def test_eleven_distinct_symptoms_allowed():
    assert len(parse_request(ok_request(symptoms=list(launcher.SYMPTOMS[:-1]))).symptoms) == 10


# --- Windows -----------------------------------------------------------------------------------

def win(**over):
    p = parse_request(ok_request(**over))
    return launcher.windows_cmd(TOKEN, IP, 8080, p)


def test_cmd_is_crlf_only():
    text = win()
    assert "\r\n" in text
    assert "\n" not in text.replace("\r\n", "")
    assert "\r" not in text.replace("\r\n", "")


def test_cmd_contains_validated_values():
    text = win()
    assert f"http://{IP}:8080/pc" in text
    assert f"$token = '{TOKEN}'" in text
    assert "Symptom = 'audio,network'" in text
    assert "Lang = 'sv'" in text
    assert "DirectCable = $true" in text  # direktkabel: 169.254 och ingen DHCP är väntat
    assert "AddDays(-7)" in text
    assert "dagag.local" not in text
    assert "Dagag-" + TOKEN[:8] in text
    assert text.startswith("@echo off\r\nchcp 65001")
    assert "#PS-BODY#\r\n" in text
    assert "-ExecutionPolicy Bypass" in text


def test_cmd_has_no_unfilled_placeholders():
    assert "@@" not in win()
    assert "@@" not in launcher.unix_sh(TOKEN, IP, 8080, parse_request(ok_request(os="linux")))


def test_cmd_start_dates():
    assert "StartDate" not in win(start="")
    assert "StartDate = (Get-Date).ToString" in win(start="today")
    assert "AddDays(-1)" in win(start="yesterday")
    assert "$params.StartDate = '2026-11-20'" in win(start="2026-11-20")


def test_cmd_english():
    text = win(lang="en")
    assert "Lang = 'en'" in text and "Done - look in the web browser." in text
    assert "Klart" not in text


def test_cmd_swedish_messages():
    assert "Klart - titta i webbläsaren." in win()


def test_cmd_exactly_one_body_marker_line():
    text = win()
    lines = text.split("\r\n")
    assert lines.count("#PS-BODY#") == 1
    assert sum(1 for line in lines if line.startswith("powershell ")) == 1
    # PowerShell-delen läser filen och delar på markeringsraden
    assert "(?m)^#PS-BODY#" in text


def test_cmd_first_lines_are_ascii_safe_for_cmd():
    head = win().split("#PS-BODY#")[0]
    code = [ln for ln in head.split("\r\n") if ln and not ln.startswith("REM")]
    assert all(ln.isascii() for ln in code)


def test_cmd_posts_to_upload_with_token_header():
    text = win()
    assert "X-Dagag-Token" in text and "'/upload'" in text and "'/bundle/'" in text
    assert "sammanfattning.txt" in text and "summary.txt" in text
    assert "Dubar-reports" in text and "Dubar-rapporter" in text


# --- Mac/Linux ---------------------------------------------------------------------------------

def sh(**over):
    return launcher.unix_sh(TOKEN, IP, 8080, parse_request(ok_request(os="linux", **over)))


def test_sh_contents():
    text = sh()
    assert "\r" not in text
    assert f"BASE='http://{IP}:8080/pc'" in text and f"TOKEN='{TOKEN}'" in text
    assert "'audio,network'" in text and "--lang 'sv'" in text and "--no-open" in text
    assert text.count("--direct-cable") == 2  # båda anropen av dubar.sh
    assert "date -d '7 days ago'" in text and "date -v-7d" in text
    assert "mac-linux/dubar.sh" in text and "python3 -m zipfile" in text and "unzip" in text


def test_sh_explicit_date_and_no_date():
    assert "SD='2026-11-20'" in sh(start="2026-11-20")
    assert "date " not in sh(start="").split("# 2. Kör D.U.B.A.R.")[1].split("touch")[0]


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash saknas")
@pytest.mark.parametrize("start", ["", "today", "yesterday", "week", "2026-11-20"])
def test_sh_is_valid_bash(start, tmp_path):
    f = tmp_path / "start.sh"
    f.write_text(sh(start=start), encoding="utf-8")
    res = subprocess.run(["bash", "-n", str(f)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


# --- ovaliderat in ger fel ------------------------------------------------------------------------

HOSTILE = ["'; calc.exe; '", "a b", "a" * 19, "a" * 65, "tok\r\nen" + "a" * 30, "$(id)" + "a" * 30, "", None, 5,
           "../" + "a" * 30]


@pytest.mark.parametrize("token", HOSTILE)
def test_launcher_rejects_bad_token(token):
    p = parse_request(ok_request())
    for fn in (launcher.windows_cmd, launcher.unix_sh):
        with pytest.raises(ValueError):
            fn(token, IP, 8080, p)


@pytest.mark.parametrize("ip", ["1.2.3.4; id", "dagag.local", "::1", "169.254.1", "", "169.254.100.27\n", None])
def test_launcher_rejects_bad_ip(ip):
    p = parse_request(ok_request())
    for fn in (launcher.windows_cmd, launcher.unix_sh):
        with pytest.raises(ValueError):
            fn(TOKEN, ip, 8080, p)


@pytest.mark.parametrize("port", [0, 70000, "8080", True, None])
def test_launcher_rejects_bad_port(port):
    with pytest.raises(ValueError):
        launcher.windows_cmd(TOKEN, IP, port, parse_request(ok_request()))


@pytest.mark.parametrize("params", [
    Params("windows", ("audio; calc",), "", "sv"),
    Params("windows", ("audio",), "x'; calc; '", "sv"),
    Params("windows", ("audio",), "", "sv'; x; '"),
    Params("dos", ("audio",), "", "sv"),
    Params("windows", (), "", "sv"),
])
def test_launcher_rejects_unchecked_params(params):
    for fn in (launcher.windows_cmd, launcher.unix_sh):
        with pytest.raises(ValueError):
            fn(TOKEN, IP, 8080, params)


def test_every_substituted_value_is_a_known_safe_shape():
    text = win(symptoms=list(launcher.SYMPTOMS[:-1]), start="2026-11-20")
    # inga citattecken eller kommandotecken från värden: alla rader med 'Symptom =' har bara kända ord
    m = re.search(r"Symptom = '([^']*)'", text)
    assert set(m.group(1).split(",")) <= set(launcher.SYMPTOMS)


def test_sh_accepts_dubar_exit_codes_1_and_2():
    """D.U.B.A.R. avslutar med 1 vid varningar och 2 vid fel: det är lyckade körningar (hittat i Linux-simulering)."""
    import pathlib
    from dagag.pc import launcher
    text = pathlib.Path(launcher.__file__).read_text(encoding="utf-8")
    assert "|| RC=$?" in text and '[ "$RC" -le 2 ]' in text
    # Skrivbordet söks bara om rapporten inte finns bredvid D.U.B.A.R. (Mac frågar om åtkomst till Skrivbordet).
    assert text.index('find "$WORK" -name results.json') < text.index('"$HOME/Desktop/Dubar-reports"')

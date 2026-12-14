"""Telefonläget (CONTRACT.md 12c): status, kollen, ihopparning, behörighet och integritet.

Verktygen (adb, idevice_id, ideviceinfo, idevicepair) är falska skript i en katalog som pekas ut med
DAGAG_PHONE_TOOL_PATH. De loggar varje anrop, så testerna kan visa att bara vitlistade anrop görs. Själva kollen är
D.U.B.A.R.:s riktiga `phone/dubar-phone.sh` ur fixturen, mot de falska verktygen."""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
from pathlib import Path

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.core import db, safe_exec
from dagag.pc.conditions import BoxState, Conditions
from dagag.phone import tools
from dagag.web.app import create_app

H = {"X-Dagag": "1"}
SERIAL = "R5CT1234ABCDEF"
UDID = "00008110-001A2B3C4D5E6F70"
OLD_UDID = "a" * 40

ADB_FAKE = """#!/bin/sh
echo "adb $*" >> "{state}/calls.log"
case "$*" in
  "devices -l") cat "{state}/adb_devices" 2>/dev/null; exit 0;;
  *"get-state") echo device; exit 0;;
esac
case "$*" in
  *"shell getprop ro.product.model") echo "Pixel 8";;
  *"shell getprop ro.product.manufacturer") echo "Google";;
  *"shell getprop ro.build.version.release") echo "15";;
  *"shell getprop ro.build.display.id") echo "AP4A.250105.002";;
  *"shell getprop ro.build.version.security_patch") cat "{state}/patch" 2>/dev/null || date -d '10 days ago' +%Y-%m-%d;;
  *"shell dumpsys battery") printf '  level: 80\\n  health: 2\\n  temperature: 300\\n';;
  *"shell df /data") printf 'Filesystem 1K-blocks Used Available Use%% Mounted on\\n/dev/block/dm-5 100000 40000 60000 40%% /data\\n';;
  *"shell settings get global airplane_mode_on") echo 0;;
  *"shell settings get global auto_time") echo 1;;
  *"shell settings get global mobile_data") echo 1;;
  *"shell dumpsys wifi") echo "Wi-Fi is enabled";;
  *"shell date +%s") date +%s;;
  *"shell uptime") echo " 10:00:00 up 2 days,  1:00,  0 users,  load average: 0.5";;
esac
exit 0
"""
IDEVICE_ID_FAKE = """#!/bin/sh
echo "idevice_id $*" >> "{state}/calls.log"
cat "{state}/ios_devices" 2>/dev/null
exit 0
"""
IDEVICEINFO_FAKE = """#!/bin/sh
echo "ideviceinfo $*" >> "{state}/calls.log"
case "$*" in
  *"-k ProductType") echo "iPhone15,2";;
  *"-k ProductVersion") echo "26.1";;
  *"-k BuildVersion") echo "23B85";;
  *"-q com.apple.disk_usage") printf 'TotalDataAvailable: 60000000000\\nTotalDataCapacity: 128000000000\\n';;
esac
exit 0
"""
IDEVICEPAIR_FAKE = """#!/bin/sh
echo "idevicepair $*" >> "{state}/calls.log"
case "$*" in
  *" validate") if [ -e "{state}/paired" ]; then echo "SUCCESS: Validated pairing with device"; exit 0; fi
                echo "ERROR: Could not validate with device, a passcode is set"; exit 1;;
  *" pair") if [ -e "{state}/pair_ok" ]; then touch "{state}/paired"; echo "SUCCESS: Paired with device"; exit 0; fi
            echo "ERROR: Please accept the trust dialog on the screen of device"; exit 1;;
esac
exit 1
"""


class Phones:
    """De falska verktygen och deras tillstånd."""

    def __init__(self, root: Path):
        self.dir = root / "fakebin"
        self.state = root / "fakestate"
        self.dir.mkdir()
        self.state.mkdir()
        for name, text in (("adb", ADB_FAKE), ("idevice_id", IDEVICE_ID_FAKE), ("ideviceinfo", IDEVICEINFO_FAKE),
                           ("idevicepair", IDEVICEPAIR_FAKE)):
            p = self.dir / name
            p.write_text(text.format(state=self.state))
            p.chmod(0o755)

    def adb(self, *lines: str) -> None:
        (self.state / "adb_devices").write_text("List of devices attached\n" + "".join(l + "\n" for l in lines))

    def ios(self, *udids: str) -> None:
        (self.state / "ios_devices").write_text("".join(u + "\n" for u in udids))

    def android_ready(self, serial: str = SERIAL) -> None:
        self.adb("* daemon not running; starting now at tcp:5037", "* daemon started successfully",
                 f"{serial}          device usb:1-1 product:shiba model:Pixel_8 device:shiba transport_id:1")

    def set(self, flag: str, on: bool = True) -> None:
        f = self.state / flag
        f.touch() if on else f.unlink(missing_ok=True)

    def calls(self) -> list[str]:
        f = self.state / "calls.log"
        return f.read_text().splitlines() if f.exists() else []


@pytest.fixture
def phones(tmp_path, monkeypatch):
    p = Phones(tmp_path)
    base = "/usr/bin:/bin"
    monkeypatch.setenv("DAGAG_PHONE_TOOL_PATH", f"{p.dir}:{base}")
    # Skriptet behöver bara bash, coreutils, awk, grep, sed (i /usr/bin). Falska verktyg ligger först i sökvägen.
    return p


@pytest.fixture
def app_env(pc_dubar, phones, dagag_env, tmp_path):
    """Appen med villkoren sanna. `seen` samlar on_state-anrop, `results` on_result-anrop."""
    static = tmp_path / "static-pc"
    static.mkdir()
    (static / "index.html").write_text("<!doctype html><title>pc</title>", encoding="utf-8")
    seen, results = [], []
    dagag_env.timesync.write_text("1")  # klockan synkad
    app = create_app(conditions=lambda addr: BoxState(True, PC_BOX_IP, 100, "full"), port=8080, static_dir=static,
                     on_state=seen.append, on_result=results.append)
    app.testing = True
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    return type("E", (), {"app": app, "client": client, "seen": seen, "results": results, "phones": phones,
                          "svc": app.extensions["dagag_phone"]})


def wait_idle(client, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        body = client.get("/pc/phone/status").get_json()
        if not body["running"]:
            return body
        time.sleep(0.05)
    raise AssertionError("kollen blev aldrig klar")


def runs():
    conn = db.connect()
    db.init(conn)
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM runs ORDER BY id")]
    finally:
        conn.close()


def check(client, **over):
    body = {"lang": "sv", "anonymize": False}
    body.update(over)
    return client.post("/pc/phone/check", json=body, headers=H)


# --- status ---------------------------------------------------------------------------------------

def test_status_tools_missing(app_env, monkeypatch, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("DAGAG_PHONE_TOOL_PATH", str(empty))
    body = app_env.client.get("/pc/phone/status").get_json()
    assert body["tools"] == {"adb": False, "ios": False}
    assert body["missing_packages"] == ["adb", "libimobiledevice-utils usbmuxd"]
    assert body["devices"] == [] and body["running"] is False and body["script"] is True


def test_status_only_ios_tools_missing(app_env):
    (app_env.phones.dir / "idevicepair").unlink()
    body = app_env.client.get("/pc/phone/status").get_json()
    assert body["tools"] == {"adb": True, "ios": False}
    assert body["missing_packages"] == ["libimobiledevice-utils usbmuxd"]


def test_status_no_phone(app_env):
    body = app_env.client.get("/pc/phone/status").get_json()
    assert body["tools"] == {"adb": True, "ios": True} and body["missing_packages"] == []
    assert body["devices"] == [] and "run_id" not in body and "error" not in body


@pytest.mark.parametrize("line,state", [
    (f"{SERIAL}          device usb:1-1 product:shiba model:Pixel_8 device:shiba transport_id:1", "ready"),
    (f"{SERIAL}          unauthorized usb:1-1 transport_id:2", "unauthorized"),
    (f"{SERIAL}          offline usb:1-1 transport_id:3", "offline"),
    (f"{SERIAL}          recovery usb:1-1 transport_id:3", "offline"),
    (f"{SERIAL}          no permissions (user in plugdev group; are your udev rules wrong?); see [x] usb:1-1", "no_permission"),
])
def test_status_android_states(app_env, line, state):
    app_env.phones.adb("* daemon started successfully", line)
    body = app_env.client.get("/pc/phone/status").get_json()
    assert body["devices"] == [{"index": 1, "name": "phone 1", "kind": "android", "state": state}]


def test_status_ios_states(app_env):
    app_env.phones.ios(UDID)
    dev = app_env.client.get("/pc/phone/status").get_json()["devices"]
    assert dev == [{"index": 1, "name": "phone 1", "kind": "ios", "state": "not_paired"}]
    app_env.phones.set("paired")
    app_env.svc._cache = None
    assert app_env.client.get("/pc/phone/status").get_json()["devices"][0]["state"] == "ready"


def test_status_several_phones_android_first_and_udid_format(app_env):
    app_env.phones.adb(f"{SERIAL} device usb:1-1")
    app_env.phones.ios(OLD_UDID, "not-a-udid; rm -rf /", "short")
    devs = app_env.client.get("/pc/phone/status").get_json()["devices"]
    assert [(d["index"], d["kind"]) for d in devs] == [(1, "android"), (2, "ios")]
    assert not any("rm -rf" in c for c in app_env.phones.calls())


def test_status_calls_are_the_read_only_allowlist(app_env):
    app_env.phones.adb(f"{SERIAL} device usb:1-1")
    app_env.phones.ios(UDID)
    app_env.client.get("/pc/phone/status")
    assert sorted(set(app_env.phones.calls())) == sorted(["adb devices -l", "idevice_id -l", f"idevicepair -u {UDID} validate"])


def test_status_response_has_no_identifiers(app_env):
    app_env.phones.adb(f"{SERIAL} device usb:1-1 model:Pixel_8")
    app_env.phones.ios(UDID)
    text = app_env.client.get("/pc/phone/status").get_data(as_text=True)
    assert SERIAL not in text and UDID not in text and "Pixel" not in text


# --- behörighet -----------------------------------------------------------------------------------

def test_posts_need_x_dagag_header(app_env):
    app_env.phones.ios(UDID)
    assert app_env.client.post("/pc/phone/check", json={"lang": "sv", "anonymize": False}).status_code == 403
    assert app_env.client.post("/pc/phone/pair", json={"index": 1}).status_code == 403
    assert app_env.client.post("/pc/phone/check", json={"lang": "sv"}, headers={"X-Dagag": "0"}).status_code == 403
    assert not any(c.endswith(" pair") for c in app_env.phones.calls())
    assert runs() == []


def test_not_link_local_is_refused_like_other_pc_endpoints(pc_dubar, phones, tmp_path):
    cond = Conditions(enabled=lambda: (True, "eth0"), addresses=lambda i: {"link_local_only": True, "ipv4": [{"address": PC_BOX_IP}]},
                      link=lambda i: {})
    app = create_app(conditions=cond.check, port=8080, on_state=lambda s: None, on_result=lambda o: None)
    phones.ios(UDID)
    other = app.test_client()
    other.environ_base["REMOTE_ADDR"] = "192.168.1.5"
    assert other.get("/pc/phone/status").status_code == 404
    assert other.post("/pc/phone/check", json={"lang": "sv", "anonymize": False}, headers=H).status_code == 404
    assert other.post("/pc/phone/pair", json={"index": 1}, headers=H).status_code == 404
    assert phones.calls() == []  # inga verktyg startades
    ok = app.test_client()
    ok.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    assert ok.get("/pc/phone/status").status_code == 200


@pytest.mark.parametrize("body", [{}, {"lang": "de"}, {"lang": "sv", "anonymize": "yes"}, {"lang": "sv", "anonymize": 1},
                                  {"lang": "sv", "extra": 1}, [], "x"])
def test_check_body_is_validated(app_env, body):
    resp = app_env.client.post("/pc/phone/check", json=body, headers=H)
    assert resp.status_code == 400
    assert app_env.seen == []


def test_check_needs_json(app_env):
    assert app_env.client.post("/pc/phone/check", data="lang=sv", headers=H).status_code == 400


# --- kollen ----------------------------------------------------------------------------------------

def test_check_android_is_stored_and_readable(app_env):
    app_env.phones.android_ready()
    resp = check(app_env.client)
    assert resp.status_code == 202 and resp.get_json() == {"started": True}
    body = wait_idle(app_env.client)
    assert "error" not in body and isinstance(body["run_id"], int)
    rows = runs()
    assert len(rows) == 1 and rows[0]["type"] == "phone" and rows[0]["trigger"] == "phone"
    assert rows[0]["target"] == "phone-Pixel_8" and rows[0]["overall"] == "OK"
    view = app_env.client.get(f"/pc/runs/{body['run_id']}.json").get_json()
    assert view["results"]["platform"] == "android" and view["results"]["symptoms"] == ["phone"]
    ids = {f["id"] for f in view["results"]["findings"]}
    assert {"PHONE_OS_INFO", "PHONE_USB_DEBUG_ON"} <= ids and all(i.startswith("PHONE_") for i in ids)
    txt = app_env.client.get(f"/pc/runs/{body['run_id']}/sammanfattning.txt").get_data(as_text=True)
    assert "TELEFONEN (D.U.B.A.R.)" in txt and "phone-Pixel_8" in txt and "KABELN" not in txt
    assert app_env.client.get(f"/pc/runs/{body['run_id']}/results.json").status_code == 200
    assert app_env.seen == ["phone_running"] and app_env.results == ["OK"]


def test_check_error_overall_maps_to_failed(app_env):
    app_env.phones.android_ready()
    (app_env.phones.state / "patch").write_text("2020-01-05\n")
    check(app_env.client)
    wait_idle(app_env.client)
    assert runs()[0]["overall"] == "FAILED" and app_env.results == ["FAILED"]
    ids = [f["id"] for f in app_env.client.get(f"/pc/runs/{runs()[0]['id']}.json").get_json()["results"]["findings"]]
    assert "PHONE_PATCH_OLD" in ids


def test_check_anonymize_hides_model(app_env):
    app_env.phones.android_ready()
    check(app_env.client, anonymize=True)
    wait_idle(app_env.client)
    assert re.fullmatch(r"phone-[0-9a-f]{6}", runs()[0]["target"])


def test_check_english_report(app_env):
    app_env.phones.android_ready()
    check(app_env.client, lang="en")
    body = wait_idle(app_env.client)
    view = app_env.client.get(f"/pc/runs/{body['run_id']}.json").get_json()
    assert view["results"]["language"] == "en"


def test_check_ios_paired(app_env):
    app_env.phones.ios(UDID)
    app_env.phones.set("paired")
    check(app_env.client)
    body = wait_idle(app_env.client)
    view = app_env.client.get(f"/pc/runs/{body['run_id']}.json").get_json()
    assert view["results"]["platform"] == "ios" and runs()[0]["target"] == "phone-iPhone15,2"


def test_check_ios_not_paired_gives_a_warning_run(app_env):
    app_env.phones.ios(UDID)
    check(app_env.client)
    body = wait_idle(app_env.client)
    view = app_env.client.get(f"/pc/runs/{body['run_id']}.json").get_json()
    assert "PHONE_NOT_PAIRED" in {f["id"] for f in view["results"]["findings"]}
    assert not any(c.endswith(" pair") for c in app_env.phones.calls())  # kollen parar aldrig ihop själv


def test_check_without_phone_stores_nothing(app_env):
    check(app_env.client)
    body = wait_idle(app_env.client)
    assert body["error"] == "no_phone" and "run_id" not in body
    assert runs() == [] and app_env.seen == ["phone_running", "phone_idle"] and app_env.results == []


def test_check_clock_flag_follows_timesync(app_env, dagag_env, monkeypatch):
    """--host-time-unknown skickas bara när klockan inte är synkad. Falsk bash loggar argv."""
    fake_bash = app_env.phones.dir / "bash"
    fake_bash.write_text(f'#!/bin/sh\necho "$@" >> "{app_env.phones.state}/bash.log"\nexit 4\n')
    fake_bash.chmod(0o755)
    for synced in (True, False):
        dagag_env.timesync.write_text("1") if synced else dagag_env.timesync.unlink(missing_ok=True)
        assert check(app_env.client, anonymize=synced).status_code == 202
        wait_idle(app_env.client)
    first, second = (app_env.phones.state / "bash.log").read_text().splitlines()
    script = str(dagag_env.dubar / "phone" / "dubar-phone.sh")
    assert first.startswith(f"{script} --lang sv --no-open --json-only --out {dagag_env.data}/tmp/phone-")
    assert "--anonymize" in first and "--host-time-unknown" not in first
    assert "--host-time-unknown" in second and "--anonymize" not in second
    assert f"--adb {app_env.phones.dir}/adb" in first


def test_check_cleans_up_temp_dir(app_env, dagag_env):
    app_env.phones.android_ready()
    check(app_env.client)
    wait_idle(app_env.client)
    assert list((dagag_env.data / "tmp").glob("phone-*")) == []


def test_check_bad_results_json_is_an_error(app_env):
    fake_bash = app_env.phones.dir / "bash"
    fake_bash.write_text('#!/bin/sh\nout=""\nwhile [ $# -gt 0 ]; do [ "$1" = --out ] && out="$2"; shift; done\n'
                         'mkdir -p "$out/x" && echo \'{"tool": "NOPE"}\' > "$out/x/results.json"\nexit 0\n')
    fake_bash.chmod(0o755)
    check(app_env.client)
    body = wait_idle(app_env.client)
    assert body["error"] == "bad_results" and runs() == [] and app_env.seen[-1] == "phone_idle"


def test_check_timeout_is_an_error(app_env, monkeypatch):
    monkeypatch.setattr(safe_exec, "PHONE_CHECK_TIMEOUT_S", 1)
    fake_bash = app_env.phones.dir / "bash"
    fake_bash.write_text("#!/bin/sh\nsleep 30\n")
    fake_bash.chmod(0o755)
    check(app_env.client)
    body = wait_idle(app_env.client)
    assert body["error"] == "timeout" and runs() == []


def test_check_unavailable_without_script_or_schema(app_env, dagag_env):
    (dagag_env.dubar / "phone" / "dubar-phone.sh").unlink()
    assert check(app_env.client).status_code == 503
    assert app_env.client.get("/pc/phone/status").get_json()["script"] is False
    assert app_env.seen == []
    shutil.copy(Path(__file__).parent / "fixtures/dubar/phone/dubar-phone.sh", dagag_env.dubar / "phone" / "dubar-phone.sh")
    (dagag_env.dubar / "docs" / "results.schema.json").unlink()
    assert check(app_env.client).status_code == 503


def test_run_is_only_visible_to_the_client_that_started_it(app_env):
    app_env.phones.android_ready()
    check(app_env.client)
    body = wait_idle(app_env.client)
    other = app_env.app.test_client()
    other.environ_base["REMOTE_ADDR"] = "169.254.99.99"
    assert "run_id" not in other.get("/pc/phone/status").get_json()
    assert other.get(f"/pc/runs/{body['run_id']}.json").status_code == 404


def test_phone_runs_are_not_in_the_computer_history(app_env):
    app_env.phones.android_ready()
    check(app_env.client)
    wait_idle(app_env.client)
    assert app_env.client.get("/pc/datorer.json").get_json() == {"computers": []}


# --- ett i taget ------------------------------------------------------------------------------------

def test_only_one_check_at_a_time(app_env, monkeypatch):
    app_env.phones.android_ready()
    app_env.phones.ios(UDID)
    gate, entered = threading.Event(), threading.Event()
    real = tools.run_script

    def slow(*a, **kw):
        entered.set()
        gate.wait(30)
        return real(*a, **kw)

    monkeypatch.setattr(tools, "run_script", slow)
    assert check(app_env.client).status_code == 202
    assert entered.wait(10)
    before = len(app_env.phones.calls())
    status = app_env.client.get("/pc/phone/status").get_json()
    assert status["running"] is True and status["devices"] == []
    assert len(app_env.phones.calls()) == before  # adb rörs inte under en kollning
    assert check(app_env.client).status_code == 409
    assert app_env.client.post("/pc/phone/pair", json={"index": 1}, headers=H).status_code == 409
    gate.set()
    wait_idle(app_env.client)
    assert len(runs()) == 1
    assert check(app_env.client).status_code == 202  # låset är fritt igen
    wait_idle(app_env.client)
    assert len(runs()) == 2


def test_lock_is_released_after_a_crash(app_env, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("boom")

    real = tools.run_script
    monkeypatch.setattr(tools, "run_script", boom)
    check(app_env.client)
    assert wait_idle(app_env.client)["error"] == "failed"
    monkeypatch.setattr(tools, "run_script", real)
    assert check(app_env.client).status_code == 202
    wait_idle(app_env.client)


# --- ihopparning ------------------------------------------------------------------------------------

@pytest.mark.parametrize("body", [{}, {"index": 0}, {"index": -1}, {"index": "1"}, {"index": True}, {"index": 1.0},
                                  {"index": 99}, {"index": 1, "udid": UDID}, {"udid": UDID}, [], 5])
def test_pair_needs_a_valid_index(app_env, body):
    app_env.phones.ios(UDID)
    app_env.phones.set("pair_ok")
    assert app_env.client.post("/pc/phone/pair", json=body, headers=H).status_code == 400
    assert not any(c.endswith(" pair") for c in app_env.phones.calls())


def test_pair_refuses_android_and_already_paired(app_env):
    app_env.phones.adb(f"{SERIAL} device usb:1-1")
    app_env.phones.ios(UDID)
    app_env.phones.set("pair_ok")
    assert app_env.client.post("/pc/phone/pair", json={"index": 1}, headers=H).status_code == 400  # Android
    app_env.phones.set("paired")
    assert app_env.client.post("/pc/phone/pair", json={"index": 2}, headers=H).status_code == 400  # redan ihopparad
    assert not any(c.endswith(" pair") for c in app_env.phones.calls())


def test_pair_runs_only_on_click_and_reports_result(app_env):
    app_env.phones.ios(UDID)
    app_env.client.get("/pc/phone/status")
    app_env.client.post("/pc/phone/check", json={"lang": "sv"}, headers={})  # 403
    assert not any(c.endswith(" pair") for c in app_env.phones.calls())
    # personen har inte tryckt Lita på än: verktyget misslyckas
    resp = app_env.client.post("/pc/phone/pair", json={"index": 1}, headers=H)
    assert resp.status_code == 200 and resp.get_json() == {"paired": False, "state": "not_paired"}
    app_env.phones.set("pair_ok")
    resp = app_env.client.post("/pc/phone/pair", json={"index": 1}, headers=H)
    assert resp.get_json() == {"paired": True, "state": "ready"}
    assert UDID not in resp.get_data(as_text=True)
    assert f"idevicepair -u {UDID} pair" in app_env.phones.calls()
    assert app_env.client.get("/pc/phone/status").get_json()["devices"][0]["state"] == "ready"


def test_pair_is_audited_without_identifiers(app_env):
    app_env.phones.ios(UDID)
    app_env.phones.set("pair_ok")
    app_env.client.post("/pc/phone/pair", json={"index": 1}, headers=H)
    conn = db.connect()
    db.init(conn)
    rows = [tuple(r) for r in conn.execute("SELECT action, details FROM audit_log WHERE action = 'phone.pair'")]
    conn.close()
    assert len(rows) == 1 and UDID not in rows[0][1] and json.loads(rows[0][1]) == {"index": 1, "paired": True}


# --- integritet --------------------------------------------------------------------------------------

def test_no_serial_or_udid_anywhere_on_disk(app_env, dagag_env):
    app_env.phones.android_ready()
    app_env.client.get("/pc/phone/status")
    check(app_env.client)
    wait_idle(app_env.client)
    app_env.phones.android_ready()
    app_env.phones.adb()
    app_env.phones.ios(UDID)
    app_env.client.get("/pc/phone/status")
    app_env.phones.set("pair_ok")
    app_env.svc._cache = None
    app_env.client.post("/pc/phone/pair", json={"index": 1}, headers=H)
    check(app_env.client)
    wait_idle(app_env.client)
    assert len(runs()) == 2
    needles = [SERIAL.encode(), UDID.encode(), b"Pixel_8 device", b"usb:1-1"]
    scanned = 0
    for p in dagag_env.data.rglob("*"):
        if p.is_file():
            scanned += 1
            blob = p.read_bytes()
            for n in needles:
                assert n not in blob, f"{n!r} i {p}"
    assert scanned >= 3
    conn = db.connect()
    dump = "\n".join(conn.iterdump())
    conn.close()
    assert SERIAL not in dump and UDID not in dump
    for p in dagag_env.run.rglob("*"):
        if p.is_file():
            assert UDID.encode() not in p.read_bytes()


def test_script_phone_report_says_nothing_about_serial(app_env):
    app_env.phones.android_ready()
    check(app_env.client)
    body = wait_idle(app_env.client)
    raw = app_env.client.get(f"/pc/runs/{body['run_id']}/results.json").get_data(as_text=True)
    assert SERIAL not in raw


# --- safe_exec (telefondelen) ---------------------------------------------------------------------------

def test_safe_exec_refuses_unknown_tool_and_bad_udid(phones):
    assert safe_exec._phone_run("rm", ["-rf", "/"], 5).error.startswith("validation")
    for bad in ("", "short", "x" * 30, UDID + ";id", "-" + UDID[1:], UDID + "\n", None, 5):
        assert safe_exec.idevicepair_pair(bad).error.startswith("validation")
        assert safe_exec.idevicepair_validate(bad).error.startswith("validation")
    assert phones.calls() == []


def test_safe_exec_environment_has_adb_home(phones, dagag_env):
    env = safe_exec._phone_env()
    assert env["HOME"] == str(dagag_env.data / "adb") and (dagag_env.data / "adb").is_dir()
    assert oct((dagag_env.data / "adb").stat().st_mode & 0o777) == "0o700"
    assert set(env) == {"PATH", "HOME", "LANG", "LC_ALL", "NO_OPEN"}


def test_safe_exec_phone_tool_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("DAGAG_PHONE_TOOL_PATH", str(tmp_path))
    res = safe_exec.adb_devices()
    assert not res.ok and res.error.startswith("unavailable")
    assert tools.detect_tools() == {"adb": False, "ios": False} and tools.list_android() == [] and tools.list_ios() == []


# --- installation ------------------------------------------------------------------------------------

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def test_udev_rule_gives_group_dagag_usb_access_to_known_vendors():
    text = (DEPLOY / "51-dagag-android.rules").read_text()
    active = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    vendors = re.findall(r'ATTR\{idVendor\}=="([0-9a-f]{4})", GROUP="dagag", MODE="0660"', "\n".join(active))
    assert vendors == ["18d1", "04e8", "2a70", "2717", "22b8", "0fce", "1004", "12d1", "2b0e"]
    assert 'SUBSYSTEM!="usb", GOTO' in text and "MODE=\"0666\"" not in text


def test_web_service_lets_the_phone_tools_reach_usb_without_dropping_hardening():
    text = "\n".join(ln for ln in (DEPLOY / "dagag-web.service").read_text().splitlines() if not ln.lstrip().startswith("#"))
    assert "BindPaths=-/dev/bus/usb" in text and "DeviceAllow=char-usb_device rw" in text
    assert "PrivateDevices=yes" in text and "CapabilityBoundingSet=" in text and "SupplementaryGroups" not in text


def test_install_documents_the_phone_mode():
    text = (DEPLOY / "INSTALL.md").read_text()
    assert "## Telefonläget" in text
    for needle in ("sudo apt install adb libimobiledevice-utils usbmuxd", "51-dagag-android.rules", "/var/lib/dagag/adb", "usbmuxd"):
        assert needle in text


def test_hooks_show_running_then_clear_override(dagag_env):
    from dagag.field import override
    from dagag.pc import hooks

    hooks.on_state("phone_running")
    assert override.read() == {"mode": "running", "until": None}
    hooks.on_result("DEGRADED")
    assert override.read()["mode"] == "degraded"
    hooks.on_state("phone_running")
    hooks.on_state("phone_idle")
    assert override.read() is None

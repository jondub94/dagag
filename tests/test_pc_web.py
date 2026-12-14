import copy
import io
import json
import zipfile
from datetime import datetime

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag import paths
from dagag.core import db

H = {"X-Dagag": "1"}


def start(pc, **over):
    body = {"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv"}
    body.update(over)
    return pc.post("/pc/start", json=body, headers=H)


def upload(pc, token, results, summary="Sammanfattning från DUBAR", **kw):
    return pc.post("/pc/upload", json={"results": results, "summary": summary},
                   headers={"X-Dagag-Token": token}, **kw)


def runs(conn_fn=db.connect):
    conn = conn_fn()
    db.init(conn)
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM runs ORDER BY id")]
    finally:
        conn.close()


# --- info och statiska filer -------------------------------------------------------------------------

def test_info(pc):
    resp = pc.get("/pc/info", headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/130.0 Safari/537.36 Edg/130.0",
        "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.8"})
    assert resp.status_code == 200
    assert resp.get_json() == {"lang": "sv", "os": "windows", "browser": "edge", "box_ip": PC_BOX_IP,
                               "client_ip": PC_CLIENT_IP, "link": {"speed_mbps": 100, "duplex": "full"},
                               "dubar_version": "1.8.0", "fixar": True, "version": resp.get_json()["version"]}


@pytest.mark.parametrize("ua,os_name,browser", [
    ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/17.0 Safari/605.1.15", "mac", "safari"),
    ("Mozilla/5.0 (X11; Linux x86_64; rv:130.0) Gecko/20100101 Firefox/130.0", "linux", "firefox"),
    ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36", "linux", "chrome"),
    ("curl/8.0", "windows", "other"),
    ("", "windows", "other"),
])
def test_info_user_agents(pc, ua, os_name, browser):
    data = pc.get("/pc/info", headers={"User-Agent": ua}).get_json()
    assert (data["os"], data["browser"]) == (os_name, browser)


@pytest.mark.parametrize("al,lang", [("sv", "sv"), ("sv-SE", "sv"), ("en-US,sv;q=0.8", "en"), ("", "en"), ("de", "en")])
def test_info_language(pc, al, lang):
    assert pc.get("/pc/info", headers={"Accept-Language": al}).get_json()["lang"] == lang


def test_static_files(pc):
    resp = pc.get("/pc")
    assert resp.status_code == 200 and b"<title>pc</title>" in resp.data and resp.mimetype == "text/html"
    assert pc.get("/pc/").status_code == 200
    css = pc.get("/pc/static/pc.css")
    assert css.status_code == 200 and css.mimetype == "text/css"
    assert pc.get("/pc/static/missing.js").status_code == 404


@pytest.mark.parametrize("url", [
    "/pc/static/../secret.txt", "/pc/static/..%2fsecret.txt", "/pc/static/%2e%2e/secret.txt",
    "/pc/static/..%2f..%2f..%2fetc%2fpasswd", "/pc/static//etc/passwd", "/pc/static/..\\secret.txt",
    "/pc/static/sub/../../secret.txt",
])
def test_static_traversal_refused(pc, url):
    resp = pc.get(url, follow_redirects=True)  # // slås ihop med en omdirigering till en säker adress
    assert resp.status_code == 404 and b"hemligt" not in resp.data


def test_real_static_dir_serves_existing_assets(pc_dubar):
    from dagag.pc.conditions import BoxState
    from dagag.web.app import create_app

    client = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP), port=8080).test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    assert client.get("/pc/static/vt323.woff2").status_code == 200
    assert client.get("/pc/static/img/dagag-happy.png").status_code == 200


def test_security_headers(pc):
    resp = pc.get("/pc/info")
    assert resp.headers["X-Content-Type-Options"] == "nosniff" and resp.headers["Cache-Control"] == "no-store"


# --- /pc/start ----------------------------------------------------------------------------------------

def test_start_requires_x_dagag_header(pc):
    for headers in ({}, {"X-Dagag": "0"}, {"X-Dagag": "true"}):
        resp = pc.post("/pc/start", json={"os": "windows", "symptoms": ["all"]}, headers=headers)
        assert resp.status_code == 403
    assert pc_tokens(pc) == 0


def pc_tokens(pc):
    return len(pc.application.extensions["dagag_pc_tokens"]._tokens)


@pytest.mark.parametrize("over", [
    {"os": "amiga"}, {"symptoms": ["bad"]}, {"symptoms": []}, {"start": "yesterday-ish"}, {"start": "2026-02-30"},
    {"lang": "de"},
])
def test_start_rejects_bad_input(pc, over):
    resp = start(pc, **over)
    assert resp.status_code == 400 and resp.get_json()["error"]
    assert pc_tokens(pc) == 0


def test_start_rejects_non_json_and_big_bodies(pc):
    assert pc.post("/pc/start", data="os=windows", headers=H).status_code == 400
    assert pc.post("/pc/start", data="{nej", headers={**H, "Content-Type": "application/json"}).status_code == 400
    assert pc.post("/pc/start", data=b"{" + b" " * 5000 + b"}",
                   headers={**H, "Content-Type": "application/json"}).status_code == 413
    assert pc_tokens(pc) == 0


def test_start_windows(pc, pc_app):
    resp = start(pc)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["os"] == "windows" and data["expires_in"] == 1800 and "command" not in data
    assert data["download_url"] == f"/pc/start/{data['token']}/dagag-start.cmd"
    assert pc_app.hooks == ["waiting"]


@pytest.mark.parametrize("os_name", ["mac", "linux"])
def test_start_unix(pc, os_name):
    data = start(pc, os=os_name).get_json()
    assert data["command"] == f"curl -fsS http://{PC_BOX_IP}:8080/pc/start/{data['token']}/dagag-start.sh | bash"
    assert "download_url" not in data


def test_start_uses_ttl_setting(pc):
    conn = db.connect()
    db.init(conn)
    db.set_setting(conn, "pc_token_ttl_s", "120")
    conn.close()
    assert start(pc).get_json()["expires_in"] == 120


# --- startfiler --------------------------------------------------------------------------------------------

def test_cmd_download(pc):
    data = start(pc, symptoms=["audio", "network"], start="week", lang="en").get_json()
    resp = pc.get(data["download_url"])
    assert resp.status_code == 200
    assert resp.headers["Content-Disposition"] == 'attachment; filename="dagag-start.cmd"'
    raw = resp.data
    assert b"\r\n" in raw and b"\n" not in raw.replace(b"\r\n", b"")
    text = raw.decode("utf-8")
    assert data["token"] in text and PC_BOX_IP in text and "Symptom = 'audio,network'" in text
    assert "Lang = 'en'" in text and "AddDays(-7)" in text
    # filen kan hämtas igen tills token används
    assert pc.get(data["download_url"]).status_code == 200


def test_sh_download(pc):
    data = start(pc, os="linux", symptoms=["slow"], start="2026-11-20").get_json()
    resp = pc.get(f"/pc/start/{data['token']}/dagag-start.sh")
    assert resp.status_code == 200 and "attachment" not in resp.headers.get("Content-Disposition", "")
    text = resp.get_data(as_text=True)
    assert text.startswith("#!/bin/bash") and data["token"] in text and "SD='2026-11-20'" in text


def test_start_file_404s(pc):
    win = start(pc).get_json()
    lin = start(pc, os="linux").get_json()
    assert pc.get("/pc/start/" + "A" * 43 + "/dagag-start.cmd").status_code == 404
    assert pc.get("/pc/start/short/dagag-start.cmd").status_code == 404
    assert pc.get(f"/pc/start/{win['token']}/dagag-start.sh").status_code == 404  # fel OS
    assert pc.get(f"/pc/start/{lin['token']}/dagag-start.cmd").status_code == 404


def test_start_file_404_after_expiry(pc, clock):
    data = start(pc).get_json()
    clock.now += 1801
    assert pc.get(data["download_url"]).status_code == 404
    assert pc.get(f"/pc/status?token={data['token']}").get_json() == {"state": "expired", "run_id": None}


# --- bundle och status ----------------------------------------------------------------------------------------

def test_bundle_marks_running(pc, pc_app):
    token = start(pc).get_json()["token"]
    assert pc.get(f"/pc/status?token={token}").get_json() == {"state": "waiting", "run_id": None}
    resp = pc.get(f"/pc/bundle/{token}.zip")
    assert resp.status_code == 200 and resp.mimetype == "application/zip"
    zf = zipfile.ZipFile(io.BytesIO(resp.data))
    assert sorted(zf.namelist()) == ["LICENSE", "fixar/FIXAR.ps1", "fixar/fixar-library.json", "windows/Dubar.ps1"]
    assert pc.get(f"/pc/status?token={token}").get_json() == {"state": "running", "run_id": None}
    assert pc.get(f"/pc/bundle/{token}.zip").status_code == 200  # flera gånger går bra
    assert pc_app.hooks == ["waiting", "running"]


def test_bundle_per_os(pc):
    token = start(pc, os="mac").get_json()["token"]
    zf = zipfile.ZipFile(io.BytesIO(pc.get(f"/pc/bundle/{token}.zip").data))
    assert "mac-linux/dubar.sh" in zf.namelist()
    assert zf.getinfo("mac-linux/dubar.sh").external_attr >> 16 & 0o111


@pytest.mark.parametrize("name", ["nope.zip", "x", "../x.zip", "A" * 43 + ".zip", "A" * 43])
def test_bundle_bad_token(pc, name):
    assert pc.get(f"/pc/bundle/{name}").status_code == 404


def test_bundle_without_dubar_is_503(pc, dagag_env):
    token = start(pc).get_json()["token"]
    (dagag_env.dubar / "windows" / "Dubar.ps1").unlink()
    assert pc.get(f"/pc/bundle/{token}.zip").status_code == 503


def test_status_unknown_token(pc):
    for url in ("/pc/status", "/pc/status?token=", "/pc/status?token=zzz"):
        assert pc.get(url).get_json() == {"state": "expired", "run_id": None}


# --- uppladdning ----------------------------------------------------------------------------------------

def test_upload_requires_valid_token(pc, pc_demo):
    assert upload(pc, "x" * 43, pc_demo).status_code == 403
    assert pc.post("/pc/upload", json={"results": pc_demo}).status_code == 403
    assert upload(pc, "", pc_demo).status_code == 403
    assert runs() == []


def test_upload_valid(pc, pc_app, pc_demo):
    token = start(pc).get_json()["token"]
    pc.get(f"/pc/bundle/{token}.zip")
    resp = upload(pc, token, pc_demo)
    assert resp.status_code == 200
    run_id = resp.get_json()["run_id"]
    assert isinstance(run_id, int)
    assert pc.get(f"/pc/status?token={token}").get_json() == {"state": "done", "run_id": run_id}
    assert pc_app.hooks == ["waiting", "running", "done"]

    (row,) = runs()
    assert (row["type"], row["trigger"], row["target"], row["overall"]) == ("pc", "pc", "DEMO-PC01", "FAILED")
    assert row["id"] == run_id and row["ip"] == PC_BOX_IP
    stored = json.loads(row["result_json"])
    assert stored["pc"]["client_ip"] == PC_CLIENT_IP and stored["pc"]["results"]["tool"] == "DUBAR"
    assert stored["boot_id"] == row["boot_id"] == "00000000-0000-0000-0000-000000000000"


def test_upload_writes_report_files(pc, pc_demo):
    token = start(pc).get_json()["token"]
    run_id = upload(pc, token, pc_demo, summary="Rad 1\nRad 2").get_json()["run_id"]
    files = sorted(p.name for p in paths.reports_dir().iterdir())
    assert [f.split("-")[1] for f in files] == [f"{run_id:06d}"] * 2 and files[0].endswith(".json")
    txt = next(p for p in paths.reports_dir().iterdir() if p.suffix == ".txt").read_text(encoding="utf-8")
    assert txt.startswith("D.A.G.A.G. DIAGNOSRAPPORT") and "Diagnostyp:" in txt and "TESTER" not in txt
    assert "SAMMANFATTNING FRÅN D.U.B.A.R." in txt and "Rad 1\nRad 2" in txt and "DEMO-PC01" in txt


@pytest.mark.parametrize("dubar,dagag", [("OK", "OK"), ("Warning", "DEGRADED"), ("Error", "FAILED")])
def test_overall_mapping(pc, pc_demo, dubar, dagag):
    pc_demo["overall"] = dubar
    upload(pc, start(pc).get_json()["token"], pc_demo)
    assert runs()[0]["overall"] == dagag


def test_upload_token_is_single_use(pc, pc_demo):
    token = start(pc).get_json()["token"]
    assert upload(pc, token, pc_demo).status_code == 200
    assert upload(pc, token, pc_demo).status_code == 403
    assert len(runs()) == 1
    assert pc.get(f"/pc/bundle/{token}.zip").status_code == 404


def test_upload_too_large_is_413_and_token_survives(pc, pc_demo):
    conn = db.connect()
    db.init(conn)
    db.set_setting(conn, "pc_max_upload_kb", "64")
    conn.close()
    token = start(pc).get_json()["token"]
    big = copy.deepcopy(pc_demo)
    big["findings"][0]["text"] = "x" * (70 * 1024)
    resp = upload(pc, token, big)
    assert resp.status_code == 413 and runs() == []
    assert upload(pc, token, pc_demo).status_code == 200  # den lilla går (demon är ~18 KB)


def test_upload_chunked_without_length_is_limited(pc, pc_demo):
    conn = db.connect()
    db.init(conn)
    db.set_setting(conn, "pc_max_upload_kb", "64")
    conn.close()
    token = start(pc).get_json()["token"]
    big = json.dumps({"results": pc_demo, "summary": "y" * (80 * 1024)}).encode()
    resp = pc.post("/pc/upload", data=io.BytesIO(big), headers={"X-Dagag-Token": token, "Content-Type": "application/json"},
                   environ_overrides={"CONTENT_LENGTH": "", "HTTP_TRANSFER_ENCODING": "chunked",
                                           "wsgi.input_terminated": True})
    assert resp.status_code == 413


@pytest.mark.parametrize("body,ctype", [
    (b"{nej", "application/json"), (b"\xff\xfe", "application/json"), (b"[]", "application/json"),
    (b'{"summary": "x"}', "application/json"), (b'{"results": []}', "application/json"),
    (b'{"results": {}, "summary": 5}', "application/json"), (b'{"results": {}}', "text/plain"),
])
def test_upload_invalid_json_is_400(pc, body, ctype):
    token = start(pc).get_json()["token"]
    resp = pc.post("/pc/upload", data=body, headers={"X-Dagag-Token": token, "Content-Type": ctype})
    assert resp.status_code == 400 and resp.get_json()["error"]
    assert runs() == []


def test_upload_schema_error_is_400_with_one_line_and_token_survives(pc, pc_demo):
    token = start(pc).get_json()["token"]
    bad = copy.deepcopy(pc_demo)
    bad["tool"] = "SOMETHING"
    resp = upload(pc, token, bad)
    assert resp.status_code == 400
    assert "tool" in resp.get_json()["error"] and "\n" not in resp.get_json()["error"]
    assert pc.get(f"/pc/status?token={token}").get_json()["state"] == "waiting"
    assert upload(pc, token, pc_demo).status_code == 200
    del bad["findings"]
    assert upload(pc, start(pc).get_json()["token"], bad).status_code == 400


def test_upload_without_schema_is_503(pc, pc_demo, dagag_env):
    token = start(pc).get_json()["token"]
    (dagag_env.dubar / "docs" / "results.schema.json").unlink()
    assert upload(pc, token, pc_demo).status_code == 503
    assert pc.get(f"/pc/status?token={token}").get_json()["state"] == "waiting"


def test_upload_save_failure_is_500_and_token_survives(pc, pc_demo, monkeypatch):
    from dagag.pc import store

    token = start(pc).get_json()["token"]
    real = store.retention.save_run

    def broken(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(store.retention, "save_run", broken)
    assert upload(pc, token, pc_demo).status_code == 500
    monkeypatch.setattr(store.retention, "save_run", real)
    assert upload(pc, token, pc_demo).status_code == 200


def test_hostile_strings_are_sanitized(pc, pc_demo):
    pc_demo["computer"] = "PC\x1b]0;pwn\x07\x1b[2J01"
    pc_demo["findings"][0]["title"] = "T\x1b[31mitel\x00"
    pc_demo["findings"][0]["text"] = "ett\ntvå\x1b[1;1H<script>alert(1)</script>"
    pc_demo["facts"]["User"] = "\x9bevil\x7f"
    token = start(pc).get_json()["token"]
    run_id = upload(pc, token, pc_demo, summary="sam\x1b[0mmanfattning\x07\nrad 2").get_json()["run_id"]

    body = pc.get(f"/pc/runs/{run_id}.json").get_json()
    assert body["results"]["computer"] == "PC]0;pwn[2J01"
    assert body["results"]["findings"][0]["title"] == "T[31mitel"
    assert body["results"]["findings"][0]["text"].startswith("ett\ntvå[1;1H<script>")  # texten är data, inte HTML
    assert body["results"]["facts"]["User"] == "evil"
    for url in (f"/pc/runs/{run_id}.json", f"/pc/runs/{run_id}/results.json", f"/pc/runs/{run_id}/sammanfattning.txt"):
        raw = pc.get(url).data.decode("utf-8")
        assert "\x1b" not in raw and "\x07" not in raw and "\x00" not in raw and "\x9b" not in raw
    assert "sam[0mmanfattning\nrad 2" in pc.get(f"/pc/runs/{run_id}/sammanfattning.txt").get_data(as_text=True)
    assert "\x1b" not in runs()[0]["result_json"] and "\\u001b" not in runs()[0]["result_json"]
    assert runs()[0]["target"] == "PC]0;pwn[2J01"


# --- körningar och åtkomstregeln ----------------------------------------------------------------------------

@pytest.fixture
def uploaded(pc, pc_demo):
    return upload(pc, start(pc).get_json()["token"], pc_demo).get_json()["run_id"]


def test_run_json(pc, pc_demo, uploaded):
    resp = pc.get(f"/pc/runs/{uploaded}.json")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["run_id"] == uploaded and data["overall"] == "FAILED"
    assert datetime.fromisoformat(data["created"]).tzinfo is not None
    assert data["results"]["computer"] == "DEMO-PC01" and data["results"]["findings"] == pc_demo["findings"]
    assert data["cable"] == {"speed_mbps": 100, "duplex": "full", "client_ip": PC_CLIENT_IP, "box_ip": PC_BOX_IP}


def test_run_downloads(pc, pc_demo, uploaded):
    txt = pc.get(f"/pc/runs/{uploaded}/sammanfattning.txt")
    assert txt.status_code == 200 and "attachment" in txt.headers["Content-Disposition"]
    assert "Sammanfattning från DUBAR" in txt.get_data(as_text=True)
    res = pc.get(f"/pc/runs/{uploaded}/results.json")
    assert res.status_code == 200 and "results.json" in res.headers["Content-Disposition"]
    assert json.loads(res.data) == pc_demo


def test_other_client_cannot_read_run(pc_app, pc, uploaded):
    other = pc_app.test_client()
    other.environ_base["REMOTE_ADDR"] = "169.254.99.99"
    for url in (f"/pc/runs/{uploaded}.json", f"/pc/runs/{uploaded}/results.json",
                f"/pc/runs/{uploaded}/sammanfattning.txt"):
        assert other.get(url).status_code == 404
        assert pc.get(url).status_code == 200


def test_run_from_earlier_boot_is_hidden(pc, uploaded, dagag_env):
    dagag_env.boot_id.write_text("11111111-1111-1111-1111-111111111111\n")
    assert pc.get(f"/pc/runs/{uploaded}.json").status_code == 404


def test_other_run_types_and_missing_ids_are_404(pc, uploaded):
    from dagag.reports import retention

    assert pc.get("/pc/runs/999.json").status_code == 404
    assert pc.get("/pc/runs/abc.json").status_code == 404
    conn = db.connect()
    conn.execute("UPDATE runs SET result_json = json_set(result_json, '$.type', 'network'), type = 'network' WHERE id = ?",
                 (uploaded,))
    conn.commit()
    conn.close()
    assert pc.get(f"/pc/runs/{uploaded}.json").status_code == 404
    assert retention is not None


def test_start_is_audited_without_token(pc):
    token = start(pc).get_json()["token"]
    conn = db.connect()
    rows = [dict(r) for r in conn.execute("SELECT action, details FROM audit_log WHERE action = 'pc.start'")]
    conn.close()
    assert len(rows) == 1 and token not in rows[0]["details"]


def test_default_hooks_are_called_without_injection(pc_dubar, clock, monkeypatch):
    from dagag.pc import hooks
    from dagag.pc.conditions import BoxState
    from dagag.web.app import create_app

    seen = []
    monkeypatch.setattr(hooks, "on_state", seen.append)
    client = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP), clock=clock, port=8080).test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    client.post("/pc/start", json={"os": "windows", "symptoms": ["all"]}, headers=H)
    assert seen == ["waiting"]

"""Poseditorns routes (/poser, /poser/data, /poser/save) och ändrade bilder under /pc/static/img."""

from __future__ import annotations

import json

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.core import db
from dagag.mascot import ansi, build, overrides
from dagag.mascot.poses import POSE_NAMES
from dagag.pc.conditions import BoxState
from dagag.web.app import create_app
from test_poser_overrides import decode_png, edited_rle

H = {"X-Dagag": "1"}


def make_client(tmp_path, ok=True, with_index=True):
    static, poser = tmp_path / "static-pc", tmp_path / "static-poser"
    for d in (static, poser):
        d.mkdir(exist_ok=True)
    (static / "index.html").write_text("pc", encoding="utf-8")
    (static / "img").mkdir(exist_ok=True)
    (static / "img" / "dagag-happy.png").write_bytes(b"PACKAGED-HAPPY")
    if with_index:
        (poser / "index.html").write_text("<!doctype html><title>poser</title>", encoding="utf-8")
        (poser / "poser.js").write_text("//js", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("hemligt", encoding="utf-8")
    app = create_app(conditions=lambda addr: BoxState(ok, PC_BOX_IP, 100, "full") if ok else BoxState(False),
                     port=8080, static_dir=static, poser_dir=poser, on_state=lambda s: None)
    app.testing = True
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    return client


@pytest.fixture
def poser(tmp_path):
    return make_client(tmp_path)


def save(client, **body):
    return client.post("/poser/save", json=body, headers=H)


# --- villkor ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("method,url", [
    ("get", "/poser"), ("get", "/poser/"), ("get", "/poser/static/poser.js"), ("get", "/poser/data"),
    ("post", "/poser/save"), ("get", "/pc/static/img/dagag-happy.png"),
])
def test_404_when_conditions_not_met(tmp_path, method, url):
    client = make_client(tmp_path, ok=False)
    resp = getattr(client, method)(url, headers=H)
    assert resp.status_code == 404
    assert not (overrides.poses_dir()).exists()


def test_post_with_conditions_false_does_not_write(tmp_path):
    client = make_client(tmp_path, ok=False)
    assert save(client, name="happy", rle=edited_rle()).status_code == 404
    assert not overrides.poses_dir().exists()


# --- sidan och statiska filer ----------------------------------------------------------------------

def test_index_and_static(poser):
    for url in ("/poser", "/poser/"):
        r = poser.get(url)
        assert r.status_code == 200 and b"<title>poser</title>" in r.data and r.mimetype == "text/html"
        assert r.headers["Cache-Control"] == "no-cache"
    js = poser.get("/poser/static/poser.js")
    assert js.status_code == 200 and js.headers["Cache-Control"] == "no-cache"
    assert poser.get("/poser/static/missing.js").status_code == 404


def test_missing_index_is_404(tmp_path):
    assert make_client(tmp_path, with_index=False).get("/poser").status_code == 404


@pytest.mark.parametrize("url", [
    "/poser/static/../secret.txt", "/poser/static/..%2fsecret.txt", "/poser/static/%2e%2e/secret.txt",
    "/poser/static//etc/passwd", "/poser/static/sub/../../secret.txt",
])
def test_static_traversal_refused(poser, url):
    resp = poser.get(url, follow_redirects=True)
    assert resp.status_code == 404 and b"hemligt" not in resp.data


def test_real_poser_dir_is_default(tmp_path):
    app = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP), port=8080)
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    assert client.get("/poser").status_code in (200, 404)  # filen skrivs av frontend-arbetet


# --- /poser/data -----------------------------------------------------------------------------------

def test_data_shape(poser):
    r = poser.get("/poser/data")
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
    d = r.get_json()
    assert d["w"] == 200 and d["h"] == 150 and d["palette"][0] == [2, 12, 4] and len(d["palette"]) == 6
    assert [p["name"] for p in d["poses"]] == list(POSE_NAMES)
    for p in d["poses"]:
        assert p["edited"] is False and p["rle"] == p["original"] and sum(p["rle"][1::2]) == 30000


# --- /poser/save -----------------------------------------------------------------------------------

def test_save_then_data_then_reset(poser, dagag_env):
    rle = edited_rle()
    r = save(poser, name="happy", rle=rle)
    assert r.status_code == 200 and r.get_json() == {"ok": True, "name": "happy", "edited": True}
    happy = next(p for p in poser.get("/poser/data").get_json()["poses"] if p["name"] == "happy")
    assert happy["edited"] is True and happy["rle"] == rle and happy["original"] == overrides.original_rle("happy")
    assert ansi.cells("happy") == [[(ansi.frames_data.GLYPHS[b // 36], ansi.frames_data.PALETTE[(b // 6) % 6],
                                     ansi.frames_data.PALETTE[b % 6]) for b in r] for r in build.build_from_rle(rle)]
    assert (dagag_env.data / "poses" / "happy.frame").is_file()
    r = save(poser, name="happy", reset=True)
    assert r.status_code == 200 and r.get_json() == {"ok": True, "name": "happy", "edited": False}
    happy = next(p for p in poser.get("/poser/data").get_json()["poses"] if p["name"] == "happy")
    assert happy["edited"] is False and happy["rle"] == happy["original"]
    assert not list((dagag_env.data / "poses").iterdir())


def test_save_identical_to_original_is_reset(poser):
    save(poser, name="sad", rle=edited_rle())  # sad får happys ändring, men giltig rle: bara kontroll av flödet
    r = save(poser, name="happy", rle=overrides.original_rle("happy"))
    assert r.get_json() == {"ok": True, "name": "happy", "edited": False}
    assert overrides.is_edited("happy") is False


def test_save_is_audited(poser):
    save(poser, name="happy", rle=edited_rle())
    save(poser, name="happy", reset=True)
    conn = db.connect()
    db.init(conn)
    try:
        rows = [(r["source"], r["action"], json.loads(r["details"])) for r in
                conn.execute("SELECT * FROM audit_log WHERE action LIKE 'poser.%' ORDER BY id")]
    finally:
        conn.close()
    assert rows == [("web", "poser.save", {"name": "happy", "edited": True}),
                    ("web", "poser.reset", {"name": "happy", "edited": False})]


@pytest.mark.parametrize("body", [
    {"name": "nope", "rle": [0, 30000]}, {"rle": [0, 30000]}, {"name": 5, "rle": [0, 30000]},
    {"name": "../happy", "rle": [0, 30000]}, {"name": "happy"}, {"name": "happy", "rle": "x"},
    {"name": "happy", "rle": [0, 29999]}, {"name": "happy", "rle": [0, 30001]},
    {"name": "happy", "rle": [0, 30000, 1]}, {"name": "happy", "rle": [6, 30000]},
    {"name": "happy", "rle": [0, 0, 1, 30000]}, {"name": "happy", "rle": [0, 1.5, 1, 29998.5]},
    {"name": "happy", "rle": [0, 30000], "reset": "yes"}, [], "text", 5,
])
def test_bad_input_is_400_and_writes_nothing(poser, dagag_env, body):
    r = poser.post("/poser/save", json=body, headers=H)
    assert r.status_code == 400 and isinstance(r.get_json()["error"], str)
    assert not (dagag_env.data / "poses").exists() or not list((dagag_env.data / "poses").iterdir())


def test_reset_of_unknown_name_is_400(poser):
    assert save(poser, name="nope", reset=True).status_code == 400


def test_not_json_is_400(poser):
    assert poser.post("/poser/save", data="inte json", content_type="application/json", headers=H).status_code == 400
    assert poser.post("/poser/save", data="{}", content_type="text/plain", headers=H).status_code == 400


def test_missing_header_is_403(poser, dagag_env):
    for headers in ({}, {"X-Dagag": "0"}, {"X-Dagag": "true"}):
        r = poser.post("/poser/save", json={"name": "happy", "rle": edited_rle()}, headers=headers)
        assert r.status_code == 403
    assert overrides.is_edited("happy") is False


def test_too_big_is_413(poser):
    big = {"name": "happy", "rle": [0, 1] * 90000}  # > 512 KB
    r = poser.post("/poser/save", json=big, headers=H)
    assert r.status_code == 413 and "error" in r.get_json()
    exactly = poser.post("/poser/save", data=b" " * (512 * 1024 + 1), content_type="application/json", headers=H)
    assert exactly.status_code == 413


def test_realistic_pose_fits_in_limit(poser):
    # en bild med maximalt brus: varannan pixel olika, 30000 körningar blir över gränsen, men en vanlig pose går igenom
    px = [(i // 7 + i // 200) % 6 for i in range(30000)]
    from test_poser_overrides import rle_of

    body = json.dumps({"name": "happy", "rle": rle_of(px)})
    assert len(body) < 64 * 1024
    assert save(poser, name="happy", rle=rle_of(px)).status_code == 200


def test_write_failure_is_500(poser, monkeypatch):
    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(overrides.atomic, "write_text", boom)
    r = save(poser, name="happy", rle=edited_rle())
    assert r.status_code == 500 and r.get_json() == {"error": "kunde inte spara posen"}


# --- ändrade bilder för datorläget -----------------------------------------------------------------

def test_png_route_serves_packaged_then_override_then_packaged(poser):
    r = poser.get("/pc/static/img/dagag-happy.png")
    assert r.status_code == 200 and r.data == b"PACKAGED-HAPPY"
    save(poser, name="happy", rle=edited_rle(5))
    r = poser.get("/pc/static/img/dagag-happy.png")
    assert r.status_code == 200 and r.mimetype == "image/png" and r.headers["Cache-Control"] == "no-cache"
    w, h, rgba = decode_png(r.data)
    assert (w, h) == (200, 150) and rgba[:4] == bytes((184, 255, 192, 255))  # första pixeln blev 5
    assert poser.get("/pc/static/img/dagag-sad.png").status_code == 404  # ingen ändring, ingen fil i test-katalogen
    save(poser, name="happy", reset=True)
    assert poser.get("/pc/static/img/dagag-happy.png").data == b"PACKAGED-HAPPY"


def test_png_route_ignores_unknown_names(poser):
    assert poser.get("/pc/static/img/dagag-nope.png").status_code == 404
    assert poser.get("/pc/static/img/dagag-..%2fsecret.png").status_code == 404


# --- manualen på Pin (/manual) ---------------------------------------------------------

def test_manual_served_with_direct_cable(tmp_path):
    client = make_client(tmp_path)
    for url in ("/manual", "/manual/"):
        resp = client.get(url, headers=H)
        assert resp.status_code == 200
        assert b"D.A.G.A.G." in resp.data and b"micro:bit" in resp.data and b"TELEFON" in resp.data
        assert resp.headers["Cache-Control"] == "no-cache"  # som /pc och /poser: aldrig gammal sida efter uppdatering


def test_manual_404_without_direct_cable(tmp_path):
    client = make_client(tmp_path, ok=False)
    assert client.get("/manual", headers=H).status_code == 404

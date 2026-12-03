"""Spelet Mycel: routes under /spel, rekordet (/spel/highscore) och nodtestet för generatorn."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag import paths
from dagag.pc.conditions import BoxState
from dagag.web.app import SPEL_DIR, create_app

H = {"X-Dagag": "1"}
GOOD = {"levels": 3, "score": 500, "seed": "AB12-cd"}


def make_client(tmp_path, ok=True):
    static = tmp_path / "static-pc"
    static.mkdir(exist_ok=True)
    (static / "index.html").write_text("pc", encoding="utf-8")
    app = create_app(conditions=lambda addr: BoxState(ok, PC_BOX_IP, 100, "full") if ok else BoxState(False),
                     port=8080, static_dir=static, on_state=lambda s: None)
    app.testing = True
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    return client


@pytest.fixture
def spel(tmp_path):
    return make_client(tmp_path)


def hs_file() -> Path:
    return paths.DATA_DIR / "spel" / "highscore.json"


def post(client, body, headers=H, **kw):
    return client.post("/spel/highscore", json=body, headers=headers, **kw)


@pytest.mark.parametrize("method,url", [
    ("get", "/spel"), ("get", "/spel/"), ("get", "/spel/static/spel.js"), ("get", "/spel/static/lumi-walk.png"),
    ("get", "/spel/highscore"), ("post", "/spel/highscore"),
])
def test_404_when_conditions_not_met(tmp_path, method, url):
    client = make_client(tmp_path, ok=False)
    assert getattr(client, method)(url, json=GOOD, headers=H).status_code == 404
    assert not hs_file().exists()


def test_index_and_static(spel):
    for url in ("/spel", "/spel/"):
        r = spel.get(url)
        assert r.status_code == 200 and r.mimetype == "text/html" and "Mycel" in r.get_data(as_text=True)
        assert r.headers["Cache-Control"] == "no-cache"
    for name in ("spel.js", "gen.js", "spel.css"):
        r = spel.get(f"/spel/static/{name}")
        assert r.status_code == 200 and r.headers["Cache-Control"] == "no-cache"
    assert spel.get("/spel/static/missing.js").status_code == 404


def test_lumi_sprite_sheet_served(spel):
    r = spel.get("/spel/static/lumi-walk.png")
    assert r.status_code == 200 and r.mimetype == "image/png" and r.data[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(r.data[16:20], "big") == 768 and int.from_bytes(r.data[20:24], "big") == 108


@pytest.mark.parametrize("url", ["/spel/static/../index.html", "/spel/static/..%2f..%2fapp.py",
                                 "/spel/static/%2e%2e/app.py", "/spel/static//etc/passwd"])
def test_traversal_refused(spel, url):
    r = spel.get(url, follow_redirects=True)
    assert r.status_code in (400, 404) and b"create_app" not in r.data and b"root:" not in r.data


def test_highscore_cache_control_is_no_store(spel):
    assert spel.get("/spel/highscore").headers["Cache-Control"] == "no-store"


def test_highscore_flow(spel):
    assert spel.get("/spel/highscore").get_json() == {"best": None}
    r = post(spel, GOOD)
    assert r.status_code == 200
    best = r.get_json()["best"]
    assert (best["levels"], best["score"], best["seed"]) == (3, 500, "AB12-cd") and best["at"]
    assert hs_file().is_file() and hs_file().parent == paths.DATA_DIR / "spel"
    assert spel.get("/spel/highscore").get_json() == {"best": best}
    worse = post(spel, {"levels": 9, "score": 100, "seed": "ZZ"})
    assert worse.status_code == 200 and worse.get_json()["best"] == best
    assert json.loads(hs_file().read_text("utf-8")) == best
    better = post(spel, {"levels": 4, "score": 501, "seed": "NEW"}).get_json()["best"]
    assert better["score"] == 501 and better["seed"] == "NEW"
    assert not list(hs_file().parent.glob(".*.tmp"))


def test_highscore_corrupt_file_reads_as_null(spel):
    hs_file().parent.mkdir(parents=True)
    hs_file().write_text("{trasig", encoding="utf-8")
    assert spel.get("/spel/highscore").get_json() == {"best": None}
    assert post(spel, GOOD).get_json()["best"]["score"] == 500


@pytest.mark.parametrize("body", [
    {"levels": "3", "score": 5, "seed": "A"}, {"levels": 3.5, "score": 5, "seed": "A"},
    {"levels": True, "score": 5, "seed": "A"}, {"levels": 3, "score": None, "seed": "A"},
    {"levels": 3, "score": 5, "seed": 7}, {"levels": -1, "score": 5, "seed": "A"},
    {"levels": 3, "score": -5, "seed": "A"}, {"levels": 10000, "score": 5, "seed": "A"},
    {"levels": 3, "score": 10_000_001, "seed": "A"}, {"levels": 3, "score": 5, "seed": ""},
    {"levels": 3, "score": 5, "seed": "A" * 25}, {"levels": 3, "score": 5, "seed": "a b"},
    {"levels": 3, "score": 5, "seed": "ä"}, {"levels": 3, "score": 5, "seed": "A\n"},
    {"levels": 3, "score": 5, "seed": "../x"}, {"levels": 3, "score": 5},
    {"levels": 3, "score": 5, "seed": "A", "extra": 1}, [], "text", 5, None,
])
def test_invalid_payloads_rejected(spel, body):
    assert post(spel, body).status_code == 400
    assert not hs_file().exists()


def test_bad_json_and_content_type(spel):
    assert spel.post("/spel/highscore", data="{", content_type="application/json", headers=H).status_code == 400
    assert spel.post("/spel/highscore", data=json.dumps(GOOD), content_type="text/plain", headers=H).status_code == 400
    assert not hs_file().exists()


def test_oversized_body_rejected(spel):
    big = {"levels": 1, "score": 1, "seed": "A", "pad": "x" * 2000}
    assert post(spel, big).status_code == 413  # som poseditorn: för stor kropp ger 413, inget skrivs
    assert not hs_file().exists()


def test_missing_header_rejected(spel):
    assert post(spel, GOOD, headers={}).status_code == 403
    assert post(spel, GOOD, headers={"X-Dagag": "0"}).status_code == 403
    assert not hs_file().exists()


def test_texts_follow_naming_rules():
    for f in SPEL_DIR.glob("*"):
        if f.suffix == ".png":
            continue
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"\bDAGAG\b", text), f"{f.name}: skriv D.A.G.A.G."
        assert not re.search(r"https?://", text), f"{f.name}: inga externa adresser"
    js = (SPEL_DIR / "spel.js").read_text(encoding="utf-8")
    assert "Lumi" in js and "/pc/static/img" not in js  # egen spritesheet, inte maskotens posbilder


def test_wheel_package_data_covers_spel():
    toml = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert "static/**/*.js" in toml and "static/**/*.css" in toml and "static/**/*.html" in toml and "static/**/*.png" in toml
    assert {p.suffix for p in SPEL_DIR.glob("*")} <= {".html", ".js", ".css", ".png"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node saknas")
def test_node_generator_tests():
    script = Path(__file__).resolve().parent / "js" / "test_spel_gen.js"
    r = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr

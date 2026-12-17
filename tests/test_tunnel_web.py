"""SSH-tunneln: klienter från 127.0.0.1/::1 når manualen, G.Y.M., Mycel och poseditorn även när Pin
sitter i ett vanligt nät. Datorläget (/pc) svarar aldrig tunneln, bara /pc/static/ för typsnitt och bilder."""

from __future__ import annotations

import pytest

from dagag.pc.conditions import NOT_OK, is_loopback_client
from dagag.web.app import create_app, tunnel_path_allowed

H = {"X-Dagag": "1", "X-Dagag-Token": "x"}


def client_for(tmp_path, remote, *, tunnel=is_loopback_client):
    static, poser = tmp_path / "static-pc", tmp_path / "static-poser"
    for d in (static, poser):
        d.mkdir(exist_ok=True)
    (static / "index.html").write_text("pc", encoding="utf-8")
    (static / "pc.css").write_text("body{}", encoding="utf-8")
    (poser / "index.html").write_text("<!doctype html><title>poser</title>", encoding="utf-8")
    # NOT_OK = villkoren för direktkabel är inte uppfyllda, som när Pin sitter i routern
    app = create_app(conditions=lambda addr: NOT_OK, tunnel=tunnel, port=8080, lan_public=False,
                     static_dir=static, poser_dir=poser, on_state=lambda s: None)
    app.testing = True
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = remote
    return client


@pytest.mark.parametrize("addr", ["127.0.0.1", "127.0.1.1", "::1"])
def test_is_loopback_client_true(addr):
    assert is_loopback_client(addr)


@pytest.mark.parametrize("addr", ["192.168.1.192", "169.254.200.4", "0.0.0.0", "", None, "not-an-ip", "::ffff:8.8.8.8"])
def test_is_loopback_client_false(addr):
    assert not is_loopback_client(addr)


@pytest.mark.parametrize("path,method,ok", [
    ("/manual", "GET", True), ("/manual/", "GET", True),
    ("/gym/", "GET", True), ("/gym/active", "POST", True),
    ("/spel", "GET", True), ("/spel/highscore", "POST", True),
    ("/poser", "GET", True), ("/poser/save", "POST", True),
    ("/pc/static/vt323.woff2", "GET", True), ("/pc/static/img/dagag-happy.png", "HEAD", True),
    ("/pc/static/pc.css", "POST", False),
    ("/pc", "GET", False), ("/pc/", "GET", False), ("/pc/info", "GET", False), ("/pc/start", "POST", False),
    ("/pc/upload", "POST", False), ("/pc/datorer", "GET", False), ("/pc/fixar/status", "GET", False),
    ("/manualx", "GET", False), ("/spelare", "GET", False), ("/", "GET", True), ("/", "POST", False),
    ("/nothing", "GET", False),
])
def test_tunnel_path_allowed(path, method, ok):
    assert tunnel_path_allowed(path, method) is ok


def test_tunnel_reaches_poser_and_pc_static(tmp_path):
    client = client_for(tmp_path, "127.0.0.1")
    assert client.get("/poser").status_code == 200
    assert client.get("/pc/static/pc.css").status_code == 200


@pytest.mark.parametrize("method,url", [
    ("get", "/pc"), ("get", "/pc/"), ("get", "/pc/info"), ("post", "/pc/start"), ("get", "/pc/status?token=x"),
    ("post", "/pc/upload"), ("get", "/pc/datorer"), ("get", "/nothing"),
])
def test_tunnel_never_reaches_pc_mode(tmp_path, method, url):
    client = client_for(tmp_path, "127.0.0.1")
    assert getattr(client, method)(url, headers=H).status_code == 404, url


@pytest.mark.parametrize("remote", ["192.168.1.192", "10.0.0.5", "8.8.8.8"])
def test_lan_client_still_refused(tmp_path, remote):
    client = client_for(tmp_path, remote)
    for url in ("/poser", "/manual", "/spel", "/gym/", "/pc/static/pc.css"):
        assert client.get(url).status_code == 404, url


def test_tunnel_can_be_turned_off(tmp_path):
    client = client_for(tmp_path, "127.0.0.1", tunnel=lambda addr: False)
    assert client.get("/poser").status_code == 404


def test_custom_conditions_disable_tunnel_by_default(tmp_path):
    # tester (och annan kod) som skickar egna villkor ska inte få tunneln på köpet
    app = create_app(conditions=lambda addr: NOT_OK, port=8080, on_state=lambda s: None)
    client = app.test_client()  # test-klienten är 127.0.0.1
    assert client.get("/manual").status_code == 404


def test_default_app_lets_tunnel_reach_manual_but_not_pc(pc_dubar):
    client = create_app(port=8080).test_client()  # standardvillkor, klienten är 127.0.0.1
    assert client.get("/pc/info").status_code == 404
    assert client.get("/manual").status_code == 200

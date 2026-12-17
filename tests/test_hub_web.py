"""Startsidan (/) och hemlänken på Pins sidor (dagag/web/hub.py)."""

from __future__ import annotations

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.pc.conditions import NOT_OK, BoxState
from dagag.web import auth as web_auth
from dagag.web import hub
from dagag.web.app import create_app

LAN_IP, LAN_CLIENT = "192.168.1.42", "192.168.1.50"
PASSWORD = "rätt-lösenord"


def app_for(tmp_path, *, cable=True, configured=True):
    static = tmp_path / "static-pc"
    static.mkdir(exist_ok=True)
    (static / "index.html").write_text("<!doctype html><html><body>pc</body></html>", encoding="utf-8")
    creds = web_auth.Credentials("admin", "scrypt:t$s$h") if configured else None
    login = web_auth.Auth(lambda: creds, check=lambda h, p: p == PASSWORD)
    app = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP, 100, "full") if cable else NOT_OK,
                     lan=lambda a: BoxState(True, LAN_IP, 100, "full"), auth=login, lan_public=True,
                     tunnel=lambda a: a == "127.0.0.1", port=8080, static_dir=static, on_state=lambda s: None)
    app.testing = True
    return app


def get(app, url, remote=PC_CLIENT_IP):
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = remote
    return c, c.get(url)


ALL = ["/pc", "/poser", "/manual", "/spelen", "/gym/", "/meep/"]
GAMES = ["/spel", "/uplink/"]


def test_start_page_on_cable_links_everything(tmp_path):
    _, r = get(app_for(tmp_path), "/")
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and "D.A.G.A.G." in text and "Direktkabel" in text and PC_BOX_IP in text
    for path in ALL:
        assert f'href="{path}"' in text, path
    assert r.headers["Cache-Control"] == "no-store"


def test_start_page_on_lan_not_logged_in(tmp_path):
    _, r = get(app_for(tmp_path, cable=False), "/", LAN_CLIENT)
    text = r.get_data(as_text=True)
    assert r.status_code == 200
    assert 'href="/login?next=/pc"' in text and 'href="/login?next=/poser"' in text
    assert 'href="/manual"' in text and 'href="/meep/"' in text and "Logga in" in text and LAN_IP in text


def test_start_page_on_lan_logged_in(tmp_path):
    app = app_for(tmp_path, cable=False)
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = LAN_CLIENT
    c.post("/login", json={"user": "admin", "password": PASSWORD}, headers={"X-Dagag": "1"})
    text = c.get("/").get_data(as_text=True)
    assert 'href="/pc"' in text and 'href="/poser"' in text and "Logga ut" in text


def test_start_page_on_lan_without_password(tmp_path):
    _, r = get(app_for(tmp_path, cable=False, configured=False), "/", LAN_CLIENT)
    text = r.get_data(as_text=True)
    assert "inget lösenord satt" in text and 'href="/pc"' not in text and 'href="/login' not in text


def test_start_page_via_tunnel(tmp_path):
    _, r = get(app_for(tmp_path, cable=False), "/", "127.0.0.1")
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and "SSH-tunnel" in text
    assert 'href="/pc"' not in text and 'href="/poser"' in text


def test_start_page_closed_when_lan_public_off(tmp_path):
    app = create_app(conditions=lambda a: NOT_OK, port=8080, on_state=lambda s: None)
    assert get(app, "/", LAN_CLIENT)[1].status_code == 404


@pytest.mark.parametrize("url", ["/pc", "/manual", "/gym/", "/meep/", "/uplink/", "/spel", "/pc/datorer"])
def test_home_link_injected(tmp_path, url):
    _, r = get(app_for(tmp_path), url)
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert body.count('id="dagag-home"') == 1 and 'href="/"' in body
    assert body.index('id="dagag-home"') < body.lower().rindex("</body>")


def test_with_home_link_edge_cases():
    assert hub.with_home_link(b"no body tag") == b"no body tag"
    once = hub.with_home_link(b"<html><BODY>x</BODY></html>")
    assert once.count(b'id="dagag-home"') == 1
    assert hub.with_home_link(once) == once


def test_render_escapes_ip():
    assert "<script>" not in hub.render("cable", box_ip="<script>")


@pytest.mark.parametrize("url", ["/spelen", "/spelen/"])
def test_games_page_lists_games_and_links_back(tmp_path, url):
    _, r = get(app_for(tmp_path), url)
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and "Mycel" in text and "U.P.L.I.N.K." in text
    for path in GAMES:
        assert f'href="{path}"' in text, path
    assert 'href="/"' in text  # tillbaka till startsidan


@pytest.mark.parametrize("remote,cable", [(LAN_CLIENT, False), ("127.0.0.1", False)])
def test_games_page_open_on_lan_and_tunnel(tmp_path, remote, cable):
    _, r = get(app_for(tmp_path, cable=cable), "/spelen", remote)
    assert r.status_code == 200


def test_games_are_not_on_start_page_but_spel_tile_is(tmp_path):
    text = get(app_for(tmp_path), "/")[1].get_data(as_text=True)
    assert 'href="/spelen"' in text and 'href="/uplink/"' not in text and 'href="/spel"' not in text

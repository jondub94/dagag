"""Nätverksläget: Pin i ett vanligt nät. Manualen, Mycel och G.Y.M. är öppna; poseditorn och datorläget
kräver inloggning (dagag/web/auth.py). Direktkabeln och SSH-tunneln fungerar som förut."""

from __future__ import annotations

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.pc.conditions import NOT_OK, BoxState
from dagag.web import auth as web_auth
from dagag.web.app import create_app

H = {"X-Dagag": "1"}
LAN_BOX_IP = "192.168.1.42"
LAN_CLIENT = "192.168.1.50"
OTHER_CLIENT = "192.168.1.77"
PASSWORD = "rätt-lösenord"


def fake_check(pw_hash: str, password: str) -> bool:
    return pw_hash == "scrypt:test$salt$hash" and password == PASSWORD


def make_app(pc_dubar, clock, tmp_path, *, lan_ok=True, configured=True, cable_ok=False):
    static, poser = tmp_path / "static-pc", tmp_path / "static-poser"
    for d in (static, poser):
        d.mkdir(exist_ok=True)
    (static / "index.html").write_text("<!doctype html><title>pc</title>", encoding="utf-8")
    (static / "pc.css").write_text("body{}", encoding="utf-8")
    (poser / "index.html").write_text("<!doctype html><title>poser</title>", encoding="utf-8")
    creds = web_auth.Credentials("admin", "scrypt:test$salt$hash") if configured else None
    login = web_auth.Auth(lambda: creds, clock=clock, check=fake_check)
    lan_box = BoxState(True, LAN_BOX_IP, 100, "full") if lan_ok else BoxState(False, reason="ingen adress")
    app = create_app(conditions=lambda addr: BoxState(True, PC_BOX_IP, 100, "full") if cable_ok else NOT_OK,
                     lan=lambda addr: lan_box, auth=login, lan_public=True, clock=clock, port=8080,
                     static_dir=static, poser_dir=poser, on_state=lambda s: None)
    app.testing = True
    return app


def client(app, remote=LAN_CLIENT):
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = remote
    return c


def log_in(c, user="admin", password=PASSWORD):
    return c.post("/login", json={"user": user, "password": password}, headers=H)


@pytest.fixture
def lan_app(pc_dubar, clock, tmp_path):
    return make_app(pc_dubar, clock, tmp_path)


# --- öppna sidor ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("url", ["/manual", "/manual/", "/spel", "/gym/", "/pc/static/pc.css", "/login"])
def test_public_pages_without_login(lan_app, url):
    assert client(lan_app).get(url).status_code == 200, url


def test_public_pages_closed_when_option_off(pc_dubar, clock, tmp_path):
    app = create_app(conditions=lambda addr: NOT_OK, lan_public=False, port=8080, on_state=lambda s: None)
    assert client(app).get("/manual").status_code == 404


# --- utan inloggning -----------------------------------------------------------------------------------

@pytest.mark.parametrize("url", ["/pc", "/pc/", "/poser", "/poser/"])
def test_pages_redirect_to_login(lan_app, url):
    resp = client(lan_app).get(url)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith(f"/login?next={url}")


@pytest.mark.parametrize("method,url", [
    ("get", "/pc/info"), ("post", "/pc/start"), ("post", "/pc/upload"), ("get", "/pc/status?token=x"),
    ("get", "/poser/data"), ("post", "/poser/save"), ("get", "/pc/datorer"), ("get", "/nothing"),
])
def test_protected_routes_404_without_login(lan_app, method, url):
    assert getattr(client(lan_app), method)(url, headers=H, json={}).status_code == 404, url


def test_no_password_configured_means_no_redirect_and_no_login(pc_dubar, clock, tmp_path):
    app = make_app(pc_dubar, clock, tmp_path, configured=False)
    c = client(app)
    assert c.get("/poser").status_code == 404
    resp = log_in(c)
    assert resp.status_code == 503 and resp.get_json()["reason"] == "off"
    assert c.get("/manual").status_code == 200  # de öppna sidorna påverkas inte


# --- inloggning ----------------------------------------------------------------------------------------

def test_login_requires_x_dagag(lan_app):
    assert client(lan_app).post("/login", json={"user": "admin", "password": PASSWORD}).status_code == 403


@pytest.mark.parametrize("user,password", [("admin", "fel"), ("root", PASSWORD), ("", ""), (1, 2)])
def test_wrong_login(lan_app, user, password):
    c = client(lan_app)
    resp = log_in(c, user, password)
    assert resp.status_code == 401 and resp.get_json()["reason"] == "wrong"
    assert web_auth.COOKIE not in resp.headers.get("Set-Cookie", "")
    assert c.get("/pc/info").status_code == 404


def test_login_sets_strict_httponly_cookie_and_opens_pc_and_poser(lan_app):
    c = client(lan_app)
    resp = log_in(c)
    assert resp.status_code == 200 and resp.get_json() == {"ok": True}
    cookie = resp.headers["Set-Cookie"]
    assert cookie.startswith(f"{web_auth.COOKIE}=") and "HttpOnly" in cookie and "SameSite=Strict" in cookie
    info = c.get("/pc/info")
    assert info.status_code == 200
    assert info.get_json()["box_ip"] == LAN_BOX_IP  # startfilen ska prata med Pins adress i nätverket
    assert c.get("/poser").status_code == 200
    assert c.get("/poser/data").status_code == 200


def test_login_refused_when_pin_not_on_a_network(pc_dubar, clock, tmp_path):
    app = make_app(pc_dubar, clock, tmp_path, lan_ok=False)
    resp = log_in(client(app))
    assert resp.status_code == 403 and resp.get_json()["reason"] == "lan"


def test_login_rate_limited_per_ip(lan_app):
    c = client(lan_app)
    for _ in range(web_auth.RATE_PER_IP):
        assert log_in(c, password="fel").status_code == 401
    resp = log_in(c)  # även rätt lösenord stoppas tills minuten gått
    assert resp.status_code == 429 and resp.get_json()["reason"] == "rate"


def test_other_computer_is_not_logged_in(lan_app):
    me, other = client(lan_app), client(lan_app, OTHER_CLIENT)
    assert log_in(me).status_code == 200
    assert other.get("/pc/info").status_code == 404


def test_stolen_cookie_from_other_ip_is_useless(lan_app):
    me = client(lan_app)
    token = log_in(me).headers["Set-Cookie"].split(";")[0].split("=", 1)[1]
    other = client(lan_app, OTHER_CLIENT)
    other.set_cookie(web_auth.COOKIE, token)
    assert other.get("/pc/info").status_code == 404


def test_launcher_without_cookie_works_from_same_computer(lan_app):
    browser = client(lan_app)
    assert log_in(browser).status_code == 200
    data = browser.post("/pc/start", json={"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv"},
                        headers=H).get_json()
    launcher = client(lan_app)  # startfilen: samma dator, ingen cookie
    resp = launcher.get(data["download_url"])
    assert resp.status_code == 200
    text = resp.data.decode("utf-8")
    assert LAN_BOX_IP in text and PC_BOX_IP not in text
    assert "DirectCable = $false" in text  # via nätverket ska D.U.B.A.R. se DHCP-fel som fel


def test_unix_launcher_over_lan_has_no_direct_cable_flag(lan_app):
    browser = client(lan_app)
    log_in(browser)
    data = browser.post("/pc/start", json={"os": "linux", "symptoms": ["all"], "start": "today", "lang": "sv"},
                        headers=H).get_json()
    text = client(lan_app).get(f"/pc/start/{data['token']}/dagag-start.sh").data.decode("utf-8")
    assert "--direct-cable" not in text and LAN_BOX_IP in text


def test_session_expires(lan_app, clock):
    c = client(lan_app)
    log_in(c)
    clock.sleep(web_auth.SESSION_S + 1)
    assert c.get("/pc/info").status_code == 404


def test_logout(lan_app):
    c = client(lan_app)
    log_in(c)
    resp = c.get("/logout")
    assert resp.status_code == 302 and resp.headers["Location"].endswith("/login")
    assert c.get("/pc/info").status_code == 404


# --- direktkabel och tunnel som förut ------------------------------------------------------------------

def test_direct_cable_needs_no_login_and_keeps_direct_flag(pc_dubar, clock, tmp_path):
    app = make_app(pc_dubar, clock, tmp_path, cable_ok=True)
    c = client(app, PC_CLIENT_IP)
    assert c.get("/pc/info").get_json()["box_ip"] == PC_BOX_IP
    data = c.post("/pc/start", json={"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv"},
                  headers=H).get_json()
    assert "DirectCable = $true" in c.get(data["download_url"]).data.decode("utf-8")


def test_tunnel_cannot_log_in(pc_dubar, clock, tmp_path):
    app = create_app(conditions=lambda addr: NOT_OK, tunnel=lambda addr: addr == "127.0.0.1", port=8080,
                     lan=lambda addr: BoxState(True, LAN_BOX_IP, 100, "full"),
                     auth=web_auth.Auth(lambda: web_auth.Credentials("admin", "scrypt:test$salt$hash"),
                                        clock=clock, check=fake_check),
                     on_state=lambda s: None)
    c = client(app, "127.0.0.1")
    assert log_in(c).status_code == 404
    assert c.get("/pc/info").status_code == 404

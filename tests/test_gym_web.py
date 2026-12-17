"""G.Y.M. (Grow Your Muscles): intervalltimern under /gym, bara i direktkabel som resten."""

from __future__ import annotations

import re

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.pc.conditions import BoxState
from dagag.web.app import GYM_DIR, create_app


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
def gym(tmp_path):
    return make_client(tmp_path)


@pytest.mark.parametrize("url", ["/gym", "/gym/", "/gym/thumbsup.gif", "/gym/evil.png"])
def test_404_when_conditions_not_met(tmp_path, url):
    assert make_client(tmp_path, ok=False).get(url).status_code == 404


def test_gym_redirects_to_slash(gym):
    r = gym.get("/gym")
    assert r.status_code == 302 and r.headers["Location"].endswith("/gym/")


def test_index_served_and_not_cached(gym):
    r = gym.get("/gym/")
    assert r.status_code == 200 and r.mimetype == "text/html"
    assert b"G.Y.M." in r.data
    assert r.headers["Cache-Control"] in ("no-cache", "no-store")  # aldrig gammal kopia efter en uppdatering


def test_every_relative_image_in_the_page_is_served(gym):
    html = (GYM_DIR / "index.html").read_text(encoding="utf-8")
    srcs = set(re.findall(r'src="([^":/]+\.(?:png|gif))"', html))
    assert {"thumbsup.gif", "evil.png"} <= srcs
    for name in srcs:
        r = gym.get(f"/gym/{name}")
        assert r.status_code == 200 and r.mimetype.startswith("image/"), name


def test_page_needs_nothing_from_the_internet():
    html = (GYM_DIR / "index.html").read_text(encoding="utf-8")
    assert not re.search(r'(src|href)="https?://', html)


@pytest.mark.parametrize("url", ["/gym/../app.py", "/gym/..%2fapp.py", "/gym/%2e%2e/app.py", "/gym//etc/passwd"])
def test_traversal_refused(gym, url):
    r = gym.get(url, follow_redirects=True)
    assert r.status_code in (400, 404) and b"create_app" not in r.data and b"root:" not in r.data


# --- pulsen: lampan och micro:biten visar att någon spelar eller tränar --------------------------------------

from dagag.field import microbit as mb_mod, override
from dagag.pc import hooks


@pytest.mark.parametrize("url,mode", [("/gym/active", "gym"), ("/spel/active", "game")])
def test_pulse_shows_mode_for_a_short_while(gym, url, mode):
    before = override.now()
    r = gym.post(url, headers={"X-Dagag": "1"})
    assert r.status_code == 200 and r.get_json() == {"shown": True}
    ov = override.read()
    assert ov["mode"] == mode and before + hooks.ACTIVITY_TTL_S - 1 <= ov["until"] <= override.now() + hooks.ACTIVITY_TTL_S


@pytest.mark.parametrize("url", ["/gym/active", "/spel/active"])
def test_pulse_needs_header(gym, url):
    assert gym.post(url).status_code == 403
    assert override.read() is None


@pytest.mark.parametrize("url", ["/gym/active", "/spel/active"])
def test_pulse_404_without_direct_cable(tmp_path, url):
    assert make_client(tmp_path, ok=False).post(url, headers={"X-Dagag": "1"}).status_code == 404
    assert override.read() is None


def test_pulse_never_overwrites_the_computer_mode(gym):
    override.write("pc_waiting")  # datorläget: gäller tills kabeln dras
    assert gym.post("/gym/active", headers={"X-Dagag": "1"}).get_json() == {"shown": False}
    assert override.read() == {"mode": "pc_waiting", "until": None}


def test_game_and_gym_switch_between_each_other():
    assert hooks.on_activity("game") and override.read()["mode"] == "game"
    assert hooks.on_activity("gym") and override.read()["mode"] == "gym"


def test_unknown_activity_refused():
    with pytest.raises(ValueError):
        hooks.on_activity("pc_waiting")


def test_microbit_lines_for_game_and_gym():
    assert mb_mod.state_line("game") == "S:game" and mb_mod.state_line("gym") == "S:gym"


def test_pages_send_the_pulse_only_while_playing_or_training():
    spel = (GYM_DIR.parent / "spel" / "spel.js").read_text(encoding="utf-8")
    assert '"/spel/active"' in spel and 'S.mode !== "play"' in spel
    page = (GYM_DIR / "index.html").read_text(encoding="utf-8")
    assert '"/gym/active"' in page and 'classList.contains("hidden")' in page and 'location.protocol === "file:"' in page


def test_microbit_program_knows_game_and_gym():
    src = (GYM_DIR.parents[3] / "tools" / "microbit" / "dagag_microbit.py").read_text(encoding="utf-8")
    assert 'new == "game"' in src and 'new == "gym"' in src and 'was_gesture("shake")' in src
    # i G.Y.M. går knapparna aldrig till Pin (A skulle annars starta ett nätverkstest)
    assert 'elif a and state == "gym":' in src and src.index('elif a and state == "gym":') < src.index('send("BTN:A")')

"""M.E.E.P. (/meep) och U.P.L.I.N.K. (/uplink): fristående sidor som G.Y.M., öppna i direktkabel,
genom SSH-tunneln och i nätverksläget."""

from __future__ import annotations

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.pc.conditions import NOT_OK, BoxState
from dagag.web.app import MEEP_DIR, UPLINK_DIR, create_app

PAGES = [("/meep", "M.E.E.P."), ("/uplink", "U.P.L.I.N.K.")]


def client(tmp_path, *, cable=True, remote=PC_CLIENT_IP, lan_public=False):
    static = tmp_path / "static-pc"
    static.mkdir(exist_ok=True)
    (static / "index.html").write_text("pc", encoding="utf-8")
    app = create_app(conditions=lambda addr: BoxState(True, PC_BOX_IP, 100, "full") if cable else NOT_OK,
                     tunnel=lambda addr: addr == "127.0.0.1", lan_public=lan_public, port=8080,
                     static_dir=static, on_state=lambda s: None)
    app.testing = True
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = remote
    return c


def test_packaged_files_exist():
    assert (MEEP_DIR / "index.html").is_file()
    assert (UPLINK_DIR / "index.html").is_file()
    for name in ("shrug", "thinking", "thumbsup", "waving", "worried"):
        assert (UPLINK_DIR / "dagag" / f"{name}.gif").is_file()


@pytest.mark.parametrize("path,title", PAGES)
def test_redirect_and_index_on_cable(tmp_path, path, title):
    c = client(tmp_path)
    r = c.get(path)
    assert r.status_code == 302 and r.headers["Location"].endswith(path + "/")
    page = c.get(path + "/")
    assert page.status_code == 200 and title in page.get_data(as_text=True)
    assert page.headers["Cache-Control"] == "no-cache"


def test_uplink_gifs_served(tmp_path):
    r = client(tmp_path).get("/uplink/dagag/waving.gif")
    assert r.status_code == 200 and r.data[:3] == b"GIF"


@pytest.mark.parametrize("url", ["/meep/../app.py", "/uplink/../../web/app.py", "/uplink/dagag/../../meep/index.html/../x"])
def test_no_traversal(tmp_path, url):
    assert client(tmp_path).get(url).status_code == 404


@pytest.mark.parametrize("path,title", PAGES)
def test_open_via_tunnel_and_lan(tmp_path, path, title):
    assert client(tmp_path, cable=False, remote="127.0.0.1").get(path + "/").status_code == 200
    assert client(tmp_path, cable=False, remote="192.168.1.50", lan_public=True).get(path + "/").status_code == 200


@pytest.mark.parametrize("path,title", PAGES)
def test_closed_when_nothing_allows_it(tmp_path, path, title):
    assert client(tmp_path, cable=False, remote="192.168.1.50").get(path + "/").status_code == 404

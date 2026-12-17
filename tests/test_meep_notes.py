"""M.E.E.P. spelar på Pins micro:bit: /meep/active (musikläget), /meep/note -> tonkanalen -> fältläget -> N:<hz>."""

from __future__ import annotations

import os
import stat

import pytest

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.field import led as led_mod
from dagag.field import microbit as mb
from dagag.field import notes, override
from dagag.field.watch import FieldWatcher
from dagag.pc import hooks
from dagag.pc.conditions import BoxState
from dagag.web.app import create_app

H = {"X-Dagag": "1"}


# --- tonkanalen --------------------------------------------------------------------------------------

@pytest.mark.parametrize("data,hz", [(b"440", 440), (b"0", 0), (b" 262\n", 262), (b"5", 20), (b"99999", 20000)])
def test_parse_valid(data, hz):
    assert notes.parse(data) == hz


@pytest.mark.parametrize("data", [b"", b"-1", b"4.5", b"abc", b"440 1", b"123456", "å".encode()])
def test_parse_invalid(data):
    assert notes.parse(data) is None


def test_send_without_listener_is_false(dagag_env):
    assert notes.send(440) is False
    assert notes.send(-1) is False and notes.send(True) is False


def test_inbox_receives_in_order_and_is_private(dagag_env):
    inbox = notes.NoteInbox()
    assert inbox.open() and inbox.is_open
    try:
        assert stat.S_IMODE(os.stat(notes.path()).st_mode) == 0o600
        for hz in (262, 0, 330):
            assert notes.send(hz)
        inbox.wait(0.5)
        assert inbox.drain() == [262, 0, 330]
        assert inbox.drain() == []
    finally:
        inbox.close()
    assert not notes.path().exists()


def test_inbox_replaces_stale_socket_and_caps_burst(dagag_env):
    notes.path().parent.mkdir(parents=True, exist_ok=True)
    notes.path().write_text("gammal")
    inbox = notes.NoteInbox()
    assert inbox.open()
    try:
        sent = sum(notes.send(440) for _ in range(notes.MAX_PER_DRAIN + 10))  # sändaren väntar aldrig
        inbox.wait(0.5)
        got = inbox.drain()
        assert 0 < len(got) <= min(sent, notes.MAX_PER_DRAIN)
    finally:
        inbox.close()


def test_inbox_wait_returns_without_socket():
    notes.NoteInbox().wait(0.01)  # ingen socket: ingen väntan, inget fel


# --- micro:bit-länken och lägen ---------------------------------------------------------------------

def test_music_mode_known_everywhere():
    assert "music" in led_mod.MODES
    assert mb.state_line("music") == "S:music"
    assert "music" in hooks.ACTIVITY_MODES


def test_link_send_note_queues_n_line():
    sent = []
    link = mb.MicrobitLink()
    link._queue = sent.append  # utan riktig port: fånga raderna
    link.send_note(440)
    link.send_note(0)
    link.send_note(30000)
    link.send_note(-5)
    link.send_note(True)
    assert sent == ["N:440", "N:0", "N:20000"]


def test_on_activity_music_but_never_over_pc_mode(dagag_env):
    assert hooks.on_activity("music") and override.read()["mode"] == "music"
    override.write("pc_waiting")  # datorläget, gäller tills kabeln dras
    assert hooks.on_activity("music") is False and override.read()["mode"] == "pc_waiting"


# --- fältläget skickar vidare bara i musikläget -------------------------------------------------------

class FakeNotes:
    def __init__(self, tones):
        self.tones = list(tones)

    def drain(self):
        out, self.tones = self.tones, []
        return out


class FakeMb:
    def __init__(self):
        self.notes = []

    def set_button_handler(self, handler):
        pass

    def send_note(self, hz):
        self.notes.append(hz)


@pytest.mark.parametrize("shown,expected", [(("music", None), [440, 0]), (("link", None), []),
                                            (("running", None), []), (None, [])])
def test_watcher_forwards_only_in_music(shown, expected):
    w = FieldWatcher(microbit=FakeMb(), notes=FakeNotes([440, 0]), carrier=lambda: True)
    w._shown = shown
    w._forward_notes()
    assert w.microbit.notes == expected
    assert w.notes.tones == []  # tonerna töms alltid, även när de kastas


def test_watcher_without_notes_is_fine():
    w = FieldWatcher(microbit=FakeMb(), carrier=lambda: True)
    w._forward_notes()


# --- webben -------------------------------------------------------------------------------------------

@pytest.fixture
def client(tmp_path, dagag_env):
    static = tmp_path / "static-pc"
    static.mkdir()
    (static / "index.html").write_text("pc", encoding="utf-8")
    app = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP, 100, "full"), port=8080, static_dir=static,
                     on_state=lambda s: None)
    app.testing = True
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    return c


def test_meep_active_sets_music(client):
    r = client.post("/meep/active", headers=H)
    assert r.status_code == 200 and r.get_json() == {"shown": True}
    assert override.read()["mode"] == "music"


def test_meep_active_requires_header(client):
    assert client.post("/meep/active").status_code == 403


def test_meep_note_reaches_inbox(client):
    inbox = notes.NoteInbox()
    assert inbox.open()
    try:
        r = client.post("/meep/note", json={"hz": 523}, headers=H)
        assert r.status_code == 200 and r.get_json() == {"sent": True}
        inbox.wait(0.5)
        assert inbox.drain() == [523]
    finally:
        inbox.close()


def test_meep_note_without_field_mode_is_not_an_error(client):
    r = client.post("/meep/note", json={"hz": 523}, headers=H)
    assert r.status_code == 200 and r.get_json() == {"sent": False}


@pytest.mark.parametrize("body", [{"hz": -1}, {"hz": 20001}, {"hz": "440"}, {"hz": True}, {}, [440]])
def test_meep_note_rejects_bad_input(client, body):
    assert client.post("/meep/note", json=body, headers=H).status_code == 400


def test_meep_note_requires_header(client):
    assert client.post("/meep/note", json={"hz": 440}).status_code == 403


def test_pin_bridge_in_meep_page(client):
    page = client.get("/meep/").get_data(as_text=True)
    assert "/meep/note" in page and "/meep/active" in page and 'id="dagag-home"' in page

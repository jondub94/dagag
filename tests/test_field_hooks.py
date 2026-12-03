"""Datorläget skriver override-filen (CONTRACT.md 10, 12b): pc_waiting vid token/zip, resultatet vid uppladdning."""

from __future__ import annotations

import json

from conftest import PC_BOX_IP, PC_CLIENT_IP
from dagag.field import override
from dagag.pc import hooks
from dagag.pc.conditions import BoxState
from dagag.web.app import create_app

H = {"X-Dagag": "1"}


def test_waiting_and_running_write_pc_waiting_until_cable_is_pulled(dagag_env):
    for state in ("waiting", "running"):
        override.remove()
        hooks.on_state(state)
        assert json.loads(override.path().read_text()) == {"mode": "pc_waiting", "until_monotonic": None}


def test_done_and_expired_change_nothing(dagag_env):
    hooks.on_state("done")
    hooks.on_state("expired")
    assert not override.path().exists()


def test_result_modes(dagag_env):
    for overall, mode in (("OK", "ok"), ("DEGRADED", "degraded"), ("FAILED", "failed")):
        hooks.on_result(overall)
        assert override.read() == {"mode": mode, "until": None}
    override.remove()
    hooks.on_result("???")
    assert not override.path().exists()


def test_unwritable_run_dir_does_not_raise(dagag_env):
    import shutil

    shutil.rmtree(dagag_env.run)
    dagag_env.run.write_text("en fil, inte en katalog")
    hooks.on_state("waiting")
    hooks.on_result("OK")


def test_override_read_rejects_garbage(dagag_env):
    p = override.path()
    for text in ("", "inte json", "[]", '{"mode": "disco", "until_monotonic": null}',
                 '{"mode": "ok", "until_monotonic": "snart"}', '{"mode": "ok", "until_monotonic": true}'):
        p.write_text(text)
        assert override.read() is None
    p.write_text('{"mode": "export_done", "until_monotonic": 12.5}')
    assert override.read() == {"mode": "export_done", "until": 12.5}


def test_web_flow_writes_override_with_default_hooks(pc_dubar, pc_demo, clock):
    app = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP, 100, "full"), clock=clock, port=8080)
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    token = client.post("/pc/start", json={"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv"},
                        headers=H).get_json()["token"]
    assert override.read() == {"mode": "pc_waiting", "until": None}
    override.remove()
    client.get(f"/pc/bundle/{token}.zip")
    assert override.read() == {"mode": "pc_waiting", "until": None}
    resp = client.post("/pc/upload", json={"results": pc_demo, "summary": "s"}, headers={"X-Dagag-Token": token})
    assert resp.status_code == 200
    assert override.read() == {"mode": "failed", "until": None}  # demons overall är Error


def test_failed_upload_does_not_change_override(pc_dubar, clock):
    app = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP, 100, "full"), clock=clock, port=8080)
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    token = client.post("/pc/start", json={"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv"},
                        headers=H).get_json()["token"]
    resp = client.post("/pc/upload", json={"results": {"tool": "nej"}, "summary": ""}, headers={"X-Dagag-Token": token})
    assert resp.status_code == 400
    assert override.read() == {"mode": "pc_waiting", "until": None}


def test_injected_on_result_receives_mapped_overall(pc_dubar, pc_demo, clock):
    seen = []
    app = create_app(conditions=lambda a: BoxState(True, PC_BOX_IP, 100, "full"), clock=clock, port=8080,
                     on_state=lambda s: None, on_result=seen.append)
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    token = client.post("/pc/start", json={"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv"},
                        headers=H).get_json()["token"]
    client.post("/pc/upload", json={"results": pc_demo, "summary": "s"}, headers={"X-Dagag-Token": token})
    assert seen == ["FAILED"]
    assert not override.path().exists()  # injicerad on_state: inget skrivs av misstag

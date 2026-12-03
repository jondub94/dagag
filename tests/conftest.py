"""Gemensamma fixtures. Alla DAGAG_*-sökvägar pekar in i tmp_path så att inget test rör riktiga system."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(autouse=True)
def dagag_env(tmp_path, monkeypatch):
    """Pekar om alla sökvägar till tmp_path och rensar safe_exec-cachen före och efter."""
    from dagag.core import safe_exec

    env = SimpleNamespace(
        root=tmp_path,
        data=tmp_path / "data",
        run=tmp_path / "run",
        etc=tmp_path / "etc",
        net=tmp_path / "net",
        leds=tmp_path / "leds",
        dubar=tmp_path / "dubar",
        serial_by_id=tmp_path / "serial-by-id",
        tty=tmp_path / "dev",
        proc_mounts=tmp_path / "mounts",
        resolv=tmp_path / "resolv.conf",
        boot_id=tmp_path / "boot_id",
        timesync=tmp_path / "timesync-synchronized",
    )
    for d in (env.data, env.run, env.etc, env.net, env.leds, env.dubar, env.serial_by_id, env.tty):
        d.mkdir()
    env.proc_mounts.write_text("/dev/root / ext4 rw 0 0\n")
    env.boot_id.write_text("00000000-0000-0000-0000-000000000000\n")

    monkeypatch.setenv("DAGAG_DATA_DIR", str(env.data))
    monkeypatch.setenv("DAGAG_RUN_DIR", str(env.run))
    monkeypatch.setenv("DAGAG_ETC_DIR", str(env.etc))
    monkeypatch.setenv("DAGAG_SYSFS_NET_ROOT", str(env.net))
    monkeypatch.setenv("DAGAG_LEDS_ROOT", str(env.leds))
    monkeypatch.setenv("DAGAG_DUBAR_DIR", str(env.dubar))
    monkeypatch.setenv("DAGAG_SERIAL_BY_ID", str(env.serial_by_id))
    monkeypatch.setenv("DAGAG_TTY_DIR", str(env.tty))
    monkeypatch.setenv("DAGAG_PROC_MOUNTS", str(env.proc_mounts))
    monkeypatch.setenv("DAGAG_RESOLV_CONF", str(env.resolv))
    monkeypatch.setenv("DAGAG_BOOT_ID", str(env.boot_id))
    monkeypatch.setenv("DAGAG_TIMESYNC_FLAG", str(env.timesync))

    def make_iface(name: str = "eth0", **attrs: str) -> Path:
        """Skapar tmp/net/<name>/ med en fil per attribut (carrier, speed, duplex, address, operstate)."""
        d = env.net / name
        d.mkdir(parents=True, exist_ok=True)
        for key, value in attrs.items():
            (d / key).write_text(f"{value}\n")
        return d

    env.make_iface = make_iface

    safe_exec.reset_cache()
    yield env
    safe_exec.reset_cache()


@pytest.fixture
def load_fixture():
    """load_fixture('real/lease/ip_addr.out') -> filens text."""

    def load(name: str) -> str:
        return (FIXTURE_DIR / name).read_text(encoding="utf-8")

    return load


@pytest.fixture
def fake_tools(monkeypatch):
    """Låter safe_exec hitta alla verktyg på /usr/bin/<namn> utan att något körs på riktigt."""
    from dagag.core import safe_exec

    monkeypatch.setattr(safe_exec, "_which", lambda name: f"/usr/bin/{name}")


@pytest.fixture
def fake_run(monkeypatch, fake_tools):
    """Ersätter subprocess.run. Returnerar ett objekt med .calls, .result och .exc som testet kan styra."""
    import subprocess

    from dagag.core import safe_exec

    state = SimpleNamespace(calls=[], returncode=0, stdout="", stderr="", exc=None)

    def run(argv, **kwargs):
        state.calls.append((list(argv), kwargs))
        if state.exc is not None:
            raise state.exc
        return subprocess.CompletedProcess(argv, state.returncode, state.stdout, state.stderr)

    monkeypatch.setattr(safe_exec.subprocess, "run", run)
    return state


@pytest.fixture
def clock():
    from tests.fakes import FakeClock

    return FakeClock()


@pytest.fixture
def world(monkeypatch, dagag_env, clock):
    """Ett fungerande uttag: allt svarar. Testet ändrar det som ska vara trasigt."""
    from tests.fakes import World

    return World(monkeypatch, dagag_env, clock)


# --- datorläget ------------------------------------------------------------------------------

PC_CLIENT_IP = "169.254.200.4"
PC_BOX_IP = "169.254.100.27"


@pytest.fixture
def pc_dubar(dagag_env):
    """Kopierar låtsas-DUBAR (tests/fixtures/dubar) till DAGAG_DUBAR_DIR."""
    import shutil

    shutil.copytree(FIXTURE_DIR / "dubar", dagag_env.dubar, dirs_exist_ok=True)
    return dagag_env.dubar


@pytest.fixture
def pc_demo():
    """DUBAR:s demo-results.json som dict."""
    import json

    return json.loads((FIXTURE_DIR / "dubar" / "results_windows_demo.json").read_text(encoding="utf-8"))


@pytest.fixture
def pc_app(pc_dubar, clock, tmp_path):
    """Appen med villkoren tvingade till sant. `pc_app.hooks` samlar on_state-anrop."""
    from dagag.pc.conditions import BoxState
    from dagag.web.app import create_app

    static = tmp_path / "static-pc"
    static.mkdir()
    (static / "index.html").write_text("<!doctype html><title>pc</title>", encoding="utf-8")
    (static / "pc.css").write_text("body{}", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("hemligt", encoding="utf-8")
    seen = []
    app = create_app(conditions=lambda addr: BoxState(True, PC_BOX_IP, 100, "full"), clock=clock, port=8080,
                     static_dir=static, on_state=seen.append)
    app.hooks = seen
    app.testing = True
    return app


@pytest.fixture
def pc(pc_app):
    """Testklient som ser ut som en dator på kabeln (169.254.200.4)."""
    client = pc_app.test_client()
    client.environ_base["REMOTE_ADDR"] = PC_CLIENT_IP
    return client

"""Spara, gallring och purge (CONTRACT.md 11, 14): antal, ordning efter id, filer och audit följer med."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from dagag import config, paths
from dagag.core import atomic, db, safe_exec
from dagag.diagnostics import runner
from dagag.reports import retention


@pytest.fixture
def conn(dagag_env):
    c = db.connect()
    db.init(c)
    yield c
    c.close()


def new_result(world, clock, i=0, **overrides):
    t0 = datetime(2026, 11, 19, 14, 0, 0, tzinfo=timezone(timedelta(hours=1))) + timedelta(minutes=i)
    ticks = iter([t0, t0 + timedelta(seconds=9)])
    with safe_exec.collect() as calls:
        r = runner.run(None, clock, clock.sleep, settings=config.defaults(), wall=lambda: next(ticks))
    r["_calls"] = calls
    r.update(overrides)
    return r


def save(conn, world, clock, i=0):
    r = new_result(world, clock, i)
    calls = r.pop("_calls")
    return retention.save_run(conn, r, calls), r


def report_files():
    return sorted(p.name for p in paths.reports_dir().iterdir())


def set_retention(conn, n):
    db.set_setting(conn, "retention_runs", str(n))


# --- spara ------------------------------------------------------------------------------


def test_save_run_writes_row_files_and_last_run(conn, world, clock):
    run_id, r = save(conn, world, clock)
    assert run_id == 1 and r["run_id"] == 1
    row = conn.execute("SELECT * FROM runs WHERE id = 1").fetchone()
    assert row["type"] == "network" and row["trigger"] == "cli" and row["overall"] == "OK"
    assert row["ip"] == "172.29.41.18" and row["gateway"] == "172.29.41.16" and row["dhcp_server"] == "172.29.41.16"
    assert row["clock_synced"] == 0 and row["boot_id"] == "00000000-0000-0000-0000-000000000000"
    assert row["started_at"] == "2026-11-19T14:00:00+01:00"
    assert json.loads(row["result_json"])["run_id"] == 1
    assert report_files() == ["run-000001-20261119-140000.json", "run-000001-20261119-140000.txt"]
    last = json.loads(paths.last_run_file().read_text())
    assert last == {"run_id": 1, "type": "network", "overall": "OK", "started_at": "2026-11-19T14:00:00+01:00",
                    "root_cause": None}


def test_report_files_are_private(conn, world, clock):
    save(conn, world, clock)
    for p in paths.reports_dir().iterdir():
        assert p.stat().st_mode & 0o077 == 0


def test_saved_json_report_equals_result_and_txt_names_the_run(conn, world, clock):
    run_id, r = save(conn, world, clock)
    jf = next(paths.reports_dir().glob("*.json"))
    assert json.loads(jf.read_text()) == r
    assert "Körning:        #000001" in next(paths.reports_dir().glob("*.txt")).read_text()


def test_every_external_call_becomes_an_audit_row(conn, world, clock):
    r = new_result(world, clock)
    r.pop("_calls")
    calls = [{"argv": ["/usr/bin/ping", "-n", "-c", "4", "1.1.1.1"], "ok": True, "error": None, "duration_ms": 612},
             {"argv": ["/usr/bin/dig", "example.com"], "ok": False, "error": "timeout", "duration_ms": 3000}]
    retention.save_run(conn, r, calls)
    rows = conn.execute("SELECT action, details FROM audit_log WHERE run_id = 1 ORDER BY id").fetchall()
    assert [r["action"] for r in rows] == ["diagnose", "exec", "exec"]
    assert "/usr/bin/ping" in rows[1]["details"] and json.loads(rows[2]["details"])["error"] == "timeout"


def test_at_most_three_commits_per_diagnose_run(conn, world, clock):
    before = conn.commits
    save(conn, world, clock)
    assert conn.commits - before <= 3
    set_retention(conn, 10)
    for i in range(12):  # gallringen slår till på de sista
        before = conn.commits
        save(conn, world, clock, i + 1)
        assert conn.commits - before <= 3


def test_ids_increase_and_list_is_newest_first(conn, world, clock):
    for i in range(3):
        save(conn, world, clock, i)
    assert [r["id"] for r in retention.list_runs(conn, 10)] == [3, 2, 1]
    assert [r["id"] for r in retention.list_runs(conn, 2)] == [3, 2]


def test_get_run_returns_full_result(conn, world, clock):
    save(conn, world, clock)
    assert retention.get_run(conn, 1)["summary"]["overall"] == "OK"
    assert retention.get_run(conn, 99) is None


def test_failed_file_write_rolls_everything_back(conn, world, clock, monkeypatch):
    real = atomic.write_text
    calls = {"n": 0}

    def flaky(path, text, mode=0o600):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError(28, "No space left on device")
        real(path, text, mode)

    monkeypatch.setattr(atomic, "write_text", flaky)
    r = new_result(world, clock)
    with pytest.raises(OSError):
        retention.save_run(conn, r, r.pop("_calls"))
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM audit_log WHERE run_id IS NOT NULL").fetchone()[0] == 0
    assert report_files() == []
    assert r["run_id"] is None
    assert not paths.last_run_file().exists()


def test_last_run_json_failure_does_not_lose_the_run(conn, world, clock, monkeypatch):
    real = atomic.write_text

    def fail_last_run(path, text, mode=0o600):
        if str(path).endswith("last_run.json"):
            raise OSError("read-only")
        real(path, text, mode)

    monkeypatch.setattr(atomic, "write_text", fail_last_run)
    run_id, _ = save(conn, world, clock)
    assert run_id == 1 and len(report_files()) == 2


# --- gallring ---------------------------------------------------------------------------------


def test_retention_keeps_the_latest_n_by_id(conn, world, clock):
    set_retention(conn, 10)
    for i in range(14):
        save(conn, world, clock, i)
    ids = [r["id"] for r in retention.list_runs(conn, 100)]
    assert ids == list(range(14, 4, -1))
    names = report_files()
    assert len(names) == 20
    assert not any(n.startswith(f"run-00000{k}-") for n in names for k in (1, 2, 3, 4))
    assert any(n.startswith("run-000014-") for n in names)


def test_retention_orders_by_id_not_by_time(conn, world, clock):
    """Klockan kan stå fel: en senare körning kan ha ett äldre datum och ska ändå behållas."""
    set_retention(conn, 10)
    for i in range(10):
        save(conn, world, clock, 100 - i)  # varje körning är daterad tidigare än den förra
    save(conn, world, clock, 0)  # id 11, äldst datum
    ids = [r["id"] for r in retention.list_runs(conn, 100)]
    assert 11 in ids and 1 not in ids and len(ids) == 10


def test_retention_deletes_old_audit_rows_but_keeps_newer(conn, world, clock):
    set_retention(conn, 10)
    for i in range(12):
        save(conn, world, clock, i)
    left = {r[0] for r in conn.execute("SELECT DISTINCT run_id FROM audit_log WHERE run_id IS NOT NULL")}
    assert left == set(range(3, 13))
    first_kept = conn.execute("SELECT MIN(id) FROM audit_log WHERE run_id = 3").fetchone()[0]
    assert conn.execute("SELECT COUNT(*) FROM audit_log WHERE id < ?", (first_kept,)).fetchone()[0] == 0


def test_no_prune_below_the_limit(conn, world, clock):
    for i in range(3):
        save(conn, world, clock, i)
    assert retention.prune(conn) == {"runs": 0, "audit": 0, "files": 0}


# --- purge ----------------------------------------------------------------------------------------


def test_purge_all_removes_everything(conn, world, clock):
    for i in range(3):
        save(conn, world, clock, i)
    db.set_setting(conn, "last_exported_id", "3", internal=True)
    res = retention.purge(conn, all_runs=True)
    assert res["runs"] == 3 and res["files"] == 6 and res["audit"] > 0
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0
    assert report_files() == []
    assert not paths.last_run_file().exists()
    assert db.get_setting(conn, "last_exported_id") == "0"
    # bara raden om själva rensningen finns kvar, utan kunddata
    rows = conn.execute("SELECT action, run_id FROM audit_log").fetchall()
    assert [tuple(r) for r in rows] == [("purge", None)]


def test_purge_all_keeps_settings(conn, world, clock):
    set_retention(conn, 50)
    save(conn, world, clock)
    retention.purge(conn, all_runs=True)
    assert db.get_setting(conn, "retention_runs") == "50"


def test_purge_before_deletes_lower_ids_only(conn, world, clock):
    for i in range(5):
        save(conn, world, clock, i)
    res = retention.purge(conn, before=4)
    assert res["runs"] == 3 and res["files"] == 6
    assert [r["id"] for r in retention.list_runs(conn, 10)] == [5, 4]
    assert not any(n.startswith(("run-000001", "run-000002", "run-000003")) for n in report_files())
    assert {r[0] for r in conn.execute("SELECT DISTINCT run_id FROM audit_log WHERE run_id IS NOT NULL")} == {4, 5}
    assert paths.last_run_file().exists()  # senaste körningen (5) finns kvar


def test_purge_before_beyond_last_removes_last_run_json(conn, world, clock):
    save(conn, world, clock)
    retention.purge(conn, before=99)
    assert not paths.last_run_file().exists()
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0


def test_purge_before_leaves_last_exported_id(conn, world, clock):
    for i in range(3):
        save(conn, world, clock, i)
    db.set_setting(conn, "last_exported_id", "3", internal=True)
    retention.purge(conn, before=3)
    assert db.get_setting(conn, "last_exported_id") == "3"


def test_purge_requires_exactly_one_mode(conn):
    with pytest.raises(ValueError):
        retention.purge(conn)
    with pytest.raises(ValueError):
        retention.purge(conn, all_runs=True, before=3)


def test_purge_removes_orphan_report_files(conn, world, clock):
    save(conn, world, clock)
    (paths.reports_dir() / "run-000099-20260101-000000.txt").write_text("föräldralös")
    (paths.reports_dir() / "perf-2026-11-19.txt").write_text("rör inte")
    retention.purge(conn, all_runs=True)
    assert report_files() == ["perf-2026-11-19.txt"]


def test_purge_runs_checkpoint_and_vacuum(conn, world, clock, monkeypatch):
    save(conn, world, clock)
    seen = []
    real = conn.execute

    class Spy:
        def __init__(self, c):
            self.c = c

        def __getattr__(self, name):
            return getattr(self.c, name)

        def execute(self, sql, *a):
            seen.append(sql)
            return self.c.execute(sql, *a)

    retention.purge(Spy(conn), all_runs=True)
    assert "PRAGMA wal_checkpoint(TRUNCATE)" in seen and "VACUUM" in seen
    assert seen.index("PRAGMA wal_checkpoint(TRUNCATE)") < seen.index("VACUUM")
    assert conn.execute("PRAGMA secure_delete").fetchone()[0] == 1


def test_deleted_data_is_gone_from_the_database_file(conn, world, clock):
    run_id, r = save(conn, world, clock)
    marker = "UNIK-KUNDMARKOR"
    conn.execute("UPDATE runs SET target = ? WHERE id = ?", (marker, run_id))
    conn.commit()
    retention.purge(conn, all_runs=True)
    conn.close()
    blob = b"".join(p.read_bytes() for p in paths.get("DATA_DIR").glob("dagag.db*"))
    assert marker.encode() not in blob

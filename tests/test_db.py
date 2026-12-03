import json
import sqlite3

import pytest

from dagag import config, paths
from dagag.core import db

TABLES = {"schema_version", "runs", "audit_log", "settings"}


@pytest.fixture
def conn(dagag_env):
    c = db.connect()
    db.init(c)
    yield c
    c.close()


def tables(c):
    return {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def test_init_creates_all_tables(conn):
    assert TABLES <= tables(conn)
    idx = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")}
    assert "idx_audit_run" in idx


def test_db_file_lives_in_data_dir(conn, dagag_env):
    assert paths.db_file() == dagag_env.data / "dagag.db"
    assert paths.db_file().exists()


def test_pragmas(conn):
    assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    assert conn.execute("PRAGMA synchronous").fetchone()[0] == 2  # FULL
    assert conn.execute("PRAGMA secure_delete").fetchone()[0] == 1
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_schema_version_is_1(conn):
    assert db.current_version(conn) == 1
    assert conn.execute("SELECT version FROM schema_version").fetchall()[0][0] == 1


def test_init_returns_version(dagag_env):
    c = db.connect()
    try:
        assert db.init(c) == 1
        assert db.init(c) == 1
    finally:
        c.close()


def test_init_twice_is_idempotent(conn):
    before = conn.execute("SELECT key, value FROM settings ORDER BY key").fetchall()
    db.init(conn)
    db.init(conn)
    assert conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 1
    assert conn.execute("SELECT key, value FROM settings ORDER BY key").fetchall() == before
    assert TABLES <= tables(conn)


def test_init_does_not_overwrite_changed_setting(conn):
    db.set_setting(conn, "dhcp_wait_s", "30")
    db.init(conn)
    assert db.get_setting(conn, "dhcp_wait_s") == "30"


def test_default_settings_exist(conn):
    rows = dict(conn.execute("SELECT key, value FROM settings").fetchall())
    assert rows == config.defaults()
    assert db.all_settings(conn) == config.defaults()


def test_get_setting_falls_back_to_default_when_row_missing(conn):
    conn.execute("DELETE FROM settings WHERE key = 'interface'")
    conn.commit()
    assert db.get_setting(conn, "interface") == "eth0"


def test_get_setting_unknown_key(conn):
    with pytest.raises(config.ConfigError):
        db.get_setting(conn, "nope")


def test_set_setting_writes_value_and_audit(conn):
    assert db.set_setting(conn, "dhcp_wait_s", "30") == "30"
    assert db.get_setting(conn, "dhcp_wait_s") == "30"
    row = conn.execute("SELECT source, action, details FROM audit_log WHERE action = 'settings.set'").fetchone()
    assert row["source"] == "cli"
    assert json.loads(row["details"]) == {"key": "dhcp_wait_s", "old": "45", "new": "30"}


def test_set_setting_normalises(conn):
    assert db.set_setting(conn, "dhcp_wait_s", " 030 ") == "30"
    assert db.get_setting(conn, "dhcp_wait_s") == "30"


@pytest.mark.parametrize("key,value", [("dhcp_wait_s", "abc"), ("dhcp_wait_s", "4"), ("interface", "-x"),
                                       ("web_enabled", "2"), ("nope", "1")])
def test_set_setting_validates(conn, key, value):
    before = conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
    with pytest.raises(config.ConfigError):
        db.set_setting(conn, key, value)
    assert conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0] == before
    if key in config.SETTINGS:
        assert db.get_setting(conn, key) == config.SETTINGS[key].default


def test_last_exported_id_needs_internal(conn):
    with pytest.raises(config.ConfigError):
        db.set_setting(conn, "last_exported_id", "5")
    assert db.get_setting(conn, "last_exported_id") == "0"
    assert db.set_setting(conn, "last_exported_id", "5", source="export", internal=True) == "5"
    assert db.get_setting(conn, "last_exported_id") == "5"


def test_audit_helper(conn):
    db.audit(conn, "cli", "status", {"mode": "uttag"}, run_id=3)
    row = conn.execute("SELECT * FROM audit_log WHERE action = 'status'").fetchone()
    assert row["run_id"] == 3 and json.loads(row["details"]) == {"mode": "uttag"}
    assert row["ts"]


def test_commit_counter_counts_transactions(conn):
    start = conn.commits
    with db.transaction(conn):
        conn.execute("INSERT INTO audit_log(ts, source, action) VALUES ('t', 's', 'a')")
    assert conn.commits == start + 1
    with db.transaction(conn):
        conn.execute("INSERT INTO audit_log(ts, source, action) VALUES ('t', 's', 'b')")
    with db.transaction(conn):
        pass
    assert conn.commits == start + 3


def test_failed_transaction_rolls_back_and_is_not_counted(conn):
    start = conn.commits
    with pytest.raises(RuntimeError):
        with db.transaction(conn):
            conn.execute("INSERT INTO audit_log(ts, source, action) VALUES ('t', 's', 'x')")
            raise RuntimeError("boom")
    assert conn.commits == start
    assert conn.execute("SELECT COUNT(*) FROM audit_log WHERE action = 'x'").fetchone()[0] == 0


def test_set_setting_is_one_commit(conn):
    start = conn.commits
    db.set_setting(conn, "dhcp_wait_s", "30")
    assert conn.commits == start + 1


def test_connection_factory_is_counting(conn):
    assert isinstance(conn, db.CountingConnection)
    assert isinstance(conn, sqlite3.Connection)


def test_main_creates_database(dagag_env, capsys):
    assert db.main() == 0
    assert "schema v1" in capsys.readouterr().out
    assert paths.db_file().exists()


def test_invalid_stored_setting_names_the_key(conn):
    conn.execute("UPDATE settings SET value = 'abc' WHERE key = 'dhcp_wait_s'")
    conn.commit()
    with pytest.raises(config.ConfigError, match="dhcp_wait_s"):
        db.get_setting(conn, "dhcp_wait_s")

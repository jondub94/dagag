"""SQLite: anslutning, init, migrationer och inställningar (CONTRACT.md sektion 14).

Kör `python -m dagag.core.db` (eller `make init`) för att skapa databasen och sätta
standardinställningar. Antalet commits räknas per anslutning så att kravet
"max 3 transaktioner per diagnoskörning" kan testas.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterator

from dagag import config, paths

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "schema.sql"


def _schema_sql() -> str:
    try:
        return SCHEMA_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:  # installerat som paket: schemat ligger inbäddat nedan
        return _EMBEDDED_SCHEMA


_EMBEDDED_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY, started_at TEXT NOT NULL, finished_at TEXT NOT NULL,
    boot_id TEXT NOT NULL, clock_synced INTEGER NOT NULL, type TEXT NOT NULL, target TEXT,
    trigger TEXT NOT NULL, overall TEXT NOT NULL, root_cause TEXT, ip TEXT, gateway TEXT,
    dhcp_server TEXT, switch_name TEXT, switch_port TEXT, vlan TEXT, result_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY, ts TEXT NOT NULL, run_id INTEGER, source TEXT NOT NULL,
    action TEXT NOT NULL, details TEXT);
CREATE INDEX IF NOT EXISTS idx_audit_run ON audit_log(run_id);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""

# Migration 1 = schema.sql. Nya migrationer läggs till i listan (och i schema.sql).
MIGRATIONS: list[str] = ["__schema__"]


class CountingConnection(sqlite3.Connection):
    commits = 0

    def commit(self) -> None:  # noqa: D401
        super().commit()
        self.commits += 1


@contextlib.contextmanager
def transaction(conn: "CountingConnection") -> Iterator[None]:
    """Som en vanlig transaktion, men går via conn.commit() så att commits räknas."""
    try:
        yield
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def connect(db_path: str | Path | None = None) -> CountingConnection:
    path = Path(db_path) if db_path else paths.db_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, factory=CountingConnection, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA synchronous = FULL")
    conn.execute("PRAGMA secure_delete = ON")
    return conn


def current_version(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
    except sqlite3.OperationalError:
        return 0
    return int(row[0] or 0)


def init(conn: sqlite3.Connection) -> int:
    """Kör saknade migrationer och sätter standardinställningar som saknas. Returnerar version."""
    version = current_version(conn)
    for number, sql in enumerate(MIGRATIONS, start=1):
        if number <= version:
            continue
        script = _schema_sql() if sql == "__schema__" else sql
        # PRAGMA-raderna i schema.sql sätts redan i connect(); executescript kör resten.
        conn.executescript(script)
        conn.execute("INSERT INTO schema_version(version) VALUES (?)", (number,))
        conn.commit()
        version = number
    with transaction(conn):
        for key, value in config.defaults().items():
            conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (key, value))
    return version


def get_setting(conn: sqlite3.Connection, key: str) -> str:
    """Läser och validerar en inställning. Saknas den används standardvärdet."""
    if key not in config.SETTINGS:
        raise config.ConfigError(f"okänd inställning: {key!r}")
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    value = row[0] if row else config.SETTINGS[key].default
    try:
        return config.validate(key, value)
    except config.ConfigError as exc:
        raise config.ConfigError(f"ogiltigt värde för {key}: {exc}") from exc


def all_settings(conn: sqlite3.Connection) -> dict[str, str]:
    return {key: get_setting(conn, key) for key in config.SETTINGS}


def set_setting(conn: sqlite3.Connection, key: str, value: str, source: str = "cli", internal: bool = False) -> str:
    if key in config.SETTINGS and not config.SETTINGS[key].user_settable and not internal:
        raise config.ConfigError(f"{key} sätts av D.A.G.A.G. själv och kan inte ändras för hand")
    normalized = config.validate(key, value)
    with transaction(conn):
        old = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, normalized),
        )
        _audit(conn, source, "settings.set", {"key": key, "old": old[0] if old else None, "new": normalized})
    return normalized


def _audit(conn: sqlite3.Connection, source: str, action: str, details: dict | None = None, run_id: int | None = None) -> None:
    conn.execute(
        "INSERT INTO audit_log(ts, run_id, source, action, details) VALUES (?, ?, ?, ?, ?)",
        (now_iso(), run_id, source, action, json.dumps(details, ensure_ascii=False) if details else None),
    )


def audit(conn: sqlite3.Connection, source: str, action: str, details: dict | None = None, run_id: int | None = None) -> None:
    """Skriver en audit-rad i en egen transaktion."""
    with transaction(conn):
        _audit(conn, source, action, details, run_id)


def main() -> int:
    conn = connect()
    try:
        version = init(conn)
    finally:
        conn.close()
    print(f"Databas klar: {paths.db_file()} (schema v{version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

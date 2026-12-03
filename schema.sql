-- Dagag databasschema = migration 1 (CONTRACT.md sektion 14).
-- Hålls som aktuell totalbild; nya migrationer läggs i dagag/core/db.py MIGRATIONS och här samtidigt.
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    boot_id TEXT NOT NULL,
    clock_synced INTEGER NOT NULL,
    type TEXT NOT NULL,
    target TEXT,
    trigger TEXT NOT NULL,
    overall TEXT NOT NULL,
    root_cause TEXT,
    ip TEXT,
    gateway TEXT,
    dhcp_server TEXT,
    switch_name TEXT,
    switch_port TEXT,
    vlan TEXT,
    result_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    run_id INTEGER,
    source TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT
);
CREATE INDEX IF NOT EXISTS idx_audit_run ON audit_log(run_id);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

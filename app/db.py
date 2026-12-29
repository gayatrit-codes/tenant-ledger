from contextlib import contextmanager
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS firms (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS api_keys (
  key_hash TEXT PRIMARY KEY, firm_id INTEGER NOT NULL REFERENCES firms(id),
  username TEXT NOT NULL, role TEXT NOT NULL CHECK (role IN ('reader','writer','approver')));
CREATE TABLE IF NOT EXISTS files (
  id INTEGER PRIMARY KEY, firm_id INTEGER NOT NULL REFERENCES firms(id),
  file_key TEXT NOT NULL, business_ts TEXT NOT NULL, sha256 TEXT NOT NULL,
  status TEXT NOT NULL, load_type TEXT, uploaded_by TEXT NOT NULL, approved_by TEXT,
  received_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (firm_id, sha256));
CREATE TABLE IF NOT EXISTS entries (
  id INTEGER PRIMARY KEY, firm_id INTEGER NOT NULL REFERENCES firms(id),
  file_id INTEGER REFERENCES files(id),
  external_id TEXT NOT NULL, client_ref TEXT NOT NULL,
  type TEXT NOT NULL CHECK (type IN ('deposit','withdrawal','fee','transfer')),
  amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
  currency TEXT NOT NULL, occurred_on TEXT NOT NULL,
  extra TEXT NOT NULL DEFAULT '{}', row_hash TEXT NOT NULL,
  load_type TEXT NOT NULL CHECK (load_type IN ('NEW','ADDED','AMENDED')),
  record_status TEXT NOT NULL DEFAULT 'A' CHECK (record_status IN ('A','S','D')),
  reverses_id INTEGER REFERENCES entries(id),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')));
CREATE UNIQUE INDEX IF NOT EXISTS ux_entries_active
  ON entries(firm_id, external_id) WHERE record_status = 'A';
CREATE UNIQUE INDEX IF NOT EXISTS ux_entries_reversal
  ON entries(reverses_id) WHERE reverses_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY, firm_id INTEGER, actor TEXT NOT NULL, action TEXT NOT NULL,
  detail TEXT, at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')));

CREATE TRIGGER IF NOT EXISTS entries_no_delete BEFORE DELETE ON entries
BEGIN SELECT RAISE(ABORT, 'entries are append-only'); END;
CREATE TRIGGER IF NOT EXISTS entries_immutable BEFORE UPDATE ON entries
WHEN NEW.firm_id IS NOT OLD.firm_id OR NEW.external_id IS NOT OLD.external_id
  OR NEW.client_ref IS NOT OLD.client_ref OR NEW.type IS NOT OLD.type
  OR NEW.amount_minor IS NOT OLD.amount_minor OR NEW.currency IS NOT OLD.currency
  OR NEW.occurred_on IS NOT OLD.occurred_on OR NEW.extra IS NOT OLD.extra
  OR NEW.row_hash IS NOT OLD.row_hash OR NEW.reverses_id IS NOT OLD.reverses_id
BEGIN SELECT RAISE(ABORT, 'entries are immutable; only record_status may change'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
"""

def connect(path: str = "ledger.db") -> sqlite3.Connection:
    # isolation_level=None: autocommit, so we control transactions with explicit BEGIN IMMEDIATE
    conn = sqlite3.connect(path, timeout=5, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)

@contextmanager
def tx(conn):
    # one all-or-nothing write; BEGIN IMMEDIATE takes the write lock up front
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")
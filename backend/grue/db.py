"""SQLite : un seul fichier, SQL brut, pas de framework de migrations (choix du brief)."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from .config import get_settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS http_cache (
    key         TEXT PRIMARY KEY,
    url         TEXT NOT NULL,
    status      INTEGER NOT NULL,
    content_type TEXT NOT NULL,
    body        BLOB NOT NULL,
    synthetic   INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS state_fields (
    session_id  TEXT NOT NULL,
    field       TEXT NOT NULL,
    value_json  TEXT NOT NULL,
    source      TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (session_id, field)
);
CREATE TABLE IF NOT EXISTS suggestions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL,
    field       TEXT NOT NULL,
    value_json  TEXT NOT NULL,
    source      TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS parcels (
    session_id  TEXT PRIMARY KEY,
    card_json   TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS placements (
    session_id  TEXT PRIMARY KEY,
    placement_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS photos (
    id          TEXT PRIMARY KEY,
    session_id  TEXT NOT NULL,
    meta_json   TEXT NOT NULL,
    data        BLOB NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS chat_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL,
    role        TEXT NOT NULL,
    content     TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS waitlist (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    email       TEXT NOT NULL UNIQUE,
    project_type TEXT NOT NULL,
    commune     TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

_lock = threading.Lock()
_connections: dict[str, sqlite3.Connection] = {}


def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    """One shared connection per DB file (check_same_thread off; writes serialized by SQLite)."""
    path = db_path or get_settings().db_path
    key = str(path)
    with _lock:
        conn = _connections.get(key)
        if conn is None:
            path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(key, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=5000")
            conn.executescript(_SCHEMA)
            conn.commit()
            _connections[key] = conn
        return conn


def reset_connections() -> None:
    """Ferme toutes les connexions (utilisé par les tests)."""
    with _lock:
        for conn in _connections.values():
            conn.close()
        _connections.clear()

"""Base de datos SQLite local."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "criterio.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    handle TEXT NOT NULL UNIQUE,
    name TEXT,
    x_user_id TEXT,
    category TEXT DEFAULT 'otro',
    leaning TEXT DEFAULT 'no_aplica',
    active INTEGER DEFAULT 1,
    last_seen_id TEXT,
    last_collected_at TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    x_post_id TEXT UNIQUE,
    account_id INTEGER REFERENCES accounts(id) ON DELETE SET NULL,
    author_handle TEXT NOT NULL,
    text TEXT NOT NULL,
    url TEXT,
    posted_at TEXT,
    collected_at TEXT,
    source TEXT DEFAULT 'x',          -- x | manual | demo
    status TEXT DEFAULT 'nuevo'       -- nuevo | analizado | descartado | error
);

CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    verdict TEXT NOT NULL,
    confidence REAL,
    claim TEXT,
    explanation TEXT,
    sources TEXT,                     -- JSON [{title,url}]
    draft TEXT,
    final_text TEXT,
    review_status TEXT DEFAULT 'pendiente',  -- pendiente | aprobado | rechazado | publicado
    published_id TEXT,
    published_at TEXT,
    publish_mode TEXT,
    model TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    searches INTEGER,
    is_example INTEGER DEFAULT 0,
    created_at TEXT,
    reviewed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_posts_status ON posts(status);
CREATE INDEX IF NOT EXISTS idx_analyses_review ON analyses(review_status);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    with conn() as c:
        c.executescript(SCHEMA)


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def rows(cursor) -> list[dict]:
    out = []
    for r in cursor.fetchall():
        d = dict(r)
        if "sources" in d and isinstance(d["sources"], str):
            try:
                d["sources"] = json.loads(d["sources"])
            except json.JSONDecodeError:
                d["sources"] = []
        out.append(d)
    return out

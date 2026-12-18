"""SQLite storage for links."""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Dict, List

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""


def db_path() -> str:
    return os.path.join(config.DATA_DIR, "shelf.db")


def _row_to_dict(row: sqlite3.Row) -> Dict:
    return {
        "id": row["id"],
        "url": row["url"],
        "title": row["title"],
        "created_at": row["created_at"],
    }


def list_links() -> List[Dict]:
    path = db_path()
    if not os.path.exists(path):
        return []
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, url, title, created_at FROM links ORDER BY id DESC"
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def add_link(url: str, title: str) -> Dict:
    os.makedirs(config.DATA_DIR, exist_ok=True)
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(sqlite3.connect(db_path())) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute(SCHEMA)
        cursor = conn.execute(
            "INSERT INTO links (url, title, created_at) VALUES (?, ?, ?)",
            (url, title, created_at),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, url, title, created_at FROM links WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return _row_to_dict(row)

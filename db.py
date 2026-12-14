"""Open and initialize the monitor's SQLite database."""

from contextlib import closing
import os
from pathlib import Path
import sqlite3

PROJECT_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("UPTIME_DB_PATH", PROJECT_DIR / "uptime.db"))
DEMO_DB_PATH = PROJECT_DIR / "demo.db"


def connect(path=DB_PATH):
    connection = sqlite3.connect(path, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(path=DB_PATH):
    schema = (PROJECT_DIR / "schema.sql").read_text(encoding="utf-8")
    with closing(connect(path)) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(schema)


def add_site(connection, url):
    connection.execute("INSERT OR IGNORE INTO sites (url) VALUES (?)", (url,))
    return connection.execute("SELECT id FROM sites WHERE url = ?", (url,)).fetchone()["id"]


def insert_check(connection, site_id, result):
    """Insert one result using the caller's transaction."""
    cursor = connection.execute(
        """
        INSERT INTO checks (
            site_id, checked_at, status_code, response_ms, dns_ms,
            connect_ms, is_up, error
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            site_id, result.checked_at, result.status_code, result.response_ms,
            result.dns_ms, result.connect_ms, result.is_up, result.error,
        ),
    )
    return cursor.lastrowid


def record_round(connection, check_ids):
    """Mark all checks from a completed round using its final check ID."""
    if check_ids:
        connection.executemany(
            "INSERT INTO check_rounds (check_id, round_id) VALUES (?, ?)",
            [(check_id, check_ids[-1]) for check_id in check_ids],
        )

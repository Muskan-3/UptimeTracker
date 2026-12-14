"""Open and initialize the monitor's SQLite database."""

from contextlib import closing
import os
from pathlib import Path
import sqlite3

PROJECT_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("UPTIME_DB_PATH", PROJECT_DIR / "uptime.db"))
DEMO_DB_PATH = PROJECT_DIR / "demo.db"


def connect(path=DB_PATH):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(path=DB_PATH):
    schema = (PROJECT_DIR / "schema.sql").read_text(encoding="utf-8")
    with closing(connect(path)) as connection:
        connection.executescript(schema)

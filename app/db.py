import os
import sqlite3
from collections.abc import Iterator
from pathlib import Path
from fastapi import HTTPException

DB_PATH = Path(os.getenv("STATCAST_DB", "statcast.db"))
SCHEMA = Path(__file__).with_name("schema.sql")


def connect(path: Path) -> sqlite3.Connection:
    """Read-write connection for ingestion. Creates the file and tables."""
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text())
    return conn

def connect_readonly(path: Path) -> sqlite3.Connection:
    """Connection for the API. Raises if the file is missing."""
    conn = sqlite3.connect(
        f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request."""
    try:
        conn = connect_readonly(DB_PATH)
    except sqlite3.OperationalError:
        # The file is missing or unreadable: the service is down, not broken.
        raise HTTPException(503, "Database unavailable") from None
    try:
        yield conn
    finally:
        conn.close()
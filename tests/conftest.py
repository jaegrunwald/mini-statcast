import csv

import pytest
from fastapi.testclient import TestClient

from app.db import connect, connect_readonly, get_db
from app.ingestion import ingest_csv
from app.main import app

GOOD_ROW = {
    "game_pk": "1", "at_bat_number": "1", "pitch_number": "1",
    "game_date": "2024-04-01", "home_team": "CHC", "away_team": "COL",
    "pitcher": "100", "batter": "200", "player_name": "Doe, John",
    "stand": "L", "p_throws": "R",
    "pitch_type": "FF", "pitch_name": "4-Seam Fastball",
    "release_speed": "95.0", "release_spin_rate": "2300",
    "type": "S", "description": "called_strike", "events": "",
}


@pytest.fixture
def make_row():
    """A valid CSV row, with any fields overridden."""
    return lambda **overrides: {**GOOD_ROW, **overrides}


@pytest.fixture
def write_csv(tmp_path):
    def _write(rows):
        path = tmp_path / "pitches.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=GOOD_ROW)
            writer.writeheader()
            writer.writerows(rows)
        return path
    return _write


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture
def conn(db_path):
    connection = connect(db_path)
    yield connection
    connection.close()


@pytest.fixture
def rejects_path(tmp_path):
    return tmp_path / "rejected.jsonl"


@pytest.fixture
def load(conn, write_csv, rejects_path):
    """Write rows to a CSV, ingest it, and return the report."""
    return lambda rows, **options: ingest_csv(conn, write_csv(rows), rejects_path, **options)


@pytest.fixture
def client(conn, db_path):
    """API client pointed at the temporary database."""
    def override():
        db = connect_readonly(db_path)
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()
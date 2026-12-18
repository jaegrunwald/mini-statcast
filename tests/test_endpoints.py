from fastapi.testclient import TestClient

from app.main import app


def test_unknown_game_returns_404(client):
    assert client.get("/games/999/summary").status_code == 404


def test_invalid_batter_hand_returns_422(client):
    assert client.get("/pitchers/100/arsenal?batter_hand=X").status_code == 422


def test_game_summary(client, load, make_row):
    load([
        # Pitcher 100 strikes out batter 1 and walks batter 2
        make_row(at_bat_number="1", pitch_number="1", description="called_strike"),
        make_row(at_bat_number="1", pitch_number="2", description="swinging_strike"),
        make_row(at_bat_number="1", pitch_number="3", description="foul_tip", events="strikeout"),
        make_row(at_bat_number="2", pitch_number="1", type="B", description="ball", events="walk"),
        # Pitcher 300 gives up a single to batter 3
        make_row(at_bat_number="3", pitch_number="1", pitcher="300", player_name="Roe, Rich",
                 type="X", description="hit_into_play", events="single"),
    ])

    body = client.get("/games/1/summary").json()

    assert body == {
        "game_pk": 1, "game_date": "2024-04-01", "home_team": "CHC", "away_team": "COL",
        "total_pitches": 5,
        "pitchers": [
            {"player_id": 100, "full_name": "Doe, John", "pitches": 4, "balls": 1,
             "strikes": 3, "whiffs": 2, "batters_faced": 2, "strikeouts": 1, "walks": 1},
            {"player_id": 300, "full_name": "Roe, Rich", "pitches": 1, "balls": 0,
             "strikes": 1, "whiffs": 0, "batters_faced": 1, "strikeouts": 0, "walks": 0},
        ],
    }
    assert sum(p["pitches"] for p in body["pitchers"]) == body["total_pitches"]


def test_health_ok(client, load, make_row):
    load([make_row()])
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "pitches": 1}


def test_health_when_db_file_is_missing(tmp_path, monkeypatch):
    missing = tmp_path / "missing.db"
    monkeypatch.setattr("app.db.DB_PATH", missing)

    response = TestClient(app).get("/health")

    assert response.status_code == 503
    assert not missing.exists()  # read-only mode must not create it


def test_health_when_db_has_no_tables(tmp_path, monkeypatch):
    empty = tmp_path / "empty.db"
    empty.touch()
    monkeypatch.setattr("app.db.DB_PATH", empty)

    assert TestClient(app).get("/health").status_code == 503


def test_root_redirects_to_viewer(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/viewer/"


def test_viewer_serves_html(client):
    response = client.get("/viewer/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

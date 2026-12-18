import pytest

from app.ingestion import IngestReport


def pa(at_bat, events, stand="L", batter="200", description="hit_into_play", type="X", pitch=1):
    """One plate appearance's final pitch, by pitcher 100."""
    return dict(
        at_bat_number=str(at_bat), pitch_number=str(pitch), batter=batter, stand=stand,
        events=events, description=description, type=type,
    )


@pytest.fixture
def batters(client, load, make_row):
    load([make_row(**r) for r in [
        # Batter 200: single, strikeout (2 pitches, 1 whiff), home run, walk
        pa(1, "single"),
        pa(2, "", description="called_strike", type="S", pitch=1),
        pa(2, "strikeout", description="swinging_strike", type="S", pitch=2),
        pa(3, "home_run"),
        pa(4, "walk", description="ball", type="B"),
        # Batter 201: out, hit by pitch, sac fly
        pa(5, "field_out", batter="201", stand="R"),
        pa(6, "hit_by_pitch", batter="201", stand="R", description="hit_by_pitch", type="B"),
        pa(7, "sac_fly", batter="201", stand="R"),
        # Batter 202, a switch hitter: double batting left, out batting right
        pa(8, "double", batter="202", stand="L"),
        pa(9, "field_out", batter="202", stand="R"),
        # Batter 203: a walk only, so no at bats
        pa(10, "walk", batter="203", stand="R", description="ball", type="B"),
    ]])
    return lambda query="": client.get(f"/pitchers/100/batters{query}")


def line(body, player_id):
    return next(b for b in body["batters"] if b["player_id"] == player_id)


def test_counts_and_rates(batters):
    body = batters().json()

    assert line(body, 200) == {
        "player_id": 200, "full_name": None, "bats": "L",
        "plate_appearances": 4, "at_bats": 3, "hits": 2, "doubles": 0, "triples": 0,
        "home_runs": 1, "walks": 1, "hit_by_pitch": 0, "sac_flies": 0, "strikeouts": 1,
        "pitches": 5, "whiffs": 1,
        "avg": 0.667,  # 2 / 3
        "obp": 0.75,   # (2 H + 1 BB) / (3 AB + 1 BB)
        "slg": 1.667,  # (1 + 4 total bases) / 3
    }


def test_hit_by_pitch_and_sac_fly_are_not_at_bats(batters):
    b = line(batters().json(), 201)
    assert (b["plate_appearances"], b["at_bats"], b["hit_by_pitch"], b["sac_flies"]) == (3, 1, 1, 1)
    # OBP: (0 H + 1 HBP) / (1 AB + 1 HBP + 1 SF). A sac fly counts against OBP.
    assert (b["avg"], b["obp"], b["slg"]) == (0.0, 0.333, 0.0)


def test_rates_are_null_without_at_bats(batters):
    b = line(batters().json(), 203)
    assert (b["plate_appearances"], b["at_bats"]) == (1, 0)
    assert b["avg"] is None and b["slg"] is None
    assert b["obp"] == 1.0  # a walk still counts for OBP


def test_switch_hitter_bats_s(batters):
    b = line(batters().json(), 202)
    assert (b["bats"], b["at_bats"], b["hits"], b["doubles"], b["slg"]) == ("S", 2, 1, 1, 1.0)


def test_sorted_by_plate_appearances(batters):
    assert [b["player_id"] for b in batters().json()["batters"]] == [200, 201, 202, 203]


def test_batter_hand_filter(batters):
    body = batters("?batter_hand=L").json()

    assert [b["player_id"] for b in body["batters"]] == [200, 202]
    assert line(body, 202)["bats"] == "L"  # the switch hitter, from the left side only
    assert line(body, 202)["plate_appearances"] == 1


def test_bad_batter_hand_returns_422(batters):
    assert batters("?batter_hand=X").status_code == 422


def test_unknown_pitcher_returns_404(client):
    assert client.get("/pitchers/999/batters").status_code == 404


def test_names_from_batter_names_the_batter_only(conn, load, make_row):
    load([make_row(player_name="Doe, John")])  # pitcher search: pitcher 100's name

    report = load([make_row(player_name="Smith, Sam")], names_from="batter")

    assert report == IngestReport(read=1, unchanged=1)  # same pitch, so nothing changed
    assert dict(conn.execute("SELECT player_id, full_name FROM players")) == {
        100: "Doe, John",
        200: "Smith, Sam",
    }

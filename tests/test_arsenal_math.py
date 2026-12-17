import pytest

TEN_PITCHES = [
    ("FF", "swinging_strike"), ("FF", "foul_tip"), ("FF", "foul"),
    ("FF", "hit_into_play"), ("FF", "ball"), ("SL", "swinging_strike"), ("SL", "foul"), ("SL", "foul"),
    ("CU", "ball"), ("CU", "called_strike"),
]

@pytest.fixture
def arsenal(client, load, make_row):
    load([
        make_row(pitch_number=str(i), pitch_type=pitch_type, description=description)
        for i, (pitch_type, description) in enumerate(TEN_PITCHES, start=1)
    ])
    body = client.get("/pitchers/100/arsenal").json()
    return {p["pitch_type"]: p for p in body["arsenal"]}

def test_mix_is_calculated_within_the_batter_hand_filter(client, load, make_row):
    load([
        make_row(pitch_number="1", stand="L", pitch_type="FF"),
        make_row(pitch_number="2", stand="L", pitch_type="SL"),
        make_row(pitch_number="3", stand="R", pitch_type="FF"),
        make_row(pitch_number="4", stand="R", pitch_type="FF"),
    ])

    body = client.get("/pitchers/100/arsenal?batter_hand=L").json()

    assert body["total_pitches"] == 2
    assert {p["pitch_type"]: p["mix_pct"] for p in body["arsenal"]} == {"FF": 50.0, "SL": 50.0}

def test_fastball(arsenal):
    ff = arsenal["FF"]
    assert (ff["mix_pct"], ff["swings"], ff["whiffs"], ff["whiff_pct"]) == (50.0, 4, 2, 50.0)


def test_slider(arsenal):
    sl = arsenal["SL"]
    assert (sl["mix_pct"], sl["swings"], sl["whiffs"], sl["whiff_pct"]) == (30.0, 3, 1, 33.3)


def test_curveball_with_no_swings_has_null_whiff_pct(arsenal):
    cu = arsenal["CU"]
    assert (cu["mix_pct"], cu["swings"], cu["whiffs"]) == (20.0, 0, 0)
    assert cu["whiff_pct"] is None
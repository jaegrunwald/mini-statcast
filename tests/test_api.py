def test_csv_to_arsenal_end_to_end(client, make_row, load):
    report = load([
        make_row(pitch_number="1"),
        make_row(pitch_number="2"),
        make_row(pitch_number="3", pitch_type="SL", pitch_name="Slider"),
    ])
    assert report.inserted == 3

    response = client.get("/pitchers/100/arsenal")

    assert response.status_code == 200
    assert response.json() == {
        "player_id": 100,
        "full_name": "Doe, John",
        "total_pitches": 3,
        "arsenal": [
            {"pitch_type": "FF", "pitch_name": "4-Seam Fastball", "pitches": 2, "mix_pct": 66.7,
            "avg_velocity": 95.0, "avg_spin": 2300.0,
            "swings": 0, "whiffs": 0, "whiff_pct": None},
            {"pitch_type": "SL", "pitch_name": "Slider", "pitches": 1, "mix_pct": 33.3,
            "avg_velocity": 95.0, "avg_spin": 2300.0,
            "swings": 0, "whiffs": 0, "whiff_pct": None},
            ],
    }


def test_unknown_pitcher_returns_404(client):
    assert client.get("/pitchers/999/arsenal").status_code == 404
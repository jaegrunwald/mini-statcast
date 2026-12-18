import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.ingestion import IngestReport, MissingHeaderError, ingest_csv

ROOT = Path(__file__).parent.parent


def count_pitches(conn):
    return conn.execute("SELECT COUNT(*) FROM pitches").fetchone()[0]


def read_rejects(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_second_run_changes_nothing(conn, load, make_row):
    rows = [make_row(pitch_number="1"), make_row(pitch_number="2", release_speed="")]

    assert load(rows) == IngestReport(read=2, inserted=2)
    assert load(rows) == IngestReport(read=2, unchanged=2)
    assert count_pitches(conn) == 2


def test_corrected_pitch_type_is_an_update(conn, load, make_row):
    load([make_row(pitch_type="FF")])

    assert load([make_row(pitch_type="SI")]) == IngestReport(read=1, updated=1)
    assert conn.execute("SELECT pitch_type FROM pitches").fetchall() == [("SI",)]


@pytest.mark.parametrize("bad_values, bad_fields", [
    ({"pitch_type": ""}, {"pitch_type"}),
    ({"release_speed": "fast"}, {"release_speed"}),
    ({"release_speed": "950"}, {"release_speed"}),
    ({"release_spin_rate": "-5"}, {"release_spin_rate"}),
    ({"game_pk": ""}, {"game_pk"}),
    ({"pitcher": ""}, {"pitcher"}),
    ({"batter": ""}, {"batter"}),
    ({"game_pk": "9" * 25}, {"game_pk"}),
    ({"description": "teleported"}, {"description"}),
    ({"events": "teleported"}, {"events"}),
    ({"pitcher": "", "pitch_type": "", "release_speed": "950"},
     {"pitcher", "pitch_type", "release_speed"}),
])
def test_bad_row_is_rejected_and_next_row_still_loads(
    conn, load, make_row, rejects_path, bad_values, bad_fields
):
    bad = make_row(pitch_number="1", **bad_values)

    report = load([bad, make_row(pitch_number="2")])

    assert report == IngestReport(read=2, inserted=1, rejected=1)
    assert conn.execute("SELECT pitch_number FROM pitches").fetchall() == [(2,)]
    [reject] = read_rejects(rejects_path)
    assert reject["line"] == 2  # line 1 is the header
    assert reject["row"] == bad
    assert {e["field"] for e in reject["errors"]} == bad_fields


def test_rejects_file_only_describes_the_latest_run(load, make_row, rejects_path):
    load([make_row(pitch_type="")])
    load([make_row()])
    assert read_rejects(rejects_path) == []


def test_missing_header_loads_nothing(conn, tmp_path, rejects_path):
    path = tmp_path / "no_header.csv"
    path.write_text("game_pk,pitcher\n1,100\n")

    with pytest.raises(MissingHeaderError, match="pitch_type"):
        ingest_csv(conn, path, rejects_path)
    assert count_pitches(conn) == 0


def test_unexpected_error_rolls_back_the_whole_file(conn, load, make_row, monkeypatch):
    from app import ingestion
    real_save = ingestion.save_pitch

    def fail_on_second(conn, row, *options):
        if row.pitch_number == 2:
            raise RuntimeError("boom")
        return real_save(conn, row, *options)

    monkeypatch.setattr(ingestion, "save_pitch", fail_on_second)
    with pytest.raises(RuntimeError):
        load([make_row(pitch_number="1"), make_row(pitch_number="2")])
    assert count_pitches(conn) == 0


def test_real_game_file(conn, rejects_path):
    """The two rejects are the automatic balls of an intentional walk."""
    report = ingest_csv(conn, ROOT / "data/savant_data.csv", rejects_path)

    assert report == IngestReport(read=297, inserted=295, rejected=2)
    assert [r["row"]["description"] for r in read_rejects(rejects_path)] == ["automatic_ball"] * 2


def run_cli(csv_path, tmp_path):
    return subprocess.run(
        [sys.executable, "ingest.py", csv_path,
         "--db", tmp_path / "cli.db", "--rejects", tmp_path / "cli.jsonl"],
        cwd=ROOT, capture_output=True, text=True,
    )


def test_cli_exits_zero_when_only_rows_are_bad(tmp_path, write_csv, make_row):
    result = run_cli(write_csv([make_row(pitch_type="")]), tmp_path)
    assert result.returncode == 0, result.stderr


def test_cli_fails_on_missing_file(tmp_path):
    result = run_cli(tmp_path / "nope.csv", tmp_path)
    assert result.returncode != 0
    assert "no such file" in result.stderr
    assert not (tmp_path / "cli.db").exists()


def test_cli_fails_on_missing_header(tmp_path):
    path = tmp_path / "no_header.csv"
    path.write_text("game_pk,pitcher\n1,100\n")
    result = run_cli(path, tmp_path)
    assert result.returncode != 0
    assert "missing required columns" in result.stderr

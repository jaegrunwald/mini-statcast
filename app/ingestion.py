import csv
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from app.models import PitchRow

Outcome = Literal["inserted", "updated", "unchanged"]
# Savant puts the searched-for player in player_name: the pitcher in a pitcher
# search, the batter in a batter search. The file itself does not say which.
NamesFrom = Literal["pitcher", "batter"]

UPSERT_GAME = """
INSERT INTO games (game_pk, game_date, home_team, away_team)
VALUES (:game_pk, :game_date, :home_team, :away_team)
ON CONFLICT (game_pk) DO UPDATE SET
    game_date = excluded.game_date,
    home_team = excluded.home_team,
    away_team = excluded.away_team
"""

# COALESCE: a batter row with no name must not erase a name we already have.
UPSERT_PLAYER = """
INSERT INTO players (player_id, full_name) VALUES (?, ?)
ON CONFLICT (player_id) DO UPDATE SET
    full_name = COALESCE(excluded.full_name, players.full_name)
"""

KEY_COLUMNS = ("game_pk", "at_bat_number", "pitch_number")
VALUE_COLUMNS = (
    "pitcher_id", "batter_id", "batter_hand", "pitcher_hand",
    "pitch_type", "pitch_name", "release_speed", "release_spin_rate",
    "result_type", "description", "events", "is_swing", "is_whiff",
)
ALL_COLUMNS = KEY_COLUMNS + VALUE_COLUMNS

# Column names are constants above, never user input. Values are always bound.
UPSERT_PITCH = f"""
INSERT INTO pitches ({", ".join(ALL_COLUMNS)})
VALUES ({", ".join(":" + c for c in ALL_COLUMNS)})
ON CONFLICT ({", ".join(KEY_COLUMNS)}) DO UPDATE SET
    {", ".join(f"{c} = excluded.{c}" for c in VALUE_COLUMNS)}
WHERE ({", ".join("pitches." + c for c in VALUE_COLUMNS)})
   IS NOT ({", ".join("excluded." + c for c in VALUE_COLUMNS)})
"""

PITCH_EXISTS = """
SELECT 1 FROM pitches
WHERE game_pk = ? AND at_bat_number = ? AND pitch_number = ?
"""


class MissingHeaderError(Exception):
    """The CSV lacks columns we need, so no row in it can be trusted."""


@dataclass
class IngestReport:
    """Pitch counts for one file. read = the sum of the other four."""

    read: int = 0
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    rejected: int = 0


def save_pitch(
    conn: sqlite3.Connection, row: PitchRow, names_from: NamesFrom = "pitcher"
) -> Outcome:
    # Parents first, or the foreign keys on pitches will fail.
    conn.execute(UPSERT_GAME, {
        "game_pk": row.game_pk,
        "game_date": row.game_date.isoformat(),
        "home_team": row.home_team,
        "away_team": row.away_team,
    })
    # Only the named player gets the name; COALESCE in UPSERT_PLAYER keeps the other's.
    pitcher_name = row.player_name if names_from == "pitcher" else None
    batter_name = row.player_name if names_from == "batter" else None
    conn.execute(UPSERT_PLAYER, (row.pitcher, pitcher_name))
    conn.execute(UPSERT_PLAYER, (row.batter, batter_name))
    # The upsert reports 1 changed row for both an insert and an update, so
    # look first to tell them apart.
    exists = conn.execute(
        PITCH_EXISTS, (row.game_pk, row.at_bat_number, row.pitch_number)
    ).fetchone()
    cursor = conn.execute(UPSERT_PITCH, {
        "game_pk": row.game_pk,
        "at_bat_number": row.at_bat_number,
        "pitch_number": row.pitch_number,
        "pitcher_id": row.pitcher,
        "batter_id": row.batter,
        "batter_hand": row.stand,
        "pitcher_hand": row.p_throws,
        "pitch_type": row.pitch_type,
        "pitch_name": row.pitch_name,
        "release_speed": row.release_speed,
        "release_spin_rate": row.release_spin_rate,
        "result_type": row.type,
        "description": row.description,
        "events": row.events,
        "is_swing": int(row.is_swing),
        "is_whiff": int(row.is_whiff),
    })
    if not exists:
        return "inserted"
    return "updated" if cursor.rowcount else "unchanged"


def check_header(fieldnames: list[str] | None) -> None:
    # Every column must be present, even those whose values may be blank. If
    # release_speed vanished, a re-run would overwrite good velocities with NULL.
    missing = [c for c in PitchRow.model_fields if c not in (fieldnames or [])]
    if missing:
        raise MissingHeaderError(f"missing required columns: {', '.join(missing)}")


def describe_rejection(line: int, raw: dict, error: ValidationError) -> str:
    """One JSON line holding every reason the row failed, not just the first."""
    return json.dumps({
        "line": line,
        "errors": [
            {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
            for e in error.errors()
        ],
        "row": raw,
    }, ensure_ascii=False)


def ingest_csv(
    conn: sqlite3.Connection,
    csv_path: Path,
    rejects_path: Path,
    names_from: NamesFrom = "pitcher",
) -> IngestReport:
    """Load a CSV in one transaction. Bad rows go to rejects_path.

    rejects_path is overwritten, so it always describes the latest run.
    """
    report = IngestReport()
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        check_header(reader.fieldnames)
        # "with conn" commits at the end, or rolls the whole file back on an error.
        with rejects_path.open("w", encoding="utf-8") as rejects, conn:
            for raw in reader:
                report.read += 1
                try:
                    row = PitchRow.model_validate(raw)
                except ValidationError as error:
                    report.rejected += 1
                    rejects.write(describe_rejection(reader.line_num, raw, error) + "\n")
                    continue
                outcome = save_pitch(conn, row, names_from)
                setattr(report, outcome, getattr(report, outcome) + 1)
    return report

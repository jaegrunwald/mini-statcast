import sqlite3

from app.pitch_rules import (
    AT_BAT_EVENTS, HITS, PA_EVENTS, SAC_FLIES, STRIKEOUTS, WALKS,
)

ARSENAL = """
SELECT pitch_type,
       MAX(pitch_name) AS pitch_name,
       COUNT(*)        AS pitches,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS mix_pct,
       ROUND(AVG(release_speed), 1)     AS avg_velocity,
       ROUND(AVG(release_spin_rate), 0) AS avg_spin,
       SUM(is_swing)   AS swings,
       SUM(is_whiff)   AS whiffs,
       ROUND(100.0 * SUM(is_whiff) / NULLIF(SUM(is_swing), 0), 1) AS whiff_pct
FROM pitches
WHERE pitcher_id = :player_id
  AND (:batter_hand IS NULL OR batter_hand = :batter_hand)
GROUP BY pitch_type
ORDER BY pitches DESC, pitch_type
"""

def sql_list(values) -> str:
# Turn constants (neveer use input) into 'a', 'b' for an IN (...) list.
   return ",".join(f"'{v}'" for v in sorted(values))

def get_player(conn: sqlite3.Connection, player_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT player_id, full_name FROM players WHERE player_id = ?", (player_id,)
    ).fetchone()


def get_arsenal(
    conn: sqlite3.Connection, player_id: int, batter_hand: str | None = None
) -> list[dict]:
    rows = conn.execute(
        ARSENAL, {"player_id": player_id, "batter_hand": batter_hand}
    )
    return [dict(r) for r in rows]



GAME = "SELECT game_pk, game_date, home_team, away_team FROM games WHERE game_pk = ?"

GAME_PITCHERS = f"""
SELECT p.pitcher_id AS player_id,
       pl.full_name,
       COUNT(*) AS pitches,
       COUNT(*) FILTER (WHERE p.result_type = 'B')        AS balls,
       COUNT(*) FILTER (WHERE p.result_type IN ('S', 'X')) AS strikes,
       COUNT(*) FILTER (WHERE p.is_whiff = 1)             AS whiffs,
       COUNT(DISTINCT p.at_bat_number)                    AS batters_faced,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(STRIKEOUTS)})) AS strikeouts,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(WALKS)}))      AS walks
FROM pitches AS p
JOIN players AS pl ON pl.player_id = p.pitcher_id
WHERE p.game_pk = :game_pk
GROUP BY p.pitcher_id
ORDER BY MIN(p.at_bat_number)
"""


def get_game(conn: sqlite3.Connection, game_pk: int) -> sqlite3.Row | None:
    return conn.execute(GAME, (game_pk,)).fetchone()


def count_game_pitches(conn: sqlite3.Connection, game_pk: int) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM pitches WHERE game_pk = ?", (game_pk,)
    ).fetchone()[0]


def get_game_pitchers(conn: sqlite3.Connection, game_pk: int) -> list[dict]:
    return [dict(r) for r in conn.execute(GAME_PITCHERS, {"game_pk": game_pk})]


def count_pitches(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM pitches").fetchone()[0]


# A plate appearance is credited to whoever threw its final pitch (where the
# `events` result is recorded).
BATTERS_VS_PITCHER = f"""
SELECT p.batter_id AS player_id,
       pl.full_name,
       CASE WHEN COUNT(DISTINCT p.batter_hand) > 1 THEN 'S'
            ELSE MAX(p.batter_hand) END AS bats,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(PA_EVENTS)}))     AS plate_appearances,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(AT_BAT_EVENTS)})) AS at_bats,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(HITS)}))          AS hits,
       COUNT(*) FILTER (WHERE p.events = 'double')                     AS doubles,
       COUNT(*) FILTER (WHERE p.events = 'triple')                     AS triples,
       COUNT(*) FILTER (WHERE p.events = 'home_run')                   AS home_runs,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(WALKS)}))         AS walks,
       COUNT(*) FILTER (WHERE p.events = 'hit_by_pitch')               AS hit_by_pitch,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(SAC_FLIES)}))     AS sac_flies,
       COUNT(*) FILTER (WHERE p.events IN ({sql_list(STRIKEOUTS)}))    AS strikeouts,
       COUNT(*)                                                         AS pitches,
       COUNT(*) FILTER (WHERE p.is_whiff = 1)                          AS whiffs
FROM pitches AS p
JOIN players AS pl ON pl.player_id = p.batter_id
WHERE p.pitcher_id = :player_id
  AND (:batter_hand IS NULL OR p.batter_hand = :batter_hand)
GROUP BY p.batter_id
ORDER BY plate_appearances DESC, pitches DESC, p.batter_id
"""


def get_batters_vs_pitcher(
    conn: sqlite3.Connection, player_id: int, batter_hand: str | None = None
) -> list[dict]:
    rows = conn.execute(
        BATTERS_VS_PITCHER, {"player_id": player_id, "batter_hand": batter_hand}
    )
    return [dict(r) for r in rows]

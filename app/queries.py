import sqlite3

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
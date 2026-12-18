# Mini Statcast: Pitch Ingestion & Pitcher Arsenal API

Loads Statcast pitch-by-pitch CSVs into SQLite and serves pitcher arsenals,
game summaries and a health check over a FastAPI JSON API, plus a small
read-only viewer in the browser.

The priorities, in order: data integrity, idempotent ingestion, clean layering
and tests. Features came after those.

- **Stack:** Python 3.11+, FastAPI, Pydantic v2, `sqlite3` from the standard
  library (no ORM), pytest. The viewer is plain HTML and JavaScript with no
  build step.
- **Data:** one real game, Padres at Cubs on 2026-07-01 (`game_pk` 824660,
  297 pitches), exported from Baseball Savant.

## Quick start

Needs Python 3.11+ and nothing else. One command sets up, loads the data, runs
the tests and starts the server:

```
python tasks.py all
```

Then open http://127.0.0.1:8000 for the viewer, or http://127.0.0.1:8000/docs
for interactive API docs.

`tasks.py` replaces a Makefile so the same commands work on Windows, macOS and
Linux. Each step can also run on its own:

| Command | What it does |
|---|---|
| `python tasks.py setup` | Creates `.venv` and installs the app with its dev tools |
| `python tasks.py seed` | Loads `data/savant_data.csv` into `statcast.db` |
| `python tasks.py test` | Runs the test suite (41 tests) |
| `python tasks.py run` | Serves the API and viewer on port 8000 (stop with Ctrl+C) |

`seed` is safe to repeat: a second run inserts and updates nothing.

## Loading data

```
python ingest.py [CSV] [--db statcast.db] [--rejects rejected_rows.jsonl]
```

With no arguments it loads the real game. Output from a first run:

```
data\savant_data.csv -> statcast.db
  read         297
  inserted     295
  updated        0
  unchanged      0
  rejected       2
Rejected rows and reasons: rejected_rows.jsonl
```

A second run reports `inserted 0, updated 0, unchanged 295`.

- **Bad rows never stop the run.** Each one goes to `rejected_rows.jsonl` with
  its line number, the raw row and every reason it failed, not just the first.
- **Exit codes:** a missing file or a missing required column exits with 1 and
  loads nothing. Bad rows alone still exit with 0.
- **One transaction per file:** an unexpected error rolls back the whole file,
  so a game is never half-loaded.

`data/bad_rows.csv` demonstrates rejections: 8 deliberately broken, made-up
rows plus one good one. It uses fake player IDs, so load it into a separate
database:

```
python ingest.py data/bad_rows.csv --db scratch.db
```

## API

On Windows PowerShell 5.1, type `curl.exe` instead of `curl`. Responses below
are real output against the seeded database, reformatted for reading.

### `GET /pitchers/{player_id}/arsenal[?batter_hand=L|R]`

```
curl http://127.0.0.1:8000/pitchers/621111/arsenal
```
```json
{
  "player_id": 621111, "full_name": "Buehler, Walker", "total_pitches": 85,
  "arsenal": [
    {"pitch_type": "FF", "pitch_name": "4-Seam Fastball", "pitches": 23, "mix_pct": 27.1, "avg_velocity": 94.1, "avg_spin": 2092.0, "swings": 8, "whiffs": 2, "whiff_pct": 25.0},
    {"pitch_type": "CH", "pitch_name": "Changeup", "pitches": 16, "mix_pct": 18.8, "avg_velocity": 88.9, "avg_spin": 1002.0, "swings": 10, "whiffs": 5, "whiff_pct": 50.0},
    {"pitch_type": "SI", "pitch_name": "Sinker", "pitches": 15, "mix_pct": 17.6, "avg_velocity": 93.9, "avg_spin": 1986.0, "swings": 6, "whiffs": 0, "whiff_pct": 0.0},
    {"pitch_type": "FC", "pitch_name": "Cutter", "pitches": 9, "mix_pct": 10.6, "avg_velocity": 90.2, "avg_spin": 2334.0, "swings": 4, "whiffs": 1, "whiff_pct": 25.0},
    {"pitch_type": "KC", "pitch_name": "Knuckle Curve", "pitches": 9, "mix_pct": 10.6, "avg_velocity": 80.0, "avg_spin": 2401.0, "swings": 2, "whiffs": 1, "whiff_pct": 50.0},
    {"pitch_type": "SL", "pitch_name": "Slider", "pitches": 9, "mix_pct": 10.6, "avg_velocity": 86.7, "avg_spin": 2405.0, "swings": 4, "whiffs": 1, "whiff_pct": 25.0},
    {"pitch_type": "ST", "pitch_name": "Sweeper", "pitches": 4, "mix_pct": 4.7, "avg_velocity": 81.7, "avg_spin": 2693.0, "swings": 2, "whiffs": 1, "whiff_pct": 50.0}
  ]
}
```

With the filter, mix % is calculated within the filtered pitches. Note
`whiff_pct: null` for a pitch that drew no swings, unlike the sinker's `0.0`
above, which drew swings but no whiffs:

```
curl "http://127.0.0.1:8000/pitchers/621111/arsenal?batter_hand=L"
```
```json
{
  "player_id": 621111, "full_name": "Buehler, Walker", "total_pitches": 34,
  "arsenal": [
    {"pitch_type": "CH", "pitch_name": "Changeup", "pitches": 13, "mix_pct": 38.2, "avg_velocity": 88.9, "avg_spin": 1003.0, "swings": 7, "whiffs": 3, "whiff_pct": 42.9},
    {"pitch_type": "FF", "pitch_name": "4-Seam Fastball", "pitches": 11, "mix_pct": 32.4, "avg_velocity": 94.4, "avg_spin": 2155.0, "swings": 5, "whiffs": 1, "whiff_pct": 20.0},
    {"pitch_type": "FC", "pitch_name": "Cutter", "pitches": 6, "mix_pct": 17.6, "avg_velocity": 90.1, "avg_spin": 2342.0, "swings": 3, "whiffs": 1, "whiff_pct": 33.3},
    {"pitch_type": "KC", "pitch_name": "Knuckle Curve", "pitches": 3, "mix_pct": 8.8, "avg_velocity": 79.6, "avg_spin": 2305.0, "swings": 2, "whiffs": 1, "whiff_pct": 50.0},
    {"pitch_type": "ST", "pitch_name": "Sweeper", "pitches": 1, "mix_pct": 2.9, "avg_velocity": 79.8, "avg_spin": 2667.0, "swings": 0, "whiffs": 0, "whiff_pct": null}
  ]
}
```

- **404** for a `player_id` that isn't in the database.
- **200 with an empty arsenal** for a known player with no matching pitches.
- **422** for `batter_hand` other than `L` or `R`.

### `GET /games/{game_pk}/summary`

```
curl http://127.0.0.1:8000/games/824660/summary
```
```json
{
  "game_pk": 824660, "game_date": "2026-07-01", "home_team": "CHC", "away_team": "SD",
  "total_pitches": 295,
  "pitchers": [
    {"player_id": 607067, "full_name": "Rea, Colin", "pitches": 81, "balls": 29, "strikes": 52, "whiffs": 12, "batters_faced": 25, "strikeouts": 5, "walks": 3},
    {"player_id": 621111, "full_name": "Buehler, Walker", "pitches": 85, "balls": 35, "strikes": 50, "whiffs": 11, "batters_faced": 23, "strikeouts": 6, "walks": 3},
    {"player_id": 606996, "full_name": "Hart, Kyle", "pitches": 52, "balls": 22, "strikes": 30, "whiffs": 7, "batters_faced": 12, "strikeouts": 4, "walks": 2},
    {"player_id": 663423, "full_name": "Thornton, Trent", "pitches": 6, "balls": 1, "strikes": 5, "whiffs": 1, "batters_faced": 3, "strikeouts": 0, "walks": 0},
    {"player_id": 696136, "full_name": "Wicks, Jordan", "pitches": 40, "balls": 13, "strikes": 27, "whiffs": 3, "batters_faced": 13, "strikeouts": 2, "walks": 0},
    {"player_id": 660710, "full_name": "Durán, Rodolfo", "pitches": 31, "balls": 9, "strikes": 22, "whiffs": 1, "batters_faced": 14, "strikeouts": 0, "walks": 1}
  ]
}
```

Pitchers are listed in order of appearance. `total_pitches` is counted by its
own query, so the test that the pitchers add up to it is a real check. An
unknown `game_pk` returns 404:

```json
{"detail": "Game 999 not found"}
```

### `GET /health`

```json
{"status": "ok", "pitches": 295}
```

Returns **503** `{"detail": "Database unavailable"}` when the database file is
missing or has no tables. The API opens the database read-only, so a missing
file is never silently created.

## Viewer

http://127.0.0.1:8000 redirects to a read-only viewer at `/viewer/`. Open a
game, click a pitcher to see their arsenal, and switch between All, vs L and
vs R. The health badge in the header shows the database status.

It's plain JavaScript modules with no npm, no build step and no extra Python
dependencies. It only calls the JSON endpoints above, so the API stays the
only code that touches the database. Some details:

- **Only `js/api.js` knows the API's URLs.** Each page is one file in
  `js/views/`, and tables are built from column lists by one shared component.
- **The URL holds the state,** for example `#/pitchers/621111?hand=L`, so
  refresh, the back button and shared links all work.
- **No stale results:** switching views cancels the previous request, so a
  slow response can't overwrite a newer one.
- **No HTML injection:** all text, including player names from the CSV, is
  inserted with `textContent`, never as HTML.

The original brief said no frontend. A minimal viewer was added later to make
the data easier to review, without changing the API.

## Design decisions

**Schema** (`app/schema.sql`): `players`, `games` and `pitches`. A pitch is
identified by `(game_pk, at_bat_number, pitch_number)`, the primary key. The
tables are `STRICT` and use `CHECK` constraints, so the database rejects bad
values even if validation were bypassed.

**Idempotent upsert.** Pitches are written with
`INSERT ... ON CONFLICT DO UPDATE ... WHERE <any value differs>`:
- `INSERT OR REPLACE` was rejected because it deletes and re-inserts the row.
- `ON CONFLICT DO NOTHING` was rejected because it would ignore later
  corrections to a pitch.
- The `WHERE` clause turns an identical re-load into a no-op, which is how the
  report can tell `updated` from `unchanged`.

**Validation** (`app/models.py`, Pydantic):
- **Null allowed:** velocity and spin may be missing.
- **Out of range rejected:** velocity must be 30–110 mph and spin 0–4000 rpm.
- **Missing `pitch_type` rejected.**
- **Unknown `description` rejected:** a new value is never silently counted as
  a non-swing.
- **IDs:** must be positive and fit in 64 bits.
- **Every column we use must be in the header, even ones that may be blank.**
  Otherwise a file without `release_speed` would replace good velocities with
  nulls on re-load.

**Baseball rules live in one place** (`app/pitch_rules.py`):
- **Swing:** swinging strike (including blocked), foul tip, foul, or ball in
  play.
- **Whiff:** swinging strike or **foul tip**. A foul tip is a swing and miss
  that the catcher holds, so it counts as a whiff.
- **Bunts are not swings.** Bunt attempts are a different decision from a full
  swing and would distort whiff rates.
- **Strikeouts and walks** are recognized from the `events` column.

**Stats:**
- **Whiff % = whiffs / swings.** It's `null`, not `0`, when there are no
  swings, because 0% would claim the pitch was never missed.
- **Strikes** include balls put in play, as in a box score, so
  balls + strikes = pitches.
- **Batter and pitcher handedness are stored on each pitch,** not on the
  player, because switch hitters bat from both sides.

**Layering:**
- `ingest.py` is a thin command-line wrapper around `app/ingestion.py`.
- All SQL reads are in `app/queries.py`, and `app/main.py` only has routes.
- The API connection is read-only.

## Project layout

```
app/
  schema.sql      tables, constraints, indexes
  pitch_rules.py  swing, whiff, strikeout and walk definitions
  models.py       PitchRow (CSV validation) and API response models
  db.py           connect() for ingestion, connect_readonly() and get_db() for the API
  ingestion.py    save_pitch(), ingest_csv(), the run report and rejected rows
  queries.py      every SQL read
  main.py         routes, and serving the viewer
  static/         the viewer: index.html, styles.css, js/
ingest.py         command-line loader
tasks.py          setup / seed / test / run / all
data/
  savant_data.csv real game, Baseball Savant pitcher search
  bad_rows.csv    made-up rows demonstrating rejections
tests/            pytest suite; every test uses its own temporary database
```

## Tests

`python tasks.py test` runs 41 tests, each with its own temporary database:

- **Ingestion:**
  - A second run reports 0 inserted and 0 updated, with the same row count.
  - A corrected `pitch_type` is 1 updated, 0 inserted.
  - Parametrized bad rows, each followed by a good row that still loads.
  - A row with several problems lists every reason.
  - A missing header loads nothing.
  - An unexpected error rolls back the whole file.
  - The real game loads as 295 pitches plus 2 rejected rows.
  - The command-line exit codes.
- **Rules:** swing and whiff classification for each description.
- **Arsenal math:** the exact values from a 10-pitch fixture.
  - FF: 50% mix, 4 swings, 2 whiffs, 50.0%.
  - SL: 30% mix, 3 swings, 1 whiff, 33.3%.
  - CU: 20% mix, 0 swings, whiff % null.
  - Mix % within the `batter_hand` filter.
- **Endpoints:**
  - 404s for an unknown player and game, and 422 for `batter_hand=X`.
  - Pitcher totals add up to the game total.
  - Healthy, missing-file and empty-database health checks.
  - The viewer redirect.

## Known limitations

- **Intentional walk rows are rejected.** This game includes an intentional
  walk recorded as two `automatic_ball` rows. No pitch was thrown, so they have
  no `pitch_type` and fail validation. This matches Baseball Savant's own pitch
  counts. However, that walk is missing from the summary: Walker Buehler shows
  3 walks, but the CSV has 4 (3 walks plus the intentional walk).
- **Batters faced** counts each at bat a pitcher threw a pitch in. If a pitcher
  were replaced in the middle of an at bat, both would be credited with that
  batter. That doesn't happen in this game.
- **Batter names are unknown.** The pitcher search names only the pitcher, so
  batters are stored as IDs.
- **Rounding:** each mix % is rounded to one decimal on its own, so a filtered
  arsenal can add up to 99.9%.
- **One game and one writer:** the sample is too small for meaningful rates,
  and SQLite allows one writer at a time.
- **The viewer** has no automated browser tests. It's checked by hand.

## Scaling & trade-offs

**SQLite to Postgres.** SQLite fits a single-file take-home: there's nothing
to install, and every test gets a throwaway database. With many users or
continuous loading, its single writer becomes the limit. The move is
straightforward:
- **The SQL mostly carries over:** Postgres supports `ON CONFLICT ... DO UPDATE
  ... WHERE`, `COUNT(*) FILTER (...)` and window functions.
- **Small changes:** `STRICT` becomes Postgres's own types, and the
  `IS NOT (row value)` comparison becomes `IS DISTINCT FROM`.
- **Connections:** a connection pool replaces one connection per request.

**Partitioning.** Pitch data grows by about 700,000 rows a season and is almost
always queried by season or date range:
- **Partition `pitches` by `game_date`,** by season or by month. Queries skip
  irrelevant partitions, indexes stay small, and old seasons can be archived
  whole.
- **Index the common filters:** the existing indexes, pitcher plus pitch type
  plus batter hand, and game plus pitcher, become per-partition indexes.
- **Precompute heavy reads:** for season-long arsenals, a materialized view or
  a nightly summary table avoids scanning raw pitches on every request.

**Live game feeds.** Live data arrives one pitch at a time, can be re-sent, and
is sometimes corrected after the fact. The current design already handles most
of that:
- **Duplicates are harmless:** the upsert is keyed on the pitch's identity, so
  a re-sent pitch is `unchanged` and a corrected one is `updated`.
- **Smaller transactions:** a consumer would take pitches from a queue such as
  Kafka or SQS and commit in small batches rather than one transaction per
  file.
- **Freshness:** cached summaries would be refreshed as new pitches arrive.
- **Audit trail:** keeping an append-only log of raw events alongside the
  upserted table would make corrections auditable and allow the table to be
  rebuilt.

## Future work

- **Batter vs pitcher tables:** PA, AB, H, HR, BB and K per matchup. This needs
  batter names, from a batter-search export or a player ID register, and
  at-bat rules alongside the swing rules.
- **Batted-ball quality:** store exit velocity, launch angle and expected stats
  such as xwOBA from the same CSV.
- **A game list:** a `GET /games` endpoint, with a matching viewer page.

import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import queries
from app.db import get_db
from app.models import ArsenalResponse, BattersResponse, GameSummary, Hand, Health

app = FastAPI(title="Mini Statcast")
Db = Annotated[sqlite3.Connection, Depends(get_db)]

# The viewer is plain HTML/JS calling the JSON endpoints below, like any client.
STATIC_DIR = Path(__file__).with_name("static")
app.mount("/viewer", StaticFiles(directory=STATIC_DIR, html=True), name="viewer")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/viewer/")


@app.get("/pitchers/{player_id}/arsenal", response_model=ArsenalResponse)
def pitcher_arsenal(player_id: int, db: Db, batter_hand: Hand | None = None):
    player = queries.get_player(db, player_id)
    if player is None:
        raise HTTPException(404, f"Player {player_id} not found")
    arsenal = queries.get_arsenal(db, player_id, batter_hand)
    return {
        "player_id": player["player_id"],
        "full_name": player["full_name"],
        "total_pitches": sum(p["pitches"] for p in arsenal),
        "arsenal": arsenal,
    }


@app.get("/pitchers/{player_id}/batters", response_model=BattersResponse)
def batters_vs_pitcher(player_id: int, db: Db, batter_hand: Hand | None = None):
    player = queries.get_player(db, player_id)
    if player is None:
        raise HTTPException(404, f"Player {player_id} not found")
    return {
        "player_id": player["player_id"],
        "full_name": player["full_name"],
        "batters": queries.get_batters_vs_pitcher(db, player_id, batter_hand),
    }


@app.get("/games/{game_pk}/summary", response_model=GameSummary)
def game_summary(game_pk: int, db: Db):
    game = queries.get_game(db, game_pk)
    if game is None:
        raise HTTPException(404, f"Game {game_pk} not found")
    return {
        **dict(game),
        "total_pitches": queries.count_game_pitches(db, game_pk),
        "pitchers": queries.get_game_pitchers(db, game_pk),
    }


@app.get("/health", response_model=Health)
def health(db: Db):
    try:
        pitches = queries.count_pitches(db)
    except sqlite3.Error:
        # The file exists but isn't a usable database, e.g. no tables yet.
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "ok", "pitches": pitches}
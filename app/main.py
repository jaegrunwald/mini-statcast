import sqlite3
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from app import queries
from app.db import get_db
from app.models import ArsenalResponse, Hand

app = FastAPI(title="Mini Statcast")
Db = Annotated[sqlite3.Connection, Depends(get_db)]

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
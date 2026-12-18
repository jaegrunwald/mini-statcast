from datetime import date
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator,
)

from app.pitch_rules import KNOWN, SWINGS, WHIFFS

# SQLite integers are 64-bit. A larger value must be a rejected row, not a crash.
PositiveInt = Annotated[int, Field(gt=0, lt=2**63)]
Hand = Literal["L", "R"]
NULL_STRINGS = {"", "null", "nan", "none"}


class PitchRow(BaseModel):
    """One validated row of a Statcast CSV."""

    model_config = ConfigDict(
        extra="ignore", frozen=True, str_strip_whitespace=True, allow_inf_nan=False
    )

    game_pk: PositiveInt
    at_bat_number: PositiveInt
    pitch_number: PositiveInt
    game_date: date
    home_team: Annotated[str, Field(min_length=2, max_length=3)]
    away_team: Annotated[str, Field(min_length=2, max_length=3)]
    pitcher: PositiveInt
    batter: PositiveInt
    player_name: str | None = None
    stand: Hand
    p_throws: Hand
    pitch_type: Annotated[str, Field(pattern=r"^[A-Z]{2}$")]
    pitch_name: str | None = None
    release_speed: Annotated[float, Field(ge=30, le=110)] | None = None
    release_spin_rate: Annotated[float, Field(ge=0, le=4000)] | None = None
    type: Literal["B", "S", "X"]
    description: str
    events: str | None = None

    @model_validator(mode="before")
    @classmethod
    def blanks_to_none(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        return {
            key: None
            if isinstance(value, str) and value.strip().lower() in NULL_STRINGS
            else value
            for key, value in data.items()
            if key is not None  # DictReader puts surplus columns under None
        }

    @field_validator("description")
    @classmethod
    def description_is_known(cls, value: str) -> str:
        if value not in KNOWN:
            raise ValueError(f"unknown description {value!r}")
        return value

    @computed_field
    @property
    def is_swing(self) -> bool:
        return self.description in SWINGS

    @computed_field
    @property
    def is_whiff(self) -> bool:
        return self.description in WHIFFS


class PitchTypeStats(BaseModel):
    pitch_type: str
    pitch_name: str | None
    pitches: int
    mix_pct: float
    avg_velocity: (float | None)
    avg_spin: (float | None)
    swings: int
    whiffs: int
    whiff_pct: (float | None)


class ArsenalResponse(BaseModel):
    player_id: int
    full_name: str | None
    total_pitches: int
    arsenal: list[PitchTypeStats]



class PitcherLine(BaseModel):
    player_id: int
    full_name: str | None
    pitches: int
    balls: int
    strikes: int
    whiffs: int
    batters_faced: int
    strikeouts: int
    walks: int


class GameSummary(BaseModel):
    game_pk: int
    game_date: date
    home_team: str
    away_team: str
    total_pitches: int
    pitchers: list[PitcherLine]


class Health(BaseModel):
    status: str
    pitches: int
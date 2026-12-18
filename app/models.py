from datetime import date
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator,
)

from app.pitch_rules import KNOWN, KNOWN_EVENTS, SWINGS, WHIFFS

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

    @field_validator("events")
    @classmethod
    def events_are_known(cls, value: str | None) -> str | None:
        if value is not None and value not in KNOWN_EVENTS:
            raise ValueError(f"unknown event {value!r}")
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


def ratio(numerator: int, denominator: int) -> float | None:
    """Rounded to 3 places like a batting average; None (not 0) when undefined."""
    return round(numerator / denominator, 3) if denominator else None


class BatterLine(BaseModel):
    """One batter's results against one pitcher. Rates are derived from the
    counts here, so the two can never disagree."""

    player_id: int
    full_name: str | None
    bats: Literal["L", "R", "S"]  # S: batted from both sides against this pitcher
    plate_appearances: int
    at_bats: int
    hits: int
    doubles: int
    triples: int
    home_runs: int
    walks: int
    hit_by_pitch: int
    sac_flies: int
    strikeouts: int
    pitches: int
    whiffs: int

    @computed_field
    @property
    def avg(self) -> float | None:
        return ratio(self.hits, self.at_bats)

    @computed_field
    @property
    def obp(self) -> float | None:
        on_base = self.hits + self.walks + self.hit_by_pitch
        return ratio(on_base, self.at_bats + self.walks + self.hit_by_pitch + self.sac_flies)

    @computed_field
    @property
    def slg(self) -> float | None:
        singles = self.hits - self.doubles - self.triples - self.home_runs
        total_bases = singles + 2 * self.doubles + 3 * self.triples + 4 * self.home_runs
        return ratio(total_bases, self.at_bats)


class BattersResponse(BaseModel):
    player_id: int
    full_name: str | None
    batters: list[BatterLine]

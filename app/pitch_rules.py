# The only place that defines baseball rules: swings and whiffs from the
# `description` column, plate-appearance results from the `events` column.

WHIFFS = frozenset({"swinging_strike", "swinging_strike_blocked", "foul_tip"})
CONTACT = frozenset({"foul", "hit_into_play"})
SWINGS = WHIFFS | CONTACT


# Known results that are deliberately not counted as swings
BUNTS = frozenset({"foul_bunt", "missed_bunt", "bunt_foul_tip"})
TAKES = frozenset({"ball", "blocked_ball", "called_strike", "hit_by_pitch", "pitchout"})

KNOWN = SWINGS | BUNTS | TAKES

# Plate-appearance results, from the `events` column
STRIKEOUTS = frozenset({"strikeout", "strikeout_double_play"})
WALKS = frozenset({"walk", "intent_walk"})
HITS = frozenset({"single", "double", "triple", "home_run"})
SAC_FLIES = frozenset({"sac_fly", "sac_fly_double_play"})

# Plate appearances that don't count as at bats
NOT_AT_BATS = WALKS | SAC_FLIES | frozenset({
    "hit_by_pitch", "sac_bunt", "sac_bunt_double_play", "catcher_interf",
})
# At bats that end in neither a hit nor a strikeout (reaching on an error is still an at bat)
OTHER_AT_BATS = frozenset({
    "field_out", "force_out", "grounded_into_double_play", "double_play",
    "triple_play", "fielders_choice", "fielders_choice_out", "field_error", "other_out",
})
PA_EVENTS = HITS | STRIKEOUTS | NOT_AT_BATS | OTHER_AT_BATS
AT_BAT_EVENTS = PA_EVENTS - NOT_AT_BATS

# Results that end an inning without ending the plate appearance
NOT_PA_EVENTS = frozenset({
    "caught_stealing_2b", "caught_stealing_3b", "caught_stealing_home",
    "pickoff_1b", "pickoff_2b", "pickoff_3b",
    "pickoff_caught_stealing_2b", "pickoff_caught_stealing_3b",
    "pickoff_caught_stealing_home", "truncated_pa",
})

# As with descriptions, an unknown event is rejected rather than silently not counted.
KNOWN_EVENTS = PA_EVENTS | NOT_PA_EVENTS
# The only place that defines what counts as a swing or a whiff

WHIFFS = frozenset({"swinging_strike", "swinging_strike_blocked", "foul_tip"})
CONTACT = frozenset({"foul", "hit_into_play"})
SWINGS = WHIFFS | CONTACT


# Known results that are deliberately not counted as swings
BUNTS = frozenset({"foul_bunt", "missed_bunt", "bunt_foul_tip"})
TAKES = frozenset({"ball", "blocked_ball", "called_strike", "hit_by_pitch", "pitchout"})

KNOWN = SWINGS | BUNTS | TAKES

# Plate-appearance results, from the 'events' column
STRIKEOUTS = frozenset({"strikeout", "strikeout_double_play"})
WALKS = frozenset({"walk", "intent_walk"})
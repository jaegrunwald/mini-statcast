import pytest

from app.models import PitchRow


@pytest.mark.parametrize("description, is_swing, is_whiff", [
    ("swinging_strike", True, True),
    ("swinging_strike_blocked", True, True),
    ("foul_tip", True, True),
    ("foul", True, False),
    ("hit_into_play", True, False),
    ("missed_bunt", False, False),
    ("called_strike", False, False),
    ("ball", False, False),
])
def test_swing_and_whiff_rules(make_row, description, is_swing, is_whiff):
    row = PitchRow.model_validate(make_row(description=description))
    assert (row.is_swing, row.is_whiff) == (is_swing, is_whiff)

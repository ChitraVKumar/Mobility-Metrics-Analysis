import pandas as pd

from mobility_metrics import segments


def test_roles_follow_the_direction_of_morning_flow():
    profile = pd.DataFrame({"am_balance": [0.6, 0.5, -0.4, -0.7]})
    roles = segments.name_roles(profile, pd.Series([1, 1, 0, 0]))
    assert roles.tolist() == ["Morning origin"] * 2 + ["Morning destination"] * 2

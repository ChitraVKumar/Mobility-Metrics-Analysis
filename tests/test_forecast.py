import numpy as np
import pandas as pd

from mobility_metrics import forecast


def sample(days=60):
    index = pd.date_range("2024-01-01", periods=days * 24, freq="h")
    hourly = pd.Series(np.random.default_rng(0).integers(0, 100, len(index)), index=index)
    weather = pd.DataFrame({"day": pd.date_range("2024-01-01", periods=days), **dict.fromkeys(forecast.WEATHER, 1.0)})
    return hourly, weather


def test_features_never_use_rides_from_the_day_being_forecast():
    hourly, weather = sample()
    changed = hourly.copy()
    changed.loc["2024-02-20":] += 1000

    columns = forecast.CALENDAR + forecast.HISTORY
    before = forecast.make_features(hourly, weather).loc["2024-02-20", columns]
    after = forecast.make_features(changed, weather).loc["2024-02-20", columns]

    pd.testing.assert_frame_equal(before, after)


def test_history_features_have_the_right_values():
    hourly, weather = sample()
    row = forecast.make_features(hourly, weather).loc["2024-02-20 09:00"]
    assert row["same_hour_yesterday"] == hourly["2024-02-19 09:00"]
    assert row["same_hour_last_week"] == hourly["2024-02-13 09:00"]
    assert row["rides_yesterday"] == hourly["2024-02-19"].sum()
    assert row["rides_last_7_days"] == hourly["2024-02-13":"2024-02-19"].sum()


def test_wape_is_total_error_over_total_rides():
    result = forecast.score(pd.Series([10, 30]), np.array([14, 26]))
    assert result["wape"] == 8 / 40


def test_monthly_error_is_measured_against_that_months_rides():
    index = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-02-01"])
    predictions = pd.DataFrame({"actual": [10, 30, 50], "model": [15, 25, 50]}, index=index)
    result = forecast.monthly_wape(predictions).set_index("month")["model"]
    assert result.to_dict() == {"2026-01": 0.25, "2026-02": 0.0}

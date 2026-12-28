"""Forecast hourly demand one day ahead.

Every forecast for a day is made at the midnight before it starts, so the only ride
counts a model may use are from earlier days.
"""

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from . import config

CALENDAR = ["hour", "weekday", "day_of_year", "is_holiday"]
HISTORY = ["same_hour_yesterday", "same_hour_last_week", "same_hour_4_week_mean", "rides_yesterday", "rides_last_7_days"]
WEATHER = ["tmax_c", "tmin_c", "rain_mm", "snow_mm", "wind_ms"]


def make_features(hourly: pd.Series, weather: pd.DataFrame) -> pd.DataFrame:
    """One row per hour. `hourly` must have no gaps."""
    index = hourly.index
    day = index.normalize()
    holidays = USFederalHolidayCalendar().holidays(index.min(), index.max())

    table = pd.DataFrame(
        {
            "rides": hourly,
            "hour": index.hour,
            "weekday": index.weekday,
            "day_of_year": index.dayofyear,
            "is_holiday": day.isin(holidays).astype(int),
            "same_hour_yesterday": hourly.shift(24),
            "same_hour_last_week": hourly.shift(168),
        },
        index=index,
    )
    table["same_hour_4_week_mean"] = sum(hourly.shift(168 * week) for week in range(1, 5)) / 4

    # Daily totals are shifted by a whole day before they are joined back to hours.
    daily = hourly.resample("D").sum()
    table["rides_yesterday"] = daily.shift(1).reindex(day).to_numpy()
    table["rides_last_7_days"] = daily.rolling(7).sum().shift(1).reindex(day).to_numpy()

    by_day = weather.assign(day=pd.to_datetime(weather["day"])).set_index("day")[WEATHER]
    table[WEATHER] = by_day.reindex(day).to_numpy()
    return table.dropna()


def score(actual: pd.Series, predicted: np.ndarray) -> dict[str, float]:
    return {
        "mae": mean_absolute_error(actual, predicted),
        "rmse": root_mean_squared_error(actual, predicted),
        "r2": r2_score(actual, predicted),
        # Total absolute error as a share of total rides.
        "wape": float(np.abs(actual - predicted).sum() / actual.sum()),
    }


def monthly_wape(predictions: pd.DataFrame) -> pd.DataFrame:
    """Error share of every method in each month of the held-out year."""
    months = predictions.index.strftime("%Y-%m").rename("month")
    misses = predictions.drop(columns="actual").sub(predictions["actual"], axis=0).abs()
    return misses.groupby(months).sum().div(predictions["actual"].groupby(months).sum(), axis=0).reset_index()


def _models() -> dict:
    return {
        "Random forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=3, max_features=0.5, n_jobs=-1, random_state=config.SEED
        ),
        "Gradient boosting": HistGradientBoostingRegressor(
            loss="poisson", learning_rate=0.05, max_iter=400, min_samples_leaf=40, random_state=config.SEED
        ),
    }


def choose_model(train: pd.DataFrame, columns: list[str]) -> tuple[str, pd.DataFrame]:
    """Compare models inside the training period: fit on the past, check the next 3 months."""
    rows = []
    checks = pd.date_range(config.TEST_START - pd.DateOffset(months=12), periods=4, freq="3MS")
    for check_start in checks:
        past = train[train.index < check_start]
        ahead = train[(train.index >= check_start) & (train.index < check_start + pd.DateOffset(months=3))]
        for name, model in _models().items():
            model.fit(past[columns], past["rides"])
            rows.append({"model": name, "check_start": check_start.date(), **score(ahead["rides"], model.predict(ahead[columns]))})
    table = pd.DataFrame(rows)
    return table.groupby("model")["mae"].mean().idxmin(), table


def run(hourly: pd.Series, weather: pd.DataFrame) -> dict:
    """Choose on the first two years, then score once on the held-out third year."""
    table = make_features(hourly, weather)
    train = table[table.index < config.TEST_START]
    test = table[table.index >= config.TEST_START]
    with_weather = CALENDAR + HISTORY + WEATHER

    best, validation = choose_model(train, with_weather)

    predictions = pd.DataFrame({"actual": test["rides"]})
    predictions["Same hour last week"] = test["same_hour_last_week"]
    predictions["Average of last 4 weeks"] = test["same_hour_4_week_mean"]
    for label, columns in {
        f"{best}, no weather": CALENDAR + HISTORY,
        f"{best}, with weather": with_weather,
    }.items():
        model = _models()[best]
        model.fit(train[columns], train["rides"])
        predictions[label] = model.predict(test[columns])

    scores = pd.DataFrame(
        {name: score(predictions["actual"], predictions[name]) for name in predictions.columns[1:]}
    ).T.rename_axis("model").reset_index()
    return {"best": best, "validation": validation, "scores": scores, "predictions": predictions}

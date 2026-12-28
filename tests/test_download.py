import pandas as pd

from mobility_metrics.download import tidy_weather


def test_weather_units_and_quality_flags():
    raw = pd.DataFrame(
        [
            (20240101, "TMAX", 89, None),
            (20240101, "TMIN", -17, None),
            (20240101, "PRCP", 97, None),
            (20240101, "SNOW", 25, None),
            (20240101, "AWND", 19, None),
            (20240102, "TMAX", 900, "X"),
            (20240102, "TMIN", 0, None),
        ],
        columns=["DATE", "ELEMENT", "DATA_VALUE", "Q_FLAG"],
    )
    tidy = tidy_weather(raw).set_index("day")
    first = tidy.loc["2024-01-01"]
    assert (first["tmax_c"], first["tmin_c"], first["rain_mm"], first["snow_mm"], first["wind_ms"]) == (8.9, -1.7, 9.7, 25, 1.9)
    assert pd.isna(tidy.loc["2024-01-02", "tmax_c"])

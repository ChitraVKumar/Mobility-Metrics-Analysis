"""Download monthly ride files and daily weather from their public sources."""

import shutil
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from . import config

WEATHER_ELEMENTS = {
    "TMAX": "tmax_c",
    "TMIN": "tmin_c",
    "PRCP": "rain_mm",
    "SNOW": "snow_mm",
    "AWND": "wind_ms",
}


def _fetch(url: str, target: Path) -> None:
    """Download to a temporary name first, so a broken transfer is never reused."""
    partial = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out)
    partial.rename(target)


def download_month(month: str, raw_dir: Path) -> Path:
    """Fetch one month ("YYYYMM") and extract its CSV. Skips months already there."""
    csv_path = raw_dir / f"{month}.csv"
    if csv_path.exists():
        return csv_path

    zip_path = raw_dir / f"{month}.zip"
    # The publisher names some months ".csv.zip" and others ".zip".
    for suffix in (".csv.zip", ".zip"):
        try:
            _fetch(f"{config.RIDES_URL}/JC-{month}-citibike-tripdata{suffix}", zip_path)
            break
        except urllib.error.HTTPError as error:
            if error.code not in (403, 404):
                raise
    else:
        raise FileNotFoundError(f"No ride file is published for {month}")

    with zipfile.ZipFile(zip_path) as archive:
        members = [
            name
            for name in archive.namelist()
            if name.endswith(".csv") and not name.startswith("__MACOSX")
        ]
        if len(members) != 1:
            raise ValueError(f"Expected one CSV in {zip_path.name}, found {members}")
        partial = csv_path.with_suffix(".csv.part")
        with archive.open(members[0]) as source, partial.open("wb") as out:
            shutil.copyfileobj(source, out)
        partial.rename(csv_path)
    zip_path.unlink()
    return csv_path


def tidy_weather(raw: pd.DataFrame) -> pd.DataFrame:
    """Turn NOAA's long format into one row per day, in ordinary units."""
    good = raw[raw["ELEMENT"].isin(WEATHER_ELEMENTS) & raw["Q_FLAG"].isna()]
    wide = good.pivot(index="DATE", columns="ELEMENT", values="DATA_VALUE")
    wide = wide.rename(columns=WEATHER_ELEMENTS).rename_axis(columns=None)
    wide.index = pd.to_datetime(wide.index.astype(str), format="%Y%m%d")
    # NOAA stores tenths of a degree, millimetre and m/s. Snowfall is already in mm.
    tenths = ["tmax_c", "tmin_c", "rain_mm", "wind_ms"]
    wide[tenths] = wide[tenths] / 10
    return wide.rename_axis("day").reset_index()


def download_weather(raw_dir: Path) -> Path:
    target = raw_dir / "weather.csv"
    if target.exists():
        return target
    raw = pd.read_csv(
        config.WEATHER_URL,
        usecols=["DATE", "ELEMENT", "DATA_VALUE", "Q_FLAG"],
        dtype={"Q_FLAG": "string"},
    )
    in_study = raw["DATE"].between(
        int(config.START.strftime("%Y%m%d")), int(config.END.strftime("%Y%m%d")) - 1
    )
    tidy_weather(raw[in_study]).to_csv(target, index=False)
    return target


def run() -> None:
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    for period in pd.period_range(config.FIRST_MONTH, config.LAST_MONTH, freq="M"):
        path = download_month(period.strftime("%Y%m"), config.RAW_DIR)
        print(f"  {path.name}")
    download_weather(config.RAW_DIR)
    print("  weather.csv")

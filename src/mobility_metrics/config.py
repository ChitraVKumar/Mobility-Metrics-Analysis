"""Paths and study settings shared by every step."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "mobility.duckdb"
SQL_DIR = ROOT / "sql"
RESULTS_DIR = ROOT / "results"
FIGURES_DIR = ROOT / "reports" / "figures"
DOCS_DIR = ROOT / "docs"

# Three full years, so that every season appears three times.
FIRST_MONTH = "2023-12"
LAST_MONTH = "2026-11"
START = pd.Timestamp("2023-12-01")
END = pd.Timestamp("2026-12-01")  # exclusive

# The last year is held out: models never see it while they are chosen or fitted.
TEST_START = pd.Timestamp("2025-12-01")

RIDES_URL = "https://s3.amazonaws.com/tripdata"
WEATHER_URL = "https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/USW00014734.csv"

SEED = 42

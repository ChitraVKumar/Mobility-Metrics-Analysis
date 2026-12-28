"""Build the DuckDB database and run the queries in sql/."""

from pathlib import Path

import duckdb
import pandas as pd

from . import config


def query(con: duckdb.DuckDBPyConnection, name: str, **params) -> pd.DataFrame:
    """Run sql/<name>.sql and return the result."""
    sql = (config.SQL_DIR / f"{name}.sql").read_text()
    return con.execute(sql, params or None).df()


def build(con: duckdb.DuckDBPyConnection, raw_dir: Path) -> None:
    """Load the raw files and create the clean tables."""
    files = sorted(str(path) for path in raw_dir.glob("2*.csv"))
    if not files:
        raise FileNotFoundError(f"No ride files in {raw_dir}. Run the download step first.")
    con.execute(
        """
        CREATE OR REPLACE TEMP TABLE raw_rides AS
        SELECT * FROM read_csv($files, header = true, all_varchar = true,
                               union_by_name = true, filename = true)
        """,
        {"files": files},
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE weather AS
        SELECT CAST(day AS DATE) AS day, * EXCLUDE (day) FROM read_csv($file, header = true)
        """,
        {"file": str(raw_dir / "weather.csv")},
    )
    con.execute((config.SQL_DIR / "01_clean_rides.sql").read_text())


def hourly_demand(con: duckdb.DuckDBPyConnection) -> pd.Series:
    """Rides started in every hour of the study, with zeros where nobody rode."""
    counts = con.execute(
        "SELECT DATE_TRUNC('hour', started_at) AS hour, COUNT(*) AS rides FROM rides GROUP BY 1"
    ).df()
    every_hour = pd.date_range(config.START, config.END, freq="h", inclusive="left")
    return counts.set_index("hour")["rides"].reindex(every_hour, fill_value=0)

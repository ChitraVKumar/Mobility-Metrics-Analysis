from pathlib import Path

import duckdb
import pytest

from mobility_metrics import warehouse

HEADER = (
    "ride_id,rideable_type,started_at,ended_at,start_station_name,start_station_id,"
    "end_station_name,end_station_id,start_lat,start_lng,end_lat,end_lng,member_casual"
)


def ride(ride_id, start, end, origin="JC001", destination="HB001"):
    return (
        f"{ride_id},classic_bike,{start},{end},{origin} St,{origin},{destination} St,"
        f"{destination},40.72,-74.04,40.74,-74.03,member"
    )


@pytest.fixture
def make_warehouse(tmp_path: Path):
    """Build a real database from a handful of made-up rides."""

    def make(rides: list[str]):
        (tmp_path / "202312.csv").write_text("\n".join([HEADER, *rides]) + "\n")
        (tmp_path / "weather.csv").write_text(
            "day,tmax_c,tmin_c,rain_mm,snow_mm,wind_ms\n2023-12-04,8,1,0,0,3\n"
        )
        con = duckdb.connect()
        warehouse.build(con, tmp_path)
        return con

    return make

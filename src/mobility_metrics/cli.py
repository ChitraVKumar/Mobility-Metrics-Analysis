"""Command line: `mobility download`, `mobility analyse` or `mobility all`."""

import argparse
import json

import duckdb
import pandas as pd

from . import config, download, figures, forecast, rebalance, segments, warehouse

BUDGETS = range(50, 701, 25)
EXAMPLE_WEEK = "2026-09-14"


def _records(table: pd.DataFrame) -> list[dict]:
    return json.loads(table.to_json(orient="records", date_format="iso"))


def _save(table: pd.DataFrame, name: str) -> None:
    table.to_csv(config.RESULTS_DIR / f"{name}.csv", index=False, float_format="%.4f", lineterminator="\n")


def analyse() -> None:
    config.RESULTS_DIR.mkdir(exist_ok=True)
    con = duckdb.connect(str(config.DB_PATH))
    print("Cleaning rides")
    warehouse.build(con, config.RAW_DIR)

    tables = {
        name: warehouse.query(con, name)
        for name in ("cleaning_audit", "year_summary", "monthly_rides", "hourly_profile",
                     "top_routes", "ebike_time_saving", "rain_effect", "headline_facts")
    }
    for name, table in tables.items():
        _save(table, name)

    print("Grouping stations")
    stations = warehouse.query(con, "station_profile", study_year=3)
    previous = warehouse.query(con, "station_profile", study_year=2)
    quality = segments.silhouettes(stations)
    k = int(quality.idxmax())
    if k != 2:
        raise RuntimeError(f"The data now prefers {k} groups; name_roles only describes two.")
    stations["role"] = segments.name_roles(stations, segments.cluster(stations, k))
    checks = quality.rename_axis("groups").reset_index()
    checks["agreement_with_year_before"] = [segments.stability(stations, previous, n) for n in checks["groups"]]
    _save(checks, "station_group_checks")
    _save(stations, "stations")

    print("Forecasting")
    weather = con.execute("SELECT * FROM weather").df()
    predicted = forecast.run(warehouse.hourly_demand(con), weather)
    _save(predicted["validation"], "forecast_validation")
    _save(predicted["scores"], "forecast_scores")
    _save(forecast.monthly_wape(predicted["predictions"]), "forecast_error_by_month")

    print("Testing morning plans")
    need = rebalance.to_matrix(warehouse.query(con, "morning_need"), "bikes_needed")
    departures = rebalance.to_matrix(warehouse.query(con, "morning_departures"), "departures")
    departures = departures.reindex(index=need.index, columns=need.columns, fill_value=0)
    covered = pd.concat(
        rebalance.coverage(rebalance.simulate(need, departures, bikes, config.TEST_START)) for bikes in BUDGETS
    )
    _save(covered, "rebalancing")
    test_need = need[need.index >= config.TEST_START].sum(axis=1)

    summary = {
        "best_model": predicted["best"],
        "test_hours": len(predicted["predictions"]),
        "working_days_tested": len(test_need),
        "average_bikes_needed": round(float(test_need.mean()), 1),
        "bikes_for_80_percent": {
            plan: rebalance.bikes_for(covered, plan, 0.8) for plan in covered["plan"].unique()
        },
    }
    (config.RESULTS_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    print("Drawing charts")
    no_weather = f"{predicted['best']}, no weather"
    figures.monthly(tables["monthly_rides"])
    figures.hourly(tables["hourly_profile"])
    figures.station_roles(stations)
    figures.forecast_error(predicted["scores"])
    figures.forecast_week(predicted["predictions"], no_weather, EXAMPLE_WEEK)
    figures.rebalancing(covered)

    print("Writing dashboard data")
    write_dashboard(con, tables, stations, predicted, no_weather, covered)
    con.close()


def write_dashboard(con, tables, stations, predicted, model, covered) -> None:
    days = con.execute(
        "SELECT study_year, weekday, COUNT(DISTINCT day) AS days FROM rides GROUP BY ALL ORDER BY ALL"
    ).df()
    hours = predicted["predictions"]
    data = {
        "monthly": _records(tables["monthly_rides"]),
        "heatmap": _records(warehouse.query(con, "weekly_heatmap")),
        "days": _records(days),
        "routes": _records(warehouse.query(con, "dashboard_routes")),
        "stations": _records(stations[["station_id", "station_name", "city", "lat", "lng", "role", "am_balance"]].round(5)),
        "stationRides": _records(warehouse.query(con, "dashboard_stations")),
        "forecast": {
            "start": hours.index[0].strftime("%Y-%m-%d"),
            "actual": hours["actual"].astype(int).tolist(),
            "predicted": hours[model].round().astype(int).tolist(),
        },
        "scores": _records(predicted["scores"].round(6)),
        "plans": _records(covered.round(4)),
    }
    text = json.dumps(data, separators=(",", ":"))
    # A script file, not JSON, so the page also opens straight from disk.
    (config.DOCS_DIR / "data.js").write_text(f"window.MOBILITY = {text};\n")


def main() -> None:
    parser = argparse.ArgumentParser(prog="mobility", description=__doc__)
    parser.add_argument("step", choices=["download", "analyse", "all"])
    step = parser.parse_args().step
    if step in ("download", "all"):
        print("Downloading")
        download.run()
    if step in ("analyse", "all"):
        analyse()


if __name__ == "__main__":
    main()

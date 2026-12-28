# Mobility Metrics Analysis

**When do people ride, how well can tomorrow be forecast, and where should bikes be left before the morning peak?** This project answers those questions with 3.02 million real bike-share rides in Jersey City and Hoboken, from December 2023 to November 2026.

![Dashboard showing rides per month, a weekday and hour heatmap, and the busiest routes](reports/figures/dashboard.png)

## What it shows

| Question | Answer |
|---|---|
| Can demand be forecast a day ahead? | Yes. On a full year the model had never seen, its error was **21.4%** of rides, against **25.5%** for the best simple rule. That is 16% less error. |
| Where should bikes go before 05:00? | Placing 400 bikes by chance of use would have covered **74%** of the morning need. Placing them in proportion to departures covers 64%. This is a simulation on past rides. |
| Do stations play different roles? | Yes, two. Bikes drain from 71 "morning origin" stations and collect at 34 "morning destination" stations, mostly by transit and the waterfront. |
| Are e-bikes faster? | On the same route, a member's typical trip is **4.7 minutes** by e-bike and **6.3 minutes** by classic bike. |
| What does heavy rain do? | Days with 10 mm or more have **37% fewer rides** than dry days in the same month. |

**[Read the full report](reports/REPORT.md)** for the method, the charts and the limits of each result.

## Skills used

- **SQL (DuckDB):** cleaning 3.05 million rows with an audit trail, window functions, CTEs, `CUBE`, conditional aggregates. See [`sql/`](sql).
- **Python (pandas, scikit-learn):** a day-ahead forecast without data leakage, clustering with a stability check, and a placement algorithm. See [`src/mobility_metrics/`](src/mobility_metrics).
- **Web (HTML, CSS, JavaScript):** an interactive dashboard with no libraries, keyboard support, dark mode and a phone layout. See [`docs/`](docs).
- **Testing:** 12 tests that run on every pull request, including one that proves the forecast never sees the day it predicts. See [`tests/`](tests).

## Run it

You need Python 3.11 or newer.

```bash
pip install -e ".[dev]"
mobility all    # downloads about 100 MB, then rebuilds every result and chart
pytest
```

To see the dashboard, open `docs/index.html` in a browser. It needs no server.

## Where things are

```
sql/                    cleaning and analysis queries
src/mobility_metrics/   download, forecast, station groups, bike placement, charts
tests/                  automated tests
results/                every number quoted in the report, as CSV or JSON
reports/REPORT.md       the full report
docs/                   the dashboard
```

## Data

Rides come from the public [Citi Bike system data](https://citibikenyc.com/system-data), Jersey City files. Daily weather comes from [NOAA](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily), Newark Airport station. The raw rides are not stored here, because their [licence](https://ride.citibikenyc.com/data-sharing-policy) does not allow publishing them as a dataset. The download step fetches them from the source.

This is an independent project. It is not affiliated with or endorsed by the operator.

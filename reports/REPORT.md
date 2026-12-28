# Bike-share demand in Jersey City and Hoboken

## Summary

A bike-share operator has to put a limited number of bikes in the right places before people need them. This project uses three years of public ride records to describe demand, forecast it a day ahead, and test ways of placing bikes before the morning peak.

- A day-ahead forecast missed by **21.4% of rides** over a year it had never seen. The best simple rule missed by 25.5%.
- Placing 400 bikes by **chance of use** would have covered **74%** of the morning need, against 64% for the simpler approach of following departures. To cover 80%, it needs 475 bikes instead of 575.
- Stations fall into **two clear roles**. In the morning, bikes leave 71 of them and collect at the other 34.

Every number here is produced by the code and saved in [`results/`](../results).

## The data

The source is the operator's public ride file for Jersey City and Hoboken, with one row per ride: start and end time, stations, bike type, and whether the rider is a member. I used 36 months, December 2023 to November 2026, so each season appears three times. Daily weather is from NOAA's Newark Airport station.

Of 3,052,646 raw rows, 98.9% were kept. Each removed row is labelled with the first rule it broke:

| Rule | Rows removed |
|---|---:|
| No start or end station | 9,899 |
| Started or ended outside the two cities | 9,056 |
| Shorter than 1 minute | 8,466 |
| Longer than 3 hours | 6,476 |
| Repeated ride ID | 42 |

One problem could not be fixed by a rule. In December 2023, only 5% of rides are marked as e-bike rides, and the next month it is 61%. A jump like that is more likely a recording fault than a change in behaviour, so December 2023 is left out of every e-bike figure.

## When people ride

![Rides per month](figures/monthly_rides.png)

Demand is strongly seasonal. The busiest month, October 2024, had 117,564 rides. The quietest, February 2026, had 25,262, in a month with 66 cm of snow at Newark. Total rides fell slightly each year, by 3.8% and then 2.3%, even as the number of stations in use grew from 83 to 114.

![Average rides by hour](figures/hourly_profile.png)

Weekdays follow the commute. Four hours, 07:00 to 09:00 and 17:00 to 19:00, hold 36% of weekday rides, and the evening peak is the larger one. Weekends have one long, flat peak from late morning to early evening. An average weekday has 2,863 rides and an average weekend day has 2,492.

Two comparisons needed care to be fair:

- **Rain.** Wet days are more common in some seasons, so I compared days with at least 10 mm of rain only with dry days in the same month and of the same type (weekday or weekend). Across 96 wet days, rides were **37% lower**.
- **E-bikes.** People may choose e-bikes for longer trips, so I compared the two bike types on the same route, for members, on 2,466 routes with at least 50 rides of each type. The typical trip is **4.7 minutes by e-bike and 6.3 by classic bike**, and the e-bike is faster on 97% of routes.

## Two kinds of station

![Station roles by position](figures/station_roles.png)

I grouped 105 stations with K-means, using five measures of how each is used: weekend share, casual-rider share, share of departures in the weekday morning, and the balance between departures and arrivals in each peak.

The number of groups was chosen with two checks. Two groups had the best separation (silhouette score 0.40) and were also the most repeatable: grouping the previous year's data instead gave almost the same answer (adjusted Rand index 0.95, where 1 is identical). With three groups, that agreement dropped to 0.42, so a more detailed split would mostly describe noise.

- **Morning origins (71 stations)** lose bikes in the morning peak.
- **Morning destinations (34 stations)** gain them. Grove St PATH, the busiest station in the network, is one.

A silhouette of 0.40 means the groups are real but blend into each other. Some stations sit close to the line.

The ride file has no rider IDs, so it cannot support grouping customers. That is why this project groups stations.

## Forecasting the next day

The task is to predict rides for each hour of the next day, at the midnight before. The model may use the calendar, public holidays and ride counts from earlier days. An automated test changes the future data and confirms that the model's inputs do not move.

I compared a random forest and gradient boosting on four three-month checks inside the first two years. Gradient boosting had the lower average error. It was then fitted on those two years and scored on the third.

![Forecast error by method](figures/forecast_error.png)

| Method | Error share | Average miss (rides an hour) | R² |
|---|---:|---:|---:|
| Same hour last week | 29.5% | 32.9 | 0.71 |
| Average of the last 4 weeks | 25.5% | 28.4 | 0.80 |
| **Gradient boosting, no weather** | **21.4%** | **23.8** | **0.85** |
| Gradient boosting, with weather | 17.5% | 19.5 | 0.91 |

Error share is the total miss divided by total rides.

The headline is the third row. The fourth uses the weather that actually happened, which nobody knows at midnight, so it shows roughly what a perfect weather forecast would add.

![One held-out week](figures/forecast_week.png)

The model beat the four-week average in 11 of 12 months. It lost narrowly in October 2026 (15.0% against 14.4%). It is weakest in January and February 2026, when snow stopped much of the riding and its error rose above 43%. The Sunday in the chart shows the same weakness on a smaller scale: it rained, and the forecast had no way to know.

## Placing bikes before the morning peak

For each station and working day, I worked out how many bikes had to be there at 05:00 so that every ride taken before 11:00 could have happened. This is the deepest point of "departures so far minus arrivals so far". Across the network the average was 409 bikes a day.

Three plans then compete with the same number of bikes. Each uses only the 40 working days before the day it plans for.

1. **Same number everywhere.**
2. **In proportion to departures.**
3. **By chance of use.** Give each bike, one at a time, to the station most likely to need one more. A station where arrivals replace departures needs few extra bikes, however busy it is.

![Share of morning need covered](figures/rebalancing.png)

| Bikes placed | Same number everywhere | In proportion to departures | By chance of use |
|---:|---:|---:|---:|
| 300 | 42% | 51% | **61%** |
| 400 | 52% | 64% | **74%** |
| 500 | 60% | 74% | **84%** |

The results cover 249 working days in the third year.

## What I would recommend to an operator

1. **Plan the morning by net need, not by how busy a station is.** Busy stations by transit fill up on their own in the morning.
2. **Use the hourly forecast to schedule staff, and add a weather forecast first.** It is the largest improvement available in these results.
3. **Refresh station needs from recent weeks.** The plans here use a rolling 40-day window, so they adjust as seasons change.

## Limits

- **Unmet demand is invisible.** Someone who found an empty station left no record, so the true morning need is higher than measured.
- **The placement result is a simulation.** It ignores dock space, truck routes and cost, and the operator's own current plan is not public. It compares plans with each other, not with what the operator does.
- **There is no revenue analysis.** The files hold no prices.
- **Weather is daily.** A storm in the evening and one at the morning peak look the same.

## How it is built

| Step | Tools | Where |
|---|---|---|
| Download 36 monthly files and weather | Python | [`download.py`](../src/mobility_metrics/download.py) |
| Clean, label and store | SQL in DuckDB | [`01_clean_rides.sql`](../sql/01_clean_rides.sql) |
| Analyse demand, routes, rain, e-bikes | SQL window functions and CTEs | [`sql/`](../sql) |
| Group stations | scikit-learn | [`segments.py`](../src/mobility_metrics/segments.py) |
| Forecast | pandas, scikit-learn | [`forecast.py`](../src/mobility_metrics/forecast.py) |
| Place bikes | NumPy, a priority queue | [`rebalance.py`](../src/mobility_metrics/rebalance.py) |
| Dashboard | HTML, CSS, JavaScript | [`docs/`](../docs) |
| Tests | pytest, GitHub Actions | [`tests/`](../tests) |

One command, `mobility all`, downloads the data and rebuilds every number and chart in this report.

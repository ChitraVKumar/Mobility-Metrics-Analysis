"""Decide where to leave a limited number of bikes before the morning peak.

`need` has one row per working day and one column per station: the bikes that had to be
there at 05:00 for every ride actually taken before 11:00 (see sql/morning_need.sql).
"""

import heapq

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

HISTORY_DAYS = 40  # eight working weeks


def to_matrix(rows: pd.DataFrame, value: str) -> pd.DataFrame:
    """Working days down, stations across, zero where a station was not used."""
    table = rows.pivot(index="day", columns="station_id", values=value).fillna(0).astype(int)
    table.index = pd.to_datetime(table.index)
    holidays = USFederalHolidayCalendar().holidays(table.index.min(), table.index.max())
    return table[~table.index.isin(holidays)]


def split_evenly(stations: int, bikes: int) -> np.ndarray:
    plan = np.full(stations, bikes // stations)
    plan[: bikes % stations] += 1
    return plan


def split_by_weight(weights: np.ndarray, bikes: int) -> np.ndarray:
    """Whole bikes in proportion to `weights`, by largest remainder."""
    if weights.sum() == 0:
        return split_evenly(len(weights), bikes)
    exact = weights / weights.sum() * bikes
    plan = np.floor(exact).astype(int)
    leftovers = np.argsort(-(exact - plan), kind="stable")[: bikes - plan.sum()]
    plan[leftovers] += 1
    return plan


def split_by_chance_of_use(history: np.ndarray, bikes: int) -> np.ndarray:
    """Give each bike to the station most likely to need one more.

    The k-th bike at a station is useful on the days when its need was at least k. That
    chance only falls as k grows, so taking the best next bike each time is optimal for
    the days in `history`.
    """
    days, stations = history.shape
    plan = np.zeros(stations, dtype=int)
    queue = [(-(history[:, s] >= 1).mean(), s) for s in range(stations)]
    heapq.heapify(queue)
    for _ in range(bikes):
        _, station = heapq.heappop(queue)
        plan[station] += 1
        chance = (history[:, station] >= plan[station] + 1).mean()
        heapq.heappush(queue, (-chance, station))
    return plan


def simulate(need: pd.DataFrame, departures: pd.DataFrame, bikes: int, start: pd.Timestamp) -> pd.DataFrame:
    """Share of each day's need that each plan would have covered.

    Plans for a day use only the HISTORY_DAYS working days before it.
    """
    rows = []
    values, volumes = need.to_numpy(), departures.to_numpy()
    for i in range(HISTORY_DAYS, len(need)):
        if need.index[i] < start:
            continue
        past, past_volume = values[i - HISTORY_DAYS : i], volumes[i - HISTORY_DAYS : i]
        open_now = past_volume.sum(axis=0) > 0  # stations in use during the window
        plans = {
            "Same number everywhere": split_evenly(open_now.sum(), bikes),
            "In proportion to departures": split_by_weight(past_volume[:, open_now].sum(axis=0), bikes),
            "By chance of use": split_by_chance_of_use(past[:, open_now], bikes),
        }
        for name, plan in plans.items():
            covered = np.minimum(plan, values[i][open_now]).sum()
            rows.append({"day": need.index[i], "plan": name, "bikes": bikes, "covered": covered, "needed": values[i].sum()})
    return pd.DataFrame(rows)


def coverage(simulated: pd.DataFrame) -> pd.DataFrame:
    totals = simulated.groupby(["bikes", "plan"], sort=False)[["covered", "needed"]].sum()
    return (totals["covered"] / totals["needed"]).rename("coverage").reset_index()


def bikes_for(covered: pd.DataFrame, plan: str, target: float) -> int | None:
    """Smallest tested number of bikes with which a plan reaches the target coverage."""
    enough = covered[(covered["plan"] == plan) & (covered["coverage"] >= target)]
    return None if enough.empty else int(enough["bikes"].min())

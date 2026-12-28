from itertools import product

import numpy as np
import pandas as pd

from mobility_metrics import rebalance


def test_every_plan_places_exactly_the_bikes_available():
    history = np.random.default_rng(1).integers(0, 9, (40, 7))
    for bikes in (0, 5, 23, 60):
        assert rebalance.split_evenly(7, bikes).sum() == bikes
        assert rebalance.split_by_weight(history.sum(axis=0), bikes).sum() == bikes
        assert rebalance.split_by_chance_of_use(history, bikes).sum() == bikes


def test_chance_of_use_matches_the_best_plan_found_by_trying_them_all():
    history = np.random.default_rng(2).integers(0, 6, (15, 3))
    bikes = 6

    def covered(plan):
        return np.minimum(history, plan).sum()

    best = max(covered(p) for p in product(range(bikes + 1), repeat=3) if sum(p) == bikes)
    assert covered(rebalance.split_by_chance_of_use(history, bikes)) == best


def test_a_plan_cannot_see_the_day_it_is_for():
    days = pd.bdate_range("2024-01-01", periods=rebalance.HISTORY_DAYS + 1)
    need = pd.DataFrame(0, index=days, columns=["a", "b"])
    need["a"] = 1
    need.iloc[-1] = [0, 10]  # the last day is unlike every day before it
    result = rebalance.simulate(need, need, 10, days[-1]).set_index("plan")
    assert result.loc["By chance of use", "covered"] < 10
    assert result.loc["In proportion to departures", "covered"] == 0

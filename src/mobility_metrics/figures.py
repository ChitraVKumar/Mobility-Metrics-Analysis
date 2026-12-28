"""Charts for the written report."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patheffects import withStroke
from matplotlib.ticker import FuncFormatter, PercentFormatter

from . import config

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": MUTED,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 14,
        "axes.axisbelow": True,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "ytick.left": False,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "lines.linewidth": 2,
        "lines.solid_capstyle": "round",
        "legend.frameon": False,
    }
)
THOUSANDS = FuncFormatter(lambda value, _: f"{value:,.0f}")


def _save(fig, name: str) -> None:
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(config.FIGURES_DIR / f"{name}.png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def monthly(rides: pd.DataFrame) -> None:
    totals = rides.groupby("month")["rides"].sum()
    totals.index = pd.to_datetime(totals.index)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(totals.index, totals, color=BLUE)
    ax.fill_between(totals.index, totals, color=BLUE, alpha=0.1, linewidth=0)
    for point in (totals.idxmax(), totals.idxmin()):
        above = point == totals.idxmax()
        ax.plot(point, totals[point], "o", color=BLUE, markersize=8, markeredgecolor="white", markeredgewidth=2)
        ax.annotate(
            f"{point:%b %Y}: {totals[point]:,.0f}", (point, totals[point]),
            xytext=(0, 10 if above else -18), textcoords="offset points", ha="center",
        )
    ax.set(title="Rides per month", ylim=(0, totals.max() * 1.15))
    ax.yaxis.set_major_formatter(THOUSANDS)
    ax.grid(axis="y")
    _save(fig, "monthly_rides")


def hourly(profile: pd.DataFrame) -> None:
    totals = profile.pivot_table(index="hour", columns="is_weekend", values="rides_per_day", aggfunc="sum")
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for weekend, label, color in ((False, "Weekday", BLUE), (True, "Weekend", ORANGE)):
        ax.plot(totals.index, totals[weekend], color=color, label=label)
    ax.set(title="Average rides started in each hour of the day", xlabel="Hour of day", ylim=(0, None), xlim=(0, 23))
    ax.set_xticks(range(0, 24, 3), [f"{hour:02d}:00" for hour in range(0, 24, 3)])
    ax.grid(axis="y")
    ax.legend(loc="upper left")
    _save(fig, "hourly_profile")


def station_roles(stations: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7, 7.5))
    for role, color in (("Morning origin", BLUE), ("Morning destination", ORANGE)):
        part = stations[stations["role"] == role]
        ax.scatter(part["lng"], part["lat"], s=part["departures"] / 90 + 25, color=color, alpha=0.85,
                   edgecolor="white", linewidth=1.5, label=f"{role} ({len(part)})")
    labelled = []
    for row in stations.nlargest(6, "departures").itertuples():
        if any(abs(row.lat - lat) < 0.002 for lat in labelled):
            continue  # its label would sit on top of a busier neighbour's
        labelled.append(row.lat)
        ax.annotate(row.station_name.split(" - ")[0], (row.lng, row.lat), xytext=(12, -3),
                    textcoords="offset points", fontsize=9,
                    path_effects=[withStroke(linewidth=3, foreground="white")])
    ax.set_aspect(1 / 0.758)  # one degree of longitude is shorter at this latitude
    ax.set(title="Station roles, by position (dot size = departures)", xticks=[], yticks=[])
    ax.spines["bottom"].set_visible(False)
    legend = ax.legend(loc="lower right")
    for handle in legend.legend_handles:
        handle.set_sizes([60])
    _save(fig, "station_roles")


def forecast_error(scores: pd.DataFrame) -> None:
    ordered = scores.iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 2.6))
    bars = ax.barh(ordered["model"], ordered["wape"], height=0.5, color=BLUE)
    ax.bar_label(bars, [f"{value:.1%}" for value in ordered["wape"]], padding=5, color=INK)
    ax.set(title="Forecast error on the held-out year (lower is better)", xticks=[])
    ax.spines["bottom"].set_visible(False)
    _save(fig, "forecast_error")


def forecast_week(predictions: pd.DataFrame, model: str, start: str) -> None:
    week = predictions.loc[start : pd.Timestamp(start) + pd.Timedelta(days=7, hours=-1)]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(week.index, week["actual"], color=BLUE, label="Actual")
    ax.plot(week.index, week[model], color=ORANGE, label="Forecast made the midnight before")
    days = pd.date_range(start, periods=7)
    ax.set_xticks(days, [f"{day:%a %d %b}" for day in days])
    ax.set(title="Rides per hour in one held-out week", ylim=(0, week[["actual", model]].max().max() * 1.25))
    ax.grid(axis="y")
    ax.legend(loc="upper left", ncols=2)
    _save(fig, "forecast_week")


def rebalancing(covered: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 4))
    colors = {"By chance of use": BLUE, "In proportion to departures": ORANGE, "Same number everywhere": AQUA}
    for plan, color in colors.items():
        line = covered[covered["plan"] == plan]
        ax.plot(line["bikes"], line["coverage"], color=color, label=plan)
    ax.set(title="Share of morning bike need covered, by plan", xlabel="Bikes placed before 05:00",
           ylim=(0, 1), xlim=(covered["bikes"].min(), covered["bikes"].max()))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="y")
    ax.legend(loc="upper left")
    _save(fig, "rebalancing")

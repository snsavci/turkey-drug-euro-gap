"""Compare the dates of shortage statements with the gap between the drug euro and the market euro.

Two comparisons, both on statements by pharmacists' organisations only:
1. The same calendar month in different years: was the gap larger when a statement was made?
2. The 90 days before and after each drug euro update: are there fewer statements afterwards?
   The chart in reports/figures/ shows this one.

Usage (from the repository root; needs no EVDS download):
    python -m drug_euro_gap.shortage_link
"""
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import FixedLocator, NullFormatter

from drug_euro_gap.build_analysis_table import ROOT
from drug_euro_gap.charts import (
    FIGURES, GRID, INK, MUTED, STATEMENTS, day_name, load_monthly, load_updates, new_chart,
)

EVENTS = ROOT / "data" / "manual" / "events.csv"
CHART = "statements_around_updates.png"
# no statement was found for 2016, which may only mean that older news is harder to find
START, END = "2017-01", "2026-10"
SHUFFLES = 10_000
PERIOD_DAYS, PERIODS = 30, 3


def load_statements(organisation: str | None = None) -> pd.DataFrame:
    events = pd.read_csv(EVENTS, parse_dates=["date"])
    events = events[events["type"] == "shortage_statement"]
    return events if organisation is None else events[events["organisation"] == organisation]


def monthly_statements(monthly: pd.DataFrame, dates: pd.Series, start: str = START, lag: int = 1) -> pd.DataFrame:
    """One row per month: was there a statement, and how large was the gap `lag` months earlier."""
    months = pd.period_range(start, END, freq="M")
    gap = monthly.set_index("month")["gap"].shift(lag).reindex(months)
    return pd.DataFrame({"statement": months.isin(dates.dt.to_period("M")), "gap": gap}, index=months)


def seasonal_difference(statement: np.ndarray, gap: np.ndarray) -> np.ndarray:
    """Average gap in months with a statement minus months without, within each calendar month.

    The last two axes are years and calendar months; `gap` may have a leading axis of shuffled versions.
    A calendar month that always or never has a statement gives no comparison and gets no weight.
    """
    known = ~np.isnan(gap) & ~np.isnan(statement)
    said, size = np.where(known, statement, 0), np.where(known, gap, 0)
    months, with_statement = known.sum(axis=-2), said.sum(axis=-2)
    share = with_statement / np.maximum(months, 1)
    total = ((said * size).sum(axis=-2) - share * size.sum(axis=-2)).sum(axis=-1)
    return total / (with_statement * (1 - share)).sum(axis=-1)


def compare_same_months(table: pd.DataFrame, shuffles: int = SHUFFLES, seed: int = 0) -> tuple[float, float]:
    """The seasonal difference, and how often a random order of the years gives one at least as large.

    Years are shuffled whole because the gap in one month is close to the gap in the next. They run from
    July to June, so that a winter is not cut in two.
    """
    season = np.where(table.index.month >= 7, table.index.year, table.index.year - 1)
    grid = table.astype(float).assign(season=season, month=table.index.month)
    statement = grid.pivot(index="season", columns="month", values="statement").to_numpy()
    gap = grid.pivot(index="season", columns="month", values="gap").to_numpy()
    observed = float(seasonal_difference(statement, gap))
    rng = np.random.default_rng(seed)
    orders = np.array([rng.permutation(len(gap)) for _ in range(shuffles)])
    shuffled = seasonal_difference(statement, gap[orders])
    return observed, float((np.sum(np.abs(shuffled) >= abs(observed) - 1e-12) + 1) / (shuffles + 1))


def periods_with_statement(day: pd.Timestamp, dates: pd.Series) -> pd.Series:
    """For the 30-day periods around a day (-3 to -1 before, 0 to 2 from the day on): any statement?"""
    period = (dates - day).dt.days // PERIOD_DAYS
    return pd.Series({number: bool((period == number).any()) for number in range(-PERIODS, PERIODS)})


def separate_updates(updates: pd.DataFrame, dates_until: str = END) -> pd.Series:
    """Updates since START that come at least 90 days after the one before and have 90 days of data after."""
    days = updates["effective_date"]
    span = pd.Timedelta(days=PERIOD_DAYS * PERIODS)
    last = pd.Period(dates_until, freq="M").end_time.normalize()
    keep = (days.diff() >= span) & (days >= START) & (days + span <= last)
    return days[keep].reset_index(drop=True)


def compare_updates(days: pd.Series, dates: pd.Series) -> pd.DataFrame:
    """Periods with a statement before and after each update, and the usual change at that time of year."""
    first, last = pd.Timestamp(START), pd.Period(END, freq="M").end_time.normalize()
    span = pd.Timedelta(days=PERIOD_DAYS * PERIODS)
    rows = []
    for day in days:
        periods = periods_with_statement(day, dates)
        others = [day + pd.DateOffset(years=year - day.year) for year in range(first.year, last.year + 1)
                  if year != day.year]
        changes = []
        for other in others:
            if other - span >= first and other + span <= last:
                usual = periods_with_statement(other, dates)
                changes.append(int(usual.loc[0:].sum()) - int(usual.loc[:-1].sum()))
        before, after = int(periods.loc[:-1].sum()), int(periods.loc[0:].sum())
        rows.append({"update": day, "before": before, "after": after, "change": after - before,
                     "usual_change": float(np.mean(changes))})
    return pd.DataFrame(rows)


def update_statement_chart(result: pd.DataFrame, dates: pd.Series) -> Figure:
    """One row per update, one dot per day with a statement in the 90 days before and after it."""
    fewer = (result["change"] < 0).sum()
    span = PERIOD_DAYS * PERIODS
    figure, ax = new_chart(
        f"Fewer periods with a shortage statement after {fewer} of {len(result)} drug euro updates",
        f"Days with a statement by pharmacists' organisations, {span} days before and after each update. "
        "Part of the drop is seasonal.",
        f"Before, after: how many of the three {PERIOD_DAYS}-day periods have a statement. Usual change: the average change "
        "around the same date in other years.\nWindows of nearby updates overlap, so a statement can appear twice. "
        "Sources: news reports listed in events.csv; decrees and secondary sources (updates).",
    )
    ax.set_position([0.17, 0.17, 0.52, 0.61])
    rows = range(len(result))
    for row, day in zip(rows, result["update"]):
        offsets = (dates - day).dt.days
        shown = offsets[(offsets >= -span) & (offsets < span)].unique()
        ax.plot(shown, [row] * len(shown), "o", color=STATEMENTS, markersize=8, markeredgecolor="white",
                clip_on=False, zorder=3)
    ax.axvline(0, color=INK, linewidth=1.3, zorder=2)
    ax.annotate("Update", (0, 1), xycoords=("data", "axes fraction"), xytext=(0, 5), textcoords="offset points",
                ha="center", fontsize=10, color=INK)

    ax.set_xlim(-span - 4, span + 4)  # room for a dot on the first or last day
    ax.xaxis.set_major_locator(FixedLocator(range(-span, span + 1, PERIOD_DAYS)))
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f}" if x else "0")
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Days from the update", fontsize=10, color=MUTED)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_ylim(len(result) - 0.5, -0.5)
    ax.set_yticks(rows, [day_name(day) for day in result["update"]], color=INK)

    columns = {
        "Before": (1.08, [str(count) for count in result["before"]]),
        "After": (1.20, [str(count) for count in result["after"]]),
        "Change": (1.33, [f"{change:+d}" if change else "0" for change in result["change"]]),
        "Usual change": (1.49, [f"{change:+.1f}" if round(change, 1) else "0" for change in result["usual_change"]]),
    }
    for name, (x, values) in columns.items():
        ax.annotate(name.replace(" ", "\n"), (x, 1), xycoords="axes fraction", xytext=(0, 5),
                    textcoords="offset points", ha="center", va="bottom", fontsize=10, color=MUTED)
        for row, value in zip(rows, values):
            ax.annotate(value, (x, row), xycoords=("axes fraction", "data"), ha="center", va="center", fontsize=10,
                        color=INK, annotation_clip=False)
    return figure


def main() -> None:
    monthly, statements = load_monthly(), load_statements()
    dates = statements["date"]

    print("1. Same calendar month, different years: gap in months with a statement minus months without")
    versions = {
        "main: gap of the month before": monthly_statements(monthly, dates),
        "check: gap of the same month": monthly_statements(monthly, dates, lag=0),
        "check: with 2016": monthly_statements(monthly, dates, start="2016-01"),
        # the year with the largest gap also has the most months with a statement
        "check: without 2022": monthly_statements(monthly, dates).loc[lambda table: table.index.year != 2022],
        "check: TEİS statements only": monthly_statements(monthly, load_statements("TEİS")["date"]),
    }
    for name, table in versions.items():
        difference, chance = compare_same_months(table)
        print(f"   {name}: {difference * 100:+.1f} points, p = {chance:.3f} "
              f"({table['statement'].sum()} of {len(table)} months with a statement)")

    result = compare_updates(separate_updates(load_updates()), dates)
    print("\n2. Number of 30-day periods with a statement, out of 3 before and 3 after each update")
    print(result.round(2).to_string(index=False))
    for name, rows in {
        "all": result,
        "February": result[result["update"].dt.month == 2],
        "other months": result[result["update"].dt.month != 2],
    }.items():
        print(f"   {name} ({len(rows)}): change {rows['change'].mean():+.2f}, "
              f"usual change at that time of year {rows['usual_change'].mean():+.2f}")
    update_statement_chart(result, dates).savefig(FIGURES / CHART, dpi=200)
    print(f"saved {CHART}")


if __name__ == "__main__":
    main()

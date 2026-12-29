"""Draw the charts in reports/figures/ from data/processed/monthly_table.csv.

Usage (from the repository root; needs no EVDS download):
    python -m drug_euro_gap.charts
"""
import math

import pandas as pd
from matplotlib.dates import DateFormatter, YearLocator
from matplotlib.figure import Figure
from matplotlib.ticker import FixedLocator, NullLocator, StrMethodFormatter

from drug_euro_gap.build_analysis_table import ROOT, load_drug_euro
from drug_euro_gap.build_monthly_table import OUT as MONTHLY_TABLE

FIGURES = ROOT / "reports" / "figures"
# file name: base month, series to draw
INFLATION_CHARTS = {
    "inflation_since_2016.png": ("2016-03", ["drug_euro", "cpi", "cpi_medicines", "ppi_pharma"]),
    "inflation_since_2007.png": ("2007-04", ["drug_euro", "cpi", "ppi_pharma"]),
}

# column: legend name, short name at the end of the line, colour (checked for colour-blind readers)
SERIES = {
    "drug_euro": ("Drug euro", "Drug euro", "#257de0"),
    "cpi": ("Consumer prices (CPI)", "Consumer prices", "#f47230"),
    # near-black: no fourth hue stays distinct from the other three for colour-blind readers
    "cpi_medicines": ("Medicine prices (CPI)", "Medicine prices", "#191919"),
    "ppi_pharma": ("Pharmaceutical producer prices (PPI)", "Pharma producers", "#00b894"),
}
INK, MUTED, GRID, SHADE = "#191919", "#666666", "#e7e7e7", "#f3f3f3"
TICKS = [50, 100, 200, 500, 1000, 2000, 5000]


def load_monthly() -> pd.DataFrame:
    df = pd.read_csv(MONTHLY_TABLE)
    df["month"] = pd.PeriodIndex(df["month"], freq="M")
    return df


def first_checked_date() -> pd.Timestamp:
    """First drug euro change that rests on more than the secondary table (grade A or B)."""
    drug = load_drug_euro()
    return drug.loc[drug["drug_euro_conf"] != "C", "drug_euro_since"].min()


def index_to(table: pd.DataFrame, base: str, columns: list[str] | None = None) -> pd.DataFrame:
    values = table.set_index("month")[columns or list(SERIES)]
    start = pd.Period(base, freq="M")
    if start not in values.index:
        raise ValueError(f"base month {base} is not in the monthly table")
    return values.loc[start:] / values.loc[start] * 100


def spread(positions: list[float], gap: float) -> list[float]:
    """Move positions up where needed so that neighbours are at least `gap` apart."""
    placed = list(positions)
    order = sorted(range(len(placed)), key=placed.__getitem__)
    for lower, upper in zip(order, order[1:]):
        placed[upper] = max(placed[upper], placed[lower] + gap)
    return placed


def inflation_chart(
    table: pd.DataFrame, base: str, checked_from: pd.Timestamp, columns: list[str] | None = None
) -> Figure:
    indexed = index_to(table, base, columns)
    dates = indexed.index.to_timestamp()
    base_name = dates[0].strftime("%B %Y")
    times = indexed.iloc[-1] / 100

    figure = Figure(figsize=(10, 6), facecolor="white")
    ax = figure.add_axes([0.07, 0.13, 0.70, 0.67])
    ax.set_yscale("log")
    for column in indexed:
        name, _, colour = SERIES[column]
        ax.plot(dates, indexed[column], color=colour, linewidth=2, solid_capstyle="round", label=name)

    ax.set_xlim(dates[0], dates[-1])
    ax.set_ylim(indexed.min().min() * 0.85, indexed.max().max() * 1.25)
    low, high = ax.get_ylim()
    ax.yaxis.set_major_locator(FixedLocator([t for t in TICKS if low <= t <= high]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.xaxis.set_major_locator(YearLocator(2))
    ax.xaxis.set_major_formatter(DateFormatter("%Y"))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")

    if dates[0] < checked_from:
        ax.axvspan(dates[0], checked_from, color=SHADE, linewidth=0, zorder=0)
        ax.annotate(
            "Shaded: drug euro values known only\nfrom a secondary table (grade C)",
            (dates[0], 1), xycoords=("data", "axes fraction"), xytext=(8, -8), textcoords="offset points",
            va="top", fontsize=9, color=MUTED,
        )

    # label height as a share of the axis height, converted to log units
    axis_points = ax.get_position().height * figure.get_figheight() * 72
    gap = 15 / axis_points * math.log10(high / low)
    ends = [math.log10(value) for value in indexed.iloc[-1]]
    for column, end, label_at in zip(indexed, ends, spread(ends, gap)):
        _, short_name, colour = SERIES[column]
        ax.plot(dates[-1], 10**end, "o", color=colour, markersize=8, markeredgecolor="white",
                clip_on=False, zorder=3)
        ax.annotate(
            f"{short_name}  {10**end:,.0f}", (dates[-1], 10**end),
            xytext=(1.035, (label_at - math.log10(low)) / math.log10(high / low)), textcoords="axes fraction",
            va="center", fontsize=10, color=INK, annotation_clip=False,
            arrowprops={"arrowstyle": "-", "color": "#c2c2c2", "linewidth": 0.8, "shrinkA": 2, "shrinkB": 4,
                        "relpos": (0, 0.5)},
        )

    figure.text(
        0.03, 0.945, f"The drug euro is {times['drug_euro']:.1f} times its {base_name} level, "
        f"consumer prices {times['cpi']:.1f} times", fontsize=14, fontweight="bold", color=INK,
    )
    figure.text(
        0.03, 0.9, f"Monthly index, {base_name} = 100. Log scale: equal heights mean equal percentage changes.",
        fontsize=10.5, color=MUTED,
    )
    figure.legend(
        handles=ax.get_lines()[:len(indexed.columns)], loc="upper left", bbox_to_anchor=(0.022, 0.88), ncols=len(indexed.columns),
        frameon=False, fontsize=10, labelcolor=INK, handlelength=1.4, columnspacing=1.8,
    )
    figure.text(
        0.03, 0.03, f"Data to {dates[-1].strftime('%B %Y')}. Sources: CBRT EVDS and TURKSTAT (price indices); "
        "Resmî Gazete decrees and secondary sources (drug euro).", fontsize=8.5, color=MUTED,
    )
    return figure


def main() -> None:
    try:
        table = load_monthly()
        checked_from = first_checked_date()
        for name, (base, columns) in INFLATION_CHARTS.items():
            inflation_chart(table, base, checked_from, columns).savefig(FIGURES / name, dpi=200)
            print(f"saved {name}")
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(f"error: {error}")


if __name__ == "__main__":
    main()

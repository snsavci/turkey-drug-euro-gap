"""Draw the charts in reports/figures/ from the tables in data/processed/.

Usage (from the repository root; needs no EVDS download):
    python -m drug_euro_gap.charts
"""
import math

import pandas as pd
from matplotlib.axes import Axes
from matplotlib.dates import DateFormatter, YearLocator
from matplotlib.figure import Figure
from matplotlib.ticker import FixedLocator, NullLocator, PercentFormatter, StrMethodFormatter

from drug_euro_gap.build_analysis_table import OUT as DAILY_TABLE
from drug_euro_gap.build_analysis_table import ROOT, load_drug_euro
from drug_euro_gap.build_monthly_table import OUT as MONTHLY_TABLE
from drug_euro_gap.build_update_table import OUT as UPDATE_TABLE

FIGURES = ROOT / "reports" / "figures"
# file name: base month, series to draw
INFLATION_CHARTS = {
    "inflation_since_2016.png": ("2016-03", ["drug_euro", "cpi", "cpi_medicines", "ppi_pharma"]),
    "inflation_since_2007.png": ("2007-04", ["drug_euro", "cpi", "ppi_pharma"]),
}

# column: legend name, short name at the end of the line, colour (checked for colour-blind readers)
SERIES = {
    "drug_euro": ("Drug euro", "Drug euro", "#007a55"),
    "cpi": ("Consumer prices (CPI)", "Consumer prices", "#d98200"),
    # near-black, the same as INK: no fourth hue stays distinct from the other three for colour-blind readers
    "cpi_medicines": ("Medicine prices (CPI)", "Medicine prices", "#10312e"),
    "ppi_pharma": ("Pharmaceutical producer prices (PPI)", "Pharma producers", "#7a5af8"),
}
MARKET, STATEMENTS = "#ff7561", "#4c8fd6"
INK, MUTED, LINE, GRID, SHADE = "#10312e", "#666666", "#c2c2c2", "#e7e7e7", "#f3f3f3"
TICKS = [50, 100, 200, 500, 1000, 2000, 5000]


def load_daily() -> pd.DataFrame:
    return pd.read_csv(DAILY_TABLE, parse_dates=["date", "drug_euro_since"])


def load_monthly() -> pd.DataFrame:
    df = pd.read_csv(MONTHLY_TABLE)
    df["month"] = pd.PeriodIndex(df["month"], freq="M")
    return df


def load_updates() -> pd.DataFrame:
    return pd.read_csv(UPDATE_TABLE, parse_dates=["effective_date"])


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


def new_chart(title: str, subtitle: str, sources: str) -> tuple[Figure, Axes]:
    figure = Figure(figsize=(10, 6), facecolor="white")
    ax = figure.add_axes([0.07, 0.13, 0.70, 0.67])
    ax.xaxis.set_major_locator(YearLocator(2))
    ax.xaxis.set_major_formatter(DateFormatter("%Y"))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(LINE)
    figure.text(0.03, 0.945, title, fontsize=14, fontweight="bold", color=INK)
    figure.text(0.03, 0.9, subtitle, fontsize=10.5, color=MUTED)
    figure.text(0.03, 0.03, sources, fontsize=8.5, color=MUTED)
    return figure, ax


def shade_unchecked(ax: Axes, start: pd.Timestamp, checked_from: pd.Timestamp, corner: str = "top") -> None:
    if start >= checked_from:
        return
    ax.axvspan(start, checked_from, color=SHADE, linewidth=0, zorder=0)
    ax.annotate(
        "Shaded: drug euro values known only\nfrom a secondary table (grade C)",
        (start, 1 if corner == "top" else 0), xycoords=("data", "axes fraction"),
        xytext=(8, -8 if corner == "top" else 8), textcoords="offset points",
        va=corner, fontsize=9, color=MUTED, bbox={"facecolor": SHADE, "edgecolor": "none", "pad": 1.5},
    )


def label_ends(ax: Axes, day: pd.Timestamp, ends: list[tuple[str, float, str]]) -> None:
    """Mark the last value of each line and name it to the right; `ends` holds text, value and colour.
    For log axes."""
    low, high = ax.get_ylim()
    # label height as a share of the axis height, converted to log units
    axis_points = ax.get_position().height * ax.figure.get_figheight() * 72
    gap = 15 / axis_points * math.log10(high / low)
    heights = spread([math.log10(value) for _, value, _ in ends], gap)
    for (text, value, colour), label_at in zip(ends, heights):
        ax.plot(day, value, "o", color=colour, markersize=8, markeredgecolor="white", clip_on=False, zorder=3)
        ax.annotate(
            text, (day, value),
            xytext=(1.035, (label_at - math.log10(low)) / math.log10(high / low)), textcoords="axes fraction",
            va="center", fontsize=10, color=INK, annotation_clip=False,
            arrowprops={"arrowstyle": "-", "color": LINE, "linewidth": 0.8, "shrinkA": 2, "shrinkB": 4,
                        "relpos": (0, 0.5)},
        )


def inflation_chart(
    table: pd.DataFrame, base: str, checked_from: pd.Timestamp, columns: list[str] | None = None
) -> Figure:
    indexed = index_to(table, base, columns)
    dates = indexed.index.to_timestamp()
    base_name = dates[0].strftime("%B %Y")
    times = indexed.iloc[-1] / 100

    figure, ax = new_chart(
        f"The drug euro is {times['drug_euro']:.1f} times its {base_name} level, "
        f"consumer prices {times['cpi']:.1f} times",
        f"Monthly index, {base_name} = 100. Log scale: equal heights mean equal percentage changes.",
        f"Data to {dates[-1].strftime('%B %Y')}. Sources: CBRT EVDS and TURKSTAT (price indices); "
        "Resmî Gazete decrees and secondary sources (drug euro).",
    )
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
    shade_unchecked(ax, dates[0], checked_from)

    label_ends(ax, dates[-1], [
        (f"{SERIES[column][1]}  {value:,.0f}", value, SERIES[column][2]) for column, value in indexed.iloc[-1].items()
    ])
    figure.legend(
        handles=ax.get_lines()[:len(indexed.columns)], loc="upper left", bbox_to_anchor=(0.022, 0.88), ncols=len(indexed.columns),
        frameon=False, fontsize=10, labelcolor=INK, handlelength=1.4, columnspacing=1.8,
    )
    return figure


def day_name(day: pd.Timestamp) -> str:
    return f"{day.day} {day.strftime('%B %Y')}"


def ratio_chart(table: pd.DataFrame, checked_from: pd.Timestamp) -> Figure:
    lowest, latest = table.loc[table["ratio"].idxmin()], table.iloc[-1]
    figure, ax = new_chart(
        f"Drug euro: {lowest['ratio']:.0%} of the market euro in {lowest['date'].strftime('%B %Y')}, "
        f"{latest['ratio']:.0%} in {latest['date'].strftime('%B %Y')}",
        "Drug euro as a share of the market euro, daily. Thin vertical lines mark the days the drug euro changed.",
        "Sources: CBRT EVDS, daily euro selling rate (market euro); Resmî Gazete decrees and secondary sources "
        "(drug euro).",
    )
    ax.set_xlim(table["date"].iloc[0], latest["date"])
    ax.set_ylim(0, 1.2)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    shade_unchecked(ax, table["date"].iloc[0], checked_from, corner="bottom")

    changes = table["drug_euro_since"].unique()[1:]  # the first value is the start of the series, not a change
    ax.vlines(changes, 0, 1.2, color=LINE, linewidth=0.8, zorder=1)
    ax.axhline(1, color=MUTED, linewidth=1.5, dashes=(4, 2.7), zorder=1.5)
    ax.plot(table["date"], table["ratio"], color=SERIES["drug_euro"][2], linewidth=1.5, label="ratio")

    beside = {"xycoords": ("axes fraction", "data"), "va": "center", "fontsize": 10, "color": INK}
    ax.annotate("Same as market euro, 100%", (1.02, 1), **beside)
    ax.annotate(f"Latest  {latest['ratio']:.1%}", (1.02, latest["ratio"]), **beside)
    ax.annotate(
        f"Lowest  {lowest['ratio']:.1%}, {day_name(lowest['date'])}", (lowest["date"], lowest["ratio"]), xytext=(0, -9),
        textcoords="offset points", ha="center", va="top", fontsize=10, color=INK,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5},
    )
    for point in (lowest, latest):
        ax.plot(point["date"], point["ratio"], "o", color=SERIES["drug_euro"][2], markersize=8,
                markeredgecolor="white", clip_on=False, zorder=3)
    return figure


def rule_chart(table: pd.DataFrame) -> Figure:
    # the rule level starts with the first coefficient that could be verified
    shown = table[table["rule_level"].notna()]
    latest = shown.iloc[-1]
    figure, ax = new_chart(
        f"The rule itself puts the drug euro at {latest['rule_level'] / latest['market_euro']:.0%} of the market euro "
        f"in {latest['date'].strftime('%B %Y')}",
        "TL per euro, daily. Rule level: a set share (60% to 70%) of the previous year's average market euro. Log scale.",
        "The rule level moves on 1 January. Up to 2022 the drug euro followed in February, so the gaps in those weeks are "
        "not delays.\nSources: CBRT EVDS, daily euro selling rate; Resmî Gazete decrees and secondary sources (drug euro).",
    )
    ax.set_yscale("log")
    drug_colour = SERIES["drug_euro"][2]
    ax.plot(shown["date"], shown["market_euro"], color=MARKET, linewidth=1.5, label="Market euro")
    ax.plot(shown["date"], shown["drug_euro"], color=drug_colour, linewidth=3, drawstyle="steps-post",
            label="Drug euro")
    # thin and dashed on top of the drug euro, so that both stay visible where they are equal
    ax.plot(shown["date"], shown["rule_level"], color=INK, linewidth=1.3, dashes=(3, 2), drawstyle="steps-post",
            label="Rule level")
    ax.set_xlim(shown["date"].iloc[0], latest["date"])
    values = shown[["market_euro", "drug_euro", "rule_level"]]
    ax.set_ylim(values.min().min() * 0.85, values.max().max() * 1.25)
    ax.yaxis.set_major_locator(FixedLocator([2, 5, 10, 20, 50]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))

    figure.legend(loc="upper left", bbox_to_anchor=(0.022, 0.88), ncols=3, frameon=False, fontsize=10,
                  labelcolor=INK, handlelength=2, columnspacing=1.8)
    label_ends(ax, latest["date"], [
        (f"Market euro  {latest['market_euro']:.2f}", latest["market_euro"], MARKET),
        (f"Rule level  {latest['rule_level']:.2f}", latest["rule_level"], INK),
        (f"Drug euro  {latest['drug_euro']:.2f}", latest["drug_euro"], drug_colour),
    ])
    return figure


def yearly_compliance(table: pd.DataFrame) -> pd.DataFrame:
    """Mean, lowest and highest compliance per year, without the weeks before the yearly update."""
    days = table[table["compliance"].notna() & ~table["update_window"]]
    return days.groupby(days["date"].dt.year)["compliance"].agg(["mean", "min", "max"])


def compliance_chart(table: pd.DataFrame) -> Figure:
    years = yearly_compliance(table)
    # half a percent either way counts as at the rule: published values are rounded, and 2019 is 0.2% off
    below, above = (years["mean"] < 0.995).sum(), (years["mean"] > 1.005).sum()
    figure, ax = new_chart(
        f"The drug euro averaged below its rule level in {below} of {len(years)} years, above it in {above}",
        "Drug euro as a share of its rule level. Dot: average of the year. Line: lowest to highest day.",
        "Rule level: a set share (60% to 70%) of the previous year's average market euro. Days in January and February "
        "before the yearly update\nare left out (2017 to 2022). "
        f"{years.index[-1]}: to {table['date'].iloc[-1].strftime('%B')}. "
        "Sources: CBRT EVDS; Resmî Gazete decrees and secondary sources (drug euro).",
    )
    ax.set_position([0.07, 0.15, 0.75, 0.68])
    colour = SERIES["drug_euro"][2]
    ax.axhline(1, color=MUTED, linewidth=1.5, dashes=(4, 2.7), zorder=1.5)
    ax.vlines(years.index, years["min"], years["max"], color=colour, linewidth=3, alpha=0.45, zorder=2)
    ax.plot(years.index, years["mean"], "o", color=colour, markersize=9, markeredgecolor="white", zorder=3,
            label="average")
    ax.set_xlim(years.index[0] - 0.6, years.index[-1] + 0.6)
    ax.set_xticks(years.index, [str(year) for year in years.index])
    ax.set_ylim(min(0.8, years["min"].min() - 0.1), years["max"].max() + 0.1)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.annotate("At the rule, 100%", (1.02, 1), xycoords=("axes fraction", "data"), va="center", fontsize=10,
                color=INK)

    for year, row in years.iterrows():
        # on the side of the dot that the lowest-to-highest line leaves free
        if row["mean"] - row["min"] < 0.02:
            place = {"xytext": (0, -8), "ha": "center", "va": "top"}
        elif row["max"] - row["mean"] < 0.02:
            place = {"xytext": (0, 8), "ha": "center", "va": "bottom"}
        else:
            place = {"xytext": (8, 0), "ha": "left", "va": "center"}
        ax.annotate(f"{row['mean']:.0%}", (year, row["mean"]), textcoords="offset points", fontsize=10, color=INK,
                    **place)
    return figure


def update_chart(updates: pd.DataFrame, checked_from: pd.Timestamp) -> Figure:
    shown = updates[updates["effective_date"] >= checked_from].reset_index(drop=True)
    drug, market = shown["drug_euro_change"], shown["market_euro_change"]
    dates = shown["effective_date"]
    figure, ax = new_chart(
        f"The drug euro rose less than the market euro in {(drug < market).sum()} of {len(shown)} updates "
        f"since {dates[0].year}",
        "Change at each drug euro update, and change in the market euro since the update before it.",
        "Time between updates varies, so compare the two bars of a pair, not one pair with another. "
        f"The {dates[0].strftime('%B %Y')} pair starts from a value known only\nfrom a secondary table (grade C). "
        "Sources: CBRT EVDS, daily euro selling rate; Resmî Gazete decrees and secondary sources (drug euro).",
    )
    ax.set_position([0.07, 0.17, 0.90, 0.63])
    for offset, values, colour, name in (
        (-0.2, drug, SERIES["drug_euro"][2], "Drug euro"),
        (0.2, market, MARKET, "Market euro"),
    ):
        ax.bar(shown.index + offset, values, width=0.36, color=colour, label=name)
    ax.set_xticks(shown.index, [day.strftime("%b\n%Y") for day in dates])
    ax.set_xlim(-0.6, len(shown) - 0.4)
    ax.yaxis.set_major_formatter(PercentFormatter(1))

    widest = (market - drug).abs().idxmax()
    label = {"xytext": (0, 3), "textcoords": "offset points", "fontsize": 10, "color": INK}
    # right-aligned to its own bar, so that it stays clear of the taller one beside it
    ax.annotate(f"{drug[widest]:.0%}", (widest - 0.04, drug[widest]), ha="right", **label)
    ax.annotate(f"{market[widest]:.0%}", (widest + 0.2, market[widest]), ha="center", **label)
    # a bar this short is invisible and would read as missing data
    for row in shown.index[market.abs() < 0.005]:
        ax.annotate(f"{market[row]:.1%}", (row + 0.04, market[row]), ha="left", **label)
    figure.legend(loc="upper left", bbox_to_anchor=(0.022, 0.88), ncols=2, frameon=False, fontsize=10,
                  labelcolor=INK, handlelength=1.4, columnspacing=1.8)
    return figure


def main() -> None:
    try:
        table = load_monthly()
        checked_from = first_checked_date()
        for name, (base, columns) in INFLATION_CHARTS.items():
            inflation_chart(table, base, checked_from, columns).savefig(FIGURES / name, dpi=200)
            print(f"saved {name}")
        daily = load_daily()
        ratio_chart(daily, checked_from).savefig(FIGURES / "drug_euro_ratio.png", dpi=200)
        print("saved drug_euro_ratio.png")
        rule_chart(daily).savefig(FIGURES / "drug_euro_rule.png", dpi=200)
        print("saved drug_euro_rule.png")
        compliance_chart(daily).savefig(FIGURES / "rule_compliance.png", dpi=200)
        print("saved rule_compliance.png")
        update_chart(load_updates(), checked_from).savefig(FIGURES / "drug_euro_updates.png", dpi=200)
        print("saved drug_euro_updates.png")
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(f"error: {error}")


if __name__ == "__main__":
    main()

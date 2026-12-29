"""Build data/processed/update_table.csv: one row per drug euro change, with how far it moved
the ratio to the market euro and how long that lasted.

Usage (from the repository root, after running drug_euro_gap.fetch_evds fx):
    python -m drug_euro_gap.build_update_table
"""
import pandas as pd

from drug_euro_gap.build_analysis_table import ROOT, build_table

OUT = ROOT / "data" / "processed" / "update_table.csv"


def decay_days(period: pd.DataFrame, ratio_before: float) -> int | None:
    """Days from the update to the first day the ratio is back at its old level, within the
    period in which the new value is in force; None if that does not happen."""
    if period["ratio"].iloc[0] <= ratio_before:
        return None
    back = period.loc[period["ratio"] <= ratio_before, "date"]
    return None if back.empty else (back.iloc[0] - period["date"].iloc[0]).days


def build_update_table(daily: pd.DataFrame | None = None) -> pd.DataFrame:
    daily = build_table() if daily is None else daily
    periods = [period for _, period in daily.groupby("drug_euro_since")]
    rows = []
    # the first value has nothing before it to compare with
    for old, new in zip(periods, periods[1:]):
        first, before = new.iloc[0], old.iloc[-1]
        rows.append({
            "effective_date": first["date"],
            "drug_euro_conf": first["drug_euro_conf"],
            "drug_euro_before": before["drug_euro"],
            "drug_euro_after": first["drug_euro"],
            "drug_euro_change": first["drug_euro"] / before["drug_euro"] - 1,
            "market_euro_change": first["market_euro"] / old["market_euro"].iloc[0] - 1,
            "ratio_before": before["ratio"],
            "ratio_after": first["ratio"],
            "jump": first["ratio"] - before["ratio"],
            "decay_days": decay_days(new, before["ratio"]),
        })
    table = pd.DataFrame(rows)
    table["days_in_force"] = -table["effective_date"].diff(-1).dt.days
    # Int64 keeps whole numbers next to empty cells
    return table.astype({"decay_days": "Int64", "days_in_force": "Int64"})


def main() -> None:
    try:
        table = build_update_table()
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(f"error: {error}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    print(f"saved {len(table)} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

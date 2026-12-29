"""Build data/processed/monthly_table.csv: one row per month with the average drug euro
and market euro, their ratio, and the consumer and producer price indices.

Usage (from the repository root, after running drug_euro_gap.fetch_evds fx and prices):
    python -m drug_euro_gap.build_monthly_table
"""
from pathlib import Path

import pandas as pd

from drug_euro_gap.build_analysis_table import RAW, ROOT, build_table

OUT = ROOT / "data" / "processed" / "monthly_table.csv"
PRICES_GLOB = "evds_prices_monthly_*.csv"
PRICE_COLUMNS = {
    "TP_TUKFIY2025_GENEL": "cpi",
    "TP_TUKFIY2025_0611": "cpi_medicines",
    "TP_TUFE1YI_T1": "ppi",
    "TP_TUFE1YI_T59": "ppi_pharma",
}


def price_files() -> list[Path]:
    files = sorted(RAW.glob(PRICES_GLOB))  # by name: download date, then start date
    if not files:
        raise FileNotFoundError(
            f"no {PRICES_GLOB} in data/raw; run: python -m drug_euro_gap.fetch_evds prices --start 2000-01-01 --end <date>"
        )
    return files


def load_prices() -> pd.DataFrame:
    # where downloads overlap, the one that sorts last by name wins, as for the market euro
    df = pd.concat([pd.read_csv(path) for path in price_files()], ignore_index=True)
    df["month"] = pd.to_datetime(df["Tarih"], format="%Y-%m").dt.to_period("M")
    df = df.rename(columns=PRICE_COLUMNS)[["month", *PRICE_COLUMNS.values()]]
    return df.drop_duplicates("month", keep="last").sort_values("month").reset_index(drop=True)


def build_monthly_table(daily: pd.DataFrame | None = None, prices: pd.DataFrame | None = None) -> pd.DataFrame:
    daily = build_table() if daily is None else daily
    prices = load_prices() if prices is None else prices

    # both means use the same days, and a rate carried over a weekend or holiday is not counted again
    published = daily[daily["rate_published"]]
    month = published["date"].dt.to_period("M").rename("month")
    table = published.groupby(month)[["drug_euro", "market_euro"]].mean().reset_index()
    table["ratio"] = table["drug_euro"] / table["market_euro"]
    table["gap"] = 1 - table["ratio"]
    return table.merge(prices, on="month", how="left")


def main() -> None:
    try:
        print("price indices from " + ", ".join(str(p.relative_to(ROOT)) for p in price_files()))
        table = build_monthly_table()
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(f"error: {error}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    print(f"saved {len(table)} rows ({table['month'].min()} to {table['month'].max()}) to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

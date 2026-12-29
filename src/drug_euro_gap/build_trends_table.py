"""Build data/processed/trends_table.csv: monthly Google search interest in Turkey for
medicines missing from pharmacies, from the files downloaded by hand from Google Trends.

Usage (from the repository root, with the downloads in data/raw/):
    python -m drug_euro_gap.build_trends_table
"""
from pathlib import Path

import pandas as pd

from drug_euro_gap.build_analysis_table import RAW, ROOT

OUT = ROOT / "data" / "processed" / "trends_table.csv"
# file pattern: search term as typed in Google Trends, column in the table
# plain "ilaç yok" (no medicine) is not used: it also counts searches such as "basuru yok eden ilaç"
# (medicine that gets rid of haemorrhoids)
TERMS = {
    "trends_pharmacy_*.csv": {
        "eczanelerde yok + eczanede yok + eczanelerde bulunmayan + eczanelerde bulunamayan":
            "search_not_in_pharmacies"
    },
    "trends_control_*.csv": {"eczane": "search_pharmacy"},
}


def trends_files(pattern: str) -> list[Path]:
    files = sorted(RAW.glob(pattern))
    if not files:
        raise FileNotFoundError(f"no {pattern} in data/raw; download it from trends.google.com (see README)")
    return files


def read_download(path: Path, terms: dict[str, str]) -> pd.DataFrame:
    # the first two lines are the search category and an empty line
    df = pd.read_csv(path, skiprows=2, encoding="utf-8-sig", index_col=0, dtype=str)
    df.columns = [column.split(":")[0].strip() for column in df.columns]
    missing = [term for term in terms if term not in df.columns]
    if missing:
        raise ValueError(f"{path.name}: no column for {', '.join(missing)}")
    df.index = pd.PeriodIndex(df.index, freq="M", name="month")
    # Trends writes "<1" for interest that is above zero but rounds to it
    return df[list(terms)].rename(columns=terms).replace("<1", "0.5").astype(float)


def load_term_group(pattern: str) -> pd.DataFrame:
    """Mean of all downloads: Trends works from a sample, so each download differs a little."""
    paths = trends_files(pattern)
    downloads = [read_download(path, TERMS[pattern]) for path in paths]
    for path, download in zip(paths, downloads):
        # 100 is the highest month of the chosen period, so other periods are on another scale
        if not download.index.equals(downloads[0].index):
            raise ValueError(f"{path.name}: covers other months than {paths[0].name}")
    return pd.concat(downloads).groupby(level="month").mean()


def build_trends_table() -> pd.DataFrame:
    return pd.concat([load_term_group(pattern) for pattern in TERMS], axis=1).reset_index()


def main() -> None:
    try:
        table = build_trends_table()
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(f"error: {error}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    print(f"saved {len(table)} rows ({table['month'].min()} to {table['month'].max()}) to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

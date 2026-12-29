import pandas as pd
import pytest

from drug_euro_gap import build_analysis_table as bat
from drug_euro_gap import build_monthly_table as bmt


def daily_table(rows: list[tuple]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["date", "drug_euro", "market_euro", "rate_published"])
    df["date"] = pd.to_datetime(df["date"])
    return df


def price_table(months: list[str]) -> pd.DataFrame:
    df = pd.DataFrame({"month": pd.PeriodIndex(months, freq="M")})
    for number, column in enumerate(["cpi", "cpi_medicines", "ppi", "ppi_pharma"], start=1):
        df[column] = 100.0 * number
    return df


def write_price_file(folder, name, rows):
    # one number per month, spread over the series so that a swapped column shows up
    df = pd.DataFrame(rows, columns=["Tarih", "TP_TUKFIY2025_GENEL"])
    df["TP_TUKFIY2025_061"] = df["TP_TUKFIY2025_GENEL"] + 1
    df["TP_TUKFIY2025_0611"] = df["TP_TUKFIY2025_GENEL"] + 2
    df["TP_TUFE1YI_T1"] = df["TP_TUKFIY2025_GENEL"] + 3
    df["TP_TUFE1YI_T59"] = df["TP_TUKFIY2025_GENEL"] + 4
    df.to_csv(folder / name, index=False)


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    # needs the real EVDS downloads, which are git-ignored; the other tests run without them
    if not list(bat.RAW.glob(bat.MARKET_GLOB)) or not list(bmt.RAW.glob(bmt.PRICES_GLOB)):
        pytest.skip("no EVDS downloads in data/raw; run drug_euro_gap.fetch_evds fx and prices first")
    return bmt.build_monthly_table()


def test_monthly_means_use_only_days_with_a_published_rate():
    daily = daily_table([
        ("2020-01-30", 3.0, 6.0, True),
        ("2020-01-31", 4.0, 8.0, True),
        ("2020-02-01", 4.0, 8.0, False),  # carried over the weekend, must not count
        ("2020-02-02", 4.0, 8.0, False),
        ("2020-02-03", 5.0, 10.0, True),
    ])
    table = bmt.build_monthly_table(daily, price_table(["2020-01", "2020-02"]))
    assert table["month"].astype(str).tolist() == ["2020-01", "2020-02"]
    assert table["drug_euro"].tolist() == [3.5, 5.0]
    assert table["market_euro"].tolist() == [7.0, 10.0]


def test_ratio_and_gap_come_from_the_monthly_means():
    # the mean of the daily ratios would be 0.625
    daily = daily_table([("2020-01-30", 4.0, 4.0, True), ("2020-01-31", 4.0, 16.0, True)])
    table = bmt.build_monthly_table(daily, price_table(["2020-01"]))
    assert table["ratio"].tolist() == [0.4]
    assert table["gap"].tolist() == [0.6]


def test_month_without_a_price_index_is_kept_and_left_empty():
    daily = daily_table([("2020-01-31", 3.0, 6.0, True), ("2020-02-03", 3.0, 6.0, True)])
    table = bmt.build_monthly_table(daily, price_table(["2019-12", "2020-01"]))
    assert table["month"].astype(str).tolist() == ["2020-01", "2020-02"]
    assert table["cpi"].iloc[0] == 100
    assert table[["cpi", "cpi_medicines", "ppi", "ppi_pharma"]].iloc[1].isna().all()


def test_prices_are_renamed_and_sorted_by_month(tmp_path, monkeypatch):
    # EVDS writes months without a leading zero, so sorting them as text would put 10 before 9
    write_price_file(tmp_path, "evds_prices_monthly_2026-11-03.csv", [("2020-10", 20.0), ("2020-9", 10.0)])
    monkeypatch.setattr(bmt, "RAW", tmp_path)
    prices = bmt.load_prices()
    assert prices.columns.tolist() == ["month", "cpi", "cpi_medicines", "ppi", "ppi_pharma"]
    assert prices["month"].astype(str).tolist() == ["2020-09", "2020-10"]
    assert prices.iloc[0, 1:].tolist() == [10.0, 12.0, 13.0, 14.0]


def test_overlapping_price_downloads_are_merged_and_the_later_file_wins(tmp_path, monkeypatch):
    write_price_file(tmp_path, "evds_prices_monthly_2026-11-03.csv", [("2020-1", 1.0), ("2020-2", 2.0)])
    write_price_file(
        tmp_path, "evds_prices_monthly_2026-12-03_2020-02-01_2020-03-31.csv", [("2020-2", 2.5), ("2020-3", 3.0)]
    )
    monkeypatch.setattr(bmt, "RAW", tmp_path)
    assert bmt.load_prices()["cpi"].tolist() == [1.0, 2.5, 3.0]


def test_missing_price_download_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(bmt, "RAW", tmp_path)
    with pytest.raises(FileNotFoundError, match="drug_euro_gap.fetch_evds prices"):
        bmt.price_files()


def test_real_table_has_every_month_and_no_empty_cells(table):
    expected = pd.period_range("2007-04", table["month"].iloc[-1], freq="M")
    assert table["month"].tolist() == expected.tolist()
    # the index of the latest month can still be unpublished when the data is downloaded
    assert table.iloc[:-1].notna().all().all()


def test_real_months_line_up_with_the_right_index_values(table):
    # values read from the EVDS download
    by_month = table.set_index(table["month"].astype(str))
    assert by_month.loc["2007-04", "ppi_pharma"] == pytest.approx(90.90)
    assert by_month.loc["2026-01", "cpi"] == pytest.approx(115.73)
    assert by_month.loc["2026-10", "cpi_medicines"] == pytest.approx(139.18)

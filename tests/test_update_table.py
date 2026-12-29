import pandas as pd
import pytest

from drug_euro_gap import build_analysis_table as bat
from drug_euro_gap import build_update_table as but


def daily_table(drug: list[float], market: list[float], since: list[str]) -> pd.DataFrame:
    df = pd.DataFrame({
        "date": pd.date_range("2020-01-01", periods=len(drug)),
        "drug_euro": drug,
        "drug_euro_since": pd.to_datetime(since),
        "drug_euro_conf": "A",
        "market_euro": market,
    })
    df["ratio"] = df["drug_euro"] / df["market_euro"]
    return df


@pytest.fixture
def two_updates() -> pd.DataFrame:
    # the first update is eroded after two days, the second is still above its old level at the end
    return daily_table(
        drug=[4, 4, 6, 6, 6, 9, 9],
        market=[8, 10, 10, 12, 15, 15, 16],
        since=["2020-01-01"] * 2 + ["2020-01-03"] * 3 + ["2020-01-06"] * 2,
    )


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    # needs the real EVDS download, which is git-ignored
    if not list(bat.RAW.glob(bat.MARKET_GLOB)):
        pytest.skip("no EVDS download in data/raw; run drug_euro_gap.fetch_evds fx first")
    return but.build_update_table()


def test_one_row_per_change_without_the_first_value(two_updates):
    updates = but.build_update_table(two_updates)
    assert updates["effective_date"].dt.strftime("%Y-%m-%d").tolist() == ["2020-01-03", "2020-01-06"]


def test_changes_are_measured_from_the_previous_update(two_updates):
    updates = but.build_update_table(two_updates)
    assert updates["drug_euro_change"].tolist() == [0.5, 0.5]
    assert updates["market_euro_change"].tolist() == [0.25, 0.5]  # 8 to 10, then 10 to 15


def test_jump_compares_the_update_day_with_the_day_before(two_updates):
    first = but.build_update_table(two_updates).iloc[0]
    assert first["ratio_before"] == 0.4
    assert first["ratio_after"] == 0.6
    assert first["jump"] == pytest.approx(0.2)


def test_decay_days_count_to_the_first_day_back_at_the_old_level(two_updates):
    updates = but.build_update_table(two_updates)
    assert updates["decay_days"].iloc[0] == 2  # 6 / 15 = 0.4 on 5 January
    assert pd.isna(updates["decay_days"].iloc[1])


def test_days_in_force_run_to_the_next_update_and_stay_empty_for_the_last(two_updates):
    updates = but.build_update_table(two_updates)
    assert updates["days_in_force"].iloc[0] == 3
    assert pd.isna(updates["days_in_force"].iloc[1])


def test_a_later_update_does_not_count_as_decay_of_the_earlier_one():
    # the ratio reaches the first update's old level only after the second update
    daily = daily_table(
        drug=[4, 6, 6, 8, 8], market=[10, 10, 11, 11, 40],
        since=["2020-01-01", "2020-01-02", "2020-01-02", "2020-01-04", "2020-01-04"],
    )
    assert pd.isna(but.build_update_table(daily)["decay_days"].iloc[0])


def test_decay_is_empty_when_the_update_did_not_raise_the_ratio():
    daily = daily_table(drug=[4, 3, 3], market=[10, 10, 10], since=["2020-01-01", "2020-01-02", "2020-01-02"])
    updates = but.build_update_table(daily)
    assert updates["jump"].iloc[0] < 0
    assert pd.isna(updates["decay_days"].iloc[0])


def test_real_table_has_every_change_in_drug_euro_csv(table):
    assert table["effective_date"].tolist() == bat.load_drug_euro()["drug_euro_since"].iloc[1:].tolist()


def test_real_change_matches_the_increase_in_the_decree(table):
    # Decree 7399 raised the value by 30.5 percent
    change = table.set_index("effective_date").loc["2023-07-24", "drug_euro_change"]
    assert change == pytest.approx(0.305, abs=5e-5)

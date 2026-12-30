import numpy as np
import pandas as pd
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.text import Text

from drug_euro_gap import shortage_link

NAN = float("nan")


def dates(*days: str) -> pd.Series:
    return pd.Series(pd.to_datetime(list(days)))


def test_only_statements_by_pharmacists_organisations_are_used(tmp_path, monkeypatch):
    path = tmp_path / "events.csv"
    path.write_text(
        "date,type,organisation\n"
        "2020-01-01,shortage_statement,TEB\n"
        "2020-01-02,official_response,TİTCK\n"
        "2020-01-03,parliament_question,CHP\n"
        "2020-01-04,shortage_statement,TEİS\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(shortage_link, "EVENTS", path)
    assert shortage_link.load_statements()["organisation"].tolist() == ["TEB", "TEİS"]
    assert shortage_link.load_statements("TEİS")["date"].tolist() == [pd.Timestamp("2020-01-04")]


def test_event_list_is_complete_and_in_order():
    events = pd.read_csv(shortage_link.EVENTS, parse_dates=["date"])
    assert events["date"].is_monotonic_increasing
    assert set(events["type"]) == {"shortage_statement", "official_response", "parliament_question"}
    assert events[["date", "organisation", "description", "source_url"]].notna().all().all()
    assert events["source_url"].str.startswith("http").all()
    assert (events["figure"].isna() == events["method"].isna()).all()
    assert not events.duplicated(["date", "organisation", "person"]).any()


def test_months_are_matched_with_the_gap_of_the_month_before():
    months = pd.period_range("2016-12", shortage_link.END, freq="M")
    monthly = pd.DataFrame({"month": months, "gap": np.arange(len(months)) / 1000})
    table = shortage_link.monthly_statements(monthly, dates("2017-02-03", "2017-02-20"))
    assert table.index[0] == pd.Period("2017-01", freq="M")
    assert table["statement"].tolist()[:3] == [False, True, False]
    assert table["gap"].tolist()[:3] == [0, 0.001, 0.002]
    same_month = shortage_link.monthly_statements(monthly, dates("2017-02-03"), lag=0)
    assert same_month["gap"].tolist()[:2] == [0.001, 0.002]


def test_difference_is_taken_within_each_calendar_month():
    # month 1: 0.6 against 0.4; month 2: 0.9 against 0.5 and 0.7. Weights 1/2 and 2/3
    statement = np.array([[1.0, 0.0], [0.0, 1.0], [NAN, 0.0]])
    gap = np.array([[0.6, 0.5], [0.4, 0.9], [NAN, 0.7]])
    expected = (0.2 * 1 / 2 + 0.3 * 2 / 3) / (1 / 2 + 2 / 3)
    assert shortage_link.seasonal_difference(statement, gap) == pytest.approx(expected)


def test_a_season_with_more_statements_and_a_larger_gap_is_not_a_link():
    # month 1 has the larger gap and most statements, but the gap is the same in every year
    statement = np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    gap = np.array([[0.6, 0.4]] * 3)
    assert shortage_link.seasonal_difference(statement, gap) == pytest.approx(0)


def test_months_that_always_or_never_have_a_statement_get_no_weight():
    statement = np.array([[1.0, 1.0, 0.0], [0.0, 1.0, 0.0]])
    gap = np.array([[0.6, 0.9, 0.1], [0.4, 0.1, 0.9]])
    assert shortage_link.seasonal_difference(statement, gap) == pytest.approx(0.2)


def test_shuffled_versions_are_worked_out_one_by_one():
    rng = np.random.default_rng(1)
    statement, gaps = rng.integers(0, 2, (6, 12)).astype(float), rng.random((4, 6, 12))
    gaps[:, 5, 10:] = NAN
    together = shortage_link.seasonal_difference(statement, gaps)
    assert together == pytest.approx([float(shortage_link.seasonal_difference(statement, gap)) for gap in gaps])


def years_table(linked: bool) -> pd.DataFrame:
    """Eight years from July to June. The gap is 0.6 in four of them and 0.4 in the others."""
    months = pd.period_range("2010-07", "2018-06", freq="M")
    year = np.arange(len(months)) // 12
    large_gap = year < 4
    statement = large_gap if linked else year % 2 == 0
    return pd.DataFrame({"statement": statement, "gap": np.where(large_gap, 0.6, 0.4)}, index=months)


def test_shuffling_the_years_tells_a_link_from_no_link():
    difference, chance = shortage_link.compare_same_months(years_table(linked=True), shuffles=2000)
    assert difference == pytest.approx(0.2)
    # 2 of the 70 ways to place four large-gap years are this extreme
    assert chance == pytest.approx(2 / 70, abs=0.015)
    difference, chance = shortage_link.compare_same_months(years_table(linked=False), shuffles=2000)
    assert difference == pytest.approx(0)
    assert chance == 1


def test_the_update_day_counts_as_after():
    day = pd.Timestamp("2020-06-01")

    def periods(offset: int) -> list[int]:
        found = shortage_link.periods_with_statement(day, pd.Series([day + pd.Timedelta(days=offset)]))
        return found.index[found].tolist()

    assert [periods(offset) for offset in (-91, -90, -31, -30, -1)] == [[], [-3], [-2], [-1], [-1]]
    assert [periods(offset) for offset in (0, 29, 30, 89, 90)] == [[0], [0], [1], [2], []]


def test_updates_too_close_to_another_or_to_the_ends_are_left_out():
    updates = pd.DataFrame({"effective_date": dates(
        "2015-07-21", "2016-02-22", "2017-02-20", "2025-12-20", "2026-03-13", "2026-04-01", "2026-08-15",
    )})
    kept = shortage_link.separate_updates(updates)
    assert kept.dt.strftime("%Y-%m-%d").tolist() == ["2017-02-20", "2025-12-20"]


def test_change_at_an_update_is_set_against_the_same_date_in_other_years():
    # the update year loses two periods with a statement, one other year loses one
    statements = dates("2020-05-10", "2020-05-20", "2020-04-10", "2019-05-10")
    result = shortage_link.compare_updates(dates("2020-06-01"), statements).iloc[0]
    assert (result["before"], result["after"], result["change"]) == (2, 0, -2)
    # nine other years from 2017 to 2026 have the full 90 days on both sides
    assert result["usual_change"] == pytest.approx(-1 / 9)


def test_chart_draws_one_row_per_update_and_only_days_in_the_window():
    updates, statements = dates("2020-06-01", "2021-06-01"), dates("2020-05-22", "2020-05-22", "2020-06-06", "2020-12-01")
    result = shortage_link.compare_updates(updates, statements)
    figure = shortage_link.update_statement_chart(result, statements)
    rows = [sorted(line.get_xdata()) for line in figure.axes[0].get_lines() if line.get_marker() == "o"]
    assert rows == [[-10, 5], []]
    assert "after 0 of 2" in figure.texts[0].get_text()


def test_chart_text_fits():
    statements = shortage_link.load_statements()["date"]
    days = shortage_link.separate_updates(shortage_link.load_updates())
    figure = shortage_link.update_statement_chart(shortage_link.compare_updates(days, statements), statements)
    renderer = FigureCanvasAgg(figure).get_renderer()
    figure.draw(renderer)
    for text in [*figure.texts, *figure.axes[0].texts, *figure.axes[0].get_yticklabels()]:
        box = Text.get_window_extent(text, renderer)
        assert 0 <= box.x0 and box.x1 <= figure.bbox.width
        assert 0 <= box.y0 and box.y1 <= figure.bbox.height


def test_main_prints_both_comparisons_and_saves_the_chart(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(shortage_link, "FIGURES", tmp_path)
    shortage_link.main()
    printed = capsys.readouterr().out
    assert "main: gap of the month before" in printed and "all (12)" in printed
    assert [path.name for path in tmp_path.iterdir()] == [shortage_link.CHART]

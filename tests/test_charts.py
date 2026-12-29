from itertools import combinations

import pandas as pd
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.dates import num2date
from matplotlib.text import Text

from drug_euro_gap import charts


def monthly_table() -> pd.DataFrame:
    return pd.DataFrame({
        "month": pd.period_range("2015-12", "2016-05", freq="M"),
        "drug_euro": [1.0, 2.0, 2.0, 2.0, 3.0, 5.0],
        "cpi": [5.0, 10.0, 11.0, 12.0, 20.0, 40.0],
        "cpi_medicines": [4.0, 8.0, 8.0, 8.0, 10.0, 24.0],
        "ppi_pharma": [50.0, 100.0, 100.0, 90.0, 95.0, 110.0],
    })


def daily_table() -> pd.DataFrame:
    changes = pd.to_datetime(["2020-01-01"] * 2 + ["2020-01-03"] * 2 + ["2020-01-05"])
    return pd.DataFrame({
        "date": pd.date_range("2020-01-01", periods=5),
        "drug_euro_since": changes,
        "ratio": [0.9, 0.3, 0.6, 0.5, 0.7],
    })


def update_table() -> pd.DataFrame:
    return pd.DataFrame({
        "effective_date": pd.to_datetime(["2015-07-21", "2016-02-22", "2017-02-20", "2018-02-19"]),
        "drug_euro_change": [0.04, 0.02, 0.30, 0.15],
        "market_euro_change": [0.01, 0.13, 0.10, 0.60],
    })


def shaded_areas(figure) -> list:
    return figure.axes[0].patches


def test_index_starts_at_100_in_the_base_month():
    indexed = charts.index_to(monthly_table(), "2016-01")
    assert indexed.index.astype(str).tolist() == ["2016-01", "2016-02", "2016-03", "2016-04", "2016-05"]
    assert indexed.iloc[0].tolist() == [100, 100, 100, 100]
    assert indexed["drug_euro"].tolist() == [100, 100, 100, 150, 250]
    assert indexed["cpi"].iloc[-1] == 400


def test_index_rejects_a_base_month_outside_the_table():
    with pytest.raises(ValueError, match="2010-01"):
        charts.index_to(monthly_table(), "2010-01")


def test_chart_draws_every_series_on_one_log_axis():
    figure = charts.inflation_chart(monthly_table(), "2016-01", checked_from=pd.Timestamp("2015-12-01"))
    assert len(figure.axes) == 1
    assert figure.axes[0].get_yscale() == "log"
    drawn = {line.get_label(): list(line.get_ydata()) for line in figure.axes[0].get_lines()}
    assert drawn["Drug euro"] == [100, 100, 100, 150, 250]
    assert drawn["Consumer prices (CPI)"][-1] == 400
    assert drawn["Medicine prices (CPI)"][-1] == 300
    assert drawn["Pharmaceutical producer prices (PPI)"][-1] == pytest.approx(110)


def test_chart_can_leave_a_series_out():
    figure = charts.inflation_chart(
        monthly_table(), "2016-01", checked_from=pd.Timestamp("2015-12-01"), columns=["drug_euro", "cpi"]
    )
    names = [text.get_text() for text in figure.legends[0].get_texts()]
    assert names == ["Drug euro", "Consumer prices (CPI)"]
    assert len(figure.axes[0].texts) == 2


def test_only_the_main_chart_shows_medicine_prices():
    shown = {name: "cpi_medicines" in columns for name, (_, columns) in charts.INFLATION_CHARTS.items()}
    assert shown == {"inflation_since_2016.png": True, "inflation_since_2007.png": False}


def test_title_states_how_far_each_series_has_moved():
    figure = charts.inflation_chart(monthly_table(), "2016-01", checked_from=pd.Timestamp("2015-12-01"))
    text = " ".join(t.get_text() for t in figure.texts)
    assert "2.5 times its January 2016 level" in text
    assert "4.0 times" in text


def test_months_with_unchecked_drug_euro_values_are_shaded():
    figure = charts.inflation_chart(monthly_table(), "2016-01", checked_from=pd.Timestamp("2016-03-10"))
    assert len(shaded_areas(figure)) == 1


def test_nothing_is_shaded_when_all_values_are_checked():
    figure = charts.inflation_chart(monthly_table(), "2016-01", checked_from=pd.Timestamp("2015-12-20"))
    assert not shaded_areas(figure)


def test_labels_are_pushed_apart_only_when_they_are_too_close():
    assert charts.spread([5.0, 1.0, 1.5], gap=1.0) == [5.0, 1.0, 2.0]


def test_drug_euro_values_are_checked_from_february_2016():
    # every row before this date has grade C in drug_euro.csv
    assert charts.first_checked_date() == pd.Timestamp("2016-02-22")


@pytest.mark.parametrize("base, columns", charts.INFLATION_CHARTS.values())
def test_no_text_is_cut_off_or_overlaps_another_end_label(base, columns):
    figure = charts.inflation_chart(charts.load_monthly(), base, charts.first_checked_date(), columns)
    renderer = FigureCanvasAgg(figure).get_renderer()
    figure.draw(renderer)
    # Text's own method: the Annotation version would count the connector line as part of the label
    labels = [Text.get_window_extent(t, renderer) for t in figure.axes[0].texts]
    others = [t.get_window_extent(renderer) for t in [*figure.texts, *figure.legends]]
    for box in labels + others:
        assert 0 <= box.x0 and box.x1 <= figure.bbox.width
        assert 0 <= box.y0 and box.y1 <= figure.bbox.height
    assert not any(a.overlaps(b) for a, b in combinations(labels, 2))


def test_ratio_chart_draws_the_daily_ratio():
    figure = charts.ratio_chart(daily_table(), checked_from=pd.Timestamp("2019-01-01"))
    drawn = {line.get_label(): list(line.get_ydata()) for line in figure.axes[0].get_lines()}
    assert drawn["ratio"] == [0.9, 0.3, 0.6, 0.5, 0.7]
    assert not shaded_areas(figure)


def test_ratio_chart_marks_every_change_but_not_the_first_value():
    figure = charts.ratio_chart(daily_table(), checked_from=pd.Timestamp("2019-01-01"))
    marked = figure.axes[0].collections[0].get_segments()
    days = [num2date(segment[0][0]).strftime("%Y-%m-%d") for segment in marked]
    assert days == ["2020-01-03", "2020-01-05"]


def test_ratio_chart_names_the_lowest_and_the_latest_day():
    figure = charts.ratio_chart(daily_table(), checked_from=pd.Timestamp("2019-01-01"))
    title = figure.texts[0].get_text()
    assert "30% of the market euro in January 2020" in title
    assert "70% in January 2020" in title
    assert "Lowest  30.0%, 2 January 2020" in [text.get_text() for text in figure.axes[0].texts]


def test_ratio_chart_shades_unchecked_days():
    figure = charts.ratio_chart(daily_table(), checked_from=pd.Timestamp("2020-01-03"))
    assert len(shaded_areas(figure)) == 1


def test_ratio_chart_text_fits():
    figure = charts.ratio_chart(charts.load_daily(), charts.first_checked_date())
    renderer = FigureCanvasAgg(figure).get_renderer()
    figure.draw(renderer)
    for text in [*figure.texts, *figure.axes[0].texts]:
        box = Text.get_window_extent(text, renderer)
        assert 0 <= box.x0 and box.x1 <= figure.bbox.width
        assert 0 <= box.y0 and box.y1 <= figure.bbox.height


def rule_table() -> pd.DataFrame:
    return pd.DataFrame({
        "date": pd.date_range("2020-01-01", periods=4),
        "market_euro": [5.0, 6.0, 8.0, 10.0],
        "drug_euro": [2.0, 2.0, 3.0, 5.0],
        "rule_level": [None, 3.0, 3.0, 4.0],
    })


def test_rule_chart_draws_three_lines_from_the_first_rule_level():
    figure = charts.rule_chart(rule_table())
    assert figure.axes[0].get_yscale() == "log"
    drawn = {line.get_label(): list(line.get_ydata()) for line in figure.axes[0].get_lines()}
    assert drawn["Market euro"] == [6, 8, 10]
    assert drawn["Drug euro"] == [2, 3, 5]
    assert drawn["Rule level"] == [3, 3, 4]


def test_rule_chart_title_compares_the_rule_level_with_the_market_euro():
    title = charts.rule_chart(rule_table()).texts[0].get_text()
    assert "at 40% of the market euro in January 2020" in title


def test_rule_chart_text_fits_and_end_labels_do_not_overlap():
    figure = charts.rule_chart(charts.load_daily())
    renderer = FigureCanvasAgg(figure).get_renderer()
    figure.draw(renderer)
    labels = [Text.get_window_extent(text, renderer) for text in figure.axes[0].texts]
    for box in labels + [text.get_window_extent(renderer) for text in figure.texts]:
        assert 0 <= box.x0 and box.x1 <= figure.bbox.width
        assert 0 <= box.y0 and box.y1 <= figure.bbox.height
    assert not any(a.overlaps(b) for a, b in combinations(labels, 2))


def compliance_table() -> pd.DataFrame:
    return pd.DataFrame({
        "date": pd.to_datetime(["2019-12-31", "2020-01-01", "2020-06-01", "2020-07-01", "2021-06-01", "2022-06-01"]),
        "compliance": [None, 0.5, 1.0, 1.4, 0.9, 1.002],
        "update_window": [False, True, False, False, False, False],
    })


def test_yearly_compliance_leaves_out_the_weeks_before_the_update():
    years = charts.yearly_compliance(compliance_table())
    assert years.index.tolist() == [2020, 2021, 2022]
    assert years.loc[2020].tolist() == pytest.approx([1.2, 1.0, 1.4])


def test_compliance_chart_title_does_not_count_rounding_as_a_departure():
    title = charts.compliance_chart(compliance_table()).texts[0].get_text()
    assert "below its rule level in 1 of 3 years, above it in 1" in title


def test_compliance_chart_draws_the_yearly_averages():
    ax = charts.compliance_chart(compliance_table()).axes[0]
    drawn = {line.get_label(): list(line.get_ydata()) for line in ax.get_lines()}
    assert drawn["average"] == pytest.approx([1.2, 0.9, 1.002])


def test_compliance_chart_text_fits():
    figure = charts.compliance_chart(charts.load_daily())
    renderer = FigureCanvasAgg(figure).get_renderer()
    figure.draw(renderer)
    labels = [Text.get_window_extent(text, renderer) for text in figure.axes[0].texts]
    for box in labels + [text.get_window_extent(renderer) for text in figure.texts]:
        assert 0 <= box.x0 and box.x1 <= figure.bbox.width
        assert 0 <= box.y0 and box.y1 <= figure.bbox.height
    assert not any(a.overlaps(b) for a, b in combinations(labels, 2))


def test_update_chart_pairs_both_changes_and_leaves_out_unchecked_updates():
    figure = charts.update_chart(update_table(), checked_from=pd.Timestamp("2016-02-22"))
    ax = figure.axes[0]
    drawn = {bars.get_label(): [bar.get_height() for bar in bars] for bars in ax.containers}
    assert drawn == {"Drug euro": [0.02, 0.30, 0.15], "Market euro": [0.13, 0.10, 0.60]}
    assert [label.get_text() for label in ax.get_xticklabels()] == ["Feb\n2016", "Feb\n2017", "Feb\n2018"]


def test_update_chart_title_counts_the_updates_that_fell_short():
    figure = charts.update_chart(update_table(), checked_from=pd.Timestamp("2016-02-22"))
    assert "less than the market euro in 2 of 3 updates since 2016" in figure.texts[0].get_text()


def test_update_chart_labels_the_pair_furthest_apart():
    figure = charts.update_chart(update_table(), checked_from=pd.Timestamp("2016-02-22"))
    assert [text.get_text() for text in figure.axes[0].texts] == ["15%", "60%"]


def test_update_chart_labels_a_market_change_too_small_to_see():
    updates = update_table()
    updates.loc[2, "market_euro_change"] = 0.001
    figure = charts.update_chart(updates, checked_from=pd.Timestamp("2016-02-22"))
    assert "0.1%" in [text.get_text() for text in figure.axes[0].texts]


def test_update_chart_text_fits():
    figure = charts.update_chart(charts.load_updates(), charts.first_checked_date())
    renderer = FigureCanvasAgg(figure).get_renderer()
    figure.draw(renderer)
    ticks = [label.get_window_extent(renderer) for label in figure.axes[0].get_xticklabels()]
    boxes = [Text.get_window_extent(text, renderer) for text in [*figure.texts, *figure.axes[0].texts]]
    for box in ticks + boxes:
        assert 0 <= box.x0 and box.x1 <= figure.bbox.width
        assert 0 <= box.y0 and box.y1 <= figure.bbox.height
    assert not any(a.overlaps(b) for a, b in combinations(ticks, 2))


def test_main_saves_every_chart(tmp_path, monkeypatch):
    monkeypatch.setattr(charts, "FIGURES", tmp_path)
    charts.main()
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "drug_euro_ratio.png", "drug_euro_rule.png", "drug_euro_updates.png",
        "inflation_since_2007.png", "inflation_since_2016.png", "rule_compliance.png",
    ]

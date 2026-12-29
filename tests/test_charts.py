from itertools import combinations

import pandas as pd
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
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


def test_main_saves_both_charts(tmp_path, monkeypatch):
    monkeypatch.setattr(charts, "FIGURES", tmp_path)
    charts.main()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["inflation_since_2007.png", "inflation_since_2016.png"]

import pytest

from drug_euro_gap import build_trends_table as btt

TERM = "eczanelerde yok + eczanede yok + eczanelerde bulunmayan + eczanelerde bulunamayan"
PHARMACY_HEADER = f"Ay,{TERM}: (Türkiye)"


def write_download(folder, name, header, rows):
    (folder / name).write_text("\n".join(["Kategori: Tüm kategoriler", "", header, *rows]) + "\n", encoding="utf-8")


@pytest.fixture
def raw(tmp_path, monkeypatch):
    monkeypatch.setattr(btt, "RAW", tmp_path)
    write_download(tmp_path, "trends_pharmacy_2026-12-29.csv", PHARMACY_HEADER, ["2020-01,<1", "2020-02,100"])
    write_download(tmp_path, "trends_control_2026-12-29.csv", "Ay,eczane: (Türkiye)", ["2020-01,60", "2020-02,70"])
    return tmp_path


def test_terms_are_renamed_and_joined_by_month(raw):
    table = btt.build_trends_table()
    assert table.columns.tolist() == ["month", "search_not_in_pharmacies", "search_pharmacy"]
    assert table["month"].astype(str).tolist() == ["2020-01", "2020-02"]
    assert table["search_not_in_pharmacies"].tolist() == [0.5, 100]
    assert table["search_pharmacy"].tolist() == [60, 70]


def test_repeated_downloads_are_averaged(raw):
    write_download(raw, "trends_pharmacy_2027-01-05.csv", PHARMACY_HEADER, ["2020-01,50.5", "2020-02,90"])
    table = btt.build_trends_table()
    assert table["search_not_in_pharmacies"].tolist() == [25.5, 95]


def test_downloads_for_different_periods_are_rejected(raw):
    write_download(raw, "trends_pharmacy_2027-01-05.csv", PHARMACY_HEADER, ["2020-02,50", "2020-03,100"])
    with pytest.raises(ValueError, match="2027-01-05"):
        btt.build_trends_table()


def test_download_without_the_expected_term_is_rejected(raw):
    write_download(raw, "trends_control_2026-12-29.csv", "Ay,hastane: (Türkiye)", ["2020-01,60"])
    with pytest.raises(ValueError, match="eczane"):
        btt.build_trends_table()


def test_missing_download_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(btt, "RAW", tmp_path)
    with pytest.raises(FileNotFoundError, match="trends_pharmacy"):
        btt.build_trends_table()

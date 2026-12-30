# Turkey's Drug Euro Gap

Turkey prices medicines with a government-set exchange rate, the **drug euro**, that has fallen far behind the market euro. This project measures how that gap has evolved, checks whether the government's own indexation rule is being followed, and tests whether the gap is linked to medicine shortages.

| | Drug euro | Market euro | Ratio |
|---|---|---|---|
| 31 Aug 2026 | 29.1164 TL | 56.0853 TL | 51.9% |

*Drug euro in force since 1 April 2026 (IEIS, August 2026 report). Market euro is the end-of-month rate used in that report.*

## Main findings

**In October 2026 the drug euro is exactly where the government's own rule puts it, and that is still only 52% of the market euro.** Today's gap comes from the rule, not from a missed update. The rule takes 65% of the average euro rate of the *previous* year, so when the lira keeps losing value, the drug euro starts each year behind and falls further back until the next update.

![Drug euro, market euro and rule level since 2016](reports/figures/drug_euro_rule.png)

| Question | Answer so far |
|---|---|
| How has the ratio changed? | It was about 100% in 2007, 64% in February 2016 and 52% in October 2026. The lowest point was 23% on 21 December 2021, after it had halved in three months while the lira fell sharply ([chart](reports/figures/drug_euro_ratio.png)) |
| Do the updates follow the rule? | Not in every year. Of the 11 years from 2016 to 2026, the drug euro was on average at its rule level in 4, below it in 3 and above it in 4. In 2018 and 2021 a decree capped the increase; from July 2022 to 2025 decrees raised it more than the formula would have ([chart](reports/figures/rule_compliance.png)) |
| How long does an update help? | The 15 updates since February 2016 raised the ratio by 8 percentage points on average. After 8 of them the ratio was back at its old level within 50 to 241 days. After the other 7 the next update came before that happened ([chart](reports/figures/drug_euro_updates.png), [table](data/processed/update_table.csv)) |
| Is the gap linked to shortages? | No clear link in this data. From 2017 on, the gap was on average 3 percentage points larger before months in which pharmacists' organisations spoke of shortages than before the same calendar months without a statement. A difference that size also comes up by chance about 14% of the time, and it falls to about 1 point without 2022. Statements became less frequent after 9 of 12 drug euro updates, but part of that drop is seasonal ([chart](reports/figures/statements_around_updates.png), [table](data/manual/events.csv)) |
| Have medicine prices kept up with inflation? | No. From March 2016 to October 2026 consumer prices rose to 16.3 times their starting level and medicine prices to 13.2 times, which leaves medicines about 19% cheaper relative to consumer prices overall ([chart](reports/figures/inflation_since_2016.png)) |

Drug euro values before 2016 come only from a secondary table, so the 2007 figure is less certain than the rest. All market rates are CBRT daily selling rates up to 30 October 2026.

**Status:** the data tables and the charts for the core questions are done. Google searches turned out to be too sparse to measure shortages on their own, so that question rests on a list of dated shortage statements, which has now been compared with the gap. The dashboard and the write-up are not started.

| Stage | State |
|---|---|
| Drug euro table (`data/manual/drug_euro.csv`) | 21 changes from April 2007 to April 2026. Each row has a source link and a confidence grade in the `confidence` column: A (decree text read, 9 rows), B (value reproduced from the rule, 6 rows), C (value and date only from a secondary table, 6 rows; all from 2007-2015) |
| Rule coefficient history (`rule_coefficient.csv`) | Done: 0.70 from 2016, 0.60 from 2019, 0.65 from April 2026 |
| Market euro and price indices (EVDS) | Downloaded to `data/raw/` on 3 November 2026 |
| Daily analysis table | Built: 7,151 days from 3 April 2007 to 30 October 2026 |
| Monthly table with price indices | Built: 235 months from April 2007 to October 2026 |
| Shortage searches (`trends_table.csv`) | Built from Google Trends, 130 months from January 2016 to October 2026. Too sparse to be the main shortage indicator, see [known pitfalls](#known-pitfalls) |
| Shortage events (`events.csv`) | 91 statements from January 2017 to October 2026, found with the same searches for every year from 2016: 74 from pharmacists' organisations, 11 from the health ministry or its medicines agency (TİTCK), 6 parliamentary questions. See [known pitfalls](#known-pitfalls) for what the list cannot show |
| Shortage statements and the gap | Compared in two ways: the same calendar month in different years, and the 90 days before and after 12 updates since 2017 ([chart](reports/figures/statements_around_updates.png)). The method is in the [data dictionary](docs/data_dictionary.md#comparing-the-statements-with-the-gap) |
| Inflation comparison | Charts drawn [from March 2016](reports/figures/inflation_since_2016.png), when the drug euro values start to be checked against the rule or a decree, and [from April 2007](reports/figures/inflation_since_2007.png), the full series |
| Ratio of the drug euro to the market euro | [Daily chart](reports/figures/drug_euro_ratio.png) drawn, with the days the drug euro changed |
| Update-by-update measures (`update_table.csv`) | Built: 20 changes, with the jump in the ratio and the decay time |
| Drug euro and market euro changes at each update | [Chart](reports/figures/drug_euro_updates.png) drawn for the 15 updates since February 2016 |
| Drug euro, market euro and rule level | [Daily chart](reports/figures/drug_euro_rule.png) drawn from February 2016, the first date the rule coefficient could be verified |
| Rule compliance by year | [Chart](reports/figures/rule_compliance.png) drawn for 2016 to 2026 |
| Dashboard and write-up | Not started |

## Background: how a medicine price is set

For most medicines sold in Turkey, the price is built in four steps:

1. **Reference price.** Take the lowest ex-factory price of the medicine in France, Spain, Italy, Portugal and Greece, in euros.
2. **Conversion.** Multiply by the drug euro (officially the *dönemsel avro değeri*, "periodic euro value") to get a price in TL.
3. **Drug euro level.** By rule, the drug euro is the previous year's average CBRT daily euro selling rate multiplied by an adaptation coefficient `k`. The coefficient was raised from 0.60 to 0.65 in April 2026.
4. **Retail price.** Wholesaler and pharmacist margins are added.

Written as a formula, with `D_t` the drug euro, `S` the CBRT euro selling rate and `N` the number of days in the previous year on which a rate was published:

$$D_t = k \times \frac{1}{N} \sum_{g=1}^{N} S_{g,\,t-1}$$

In recent years the drug euro was changed by decision one to three times a year (three times in 2022), so in a year of fast depreciation it can sit far below the market rate for months.

## Research questions

**Core**

1. How has the ratio of the drug euro to the market euro changed over time, and when did the gap widen most?
2. How closely do actual updates follow the rule above?
3. How much does the gap close after each update, and how long until it reopens?

**Extended**

4. Do searches and news about medicine shortages increase when the gap widens?
5. How far have medicine prices fallen behind general inflation?

## Measures

| Symbol | Name | Definition |
|---|---|---|
| `D_t` | Drug euro | Value in force on day `t` (effective date, not publication date) |
| `P_t` | Market euro | CBRT daily euro selling rate, `TP.DK.EUR.S.YTL` |
| `R_t` | Ratio | `D_t / P_t` |
| `F_t` | Gap | `1 − R_t` |
| `K_t` | Rule level | `k ×` previous year's mean of `P`, over days with a published rate |
| `U_t` | Rule compliance | `D_t / K_t`; below 1 means the drug euro lags its own rule. `K_t` switches on 1 January, but in years when the first drug euro update came in January or February (2016 to 2022) `U_t` is below 1 from 1 January until that update without a real lag. Those days carry `update_window = True` in the analysis table; from 2023 on the updates came later in the year, so a gap in January and February is a real lag |

**What a `U_t` above 1 means.** The drug euro is higher than the formula alone would give. This is not a broken rule: from July 2022 to the end of 2025 the value was set by decrees that raised it by a stated percentage, sometimes twice in a year, and the October 2024 decree also said its value would carry on through 2025. `K_t` only looks at the previous year's average, so it does not see those raises. The same goes for 2018 and 2021, when `U_t` is below 1 because a decree capped the yearly increase at 15% and 20%. So read `K_t` as a yardstick that is worked out the same way for every year, not as the value the law required on each day.

Also computed per update: the **jump** in the ratio, and the **decay time** until the ratio falls back to its pre-update level. For the inflation comparison: the drug euro deflated by CPI, and the drug euro, CPI, CPI for medicines and pharmaceutical PPI indexed to 100 at a common start date.

## Data sources

| Data | Source | Notes |
|---|---|---|
| Drug euro values and dates | Official Gazette (*Resmî Gazete*) pricing decrees, compiled by hand: 11 of the 21 rows link to one. The other 10 rest on secondary sources: the TEİS table (8 rows), a law-firm article (1) and a news article (1) | Each row carries a source link and a confidence grade that says how far the value and date were checked. News tables are used only as a starting point |
| Market euro, daily | CBRT EVDS (`TP.DK.EUR.S.YTL`, buying rate `TP.DK.EUR.A.YTL`) | Needs a free EVDS API key |
| Inflation | EVDS / TURKSTAT: CPI (`TP.TUKFIY2025.GENEL`), CPI for medicines (`TP.TUKFIY2025.0611`), domestic PPI (`TP.TUFE1YI.T1`), pharmaceutical PPI, NACE 21 (`TP.TUFE1YI.T59`) | CPI moved to a 2025=100 base in January 2026. EVDS serves the 2025=100 series back to 2005, and the old 2003=100 series is the same data rescaled, so no chaining is needed |
| Cross-check | IEIS monthly *Price and Exchange Rate Developments* report | Uses the end-of-month rate, which gives slightly different ratios than the formula |
| Shortage interest (extended scope) | Google Trends, Turkey, downloaded by hand | Searches for "eczanelerde yok" (not in pharmacies) and close variants, with "eczane" (pharmacy) for comparison. Relative 0-100 index, rescaled on every download. Supporting evidence only |
| Shortage claims (extended scope) | Hand-kept list of statements by pharmacists' organisations, the health ministry and members of parliament, mostly read in news reports | Each row has a source link. Methods behind the figures are often unclear |

## Repository layout

| Path | Contents |
|---|---|
| `data/raw/` | Downloaded files, left untouched and not tracked by git |
| `data/manual/` | Hand-compiled tables: `drug_euro.csv` (one row per drug euro change), `rule_coefficient.csv` (the coefficient `k` over time) and `events.csv` (dated statements about medicine shortages) |
| `data/processed/` | Cleaned, merged tables used for analysis |
| `notebooks/` | Collection, cleaning and analysis notebooks |
| `src/drug_euro_gap/` | Reusable Python code (installed with `pip install -e .`) |
| `app/` | Streamlit dashboard |
| `reports/figures/` | Exported charts |
| `docs/` | Glossary and data dictionary |

## Known pitfalls

- **Publication vs effective date.** An update can be published a day or more before it takes effect. The analysis uses the effective date.
- **Which euro rate.** The legal formula uses the average daily selling rate of the previous year. IEIS reports the end-of-month rate. Every chart states which one it uses.
- **Repeated EVDS rates.** On 73 days since 2000 (mostly the first day after a holiday) EVDS carries the same selling rate as the previous published day. `rate_published` means that EVDS has a value for the day, not that the CBRT announced a new rate. These days stay in the yearly mean, because removing them stops the means from reproducing the decree values to four decimals.
- **Not every medicine follows the rule.** Some groups, such as orphan drugs, biosimilars and vaccines, have flexible pricing, and wholesaler and pharmacist margins vary by price band. The gap describes the rule-based pricing, not all medicine prices.
- **Shortages are not directly measured.** There is no official shortage series. Search interest and association statements are indirect indicators, and any link found is a correlation, not proof of cause. Shortages also have other drivers, including global raw-material problems and distribution imbalances.
- **Google searches are a weak shortage signal.** Several terms were tried. "ilaç yok" (no medicine) has plenty of data but measures the wrong thing: it also counts searches such as "basuru yok eden ilaç" (medicine that gets rid of haemorrhoids). In quotation marks it is 0 in 113 of 130 months, and "ilaç bulunamıyor" (medicine cannot be found) is 0 in all of them. "eczanelerde yok" (not in pharmacies) with its variants is about the right subject, but is 0 in 82 months. Terms were judged on what they mean and how much data they have, not on how well they match the gap.
- **The event list counts statements, not missing medicines.** Rows were chosen by a rule written before the search, not by how well they match the gap, and the rule is in the [data dictionary](docs/data_dictionary.md#datamanualeventscsv). The list still depends on what a search engine finds today. It has no row for 2016 and only 3 for 2020, which does not show that there were no shortages then. Pharmacists' organisations may also speak up more when a price update is near, so a cluster of statements can reflect the calendar as well as the gap. The figures count different things (medicines, percentages, patients) and should not be joined into one series.
- **Official wording.** A new communiqué from 29 August 2026 also defines a "current euro value" based on the CBRT rate published every two weeks. Until it is clear which products it applies to, the analysis is limited to the periodic euro value.

## Running the project

Requires Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

Store the EVDS API key in a `.env` file at the repository root (git-ignored):

```
EVDS_API_KEY=your_key_here
```

Then download the EVDS series, build the daily, monthly and update tables, draw the charts and run the tests:

```bash
python -m drug_euro_gap.fetch_evds fx --start 2000-01-01 --end 2026-10-30
python -m drug_euro_gap.fetch_evds prices --start 2000-01-01 --end 2026-10-30
python -m drug_euro_gap.build_analysis_table
python -m drug_euro_gap.build_monthly_table
python -m drug_euro_gap.build_update_table
python -m drug_euro_gap.build_trends_table
python -m drug_euro_gap.charts
python -m drug_euro_gap.shortage_link
python -m pytest tests
```

`build_trends_table` needs two files from [Google Trends](https://trends.google.com/trends/explore), saved in `data/raw/`. Set the region to Turkey and the period to 1 January 2016 - 31 October 2026, and download "Interest over time":

- `trends_pharmacy_<date>.csv`: the term `eczanelerde yok + eczanede yok + eczanelerde bulunmayan + eczanelerde bulunamayan`
- `trends_control_<date>.csv`: the term `eczane`

## Data and sources

`data/manual/drug_euro.csv` and `rule_coefficient.csv` carry a source link for every row; check the confidence grade before relying on a value. `events.csv` also has a source link for every row, but no grade. Raw EVDS downloads are not tracked by git: rebuild them with the commands above. Every column is explained in the [data dictionary](docs/data_dictionary.md). A public release of the dataset is planned. Third-party reports are cited, not redistributed.

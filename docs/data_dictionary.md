# Data dictionary

What each column in the project's tables means. The terms themselves (drug euro, adaptation coefficient and so on) are explained in the [glossary](glossary.md).

All files are UTF-8 CSV files with a comma between columns and a dot as the decimal sign. Dates are written as `YYYY-MM-DD`. "TL" means Turkish lira.

## `data/processed/analysis_table.csv`

One row for every calendar day, weekends included, from 3 April 2007 to 30 October 2026. This is the main table of the project. It is built by `python -m drug_euro_gap.build_analysis_table`, so do not edit it by hand: change the manual tables and build it again.

| Column | Unit | Meaning | Can it be empty? |
|---|---|---|---|
| `date` | date | The day the row describes | No |
| `drug_euro` | TL per euro | Drug euro in force on that day | No |
| `drug_euro_since` | date | The day this drug euro value took effect | No |
| `drug_euro_conf` | A, B or C | How well the drug euro value is documented, see [confidence grades](#confidence-grades) | No |
| `market_euro` | TL per euro | Central bank (CBRT) euro selling rate. On days without a rate, the last published one is carried forward | No |
| `rate_published` | True / False | True if EVDS, the central bank's data service, has a rate for that day. False means `market_euro` was carried forward, as on weekends and holidays | No |
| `ratio` | share | `drug_euro / market_euro`. 0.52 means the drug euro is worth 52% of the market euro | No |
| `gap` | share | `1 - ratio`. 0.48 means the drug euro is 48% below the market euro. It is negative on some days up to December 2010, when the drug euro was the higher of the two | No |
| `coefficient` | share | Adaptation coefficient in force on that day: 0.70, 0.60 or 0.65 | Yes, before 22 February 2016 |
| `rule_level` | TL per euro | What the drug euro would be if it followed the rule: `coefficient` times the previous calendar year's average market euro. Only days with a published rate count in the average | Yes, before 22 February 2016 |
| `compliance` | ratio | `drug_euro / rule_level`. 1 means the drug euro is exactly at the rule, below 1 means it is under it, above 1 means it is over it | Yes, before 22 February 2016 |
| `update_window` | True / False | True from 1 January until that year's first drug euro update, but only in years when the update came in January or February (2016 to 2022) | No |

The three columns that can be empty start on 22 February 2016 because the coefficient has not been verified for earlier dates.

**Example.** On 31 August 2026 the drug euro was 29.1164 TL and the market euro was 56.0853 TL. The ratio is 29.1164 / 56.0853 = 0.519, so the gap is 0.481. The rule level that day was 29.1165 TL, so compliance is practically 1: the drug euro was where the rule puts it, and still about half the market rate.

Two things to watch for when reading `compliance`:

- **Low values at the start of a year.** The rule level moves to the new year on 1 January, but the drug euro itself was updated a few weeks later. On 13 February 2019, for example, compliance is 0.68, although the yearly update was only six days away. Leave out the days with `update_window = True` if you want to measure real delays.
- **Values above 1.** From July 2022 to the end of 2025 the drug euro is above the rule level, by as much as 71% in December 2022. In those years decrees raised it by a set percentage during the year, while `rule_level` only looks at the previous year's average.

## `data/processed/monthly_table.csv`

One row for every month from April 2007 to October 2026. It puts the drug euro next to the price indices, which are only published once a month. It is built by `python -m drug_euro_gap.build_monthly_table`, so do not edit it by hand either.

| Column | Unit | Meaning | Can it be empty? |
|---|---|---|---|
| `month` | `YYYY-MM` | The month the row describes | No |
| `drug_euro` | TL per euro | Average drug euro of the month | No |
| `market_euro` | TL per euro | Average market euro of the month | No |
| `ratio` | share | `drug_euro / market_euro`, worked out from the two monthly averages | No |
| `gap` | share | `1 - ratio` | No |
| `cpi` | index, 2025 = 100 | Consumer price index: the general price level that households face | Only in the latest month, if the index was not out yet when the data was downloaded |
| `cpi_medicines` | index, 2025 = 100 | The part of the consumer price index that covers medicines | Same as `cpi` |
| `ppi` | index, 2003 = 100 | Domestic producer price index: the prices producers in Turkey charge at home | Same as `cpi` |
| `ppi_pharma` | index, 2003 = 100 | The part of the producer price index that covers pharmaceutical products | Same as `cpi` |

An index has no unit of its own. A `cpi` of 140.77 in October 2026 means that prices were 40.77% higher than their 2025 average. The consumer and producer indices start from different years, so compare how much they grew, not their levels.

**How the averages are taken.** Both euro averages use only the days on which EVDS has a rate, so a Friday rate is not counted again for the weekend. When the drug euro changes in the middle of a month, the average falls between the old and the new value: in July 2022 it rose from 6.2925 to 7.8656 TL, and the average for the month is 7.3412. April 2007 leaves out 2 April, because the drug euro series starts on the 3rd. The confidence grades are only in the daily table, since one month can mix two values.
## `data/processed/update_table.csv`

One row for every change of the drug euro after the first value, 20 in total. It shows how far each change moved the ratio to the market euro and how long that lasted. It is built by `python -m drug_euro_gap.build_update_table`.

| Column | Unit | Meaning | Can it be empty? |
|---|---|---|---|
| `effective_date` | date | The day the new value took effect | No |
| `drug_euro_conf` | A, B or C | How well the new value is documented, see [confidence grades](#confidence-grades) | No |
| `drug_euro_before` | TL per euro | Drug euro on the day before | No |
| `drug_euro_after` | TL per euro | New drug euro | No |
| `drug_euro_change` | share | How much the drug euro changed. 0.25 means it went up by 25% | No |
| `market_euro_change` | share | How much the market euro changed since the previous drug euro change | No |
| `ratio_before` | share | `ratio` on the day before | No |
| `ratio_after` | share | `ratio` on the day the new value took effect | No |
| `jump` | share | `ratio_after - ratio_before`. 0.14 means the ratio rose by 14 percentage points | No |
| `decay_days` | days | Days until the ratio was first back at `ratio_before` or lower | Yes, if the next change came before that happened, or if the change did not raise the ratio (November 2007) |
| `days_in_force` | days | Days until the next change | Only in the last row, where the value is still in force |

**Example.** On 15 December 2022 the drug euro went from 7.8656 to 10.7577 TL, and the ratio rose from 40% to 54%. After 193 days the ratio was back at 40%, and the next change came after 221 days.

An empty `decay_days` does not mean the gain lasted forever. It only says that the next change came first, so leaving those rows out of an average would make the gains look shorter than they were.

## `data/processed/trends_table.csv`

One row for every month from January 2016 to October 2026. It shows how often people in Turkey searched Google for medicines missing from pharmacies. The files are downloaded by hand from Google Trends, and `python -m drug_euro_gap.build_trends_table` puts them together.

**This is weak evidence.** The shortage column is 0 in 82 of the 130 months, so it can support a story told by better sources but cannot carry one.

| Column | Unit | Meaning | Can it be empty? |
|---|---|---|---|
| `month` | `YYYY-MM` | The month the row describes | No |
| `search_not_in_pharmacies` | 0 to 100 | Searches with "eczanelerde yok" (not in pharmacies) or a close variant: "eczanede yok", "eczanelerde bulunmayan", "eczanelerde bulunamayan" | No |
| `search_pharmacy` | 0 to 100 | Searches with "eczane" (pharmacy). A comparison series, to tell a rise in shortage searches from a rise in pharmacy searches in general | No |

**How to read the numbers.** They are not search counts. Google takes the searches as a share of all searches in Turkey and sets the highest month to 100. Each column has its own scale, so 60 in one and 60 in the other do not mean the same number of searches. A 0 means too few searches to measure, not that nobody searched. Searches from 2020 may partly be about masks and other pandemic goods.

## `data/manual/drug_euro.csv`

One row for every change of the drug euro, 21 in total, compiled by hand.

| Column | Unit | Meaning | Can it be empty? |
|---|---|---|---|
| `effective_date` | date | The day the value took effect. This is the date the analysis uses. For the C rows it is not known whether the source gives the effective date or the announcement date | No |
| `publication_date` | date | The day the decree or the announcement behind the value was published. In the 2018 and 2019 rows it belongs to the decree that changed the rule or capped the increase, not to an announcement of the value | Yes, in the 8 rows up to 2017 |
| `value_try` | TL per euro | The new drug euro | No |
| `legal_basis` | text | The decree, article or announcement the value rests on | No |
| `source_url` | link | Where the value or the decree can be checked | No |
| `confidence` | A, B or C | See [confidence grades](#confidence-grades) | No |
| `note` | text | How the row was checked, and any disagreement between sources | No |

## `data/manual/rule_coefficient.csv`

One row for every change of the adaptation coefficient, 3 in total.

| Column | Unit | Meaning | Can it be empty? |
|---|---|---|---|
| `effective_from` | date | The first day the coefficient applies in this project. It stays in force until the next row. For the 2016 row this is the first date it could be verified, and it may have applied earlier | No |
| `coefficient` | share | 0.60 means 60% of the previous year's average market euro | No |
| `legal_basis` | text | The decree and article that set it | No |
| `source_url` | link | Link to the decree | No |
| `confidence` | A or B | See [confidence grades](#confidence-grades) | No |
| `note` | text | How the row was checked | No |

## `data/manual/events.csv`

One row for every public statement about medicine shortages that the search below found, 91 in total, from 20 January 2017 to 28 October 2026. Changes to the pricing rules are not repeated here: they are in `drug_euro.csv` and `rule_coefficient.csv`.

| Column | Meaning | Can it be empty? |
|---|---|---|
| `date` | The day of the statement. Where the source does not give it, the day the news was published, which can be a day or so later. For the three parliamentary questions read as documents, the day they were signed | No |
| `type` | `shortage_statement`: a pharmacists' organisation (74 rows). `official_response`: the health ministry or its medicines agency TİTCK, including denials (11 rows). `parliament_question`: a written question by a member of parliament (6 rows) | No |
| `organisation` | Who made the statement. TEB is the Turkish Pharmacists' Association, TEİS a pharmacists' employers' union. For parliamentary questions, the party of the member of parliament | No |
| `person` | The speaker or signatory, without title | Yes, in the 19 rows where the source names nobody |
| `description` | What was said, in one or two sentences. It reports the claim and does not mean the claim was checked | No |
| `figure` | The number given for the size of the shortage | Yes, in the 70 rows without one |
| `method` | What the number counts and how it was reached, as far as the source says | Yes, in the same rows as `figure` |
| `source_url` | Link to the news report or parliamentary document | No |

**Which statements are in.** The rule was set before the search, so that statements were not picked because the gap was large at the time:

- **Period:** 2016 to 2026, with the same search phrases for every year.
- **Who:** TEB, TEİS, the regional chambers of pharmacists, the health ministry and TİTCK, and written questions in parliament.
- **What:** a statement with a known date and source that speaks of a general shortage. Copies of one statement in several newspapers count as one event.

These cases came up during the search and were settled the same way throughout:

- Interviews count as statements. If two organisations speak in one article, each gets a row; a joint statement gets one.
- Left out: statements about a single medicine or a single firm, statements that mention shortages only in passing, and repeats of an earlier statement by the same organisation.
- Left out: pharmacists speaking for themselves, cooperatives, the drug industry, and members of parliament speaking outside a written question. Motions for a parliamentary inquiry are not written questions, so they are out too.
- Two written questions (7/21982 and 7/377) are left out because the documents do not show the day they were submitted.

**How the search was done.** Four phrases were searched on the web on 29 December 2026, each with every year from 2016 to 2026 added at the end:

- `eczacı odası başkanı eczanelerde ilaç yokluğu açıklama`
- `TEİS Türk Eczacıları Birliği bulunamayan ilaçlar açıklama`
- `Sağlık Bakanlığı TİTCK ilaç yokluğu iddiaları açıklama`
- `TBMM yazılı soru önergesi eczanelerde bulunamayan ilaçlar Sağlık Bakanı`

Dates were taken from the pages themselves, not from the search results. Six pages could not be opened, so what they report may be missing.

**How to read it.** The list shows when organisations spoke, not how many medicines were missing. A search engine does not find everything, and older news is probably harder to find: there is no row for 2016 and only 3 for 2020. The figures count different things, so "645 medicines" and "about 25%" cannot be compared.

### Comparing the statements with the gap

`python -m drug_euro_gap.shortage_link` prints the results and draws the chart. It uses only the 74 `shortage_statement` rows. What counts is whether there was a statement, not how many, so five chambers speaking in the same week weigh no more than one. The main comparison starts in January 2017, because having no row for 2016 may only mean that older news is harder to find.

**Same calendar month in different years.** Statements pile up in winter, so a January is only compared with other Januaries. The gap is that of the month before. To see how easily chance gives the same difference, the years are put in random order 10,000 times; `p` is the share of those that differ at least as much.

| Version | Gap in months with a statement minus months without | p |
|---|---|---|
| Main | +3.0 points | 0.14 |
| Gap of the same month | +3.0 points | 0.15 |
| 2016 included | +5.0 points | 0.03 |
| 2022 left out | +1.2 points | 0.53 |
| TEİS statements only | +2.4 points | 0.26 |

The version with 2016 looks strongest, but it reads a year with no statements found as a year without statements. The version without 2022 was added after the first results, because that year has both the largest gap and the most months with a statement.

**Before and after an update.** An update makes the gap smaller overnight. The 90 days on each side are cut into three 30-day periods, and the periods with a statement are counted. The same count around the same date in other years shows the usual change at that time of year. The updates of March and April 2026 are left out because they came less than 90 days after the one before. Over the 12 updates that remain, the count falls by 1.1 on average, against a usual fall of 0.4.

**What this cannot show.** There are only about ten years to compare. A drop after an update may come from the smaller gap, but also from firms and wholesalers no longer holding back stock before an expected price rise, or from organisations having less reason to speak. None of this proves cause.

## Confidence grades

The grade says how far a value was checked, not how likely it is to be wrong.

| Grade | Meaning | Rows in `drug_euro.csv` |
|---|---|---|
| A | The text of the decree was read | 9 |
| B | The decree text giving the value was not found or not read, but the value was checked against the rule. Five of the six match it, one of them after a 15% cap on the increase. The 2019 value is 0.18% higher than the rule gives, and the reason is not known | 6 |
| C | The value and the date come only from a table published by TEİS, a pharmacists' employers' union. All are from 2007 to 2015 | 6 |

An A does not always mean that every detail is in the decree. The December 2022 decree, for example, gives only the percentage increase, and the value itself comes from secondary sources that agree with it. The `note` column says so where this happens.

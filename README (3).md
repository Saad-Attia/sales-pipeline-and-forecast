# Sales Pipeline & Forecast: Why a Bigger Pipeline Didn't Hit a Bigger Quota

**Deals created grew 26% in 2025, but quota attainment fell from 100% to 87%. This project finds where deals stall, whether discounts win them, how far the forecast can be trusted, and whether Q1 2026 will make quota.**

`Python` · `SQL (PostgreSQL)` · `Google Sheets` · `Power BI` · `DAX` · **Simulated data**

> **About the data:** Cobalt Route is a fictional B2B company selling route-planning software to food and industrial distributors in North America and Europe, with 12 account executives in three segments (SMB, Mid-Market, Enterprise). The dataset is simulated (`python/01_generate_raw_data.py`): 4,224 opportunities, 16,768 stage-history rows, quotas and weekly forecast calls from July 2023 to December 2025. It is built to look like real Salesforce exports, including 18-character ids, close dates that keep slipping, deals nobody closes out, end-of-quarter discounting and 12 kinds of data-quality problems. Every number below is produced by the code in this repository.

---

## The business problem

The 2025 plan raised quota by 35% and funded an outbound (SDR) push, on the assumption that more pipeline means more bookings. By Q3 the team was at 74% of quota and the sales leader could not say why. The analysis answers five questions:

1. Are we hitting the number, and is the reported win rate honest?
2. At which stage do deals stall or drop out, and does it depend on the lead source?
3. Do bigger discounts win more deals?
4. How accurate are the reps' forecast calls?
5. Is there enough pipeline to make Q1 2026, once it's weighted by what actually closes?

![Bookings vs quota](outputs/charts/01_bookings_vs_quota.png)

## What I found

| | |
|---|---|
| **More deals, smaller deals** | Bookings grew 17.4% ($5.31M → $6.24M) while quota grew 35%, so attainment fell from 100.2% to 87.3%. Deals created rose 26% and deals won rose 36%, but the average won deal fell 14% ($26.7K → $23.0K). |
| **The win rate is flattering** | The reported 2025 win rate is 15.5%. 128 deals with 2025 close dates were never closed out; counting them as lost, it's 14.5%. |
| **Deals stall at Demo → Proposal** | Of 2025 deals that got a demo, 54.2% reached Proposal, down from 59.5%. Outbound went from 30% to 44% of new deals, and outbound deals reach Proposal after a demo only 42.0% of the time (inbound 63.4%) and win 8.8% (inbound 17.6%). |
| **Mid-Market proposals take longer** | Median days in Proposal rose from 22.0 to 29.8 in Mid-Market. |
| **Discounts don't buy wins** | After reaching Negotiation, SMB deals won 81.0% of the time at 0-10% discount and 57.1% at 20%+; Mid-Market 85.0% vs 63.0%. Deals closed in the last two weeks of a quarter carried 18.5% average discount vs 12.1% the rest of the quarter. In 2025, $171K of list price was given away above a 15% discount. |
| **Three reps over-commit** | Week-1 Commit vs actual bookings: Daniel Okafor +38.9%, Grace Liu +28.3%, Sofia Marin +18.1%. Five reps under-commit by 12-19%. The team total is only +3.4% because the errors cancel out. |
| **Slipped deals rarely close** | Deals that reached Proposal won 75.5% of the time if the close date was never pushed, 47.6% after one push, 15.6% after two or more. |
| **Q1 2026 looks covered, but isn't** | Open pipeline is $4.81M, 2.4x the $2.02M quota. Weighted by the win rates 2025 deals actually achieved from each stage, it's $1.81M (89.5% of quota), a $212K gap. SMB is weakest at 73.8% of quota. $393K of the pipeline has already slipped twice. |
| **Stale pipeline** | 128 open deals ($2.98M, 34% of all open value) have close dates in the past. Nobody is working them, but they inflate coverage if left in. |

![Stage conversion](outputs/charts/02_stage_conversion.png)

![Lead source](outputs/charts/03_lead_source.png)

![Discount win rate](outputs/charts/04_discount_win_rate.png)

![Slips](outputs/charts/05_slips_win_rate.png)

![Q1 2026](outputs/charts/07_q1_2026_pipeline.png)

## What to do

| Action | Why | What to track |
|---|---|---|
| **Qualification gate before Demo for outbound deals** (budget, timeline, decision maker confirmed) | Outbound is 44% of new deals but reaches Proposal 42% of the time after a demo | Outbound Demo → Proposal rate |
| **Close out stale deals** and make "close date in the past" an automatic task for the owner | 128 deals, $2.98M, 34% of open pipeline value | Stale share of open pipeline (target: under 5%) |
| **Deals that slipped twice leave Commit** until the buyer confirms a date; review the three over-committers' calls weekly | Win rate drops to 15.6% after two slips | Week-1 forecast bias by rep |
| **Manager approval for discounts above 15%**, no extra end-of-quarter allowance | Deeper discounts did not win more SMB or Mid-Market deals | Average discount, win rate after Negotiation |
| **Plan Q1 2026 on expected bookings, not CRM probability**, and build about $212K of qualified pipeline now, mainly in SMB | CRM probability says 96% of quota; history says 89.5% | Expected bookings vs quota, weekly |

History supports the coverage target: rep-quarters that started under 2x pipeline coverage averaged 66.1% attainment; 3x and above averaged 111.7%.

These are findings on simulated data. In a real engagement each would be checked with the sales team before acting on it.

## The dashboard

Three Power BI pages (star schema, DAX measures, a stage funnel on a disconnected stage table, an expected-bookings measure using historical win rates, SVG status pills). The full build guide, with every measure, visual position and the values each measure must show, is in [`docs/POWER_BI_BUILD_GUIDE.md`](docs/POWER_BI_BUILD_GUIDE.md). The design mockups are in [`docs/mockups/`](docs/mockups/).

**1. Overview**: bookings, attainment, win rate (with stale deals), bookings vs quota by quarter, attainment by rep, management attention list.
![Overview](docs/mockups/page1_overview.png)

**2. Pipeline**: stage conversion vs 2024, median days in each stage, lead source quality, win rate by discount band.
![Pipeline](docs/mockups/page2_pipeline.png)

**3. Forecast**: Q1 2026 quota vs pipeline vs CRM-weighted vs expected, forecast bias by rep, win rate by number of slips.
![Forecast](docs/mockups/page3_forecast.png)

## Google Sheets workbook

[`sheets/Pipeline_Forecast_Workbook.xlsx`](sheets/Pipeline_Forecast_Workbook.xlsx) (1,148 formulas, no hard-coded results). Every formula uses functions that work in both Google Sheets and Excel. To open it in Google Sheets: Google Drive > New > File upload, then right-click the file > Open with > Google Sheets, and File > Save as Google Sheets.

- **Attainment**: bookings, quota and attainment by rep and quarter.
- **Funnel**: stage conversion with dropdown filters for created year, segment and lead source.
- **Discounts**: win rate by discount band within each segment, and the end-of-quarter gap.
- **Forecast_Accuracy**: week-1 and week-7 Commit against actual bookings per rep.
- **Q1_2026_Forecast**: the 196 open deals closing in Q1 2026, valued three ways, with a yellow override column to test other win rates.
- **Opportunities, Quota, Forecast, Data_Quality_Log**: the clean data and every cleaning step.

Black = formulas, blue = typed inputs, yellow = cells you can change.

## Data cleaning

Each fix is logged with its row count in [`data/clean/data_quality_log.csv`](data/clean/data_quality_log.csv). The most important ones:

- **UK dates (DD/MM/YYYY)** in the opportunity export, parsed with an explicit day-first format. Letting the tool guess would swap day and month for every date with a day of 12 or less.
- **1,336 deals with old stage labels** ("Won", "Closed-Won", "Lost") from before a July 2024 picklist change, mapped to Closed Won / Closed Lost. Without this, H1 2024 win rates miss those deals.
- **308 discounts typed as whole numbers** (15 instead of 0.15) on the old field, divided by 100.
- **329 stage-history rows exported twice**, removed; otherwise days in stage are inflated.
- **755 EMEA deals in EUR**, converted at the finance team's yearly rate (1.08 in 2024, 1.10 in 2025).
- **9 won deals with a blank close date**, filled from the date the history shows them moving to Closed Won. Otherwise their bookings fall out of every quarter.
- **80 duplicate accounts** (same company typed differently) merged and 85 opportunities re-pointed.
- **128 stale deals** flagged, not deleted, and kept out of pipeline coverage.
- **Quota sheet** with quarters written three ways and rep names instead of ids: all 103 rows parsed and matched.
- Reconciliation: 4,249 raw opportunities − 25 test deals = 4,224 clean (544 won, 3,329 lost, 351 open, $12,722,713 won). Python, SQL and Google Sheets produce the same totals.

## Definitions

| Measure | Definition |
|---|---|
| Bookings | Amount after discount (USD) of won deals, counted in the quarter they closed |
| Quota attainment | Bookings ÷ quota |
| Win rate | Won ÷ (won + lost). Win rate incl. stale also counts stale deals as lost |
| Stage conversion | Of closed deals that reached a stage, the share that reached the next one (by year created) |
| Stale deal | Still open, but the close date has already passed |
| Slip | The close date was moved later while the deal was open |
| Pipeline coverage | Open, non-stale pipeline closing in the quarter ÷ the quarter's quota |
| CRM-weighted pipeline | Open amount x the CRM's default stage probability |
| Expected bookings | Open amount x the win rate closed 2025 deals in the same segment achieved from the same stage |
| Forecast bias | Week-1 Commit ÷ actual bookings − 1 |

Full column-level detail: [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md).

## Repository

```
data/raw/          7 messy exports: Salesforce opportunities, stage history, accounts, users, forecast calls,
                   finance quota sheet, currency rates
data/clean/        star schema: dim_date, dim_rep, dim_stage, dim_account, fact_opportunities, fact_stage_history,
                   fact_quota, fact_forecast, fact_pipeline_snapshot + data_quality_log.csv
python/            01 generate · 02 clean · 03 analyse · 04 Sheets workbook · 05 dashboard mockups
sql/               01 schema · 02 load · 03 views · 04 funnel and stages · 05 attainment, forecast and pipeline
sheets/            Google Sheets workbook (opens in Excel too)
outputs/           findings.md, result tables, charts
powerbi/           black theme JSON (+ Pipeline_Forecast.pbix when built)
docs/              Power BI build guide, data dictionary, mockups (+ dashboard screenshots when built)
```

## How to run

```bash
pip install -r requirements.txt
cd python
python 01_generate_raw_data.py   # optional: the raw data is already included
python 02_clean_data.py
python 03_analysis.py
python 04_build_sheets.py
python 05_render_mockups.py      # optional: needs playwright + chromium
```

SQL (PostgreSQL 14+), from the project folder:

```bash
createdb crm
psql -d crm -f sql/01_create_schema.sql -f sql/02_load_data.sql -f sql/03_views.sql
psql -d crm -f sql/04_funnel_and_stages.sql -f sql/05_attainment_forecast_pipeline.sql
```

`03_views.sql` rebuilds each deal's furthest stage from the stage history and checks it against the column Power BI uses (0 mismatches).

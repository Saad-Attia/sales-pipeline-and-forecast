# Sales Pipeline & Forecast: Why a Bigger Pipeline Didn't Hit a Bigger Quota

**Deals created grew 26% in 2025, but quota attainment fell from 100% to 87%. This project finds where deals stall, whether discounts win them, how reliable the forecast is, and whether the pipeline could support Q1 2026 quota.**

`Python` · `SQL (PostgreSQL)` · `Google Sheets` · `Power BI` · `DAX` · **Simulated data**

> **About the data:** Cobalt Route is a fictional B2B company selling route-planning software to food and industrial distributors in North America and Europe, with 12 account executives across three segments (SMB, Mid-Market, Enterprise). The dataset is simulated (`python/01_generate_raw_data.py`): 4,224 opportunities, 16,768 stage-history rows, quotas and weekly forecast calls from July 2023 to December 2025. It is built to resemble real Salesforce exports, including 18-character IDs, slipping close dates, deals nobody closes out, end-of-quarter discounting and 12 types of data-quality problems. Every number below is produced by the code in this repository.

---

## The business problem

The 2025 plan raised quota by 35% and funded an outbound (SDR) push, on the assumption that more pipeline means more bookings. By Q3, the team was at 74% of quota and the sales leader could not explain why.

The analysis answers five questions:

1. Are we hitting the number, and is the reported win rate honest?
2. At which stage do deals stall or drop out, and does it depend on the lead source?
3. Do bigger discounts win more deals?
4. How accurate are the reps' forecast calls?
5. Was there enough pipeline to make Q1 2026 quota, once weighted by what actually closes?

![Bookings vs quota](outputs/charts/01_bookings_vs_quota.png)

## What I found

| Finding | Evidence |
|---|---|
| **More deals, smaller deals** | Bookings grew 17.4% ($5.31M → $6.24M) while quota grew 35%, so attainment fell from 100.2% to 87.3%. Deals created rose 26% and deals won rose 36%, but the average won deal fell 14% ($26.7K → $23.0K). |
| **The win rate is flattering** | The reported 2025 win rate is 15.5%. Another 128 deals with 2025 close dates were never closed out; counting them as lost, the win rate is 14.5%. |
| **Deals stall at Demo → Proposal** | Of 2025 deals that reached Demo, 54.2% progressed to Proposal, down from 59.5%. Outbound grew from 30% to 44% of new deals. Outbound deals reached Proposal after Demo only 42.0% of the time (inbound: 63.4%) and won 8.8% (inbound: 17.6%). |
| **Mid-Market proposals take longer** | Median days in Proposal rose from 22.0 to 29.8 in Mid-Market. |
| **Discounts don't buy wins** | After reaching Negotiation, SMB deals won 81.0% of the time at 0–10% discount and 57.1% at 20%+. Mid-Market won 85.0% vs 63.0%. Deals closed in the last two weeks of a quarter carried an 18.5% average discount vs 12.1% during the rest of the quarter. In 2025, $171K of list price was given away above a 15% discount. |
| **Three reps over-commit** | Week-1 Commit vs actual bookings: Daniel Okafor +38.9%, Grace Liu +28.3%, Sofia Marin +18.1%. Five reps under-commit by 12–19%. The team total is only +3.4% because the errors cancel out. |
| **Slipped deals rarely close** | Deals that reached Proposal won 75.5% of the time if the close date was never pushed, 47.6% after one push and 15.6% after two or more. |
| **Q1 2026 looked covered, but wasn't** | Open pipeline was $4.81M, 2.4x the $2.02M quota. Weighted by the win rates 2025 deals actually achieved from each stage, it was $1.81M (89.5% of quota), leaving a $212K gap. SMB was weakest at 73.8% of quota. $393K of the pipeline had already slipped twice. |
| **Stale pipeline** | 128 open deals ($2.98M, 34% of all open value) had close dates in the past. Leaving them open inflated reported pipeline coverage. |

![Stage conversion](outputs/charts/02_stage_conversion.png)

![Lead source](outputs/charts/03_lead_source.png)

![Discount win rate](outputs/charts/04_discount_win_rate.png)

![Slips](outputs/charts/05_slips_win_rate.png)

![Q1 2026](outputs/charts/07_q1_2026_pipeline.png)

---

## Recommendations & Implementation Plan

The analysis identified five actions to address pipeline quality, discounting, forecast reliability and quota coverage.

Each recommendation includes the evidence behind it, a suggested owner and a metric to measure whether the change worked.

### 1. Close out stale opportunities

**Problem**

128 open opportunities worth $2.98M represent 34% of open pipeline value. Their close dates have already passed, making reported pipeline coverage unreliable. The reported win rate is also 15.5%, compared with 14.5% when stale deals are counted as lost.

**Recommended action**

- Close out stale opportunities that are no longer active.
- Make "close date in the past" an automatic task for the deal owner.
- Require owners to review and update overdue opportunities.

**Suggested owner:** Sales Operations

**Success metric**

- Stale share of open pipeline value.
- Target: below 5%.

### 2. Introduce discount approval controls

**Problem**

Deeper discounts did not correspond to higher win rates:

- SMB deals won 81.0% at 0–10% discount versus 57.1% at 20%+.
- End-of-quarter discounts averaged 18.5%, compared with 12.1% during the rest of the quarter.
- $171K of list price was given away through discounts above 15% in 2025.

**Recommended action**

- Require sales manager approval for discounts above 15%.
- Remove additional end-of-quarter discount allowances.
- Monitor discount levels and win rates by discount band.

**Suggested owner:** Sales Manager

**Success metrics**

- Average discount.
- Win rate by discount band.
- List price given away above 15%.

### 3. Improve forecast discipline

**Problem**

The team-level Week-1 forecast bias is only +3.4%, but this hides significant differences between individual representatives.

Three reps over-commit by 18–39%, while five under-commit by 13–19%.

Deals that slipped twice or more have a 15.6% win rate, compared with 75.5% for deals that never slipped. Additionally, $393K of the Q1 pipeline had already slipped twice.

**Recommended action**

- Move deals that slipped twice out of Commit until the buyer confirms a new closing date.
- Review the three over-committing representatives' forecast calls weekly.
- Establish consistent forecast accountability at the individual representative level.

**Suggested owner:** Sales Leader and Front-line Managers

**Success metric**

- Week-1 Commit forecast bias by representative.

### 4. Introduce an outbound qualification gate

**Problem**

Outbound represents 44% of new opportunities, but only 42.0% of outbound deals that reach Demo progress to Proposal, compared with 63.4% for inbound.

Outbound win rate is also lower: 8.8% versus 17.6% for inbound.

**Recommended action**

Introduce a qualification gate before Demo for outbound deals, confirming:

- Budget.
- Buying timeline.
- Decision-maker involvement.

Pilot the qualification process with part of the outbound team before expanding it.

**Suggested owner:** SDR Manager and Account Executives

**Success metrics**

- Outbound Demo-to-Proposal conversion rate.
- Outbound win rate.

### 5. Plan around expected bookings, not CRM probabilities

**Problem**

The CRM forecast indicated 96.0% quota coverage for Q1 2026, but historical stage-based win rates suggested only 89.5%.

That left an expected bookings gap of $212K. SMB was the weakest segment, at 73.8% of quota.

Historical performance also showed that rep-quarters starting below 2x pipeline coverage averaged 66.1% attainment, while those starting at 3x or above averaged 111.7%.

**Recommended action**

- Plan using historical expected bookings rather than relying exclusively on default CRM probabilities.
- Build approximately $212K of additional qualified pipeline, primarily in SMB.
- Review expected bookings and pipeline coverage by segment weekly.

**Suggested owner:** Sales Leader and Marketing

**Success metrics**

- Expected bookings versus quota, reviewed weekly.
- Pipeline coverage by segment.

### What each action protects

| Actions | Business value |
|---|---|
| **1 and 3: Pipeline and forecast controls** | Make the numbers more reliable by preventing inactive deals and unrealistic commitments from inflating pipeline coverage, win rates and forecasts. |
| **2 and 4: Discount and qualification controls** | Protect revenue by reducing unnecessary discounting and directing sales effort toward opportunities more likely to progress. |
| **5: Expected bookings planning** | Address the identified Q1 2026 quota gap using historical conversion performance rather than optimistic CRM probabilities. |

### 90-Day Implementation Roadmap

| Period | Implementation steps | Done when |
|---|---|---|
| **Weeks 1–2** | Review and close or re-date the 128 stale deals. Publish the discount approval rule (above 15%, no end-of-quarter allowance). Announce the Commit rule for deals that slipped twice. | Stale share of open pipeline is below 5%; approval rule is live in the CRM process. |
| **Weeks 3–4** | Start weekly Commit reviews with the three over-committing representatives. Move twice-slipped deals out of Commit. Rebuild the Q1 2026 plan using expected bookings. | Every Commit deal has a buyer-confirmed date; the Q1 plan shows the $212K gap by segment. |
| **Days 30–60** | Pilot the pre-Demo qualification gate with part of the outbound team. Build qualified pipeline, mainly in SMB. Ask Mid-Market owners why proposals now take 29.8 days. | Pilot group's Demo-to-Proposal rate is measured against the rest of outbound. |
| **Days 60–90** | Re-measure the baseline scorecard. Decide whether to extend the qualification gate to all outbound. Re-run expected bookings for the next quarter. | A decision memo documents which actions to keep, change or drop. |

### Baseline Performance Scorecard

These are the baseline figures from the 2025 analysis. Re-measure them monthly to evaluate the impact of the recommendations.

| Metric | Baseline | Target direction |
|---|---:|---|
| Quota attainment (2025) | 87.3% (2024: 100.2%) | Increase |
| Win rate, stale deals counted as lost | 14.5% | Increase |
| Demo-to-Proposal conversion (2025 deals) | 54.2% (2024: 59.5%) | Increase |
| Outbound Demo-to-Proposal conversion | 42.0% (inbound: 63.4%) | Increase |
| Stale share of open pipeline value | 34% ($2.98M) | Decrease, target below 5% |
| Average discount, last two weeks of quarter | 18.5% (rest of quarter: 12.1%) | Decrease |
| Week-1 Commit bias, three over-committing reps | +39%, +28%, +18% | Move toward 0% |
| Q1 2026 expected bookings vs quota | 89.5% ($212K gap) | Increase to 100% or more |

*These recommendations are based on simulated data. Discount findings are observational, and the effectiveness of each intervention would need to be validated with the sales team and measured against the baseline.*

---

## The Power BI Dashboard

Three Power BI pages built around a star schema, DAX measures, a stage funnel using a disconnected stage table, historical expected-bookings calculations and SVG status indicators.

### 1. Overview

Bookings, quota attainment, win rate (including stale deals), bookings vs quota by quarter, attainment by representative and a management attention list.

![Overview](docs/dashboard/1_overview.png.png)

### 2. Pipeline

Stage conversion vs 2024, median days in each stage, lead source quality and win rate by discount band.

![Pipeline](docs/dashboard/2_pipeline.png.png)

### 3. Forecast

Q1 2026 quota vs pipeline vs CRM-weighted pipeline vs expected bookings, forecast bias by representative and win rate by number of close-date slips.

![Forecast](docs/dashboard/3_forecast.png.png)

---

## Google Sheets Workbook

[`sheets/Pipeline_Forecast_Workbook.xlsx`](sheets/Pipeline_Forecast_Workbook.xlsx)

The workbook contains **1,148 formulas and no hard-coded results**. Every formula uses functions compatible with both Google Sheets and Excel.

To open it in Google Sheets:

1. Open Google Drive.
2. Select New → File upload.
3. Upload the workbook.
4. Right-click the uploaded file and select Open with → Google Sheets.
5. Select File → Save as Google Sheets.

### Workbook sheets

- **Attainment:** Bookings, quota and attainment by representative and quarter.
- **Funnel:** Stage conversion with dropdown filters for created year, segment and lead source.
- **Discounts:** Win rate by discount band within each segment, and the end-of-quarter discount gap.
- **Forecast_Accuracy:** Week-1 and Week-7 Commit against actual bookings per representative.
- **Q1_2026_Forecast:** The 196 open deals closing in Q1 2026, valued three ways, with a yellow override column to test alternative win rates.
- **Opportunities, Quota, Forecast, Data_Quality_Log:** Clean data and documented cleaning steps.

**Workbook conventions:**

- Black = formulas.
- Blue = typed inputs.
- Yellow = editable cells for scenario testing.

---

## Data Cleaning & Validation

Each fix is logged with its row count in [`data/clean/data_quality_log.csv`](data/clean/data_quality_log.csv).

The most important data-quality decisions:

- **UK dates (DD/MM/YYYY):** Parsed with an explicit day-first format. Letting the tool guess would swap day and month for every date with a day of 12 or less.
- **1,336 deals with old stage labels:** "Won", "Closed-Won" and "Lost" from before a July 2024 picklist change were mapped to Closed Won / Closed Lost. Without this, H1 2024 win rates miss those deals.
- **308 discounts typed as whole numbers:** Values such as 15 instead of 0.15 on the old field were divided by 100.
- **329 duplicated stage-history rows:** Removed to prevent days in stage from being inflated.
- **755 EMEA deals in EUR:** Converted at the finance team's yearly exchange rate (1.08 in 2024, 1.10 in 2025).
- **9 won deals with a blank close date:** Filled using the date they moved to Closed Won in the stage history. Otherwise, their bookings would fall out of quarterly reporting.
- **80 duplicate accounts:** Accounts with the same company name typed differently were merged, and 85 opportunities were re-pointed.
- **128 stale deals:** Flagged, not deleted, and excluded from pipeline coverage.
- **Quota sheet:** Quarters written three different ways and representative names instead of IDs; all 103 rows were parsed and matched.

### Reconciliation

4,249 raw opportunities − 25 test deals = **4,224 clean opportunities**:

- 544 won.
- 3,329 lost.
- 351 open.
- $12,722,713 in won bookings.

Python, SQL and Google Sheets produce the same totals.

The reconciliation ensures that the analysis, workbook and dashboard use consistent figures.

---

## Definitions & Methodology

| Measure | Definition |
|---|---|
| **Bookings** | Amount after discount (USD) of won deals, counted in the quarter they closed. |
| **Quota attainment** | Bookings ÷ quota. |
| **Win rate** | Won ÷ (won + lost). Win rate including stale also counts stale deals as lost. |
| **Stage conversion** | Of closed deals that reached a stage, the share that reached the next one, by year created. |
| **Stale deal** | Still open, but the close date has already passed. |
| **Slip** | The close date was moved later while the deal was open. |
| **Pipeline coverage** | Open, non-stale pipeline closing in the quarter ÷ the quarter's quota. |
| **CRM-weighted pipeline** | Open amount × the CRM's default stage probability. |
| **Expected bookings** | Open amount × the win rate that closed 2025 deals in the same segment achieved from the same stage. |
| **Forecast bias** | Week-1 Commit ÷ actual bookings − 1. |

Full column-level detail: [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md).

---

## Limitations & Assumptions

- **Simulated data:** Cobalt Route is fictional. The results demonstrate the analytical approach, not the actual performance of a real company.
- **Observational discount findings:** The relationship between discount levels and win rates does not establish that discounts caused lower conversion. Some segment samples, particularly Enterprise, are small.
- **Stage conversion:** Deals still open from 2025 are excluded from stage-conversion calculations, so later 2025 funnel steps are an early read.
- **Win-rate definitions:** The 15.5% reported win rate counts by close year, while the 13.9% shown on the dashboard's Pipeline page counts closed deals created in 2025.
- **Expected bookings:** The Q1 2026 forecast assumes that 2025 historical win rates remain applicable.
- **No cost data:** This project measures bookings, pipeline performance, discounting and forecast reliability. It does not measure gross profit or net profit.
- **Dollar figures represent exposure, not promised gains:** The $171K in discounts above 15%, $2.98M in stale pipeline and $212K expected bookings gap quantify the scale of the issues, not guaranteed financial improvements.

The recommendations are starting points for management decisions. In a real engagement, each finding would be validated with the sales team, implemented with the appropriate owners and evaluated against the baseline KPIs.

---

*Project type: Independent portfolio project · Simulated B2B sales data · Python, PostgreSQL, Google Sheets and Power BI.*

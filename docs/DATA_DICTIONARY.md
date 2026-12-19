# Data Dictionary: Sales Pipeline & Forecast

Clean tables in `data/clean/`, produced by `python/02_clean_data.py`. All money is in USD (EUR deals converted at the yearly finance rate). The data is simulated.

## Star schema

```
                 dim_date ─────────┬───────────────┬──────────────┐
                    │ date          │ quarter_start  │ quarter_start │
                    ▼ close_date    ▼                ▼               │
 dim_rep ──► fact_opportunities   fact_quota      fact_forecast     │
    │             │ opp_id              ▲               ▲            │
    │             ▼                     │               │            │
    │        fact_stage_history         └──── dim_rep ──┘            │
    │                                                                │
 dim_stage (unrelated, funnel axis only)   dim_account, fact_pipeline_snapshot (SQL / Python only)
```

## dim_date (1,280 rows, 2023-07-01 to 2026-12-31)

| Column | Type | Description |
|---|---|---|
| date | date | Calendar day (key) |
| year | int | Calendar year |
| quarter | int | 1-4 |
| year_quarter | text | `2025 Q1` (sort by quarter_start) |
| quarter_start | date | First day of the quarter |
| month_no, month_name, month_start | int / text / date | Month fields |
| week_of_quarter | int | 1-14, week 1 starts on the quarter's first day |

## dim_rep (12 rows)

| Column | Type | Description |
|---|---|---|
| rep_id | text | Salesforce user id, 18 characters (key) |
| rep_name | text | Account executive |
| segment | text | SMB, Mid-Market, Enterprise |
| region | text | North America, EMEA |
| hire_date | date | Clara Jensen joined 2025-04-01 |
| segment_order | int | 1-3, sort order for segment |

## dim_stage (7 rows)

| Column | Type | Description |
|---|---|---|
| stage | text | Prospecting, Discovery, Demo, Proposal, Negotiation, Closed Won, Closed Lost |
| stage_order | int | 1-7 |
| probability | decimal | CRM default probability (10%, 20%, 40%, 60%, 80%, 100%, 0%) |
| forecast_category | text | Pipeline, Best Case, Commit, Closed, Omitted |

## dim_account (1,935 rows)

| Column | Type | Description |
|---|---|---|
| account_id | text | Salesforce account id (key), after merging 80 duplicate records |
| account_name | text | Fictional company name |
| industry, employees, country, segment, region | | Firmographics |

## fact_opportunities (4,224 rows: 544 won, 3,329 lost, 351 open)

One row per opportunity, after removing 25 test deals.

| Column | Type | Description |
|---|---|---|
| opp_id | text | Salesforce opportunity id (key) |
| account_id, rep_id | text | Foreign keys |
| segment, region | text | From the owning rep |
| type | text | New Business, Expansion |
| lead_source | text | Inbound, Outbound, Partner, Event |
| created_date | date | When the deal was created |
| close_date | date | Close date for closed deals; expected close date for open deals |
| status | text | Won, Lost, Open |
| is_stale | 0/1 | Open but the close date is before the export date (2026-01-01). 128 deals |
| current_stage | text | Stage at export |
| highest_stage_order | int | Furthest stage reached: 1 Prospecting … 5 Negotiation, 6 won |
| list_amount_usd | money | Price before discount |
| amount_usd | money | Amount after discount (bookings for won deals). Blank for 163 early-stage open deals with no amount entered |
| discount_pct | decimal | 0.15 = 15% |
| discount_band | text | 0-10%, 10-20%, 20%+, or No proposal (deal never reached Proposal) |
| weighted_amount_usd | money | amount_usd x CRM stage probability, open deals only |
| cycle_days | decimal | Close date − created date (closed deals) |
| slip_count | int | Times the close date was pushed later |
| slip_band | text | `0`, `1`, `2 or more` |
| is_quarter_end_close | 0/1 | Closed in the last two weeks of a quarter |
| created_year | int | Year the deal was created (cohort for conversion) |
| close_quarter | text | `2025Q1` |
| loss_reason | text | Lost deals only |
| original_currency | text | USD or EUR (755 EUR deals converted) |

## fact_stage_history (10,833 rows)

One row per opportunity per stage it entered (rebuilt from the field-history export, duplicates removed).

| Column | Type | Description |
|---|---|---|
| opp_id | text | Foreign key to fact_opportunities |
| rep_id | text | Owner (do not relate in Power BI; use the path through fact_opportunities) |
| stage, stage_order | text / int | Stage entered |
| entered_date, exited_date | date | Exit = entry into the next stage or close |
| days_in_stage | decimal | Exit − entry |
| is_current | 0/1 | 1 = the deal is still in this stage (excluded from medians) |
| created_year | int | Year the deal was created |

## fact_quota (103 rows)

| Column | Type | Description |
|---|---|---|
| rep_id | text | Foreign key |
| quarter_start | date | Quarter (2024 Q1 to 2026 Q1) |
| quota_usd | money | Bookings quota for the quarter |

## fact_forecast (182 rows)

| Column | Type | Description |
|---|---|---|
| rep_id, quarter_start | | Keys |
| week | int | Week of quarter the forecast was submitted (1 or 7) |
| commit_usd | money | Rep's Commit call |
| best_case_usd | money | Rep's Best Case call |

## fact_pipeline_snapshot (102 rows)

Open pipeline per rep at the start of each quarter, 2024 Q1 to 2026 Q1 (`pipeline_usd`, `weighted_usd`, `open_deals`). Used for the coverage-vs-attainment analysis.

## data_quality_log (12 rows)

Every cleaning step: issue, source file, rows affected, action taken and why it matters.

## Measure definitions

| Measure | Definition |
|---|---|
| Bookings | Sum of `amount_usd` of won deals, by close date |
| Quota attainment | Bookings ÷ quota for the same period |
| Win rate | Won ÷ (won + lost) by close date |
| Win rate incl. stale | Won ÷ (won + lost + stale deals with a close date in the period) |
| Stage conversion | Of closed deals that reached stage k, the share that reached stage k+1, by created year |
| Median days in stage | Median `days_in_stage` of completed stage visits |
| Coverage | Open live pipeline closing in a quarter ÷ that quarter's quota |
| CRM-weighted pipeline | Open amount x CRM stage probability |
| Expected bookings | Open amount x win rate that closed 2025 deals of the same segment achieved from the same stage |
| Forecast bias | Commit at week 1 ÷ actual bookings − 1, 2024-2025 |

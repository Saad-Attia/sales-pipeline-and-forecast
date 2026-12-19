-- =====================================================================
-- 01_create_schema.sql
-- Star schema for the Cobalt Route sales pipeline & forecast project
-- (PostgreSQL 14+). Simulated data.
--
--   dim_rep ──< fact_opportunities >── dim_account
--      │            │ └──< fact_stage_history
--      ├──< fact_quota      ├──< fact_forecast      └──< fact_pipeline_snapshot
--   dim_date (calendar, quarters)   dim_stage (order, CRM probability)
-- =====================================================================
DROP SCHEMA IF EXISTS crm CASCADE;
CREATE SCHEMA crm;
SET search_path TO crm;

CREATE TABLE dim_date (
    date             DATE PRIMARY KEY,
    year             SMALLINT NOT NULL,
    quarter          CHAR(2)  NOT NULL,
    year_quarter     CHAR(7)  NOT NULL,      -- '2025 Q1'
    quarter_start    DATE     NOT NULL,
    month_no         SMALLINT NOT NULL,
    month_name       CHAR(3)  NOT NULL,
    month_start      DATE     NOT NULL,
    week_of_quarter  SMALLINT NOT NULL
);

CREATE TABLE dim_rep (
    rep_id         VARCHAR(18) PRIMARY KEY,   -- Salesforce user id
    rep_name       VARCHAR(40) NOT NULL,
    segment        VARCHAR(12) NOT NULL,      -- SMB, Mid-Market, Enterprise
    region         VARCHAR(16) NOT NULL,
    hire_date      DATE NOT NULL,
    segment_order  SMALLINT NOT NULL
);

CREATE TABLE dim_stage (
    stage              VARCHAR(12) PRIMARY KEY,
    stage_order        SMALLINT NOT NULL,     -- 1 Prospecting ... 5 Negotiation, 6 Closed Won, 7 Closed Lost
    probability        NUMERIC(3,2) NOT NULL, -- CRM default probability
    forecast_category  VARCHAR(10) NOT NULL
);

CREATE TABLE dim_account (
    account_id    VARCHAR(18) PRIMARY KEY,
    account_name  VARCHAR(60) NOT NULL,
    industry      VARCHAR(40) NOT NULL,
    employees     INT NOT NULL,
    country       VARCHAR(20) NOT NULL,
    segment       VARCHAR(12) NOT NULL,
    region        VARCHAR(16) NOT NULL
);

CREATE TABLE fact_opportunities (
    opp_id                VARCHAR(18) PRIMARY KEY,
    account_id            VARCHAR(18) NOT NULL REFERENCES dim_account(account_id),
    rep_id                VARCHAR(18) NOT NULL REFERENCES dim_rep(rep_id),
    segment               VARCHAR(12) NOT NULL,
    region                VARCHAR(16) NOT NULL,
    type                  VARCHAR(14) NOT NULL,      -- New Business / Expansion
    lead_source           VARCHAR(10) NOT NULL,      -- Inbound, Outbound, Partner, Event
    created_date          DATE NOT NULL,
    close_date            DATE NOT NULL,             -- actual close date, or the current expected close date if open
    status                VARCHAR(4)  NOT NULL,      -- Won, Lost, Open
    is_stale              SMALLINT NOT NULL,         -- 1 = open but the close date has passed
    current_stage         VARCHAR(12) NOT NULL,
    highest_stage_order   SMALLINT NOT NULL,         -- furthest stage reached (6 = won)
    list_amount_usd       NUMERIC(12,2),             -- blank for early deals with no amount entered
    amount_usd            NUMERIC(12,2),             -- after discount
    discount_pct          NUMERIC(6,4) NOT NULL,
    discount_band         VARCHAR(12) NOT NULL,      -- 0-10%, 10-20%, 20%+, No proposal
    weighted_amount_usd   NUMERIC(12,2),             -- open deals: amount x CRM probability
    cycle_days            NUMERIC(6,1),
    slip_count            SMALLINT NOT NULL,         -- times the close date was moved later
    slip_band             VARCHAR(9) NOT NULL,       -- '0', '1', '2 or more'
    is_quarter_end_close  SMALLINT NOT NULL,         -- closed in the last 2 weeks of a quarter
    created_year          SMALLINT NOT NULL,
    close_quarter         CHAR(6) NOT NULL,          -- '2025Q1'
    loss_reason           VARCHAR(20),
    original_currency     CHAR(3) NOT NULL
);

CREATE TABLE fact_stage_history (
    opp_id         VARCHAR(18) NOT NULL REFERENCES fact_opportunities(opp_id),
    rep_id         VARCHAR(18) NOT NULL,
    stage          VARCHAR(12) NOT NULL,
    stage_order    SMALLINT NOT NULL,
    entered_date   DATE NOT NULL,
    exited_date    DATE NOT NULL,
    days_in_stage  NUMERIC(6,1) NOT NULL,
    is_current     SMALLINT NOT NULL,                -- 1 = the deal is still in this stage
    created_year   SMALLINT NOT NULL,
    PRIMARY KEY (opp_id, stage)
);

CREATE TABLE fact_quota (
    rep_id         VARCHAR(18) NOT NULL REFERENCES dim_rep(rep_id),
    quarter_start  DATE NOT NULL,
    quota_usd      NUMERIC(12,2) NOT NULL,
    PRIMARY KEY (rep_id, quarter_start)
);

CREATE TABLE fact_forecast (
    rep_id         VARCHAR(18) NOT NULL REFERENCES dim_rep(rep_id),
    quarter_start  DATE NOT NULL,
    week           SMALLINT NOT NULL,                -- week of the quarter the forecast was submitted (1 or 7)
    commit_usd     NUMERIC(12,2) NOT NULL,
    best_case_usd  NUMERIC(12,2) NOT NULL,
    PRIMARY KEY (rep_id, quarter_start, week)
);

CREATE TABLE fact_pipeline_snapshot (
    quarter_start  DATE NOT NULL,                    -- pipeline as it stood on the quarter's first day
    rep_id         VARCHAR(18) NOT NULL REFERENCES dim_rep(rep_id),
    pipeline_usd   NUMERIC(14,2) NOT NULL,           -- open deals with a close date inside that quarter
    weighted_usd   NUMERIC(14,2) NOT NULL,
    open_deals     INT NOT NULL,
    PRIMARY KEY (quarter_start, rep_id)
);

CREATE INDEX ix_opp_rep_close ON fact_opportunities (rep_id, close_date);
CREATE INDEX ix_opp_status    ON fact_opportunities (status, created_year);

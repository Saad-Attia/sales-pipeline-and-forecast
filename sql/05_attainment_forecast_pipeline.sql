-- =====================================================================
-- 05_attainment_forecast_pipeline.sql
-- Are we hitting the number, can we trust the forecast, and is there
-- enough pipeline for Q1 2026? Matches outputs/tables t02, t03, t11, t12, t14.
-- =====================================================================
SET search_path TO crm;

-- Q1a. Attainment by year
SELECT EXTRACT(YEAR FROM quarter_start)::int                       AS year,
       SUM(bookings_usd)                                            AS bookings_usd,
       SUM(quota_usd)                                               AS quota_usd,
       ROUND(SUM(bookings_usd) / SUM(quota_usd), 4)                 AS attainment,
       ROUND(AVG(CASE WHEN attainment >= 1 THEN 1.0 ELSE 0 END), 4)  AS share_of_rep_quarters_at_quota
FROM v_rep_quarter
WHERE quarter_start < '2026-01-01'
GROUP BY 1
ORDER BY 1;

-- Q1b. Attainment by quarter
SELECT quarter_start,
       SUM(bookings_usd)                            AS bookings_usd,
       SUM(quota_usd)                               AS quota_usd,
       ROUND(SUM(bookings_usd) / SUM(quota_usd), 4) AS attainment
FROM v_rep_quarter
WHERE quarter_start < '2026-01-01'
GROUP BY quarter_start
ORDER BY quarter_start;

-- Q1c. Reported win rate vs win rate with stale deals counted as lost
WITH yr AS (
    SELECT EXTRACT(YEAR FROM close_date)::int AS year,
           COUNT(*) FILTER (WHERE status = 'Won')                        AS won,
           COUNT(*) FILTER (WHERE status IN ('Won', 'Lost'))             AS closed,
           COUNT(*) FILTER (WHERE is_stale = 1)                          AS stale
    FROM fact_opportunities
    GROUP BY 1
)
SELECT year,
       ROUND(won::numeric / closed, 4)            AS reported_win_rate,
       stale,
       ROUND(won::numeric / (closed + stale), 4)  AS win_rate_incl_stale
FROM yr
WHERE year IN (2024, 2025)
ORDER BY year;

-- Q4a. Forecast bias by rep: week-1 and week-7 commit vs actual bookings, 2024-2025
WITH f AS (
    SELECT rep_id, week, SUM(commit_usd) AS commit_usd
    FROM fact_forecast
    GROUP BY rep_id, week
),
b AS (
    SELECT rep_id, SUM(amount_usd) AS bookings_usd
    FROM fact_opportunities
    WHERE status = 'Won' AND close_date BETWEEN '2024-01-01' AND '2025-12-31'
    GROUP BY rep_id
)
SELECT r.rep_name,
       f.week,
       f.commit_usd,
       b.bookings_usd,
       ROUND(f.commit_usd / b.bookings_usd - 1, 4) AS bias
FROM f
JOIN b USING (rep_id)
JOIN dim_rep r USING (rep_id)
ORDER BY f.week, bias DESC;

-- Q4b. Win rate by how often the close date slipped (deals that reached Proposal)
SELECT LEAST(slip_count, 2)                                        AS slips_capped,
       COUNT(*)                                                    AS deals,
       ROUND(AVG(CASE WHEN status = 'Won' THEN 1.0 ELSE 0 END), 4) AS win_rate
FROM v_closed
WHERE highest_stage_order >= 4
  AND created_year IN (2024, 2025)
GROUP BY 1
ORDER BY 1;

-- Q5a. Q1 2026: open pipeline valued three ways against quota
WITH live AS (
    SELECT o.*, w.win_rate_from_stage
    FROM fact_opportunities o
    JOIN v_win_rate_from_stage w
      ON w.segment = o.segment AND w.stage = o.current_stage
    WHERE o.status = 'Open'
      AND o.is_stale = 0
      AND o.close_date BETWEEN '2026-01-01' AND '2026-03-31'
),
quota AS (
    SELECT SUM(quota_usd) AS quota_usd FROM fact_quota WHERE quarter_start = '2026-01-01'
)
SELECT q.quota_usd,
       SUM(l.amount_usd)                                                 AS pipeline_usd,
       ROUND(SUM(l.amount_usd) / q.quota_usd, 2)                         AS coverage,
       ROUND(SUM(l.weighted_amount_usd), 2)                              AS crm_weighted_usd,
       ROUND(SUM(l.amount_usd * l.win_rate_from_stage), 2)               AS expected_usd,
       ROUND(SUM(l.amount_usd * l.win_rate_from_stage) / q.quota_usd, 4) AS expected_vs_quota,
       SUM(l.amount_usd) FILTER (WHERE l.slip_count >= 2)                AS slipped_twice_usd
FROM live l CROSS JOIN quota q
GROUP BY q.quota_usd;

-- Q5b. Stale pipeline: open deals whose close date has already passed
SELECT COUNT(*)                                                      AS stale_deals,
       SUM(amount_usd)                                               AS stale_usd,
       ROUND(SUM(amount_usd) / (SELECT SUM(amount_usd) FROM fact_opportunities WHERE status = 'Open'), 4) AS share_of_open_value
FROM fact_opportunities
WHERE is_stale = 1;

-- Q5c. Coverage at the start of a quarter vs attainment that quarter
WITH m AS (
    SELECT s.rep_id, s.quarter_start, s.pipeline_usd / q.quota_usd AS coverage, v.attainment
    FROM fact_pipeline_snapshot s
    JOIN fact_quota q   USING (rep_id, quarter_start)
    JOIN v_rep_quarter v USING (rep_id, quarter_start)
    WHERE s.quarter_start < '2026-01-01'
)
SELECT CASE WHEN coverage < 2 THEN 'under 2x' WHEN coverage < 3 THEN '2x-3x' ELSE '3x+' END AS band,
       COUNT(*)                                                     AS rep_quarters,
       ROUND(AVG(attainment), 4)                                    AS avg_attainment
FROM m
GROUP BY 1
ORDER BY MIN(coverage);

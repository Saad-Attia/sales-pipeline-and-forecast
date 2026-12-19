-- =====================================================================
-- 03_views.sql
-- Reusable views + a check that the furthest stage reached, rebuilt from
-- the stage history, matches the column Power BI uses.
-- =====================================================================
SET search_path TO crm;

-- 1. Bookings and quota by rep and quarter
CREATE OR REPLACE VIEW v_rep_quarter AS
WITH bookings AS (
    SELECT rep_id,
           DATE_TRUNC('quarter', close_date)::date AS quarter_start,
           SUM(amount_usd)                          AS bookings_usd,
           COUNT(*)                                 AS deals_won
    FROM fact_opportunities
    WHERE status = 'Won'
    GROUP BY 1, 2
)
SELECT q.rep_id,
       r.rep_name,
       r.segment,
       q.quarter_start,
       q.quota_usd,
       COALESCE(b.bookings_usd, 0)                               AS bookings_usd,
       COALESCE(b.deals_won, 0)                                  AS deals_won,
       COALESCE(b.bookings_usd, 0) / NULLIF(q.quota_usd, 0)      AS attainment
FROM fact_quota q
JOIN dim_rep r USING (rep_id)
LEFT JOIN bookings b USING (rep_id, quarter_start);

-- 2. Closed deals only (won or lost), with the year they closed
CREATE OR REPLACE VIEW v_closed AS
SELECT o.*, EXTRACT(YEAR FROM o.close_date)::int AS close_year
FROM fact_opportunities o
WHERE o.status IN ('Won', 'Lost');

-- 3. Win rate from each stage, 2025 deals that are closed, by segment
--    ("of the closed 2025 deals that reached this stage, how many were won?")
CREATE OR REPLACE VIEW v_win_rate_from_stage AS
SELECT c.segment,
       s.stage,
       s.stage_order,
       COUNT(*)                                                    AS deals,
       AVG(CASE WHEN c.status = 'Won' THEN 1.0 ELSE 0 END)         AS win_rate_from_stage
FROM v_closed c
JOIN dim_stage s ON s.stage_order BETWEEN 1 AND 5
                AND c.highest_stage_order >= s.stage_order
WHERE c.created_year = 2025
GROUP BY c.segment, s.stage, s.stage_order;

-- ---------------------------------------------------------------------
-- Check: furthest stage rebuilt from fact_stage_history (6 for won deals)
-- must equal fact_opportunities.highest_stage_order. Expect 0.
-- ---------------------------------------------------------------------
WITH rebuilt AS (
    SELECT o.opp_id,
           CASE WHEN o.status = 'Won' THEN 6 ELSE MAX(h.stage_order) END AS max_stage
    FROM fact_opportunities o
    JOIN fact_stage_history h USING (opp_id)
    GROUP BY o.opp_id, o.status
)
SELECT COUNT(*) AS stage_mismatches
FROM rebuilt r
JOIN fact_opportunities o USING (opp_id)
WHERE r.max_stage <> o.highest_stage_order;

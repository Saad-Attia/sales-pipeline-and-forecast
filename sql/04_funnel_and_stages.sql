-- =====================================================================
-- 04_funnel_and_stages.sql
-- Where do deals stall or drop out? Matches outputs/tables t05, t06, t07.
-- =====================================================================
SET search_path TO crm;

-- Q2a. Stage-to-stage conversion of closed deals, by the year they were created
WITH steps AS (
    SELECT generate_series(1, 5) AS k
)
SELECT c.created_year,
       s1.stage                                                   AS from_stage,
       COUNT(*) FILTER (WHERE c.highest_stage_order >= k)         AS reached,
       COUNT(*) FILTER (WHERE c.highest_stage_order >= k + 1)     AS advanced,
       ROUND(COUNT(*) FILTER (WHERE c.highest_stage_order >= k + 1)::numeric
           / NULLIF(COUNT(*) FILTER (WHERE c.highest_stage_order >= k), 0), 4) AS conversion
FROM v_closed c
CROSS JOIN steps
JOIN dim_stage s1 ON s1.stage_order = steps.k
WHERE c.created_year IN (2024, 2025)
GROUP BY c.created_year, steps.k, s1.stage
ORDER BY c.created_year, steps.k;

-- Q2b. Lead source: Demo -> Proposal and overall win rate (deals created 2024-2025)
SELECT lead_source,
       COUNT(*)                                                                    AS closed_deals,
       ROUND(COUNT(*) FILTER (WHERE highest_stage_order >= 4)::numeric
           / NULLIF(COUNT(*) FILTER (WHERE highest_stage_order >= 3), 0), 4)        AS demo_to_proposal,
       ROUND(AVG(CASE WHEN status = 'Won' THEN 1.0 ELSE 0 END), 4)                  AS win_rate
FROM v_closed
WHERE created_year IN (2024, 2025)
GROUP BY lead_source
ORDER BY win_rate DESC;

-- Q2c. Median days in each stage (completed visits only), by segment and created year
SELECT o.segment,
       h.created_year,
       h.stage,
       ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY h.days_in_stage)::numeric, 1) AS median_days
FROM fact_stage_history h
JOIN fact_opportunities o USING (opp_id)
WHERE h.is_current = 0
  AND h.created_year IN (2024, 2025)
GROUP BY o.segment, h.created_year, h.stage, h.stage_order
ORDER BY o.segment, h.created_year, h.stage_order;

-- Q3a. Do discounts win deals? Win rate after reaching Negotiation, by segment and discount band
SELECT segment,
       discount_band,
       COUNT(*)                                                    AS deals,
       ROUND(AVG(CASE WHEN status = 'Won' THEN 1.0 ELSE 0 END), 4) AS win_rate
FROM v_closed
WHERE highest_stage_order >= 5
  AND created_year IN (2024, 2025)
GROUP BY segment, discount_band
ORDER BY segment, discount_band;

-- Q3b. End-of-quarter discounting (deals that reached Proposal, closed 2024-2025)
SELECT is_quarter_end_close,
       COUNT(*)                                                    AS deals,
       ROUND(AVG(discount_pct), 4)                                 AS avg_discount,
       ROUND(AVG(CASE WHEN status = 'Won' THEN 1.0 ELSE 0 END), 4) AS win_rate
FROM v_closed
WHERE highest_stage_order >= 4
  AND close_year IN (2024, 2025)
GROUP BY is_quarter_end_close;

-- =====================================================================
-- 02_load_data.sql   Run from the project root:  psql -d yourdb -f sql/02_load_data.sql
-- =====================================================================
SET search_path TO crm;

\copy dim_date               FROM 'data/clean/dim_date.csv'               WITH (FORMAT csv, HEADER true)
\copy dim_rep                FROM 'data/clean/dim_rep.csv'                WITH (FORMAT csv, HEADER true)
\copy dim_stage              FROM 'data/clean/dim_stage.csv'              WITH (FORMAT csv, HEADER true)
\copy dim_account            FROM 'data/clean/dim_account.csv'            WITH (FORMAT csv, HEADER true)
\copy fact_opportunities     FROM 'data/clean/fact_opportunities.csv'     WITH (FORMAT csv, HEADER true)
\copy fact_stage_history     FROM 'data/clean/fact_stage_history.csv'     WITH (FORMAT csv, HEADER true)
\copy fact_quota             FROM 'data/clean/fact_quota.csv'             WITH (FORMAT csv, HEADER true)
\copy fact_forecast          FROM 'data/clean/fact_forecast.csv'          WITH (FORMAT csv, HEADER true)
\copy fact_pipeline_snapshot FROM 'data/clean/fact_pipeline_snapshot.csv' WITH (FORMAT csv, HEADER true)

-- checks every other tool must match
SELECT status, COUNT(*) AS deals, SUM(amount_usd) AS amount_usd
FROM fact_opportunities GROUP BY status ORDER BY status;

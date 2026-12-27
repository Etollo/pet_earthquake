CREATE TABLE stg."tmp_fct_avg_day_earthquake_2026-03-01" AS SELECT time::date AS date, avg(mag::float) FROM ods.fact_earthquake WHERE time::date = '2026-03-01' GROUP BY 1

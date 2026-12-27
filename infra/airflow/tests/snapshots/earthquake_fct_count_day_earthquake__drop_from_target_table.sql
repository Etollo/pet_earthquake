DELETE FROM dm.fct_count_day_earthquake WHERE date IN ( SELECT date FROM stg."tmp_fct_count_day_earthquake_2026-03-01" )

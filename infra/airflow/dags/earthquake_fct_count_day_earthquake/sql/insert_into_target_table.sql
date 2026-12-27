{% import 'common/macros.sql' as common -%}
{% set ds = data_interval_start.format('YYYY-MM-DD') -%}
{{ common.insert_target_rows(params.target_schema, params.target_table, params.stg_schema, params.tmp_table_prefix ~ ds) }}

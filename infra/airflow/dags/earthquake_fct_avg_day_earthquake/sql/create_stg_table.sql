{% import 'common/macros.sql' as common -%}
{% set ds = data_interval_start.format('YYYY-MM-DD') -%}
{{ common.create_stg_table(params.stg_schema, params.tmp_table_prefix ~ ds, params.source_schema, params.source_table, params.aggregation, ds) }}
